"""Only values explicitly selected here may leave the reader."""

import json
import socket
from datetime import datetime


def obj(x):
    return x if isinstance(x, dict) else {}


def count(x):
    return type(x) is int and 0 <= x <= 2**53 - 1


def clean(x):
    return isinstance(x, str) and 0 < len(x) <= 4096 and x.isprintable()


class Reducer:
    def __init__(self):
        self.data = {"hostname": {"v": socket.gethostname(), "t": None}}
        self.window = None
        self.text_sizes = {}

    def measure_text(self, item):
        """Count visible text only. Never retain content or dynamic labels."""
        kind = item.get("type")
        if kind == "message":
            category = {
                "user": "user",
                "assistant": "assistant",
                "developer": "instructions",
                "system": "instructions",
            }.get(item.get("role"))
            content = item.get("content")
        elif kind in ("function_call_output", "custom_tool_call_output"):
            category, content = "results", item.get("output")
        elif kind in ("function_call", "custom_tool_call"):
            category, content = "calls", item.get("arguments", item.get("input"))
        elif kind == "agent_message":
            category, content = "agents", item.get("content")
        else:
            return
        if not category:
            return
        size = 0
        if isinstance(content, str):
            size = len(content)
        elif isinstance(content, list):
            for part in content:
                text = obj(part).get("text")
                if obj(part).get("type") in (
                    "input_text",
                    "output_text",
                    "text",
                ) and isinstance(text, str):
                    size += len(text)
        if size:
            self.text_sizes[category] = self.text_sizes.get(category, 0) + size

    def feed(self, line):
        try:
            record = json.loads(line)
            if not isinstance(record, dict):
                raise ValueError
            self.apply(record)
        except (ValueError, TypeError, OverflowError, RecursionError):
            self.data["degraded"] = True

    def apply(self, r):
        d = self.data
        t = r.get("timestamp")
        if clean(t):
            try:
                stamp = datetime.fromisoformat(t.replace("Z", "+00:00"))
                t = stamp.isoformat(timespec="milliseconds") if stamp.tzinfo else None
            except ValueError:
                t = None
        else:
            t = None
        d["event"] = t

        def put(key, v, **extra):
            if clean(v) or count(v) or (type(v) is float and 0 <= v <= 100):
                d[key] = {"v": v, "t": t, **extra}

        p = obj(r.get("payload"))
        typ = r.get("type")
        event = p.get("type") if typ == "event_msg" else None
        if typ == "response_item":
            self.measure_text(p)
        if typ == "session_meta":
            for field, key in [
                ("thread-id", "id"),
                ("codex-version", "cli_version"),
                ("provider", "model_provider"),
                ("thread-name", "thread_name"),
                ("current-dir", "cwd"),
            ]:
                if clean(p.get(key)):
                    put(field, p[key])
            put("git-branch", obj(p.get("git")).get("branch"))
        if typ == "turn_context" or event == "thread_settings_applied":
            s = p if typ == "turn_context" else obj(p.get("thread_settings"))
            for field, key in [
                ("model", "model"),
                ("reasoning", "effort"),
                ("reasoning", "reasoning_effort"),
                ("current-dir", "cwd"),
                ("approval-mode", "approval_policy"),
                ("profile", "profile"),
                ("provider", "model_provider_id"),
            ]:
                if key in s:
                    d.pop(field, None)
                    if clean(s[key]):
                        put(field, s[key])
            put(
                "permissions",
                obj(s.get("active_permission_profile")).get("id")
                or obj(s.get("sandbox_policy")).get("type"),
            )
            if type(s.get("daybreak")) is bool:
                put("daybreak", "On" if s["daybreak"] else "Off")
            if "service_tier" in s:
                d.pop("fast-mode", None)
                if s["service_tier"] in ("fast", "priority", "default", "flex"):
                    put("fast-mode", s["service_tier"] + " requested")
        if event == "thread_name_updated":
            d.pop("thread-name", None)
            put("thread-name", p.get("thread_name"))
        if event in ("task_started", "task_complete", "turn_aborted"):
            put(
                "run-state",
                {
                    "task_started": "Started",
                    "task_complete": "Complete",
                    "turn_aborted": "Aborted",
                }[event],
            )
            if event == "task_started":
                d.pop("task-progress", None)
                w = p.get("model_context_window")
                if count(w) and w:
                    if w != self.window:
                        self.clear_context()
                    self.window = w
                    put("context-window-size", w)
        if typ == "compacted" or event == "context_compacted":
            self.text_sizes.clear()
            self.clear_context()
        if (
            typ == "response_item"
            and p.get("type") == "function_call"
            and p.get("name") == "update_plan"
        ):
            args = p.get("arguments")
            plan = obj(json.loads(args) if isinstance(args, str) else args).get("plan")
            if isinstance(plan, list) and all(
                obj(x).get("status") in ("pending", "in_progress", "completed")
                for x in plan
            ):
                d.pop("task-progress", None)
                if plan:
                    put(
                        "task-progress",
                        f"{sum(x['status']=='completed' for x in plan)} / {len(plan)}",
                    )
        if event != "token_count":
            return
        info = obj(p.get("info"))
        if info:
            totals = obj(info.get("total_token_usage"))
            for field, key in [
                ("used-tokens", "total_tokens"),
                ("total-input-tokens", "input_tokens"),
                ("total-output-tokens", "output_tokens"),
            ]:
                if count(totals.get(key)):
                    put(field, totals[key])
            used = obj(info.get("last_token_usage")).get("total_tokens")
            w = info.get("model_context_window", self.window)
            if "model_context_window" in info:
                self.window = w if count(w) and w else None
                d.pop("context-window-size", None)
                if self.window:
                    put("context-window-size", w)
            self.clear_context()
            if count(used):
                last = obj(info.get("last_token_usage"))
                inputs, outputs = last.get("input_tokens"), last.get("output_tokens")
                cached = last.get("cached_input_tokens")
                split = {}
                if count(inputs) and count(outputs) and inputs + outputs == used:
                    split = {"input": inputs, "output": outputs}
                    if count(cached) and cached <= inputs:
                        split = {
                            "cached": cached,
                            "uncached": inputs - cached,
                            "output": outputs,
                        }
                put("current", used, split=split, characters=self.text_sizes.copy())
                if count(w) and w:
                    pct = min(100, round(100 * used / w))
                    put("context-used", pct)
                    put("context-remaining", 100 - pct)
        limits = obj(p.get("rate_limits"))
        if limits.get("limit_id") != "codex":
            return
        for key in ("primary", "secondary"):
            m = obj(limits.get(key))
            v = m.get("used_percent")
            reset = m.get("resets_at")
            if type(v) not in (float, int) or not 0 <= v <= 100:
                continue
            field = {300: "five-hour-limit", 10080: "weekly-limit"}.get(
                m.get("window_minutes")
            )
            if field:
                put(
                    field,
                    round(100 - v, 2),
                    reset=reset if count(reset) and reset < 253402300800 else None,
                )

    def clear_context(self):
        for key in ["current", "context-used", "context-remaining"]:
            self.data.pop(key, None)
