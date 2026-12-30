export const themeIds = [
  "midnight-arcade",
  "digital-design-canon-shareware-installer-screens-hero",
];
const groups = {
  Session:
    "model-with-reasoning project-name model reasoning current-dir hostname git-branch pull-request-number branch-changes thread-id thread-name thread-title provider",
  Task: "run-state task-progress workspace-headline",
  Usage:
    "context-remaining five-hour-limit weekly-limit context-used context-window-size used-tokens total-input-tokens total-output-tokens thread-credits estimated-thread-cost",
  Settings:
    "permissions approval-mode codex-version fast-mode daybreak raw-output profile",
};
const defaults =
  "model-with-reasoning project-name run-state context-remaining five-hour-limit weekly-limit".split(
    " ",
  );
export const ids = [
  ...new Set([...defaults, ...Object.values(groups).join(" ").split(" ")]),
];
const known = (list) =>
  Array.isArray(list)
    ? [...new Set(list.filter((id) => ids.includes(id)))]
    : [];
function validate(p) {
  if (p?.version !== 1) p = {};
  return {
    version: 1,
    theme: themeIds.includes(p.theme) ? p.theme : themeIds[0],
    order: [...new Set([...known(p.order), ...ids])],
    enabled: Array.isArray(p.enabled) ? known(p.enabled) : [...defaults],
    compact: p.compact === true,
    colors: p.colors !== false,
    effects: p.effects !== false,
    motion: p.motion !== false,
  };
}
const key = "sidepin.v1";
let stored;
try {
  stored = JSON.parse(localStorage.getItem(key));
} catch {}
export let prefs = validate(stored);
export function saveTheme(id) {
  if (!themeIds.includes(id)) return;
  prefs.theme = id;
  persist();
}
function persist() {
  try {
    localStorage.setItem(key, JSON.stringify(prefs));
  } catch {
    document.querySelector("main").title =
      "Preferences available in this tab only";
  }
}
const $ = (id) => document.getElementById(id);
let draft;
export function editor(render) {
  const dialog = $("drawer");
  dialog.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      e.preventDefault();
      dialog.close();
    }
  });
  for (const name of ["All groups", ...Object.keys(groups)])
    $("group").add(new Option(name));
  function list(focus, move) {
    const query = $("search").value.trim().toLowerCase(),
      group = groups[$("group").value]?.split(" ");
    const box = $("choices");
    const old = focus ? box.scrollTop : 0;
    box.replaceChildren();
    draft.order.forEach((id, i) => {
      if (
        (group && !group.includes(id)) ||
        !id.replaceAll("-", " ").includes(query.replaceAll("-", " "))
      )
        return;
      const row = document.createElement("div");
      row.className = "choice";
      const label = document.createElement("label"),
        check = document.createElement("input");
      check.type = "checkbox";
      check.checked = draft.enabled.includes(id);
      check.onchange = () => {
        draft.enabled = check.checked
          ? [...draft.enabled, id]
          : draft.enabled.filter((x) => x !== id);
        render(draft);
      };
      const name = id.replaceAll("-", " ");
      check.setAttribute("aria-describedby", "hint-" + id);
      label.append(check, name[0].toUpperCase() + name.slice(1));
      label.appendChild(document.createElement("small")).id = "hint-" + id;
      row.append(label);
      box.append(row);
      for (const n of [-1, 1]) {
        const button = document.createElement("button");
        button.textContent = n < 0 ? "↑" : "↓";
        button.setAttribute(
          "aria-label",
          "Move " + id + (n < 0 ? " up" : " down"),
        );
        button.disabled = !!(query || group || !draft.order[i + n]);
        button.onclick = () => {
          draft.order.splice(i, 1);
          draft.order.splice(i + n, 0, id);
          list(id, n);
        };
        if (focus === id && move === n)
          requestAnimationFrame(() =>
            (button.disabled ? check : button).focus(),
          );
        row.append(button);
      }
    });
    if (!box.children.length) {
      const message = document.createElement("p");
      message.setAttribute("role", "status");
      message.textContent = "No fields match. Try a different search or group.";
      box.append(message);
    }
    box.scrollTop = old;
    for (const id of ["colors", "effects", "motion"]) $(id).checked = draft[id];
    render(draft);
  }
  $("search").oninput = $("group").onchange = () => list();
  document.querySelectorAll(".edit").forEach(
    (button) =>
      (button.onclick = () => {
        draft = structuredClone(prefs);
        $("search").value = "";
        $("group").selectedIndex = 0;
        dialog.showModal();
        list();
        $("search").focus();
      }),
  );
  $("all").onclick = () => {
    draft.enabled = [...ids];
    list();
  };
  $("none").onclick = () => {
    draft.enabled = [];
    list();
  };
  $("defaults").onclick = () => {
    draft = { ...validate(), theme: prefs.theme, compact: prefs.compact };
    list();
  };
  for (const id of ["colors", "effects", "motion"])
    $(id).onchange = () => {
      draft[id] = $(id).checked;
      render(draft);
    };
  $("cancel").onclick = () => dialog.close();
  $("save").onclick = () => {
    prefs = validate(draft);
    persist();
    dialog.close();
  };
  dialog.onclose = () => {
    draft = null;
    render();
  };
  $("collapse").onclick = $("monitor").onclick = (event) => {
    if (!prefs.compact && event.currentTarget === $("monitor")) {
      $("headline").focus();
      return;
    }
    prefs.compact = !prefs.compact;
    persist();
    render();
    $(prefs.compact ? "monitor" : "collapse").focus();
  };
  return () => draft;
}
