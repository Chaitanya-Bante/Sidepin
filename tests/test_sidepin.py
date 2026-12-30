import http.client, json, os, tempfile, threading, unittest
from pathlib import Path
from sidepin.watcher import Reader, MAX, validate
from sidepin.server import Server
from sidepin.reducer import Reducer

fixtures = Path(__file__).parent / "fixtures"


class Reduction(unittest.TestCase):
    def setUp(self):
        self.r = Reducer()
        for line in (fixtures / "demo.jsonl").read_bytes().splitlines():
            self.r.feed(line)
        self.d = self.r.data

    def event(self, **kwargs):
        self.r.apply(dict(type="event_msg", payload=kwargs))

    def test_demo(self):
        for key, v in [
            ("context-remaining", 63),
            ("five-hour-limit", 78),
            ("weekly-limit", 92),
            ("task-progress", "2 / 4"),
            ("used-tokens", 193412),
        ]:
            self.assertEqual(self.d[key]["v"], v)

    def test_compaction(self):
        self.r.feed((fixtures / "compaction.jsonl").read_bytes())
        self.assertNotIn("current", self.d)
        self.assertNotIn("context-remaining", self.d)
        self.assertIn("used-tokens", self.d)

    def test_denominator(self):
        for w in [0, -1, False, None, "100"]:
            self.event(
                type="token_count",
                info=dict(
                    model_context_window=w, last_token_usage=dict(total_tokens=1)
                ),
            )
            self.assertNotIn("context-used", self.d)
        for used, left in [(0, 100), (101, 0)]:
            self.event(
                type="token_count",
                info=dict(
                    model_context_window=100, last_token_usage=dict(total_tokens=used)
                ),
            )
            self.assertEqual(self.d["context-remaining"]["v"], left)

    def test_expired(self):
        self.r.feed((fixtures / "expired.jsonl").read_bytes())
        self.assertEqual(self.d["five-hour-limit"], dict(v=0, t=None, reset=1))

    def test_freshness(self):
        original = self.d.copy()
        self.event(
            type="token_count",
            rate_limits=dict(
                limit_id="other", primary=dict(used_percent=100, window_minutes=300)
            ),
        )
        self.event(type="task_complete")
        for key in ["five-hour-limit", "current"]:
            self.assertEqual(self.d[key], original[key])
        self.assertEqual(self.d["run-state"]["v"], "Complete")

    def test_privacy(self):
        self.r.apply(
            dict(
                type="response_item",
                payload=dict(
                    type="function_call",
                    name="update_plan",
                    arguments={"plan": [dict(status="completed", step="PRIVATE")]},
                ),
            )
        )
        self.event(type="user_message", message="PRIVATE")
        self.event(
            type="token_count",
            rate_limits=dict(account_id="PRIVATE", credits="PRIVATE"),
        )
        self.r.apply(
            dict(type="turn_context", payload={"model": {"secret": "PRIVATE"}})
        )
        self.assertNotIn("PRIVATE", json.dumps(self.d))
        self.assertEqual(self.d["task-progress"]["v"], "1 / 1")

    def test_settings(self):
        self.event(
            type="thread_settings_applied",
            thread_settings={
                "model": "new",
                "reasoning_effort": "low",
                "daybreak": False,
            },
        )
        self.assertEqual(self.d["model"]["v"], "new")
        self.assertEqual(self.d["daybreak"]["v"], "Off")

    def test_split_and_text_privacy(self):
        self.assertEqual(
            self.d["current"]["split"],
            {"cached": 73216, "uncached": 17024, "output": 4480},
        )
        r = Reducer()
        for kind in ("input_text", "input_image"):
            r.apply(
                dict(
                    type="response_item",
                    payload=dict(
                        type="custom_tool_call_output",
                        output=[dict(type=kind, text="PRIVATE")],
                    ),
                )
            )
        r.apply(
            dict(
                type="response_item", payload=dict(type="reasoning", summary="PRIVATE")
            )
        )
        r.apply(
            dict(
                type="event_msg",
                payload=dict(
                    type="token_count",
                    info=dict(
                        last_token_usage=dict(
                            total_tokens=10,
                            input_tokens=8,
                            cached_input_tokens=0,
                            output_tokens=2,
                        )
                    ),
                ),
            )
        )
        self.assertEqual(r.data["current"]["characters"], {"results": 7})
        self.assertEqual(r.data["current"]["split"]["cached"], 0)
        self.assertNotIn("PRIVATE", json.dumps(r.data))

    def test_split_reset(self):
        self.event(type="context_compacted")
        self.event(
            type="token_count",
            info={
                "last_token_usage": {
                    "total_tokens": 7,
                    "input_tokens": 6,
                    "output_tokens": 5,
                }
            },
        )
        self.assertEqual(self.d["current"]["characters"], {})
        self.assertEqual(self.d["current"]["split"], {})


class Tail(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "test.jsonl"
        self.reader = Reader(self.path)
        self.path.write_bytes((fixtures / "partial.jsonl").read_bytes())

    def append(self, line):
        with self.path.open("ab") as f:
            f.write(line)

    def test_partial(self):
        self.assertNotIn("run-state", self.reader.snapshot())
        self.append(b"\n")
        self.assertEqual(self.reader.snapshot()["run-state"]["v"], "Aborted")

    def test_oversize(self):
        self.append(b"\n" + b"x" * (MAX + 200))
        self.assertTrue(self.reader.snapshot()["degraded"])
        self.append(b"\n" + (fixtures / "demo.jsonl").read_bytes())
        self.assertEqual(self.reader.snapshot()["run-state"]["v"], "Started")

    def test_replace(self):
        self.append(b"\n")
        self.reader.snapshot()
        other = self.path.with_name("next.jsonl")
        other.write_bytes((fixtures / "demo.jsonl").read_bytes())
        other.replace(self.path)
        self.assertIn("model", self.reader.snapshot())
        self.path.write_bytes(b"")
        self.assertNotIn("model", self.reader.snapshot())
        self.path.unlink()
        self.assertIn("unavailable", self.reader.snapshot()["writer"])
        self.path.touch()
        self.assertEqual("Watching", self.reader.snapshot()["writer"])

    def test_symlink(self):
        link = self.path.with_name("link.jsonl")
        link.symlink_to(self.path)
        with self.assertRaises(ValueError):
            validate(link)

    def test_malformed(self):
        self.path.write_bytes(b"\xff\n{}\n")
        self.assertTrue(self.reader.snapshot()["degraded"])


class HTTP(unittest.TestCase):
    def setUp(self):
        s = self.s = Server(0)
        threading.Thread(target=s.serve_forever, args=(0.02,), daemon=True).start()
        self.addCleanup(s.server_close)
        self.addCleanup(s.shutdown)

    def get(self, path="/events", **headers):
        c = http.client.HTTPConnection(*self.s.server_address, timeout=2)
        self.addCleanup(c.close)
        c.request("GET", path, headers=headers)
        r = c.getresponse()
        self.addCleanup(r.close)
        return r

    def test_theme_manifests(self):
        for path in Path("web/themes").glob("*/theme.json"):
            base = "/themes/" + path.parent.name + "/"
            manifest = json.loads(self.get(base + "theme.json").read())
            self.assertEqual(manifest["id"], path.parent.name)
            for key in ("css", "scene", "icon"):
                self.assertEqual(self.get(base + manifest[key]).status, 200)
            self.assertEqual(self.get(base + "../server.py").status, 404)

    def test_boundary(self):
        self.assertEqual(self.s.server_address[0], "127.0.0.1")
        self.assertEqual(self.get().status, 403)
        for h in [
            {"Host": "localhost"},
            {"Origin": "null"},
            {"Origin": "https://example.com"},
        ]:
            self.assertEqual(self.get(**{"X-Sidepin": self.s.key}, **h).status, 403)
        for path in ["/../sidepin.py", "/tests/fixtures/demo.jsonl", "/events?key=x"]:
            self.assertEqual(self.get(path).status, 404)
        self.assertIn(
            "frame-ancestors 'none'", self.get("/").getheader("Content-Security-Policy")
        )

    def test_delta(self):
        self.s.publish(dict(a=1, b=2, c=3))
        r = self.get(**{"X-Sidepin": self.s.key})
        self.assertEqual(json.loads(r.readline()[6:]), dict(a=1, b=2, c=3))
        r.readline()
        self.s.publish(dict(a=1, b=0))
        self.assertEqual(json.loads(r.readline()[6:]), dict(b=0, c=None))


class Catalog(unittest.TestCase):
    def test_ids(self):
        import re

        source = Path("web/preferences.js").read_text()
        table = Path("docs/parity.md").read_text()
        ids = re.findall(r"^\| ([a-z-]+) \|", table, re.M)
        self.assertEqual(len(set(ids)), 33)
        for field in ids:
            self.assertRegex(source, r"(?<![a-z-])" + field + r"(?![a-z-])")
