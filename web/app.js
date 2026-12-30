import { prefs, ids, editor, themeIds, saveTheme } from "./preferences.js";
const $ = (id) => document.getElementById(id);
const themes = new Map();
const picker = $("theme");
const screens = document.querySelectorAll("[data-target]");
for (const el of screens) {
  el.onclick = () =>
    el.dataset.target === "session"
      ? $("details").showModal()
      : $(el.dataset.target).focus();
}
for (const id of themeIds) {
  const base = "themes/" + id + "/";
  try {
    const response = await fetch(base + "theme.json");
    if (!response.ok) continue;
    const theme = await response.json();
    if (theme.id !== id) continue;
    const link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = base + theme.css;
    link.media = "not all";
    document.head.append(link);
    themes.set(id, { ...theme, base, link });
    picker.add(new Option(theme.name, id));
  } catch {
    /* A missing optional manifest should not block monitoring. */
  }
}
function applyTheme(id) {
  const theme = themes.get(id) || themes.values().next().value;
  if (!theme) {
    picker.disabled = true;
    return;
  }
  picker.value = theme.id;
  for (const item of themes.values())
    item.link.media = item === theme ? "all" : "not all";
  const landscape = theme.layout === "sidebar";
  document.body.dataset.theme = theme.id;
  $("room").hidden = landscape;
  $("landscape").hidden = $("shareTitle").hidden = !landscape;
  $("effects").closest("label").hidden = landscape;
  const scene = landscape
    ? document.querySelector("#landscape img")
    : $("scene");
  scene.hidden = false;
  scene.onerror = () => (scene.hidden = true);
  scene.src = theme.base + theme.scene;
  document.querySelector(".brand img").src = theme.base + theme.icon;
  document.querySelector('link[rel="icon"]').href = theme.base + theme.icon;
  theme.screens.forEach(([x, y, w, h], i) =>
    Object.assign(screens[i].style, {
      left: x / 3.2 + "%",
      top: y / 1.6 + "%",
      width: w / 3.2 + "%",
      height: h / 1.6 + "%",
    }),
  );
}
applyTheme(prefs.theme);
picker.onchange = () => {
  applyTheme(picker.value);
  saveTheme(picker.value);
};
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
function animate(node, frames, duration, delay = 0) {
  if (reduced.matches || document.hidden || prefs.compact) return;
  node.getAnimations().forEach((animation) => animation.cancel());
  node.animate(frames, {
    duration,
    delay,
    fill: "backwards",
    easing: "steps(5,end)",
  });
}
function put(id, value) {
  const node = $(id);
  if (node.textContent === String(value)) return;
  node.textContent = value;
  if (online && ["left", "right", "center"].includes(id)) {
    animate(
      node,
      [{ color: "#fff" }, { color: getComputedStyle(node).color }],
      180,
    );
  }
}
function row(parent, id, label) {
  const el = document.createElement("div");
  el.className = "row";
  el.textContent = label;
  el.appendChild(document.createElement("strong")).id = id;
  $(parent).append(el);
}
for (const [parent, rows] of Object.entries({
  session: {
    "project-name": "Project",
    "git-branch": "Initial branch",
    provider: "Provider",
    machine: "Model",
  },
  tokens: {
    context: "Context",
    "total-input-tokens": "Input",
    "total-output-tokens": "Output",
    "used-tokens": "Total",
  },
  task: { "run-state": "Last event", when: "At", "task-progress": "Steps" },
  five: { "five-hour-limit": "5 hours" },
  week: { "weekly-limit": "Weekly" },
}))
  for (const [id, label] of Object.entries(rows)) row(parent, id, label);
for (const id of ["five", "week"])
  $(id).appendChild(document.createElement("p")).id = id + "Time";

let data = {},
  connection = "Connecting",
  online = false;
const dash = "—";
const time = (t) => (t ? new Date(t).toLocaleTimeString("en-GB") : dash);
function age(t) {
  if (!t) return "time unknown";
  const mins = Math.floor((Date.now() - Date.parse(t)) / 60000);
  return mins < 0
    ? "future timestamp"
    : mins < 1
      ? "<1m ago"
      : mins < 60
        ? mins + "m ago"
        : mins < 1440
          ? Math.floor(mins / 60) + "h ago"
          : Math.floor(mins / 1440) + "d ago";
}
const expired = (id) =>
  data[id]?.reset != null && Date.now() >= data[id].reset * 1000;
const fmt = (n) =>
  typeof n === "number" ? n.toLocaleString("en-US") : (n ?? dash);
function value(id) {
  const v = data[id]?.v;
  switch (id) {
    case "model-with-reasoning":
      return value("model") + " / " + value("reasoning");
    case "thread-title":
      return data["thread-name"]?.v ?? value("thread-id");
    case "current-dir":
      return v ? "…/" + v.split("/").pop() : dash;
    case "project-name":
      return data["current-dir"]
        ? "≈" + (data["current-dir"].v.split("/").filter(Boolean).pop() || "/")
        : dash;
    case "context-remaining":
    case "context-used":
      return v == null ? dash : "≈" + v + "%";
    case "five-hour-limit":
    case "weekly-limit":
      return v == null ? dash : fmt(v) + "%" + (expired(id) ? " expired" : "");
    default:
      return fmt(v);
  }
}
const reasons = {
  "thread-credits": "No verified thread ledger",
  "estimated-thread-cost": "No recorded thread cost",
  "branch-changes": "Repository comparison unavailable",
  "pull-request-number": "No trusted PR cache",
  "workspace-headline": "No notification source",
  "raw-output": "Scrollback mode unavailable",
  "run-state": "No lifecycle event",
  "task-progress": "No recorded checklist",
  "five-hour-limit": "No 300-minute account snapshot",
  "weekly-limit": "No weekly account snapshot",
  "fast-mode": "No recognized requested tier",
};
function reason(id) {
  if (id === "model-with-reasoning" && value(id).includes(dash))
    return "Model or effort missing from settings";
  if (value(id) !== dash) return "";
  return (
    reasons[id] ??
    (id.includes("token") || id.startsWith("context")
      ? "No valid token snapshot"
      : "Absent from session metadata or settings")
  );
}
const prefixes = {
  "model-with-reasoning": "",
  "project-name": "",
  "run-state": "",
  "context-remaining": "Left ",
  "five-hour-limit": "5H ",
  "weekly-limit": "Week ",
};
function rail(node, p) {
  const selected = p.order.filter((id) => p.enabled.includes(id));
  if (node.dataset.order !== selected.join(",")) {
    node.dataset.order = selected.join(",");
    node.replaceChildren(
      ...selected.map((id) => {
        const el = document.createElement("span");
        el.dataset.id = id;
        return el;
      }),
    );
  }
  if (!selected.length && node.textContent !== "No fields selected")
    node.textContent = "No fields selected";
  for (const el of node.children) {
    const id = el.dataset.id,
      v = (prefixes[id] ?? id.replaceAll("-", " ") + " ") + value(id);
    if (el.textContent !== v) el.textContent = v;
    const hint = reason(id) || id;
    if (el.title !== hint) el.title = hint;
  }
}
const bucketLabels = {
  cached: "Cached input",
  uncached: "Uncached input",
  input: "Input",
  output: "Output",
  used: "Used",
  free: "Available",
};
const sourceLabels = {
  user: "User messages",
  assistant: "Assistant replies",
  instructions: "Instructions",
  calls: "Tool calls",
  results: "Tool results",
  agents: "Agent messages",
};
let lastContext;
function renderBreakdown() {
  if (!$("contextDialog").open) return;
  const reading = data.current,
    capacity = data["context-window-size"]?.v;
  const signature = JSON.stringify([
    reading,
    capacity,
    online,
    data.degraded,
    data.writer,
  ]);
  if (lastContext === signature) return;
  lastContext = signature;
  const grid = $("windowGrid"),
    rows = $("windowRows"),
    sources = $("sources");
  grid.replaceChildren();
  rows.replaceChildren();
  sources.replaceChildren();
  const historical = !online || data.writer?.includes("unavailable");
  put(
    "windowCaption",
    reading
      ? (historical ? "Historical · " : "") +
          fmt(reading.v) +
          " / " +
          fmt(capacity) +
          " tokens · " +
          time(reading.t)
      : "Waiting for a token count.",
  );
  if (reading) {
    const parts = Object.keys(reading.split || {}).length
      ? { ...reading.split }
      : { used: reading.v };
    if (capacity) parts.free = Math.max(0, capacity - reading.v);
    let total = 0;
    for (const [id, n] of Object.entries(parts)) {
      total += n;
      const line = document.createElement("div");
      line.className = "row";
      line.dataset.bucket = id;
      line.textContent = bucketLabels[id];
      line.appendChild(document.createElement("strong")).textContent = fmt(n);
      rows.append(line);
      if (capacity) {
        const end = Math.round((100 * total) / Math.max(capacity, reading.v));
        while (grid.childElementCount < end)
          grid.appendChild(document.createElement("span")).dataset.bucket = id;
      }
    }
  }
  const sizes = Object.entries(reading?.characters || {}).sort(
    (a, b) => b[1] - a[1],
  );
  const chars = sizes.reduce((sum, [, size]) => sum + size, 0);
  if (!chars) sources.textContent = "No text recorded for this snapshot.";
  for (const [id, n] of sizes) {
    const line = document.createElement("div");
    line.className = "row";
    line.textContent = sourceLabels[id];
    line.appendChild(document.createElement("strong")).textContent =
      fmt(n) + " · " + ((100 * n) / chars).toFixed(1) + "%";
    const bar = document.createElement("progress");
    bar.max = chars;
    bar.value = n;
    bar.setAttribute("aria-label", sourceLabels[id] + " characters");
    sources.append(line, bar);
  }
  put(
    "coverage",
    (data.degraded ? "Partial coverage. " : "") +
      "Character shares since the last compaction or session start, through this snapshot. They exclude images and hidden content. Codex doesn’t report exact tokens per source.",
  );
}
$("breakdown").onclick = () => {
  $("contextDialog").showModal();
  renderBreakdown();
};

const getDraft = editor(render);
const progress = document.querySelector("#task progress");
$("task").append(progress);
function createMeter(id) {
  const cells = Array.from({ length: 20 }, () =>
    $(id).appendChild(document.createElement("i")),
  );
  let previousLevel = 0;
  return (percent) => {
    const level = Math.round((percent ?? 0) / 5);
    if (previousLevel === level) return;
    cells.forEach((cell, i) => {
      if (cell.classList.contains("on") === i < level) return;
      cell.classList.toggle("on", i < level);
      if (i < level)
        animate(
          cell,
          [
            { transform: "scaleY(.2)", opacity: 0.4 },
            { transform: "scaleY(1)", opacity: 1 },
          ],
          130,
          (i - previousLevel) * 14,
        );
      else cell.getAnimations().forEach((animation) => animation.cancel());
    });
    previousLevel = level;
  };
}
const meters = {
  context: createMeter("meter"),
  five: createMeter("fiveMeter"),
  week: createMeter("weekMeter"),
};
let expiryTimer;
function render(draft = getDraft()) {
  clearTimeout(expiryTimer);
  const next = Math.min(
    ...["five-hour-limit", "weekly-limit"]
      .map((id) => data[id]?.reset * 1000 - Date.now())
      .filter((ms) => ms > 0),
  );
  if (next < 15000) expiryTimer = setTimeout(() => render(), next + 1);
  const p = draft || prefs;
  document.body.classList.toggle("fx", p.effects);
  document.body.classList.toggle("arcade-motion", p.motion && !document.hidden);
  for (const el of [
    document.querySelector("main"),
    $("preview"),
    $("contextDialog"),
  ])
    el.classList.toggle("mono", !p.colors);
  document.body.classList.toggle("compact", prefs.compact);
  put("monitor", prefs.compact ? "Expand" : "Monitor");
  put("demo", data.demo ? "DEMO" : "");
  put("connection", connection + (data.event ? " · " + time(data.event) : ""));
  $("connection").classList.toggle("off", !online);
  rail($("rail"), prefs);
  if (draft) {
    rail($("preview"), draft);
    put("count", draft.enabled.length + " / " + ids.length + " selected");
    for (const id of ids)
      if ($("hint-" + id)) put("hint-" + id, value(id) + " " + reason(id));
  }
  put("metric", value("context-remaining"));
  meters.context(data["context-remaining"]?.v);
  renderBreakdown();
  put(
    "pair",
    data["context-remaining"]
      ? value("current") +
          " / " +
          value("context-window-size") +
          " tokens · " +
          time(data.current.t)
      : "Waiting for a token count.",
  );
  put("model", value("model-with-reasoning"));
  put("machine", value("model"));
  put(
    "workspace",
    data["current-dir"] ? value("project-name").slice(1) : "Pinned session",
  );
  put(
    "lifecycle",
    "Last task event · " +
      value("run-state") +
      " · " +
      time(data["run-state"]?.t),
  );
  for (const id of ids)
    if ($(id) && $(id).tagName === "STRONG") put(id, value(id));
  put("context", value("current"));
  put("when", time(data["run-state"]?.t));
  const steps = $("task-progress").parentElement;
  if (steps.hidden === !!data["task-progress"])
    steps.hidden = !data["task-progress"];
  if (progress.hidden !== steps.hidden) progress.hidden = steps.hidden;
  if (!steps.hidden) {
    const [done, total] = value("task-progress").split(" / ").map(Number);
    if (progress.max !== total) progress.max = total;
    if (!progress.hasAttribute("value") || progress.value !== done)
      progress.value = done;
  }
  put("center", value("run-state"));
  $("center").parentElement.classList.toggle("dim", !data["run-state"]);
  for (const [id, screen, group] of [
    ["five-hour-limit", "left", "five"],
    ["weekly-limit", "right", "week"],
  ]) {
    const item = data[id];
    put(screen, expired(id) ? "OLD" : value(id));
    $(screen).classList.toggle("decimal", value(id).length > 4);
    $(screen).parentElement.classList.toggle("dim", !item || expired(id));
    const reset =
      item?.reset == null
        ? dash
        : new Date(item.reset * 1000).toLocaleString("en-GB", {
            day: "numeric",
            month: "short",
            hour: "2-digit",
            minute: "2-digit",
          });
    const caption = item ? "Reset " + reset + " · " + age(item.t) : reason(id);
    put(group + "Time", caption);
    const stale = expired(id);
    const reading = $(group + "Value");
    put(reading.id, stale ? dash : value(id));
    reading.parentElement.classList.toggle("expired", stale);
    put(
      group + "Caption",
      stale
        ? "Expired · " + fmt(item.v) + "% left at last reading · " + reset
        : item
          ? "Remaining · " + caption
          : caption,
    );
    meters[group](stale ? null : item?.v);
  }
  put(
    "pin",
    "PINNED  /  " +
      (data["thread-id"]?.v || data.file?.split("/").pop() || dash).slice(
        0,
        12,
      ),
  );
  put(
    "fresh",
    (online ? "Source" : "Historical") +
      " · " +
      (data.writer || dash) +
      " · " +
      age(data.event) +
      (data.degraded ? " · Partial coverage" : ""),
  );
  put(
    "identity",
    value("thread-id") +
      " · " +
      value("run-state") +
      " · " +
      time(data["run-state"]?.t),
  );
  put("paths", (data.file || dash) + " · " + (data["current-dir"]?.v || dash));
}
$("pin").onclick = () => $("details").showModal();
$("close").onclick = () => $("details").close();
$("details").onclose = () => (document.querySelector("details").open = false);
render();
const key = location.hash.slice(1);
let controller,
  retry,
  delay = 500,
  invalid = false;
async function connect() {
  if (document.hidden || invalid || controller) return;
  const ac = (controller = new AbortController());
  let watchdog = setTimeout(() => ac.abort(), 55000);
  try {
    const response = await fetch("/events", {
      headers: { "X-Sidepin": key },
      signal: ac.signal,
    });
    if (response.status === 403) {
      invalid = true;
      throw Error();
    }
    if (!response.ok) throw Error();
    const reader = response.body
      .pipeThrough(new TextDecoderStream())
      .getReader();
    let buffer = "",
      first = true;
    while (true) {
      const { value: chunk, done } = await reader.read();
      if (done) break;
      clearTimeout(watchdog);
      watchdog = setTimeout(() => ac.abort(), 55000);
      buffer += chunk;
      const frames = buffer.split("\n\n");
      buffer = frames.pop();
      for (const frame of frames)
        if (frame.startsWith("data: ")) {
          const patch = JSON.parse(frame.slice(6));
          if (first) data = {};
          for (const [k, v] of Object.entries(patch))
            if (v === null) delete data[k];
            else data[k] = v;
          first = false;
          delay = 500;
          online = true;
          connection = "Connected";
          render();
        }
    }
  } catch {
  } finally {
    clearTimeout(watchdog);
    ac.abort();
    if (controller === ac) {
      controller = null;
      online = false;
      connection = invalid
        ? "Invalid key · open launch URL"
        : "Disconnected · historical";
      render();
      if (!invalid && !document.hidden) {
        retry = setTimeout(connect, delay);
        delay = Math.min(delay * 2, 30000);
      }
    }
  }
}
document.onvisibilitychange = () => {
  clearTimeout(retry);
  if (document.hidden) {
    controller?.abort();
    controller = null;
    online = false;
    connection = "Paused · historical";
    render();
  } else connect();
};
setInterval(() => {
  if (!document.hidden) render();
}, 15000);
connect();
