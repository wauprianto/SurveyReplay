"use strict";
const one = (selector, root = document) => root.querySelector(selector);
const all = selector => document.querySelectorAll(selector);
let mode = "example";
let changed = false;
let busy = false;
let timer;
let generation = 0;

function dirty(value) {
  changed = value;
  one("#results").hidden = value && mode === "files";
  one("#pending").hidden = !value;
  all("[data-format]").forEach(button => button.disabled = value || busy);
}

function switchMode(next) {
  mode = next;
  all("[data-mode]").forEach(button => {
    const key = button.dataset.mode;
    button.setAttribute("aria-pressed", key === mode);
    const fieldset = document.getElementById(key);
    fieldset.disabled = fieldset.hidden = key !== mode;
  });
}

function refreshFiles() {
  all("input[type=file]").forEach(input => {
    const label = one("span", input.parentElement);
    label.dataset.prompt ||= label.textContent;
    label.textContent = input.files[0]?.name || label.dataset.prompt;
  });
}

function updateSettings() {
  ++generation;
  clearTimeout(timer);
  dirty(true);
  one("#error").hidden = true;
  one("#age-output").textContent = one("#age").value;
  refreshFiles();
  if (mode === "example") timer = setTimeout(() => run(), 180);
}

async function run(format = "fragment") {
  clearTimeout(timer);
  const form = one("#study");
  if (!form.reportValidity()) return;
  const data = new FormData(form);
  const ticket = ++generation;
  data.set("lang", document.documentElement.lang);
  data.set("mode", mode);
  data.set("fmt", format);
  const button = one(".primary");
  const error = one("#error");
  busy = true;
  dirty(changed);
  button.disabled = true;
  button.textContent = button.dataset.busy;
  error.hidden = true;
  try {
    const res = await fetch("/run", {method:"POST", body:data, headers:{"X-Replay":"studio"}});
    if (ticket !== generation) return;
    if (!res.ok) throw Error((await res.json()).detail || res.statusText);
    if (format === "fragment") {
      const fragment = await res.text();
      if (ticket !== generation) return;
      one("#results").innerHTML = fragment;
      dirty(false);
    } else {
      const blob = await res.blob();
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = "surveyreplay." + format;
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 10000);
    }
  } catch (err) {
    if (ticket !== generation) return;
    error.hidden = false;
    error.textContent = error.dataset.label + " · " + err.message;
  } finally {
    if (button.isConnected && (ticket === generation || changed)) {
      busy = false;
      button.disabled = false;
      button.textContent = button.dataset.label;
      dirty(changed);
    }
  }
}

async function translate(lang) {
  clearTimeout(timer);
  ++generation;
  const page = await fetch("/?lang=" + lang);
  if (!page.ok) return;
  const doc = new DOMParser().parseFromString(await page.text(), "text/html");
  const old = one("#study");
  const target = one("#study", doc);
  for (const field of old.querySelectorAll("input")) {
    const newField = target.elements.namedItem(field.name);
    if (field.type === "file") newField.files = field.files;
    else if (field.type === "checkbox") newField.checked = field.checked;
    else newField.value = field.value;
  }
  document.documentElement.lang = lang;
  document.title = doc.title;
  document.body.replaceWith(doc.body);
  history.replaceState(null, "", "?lang=" + lang);
  switchMode(mode);
  updateSettings();
  if (mode === "files" && target.checkValidity()) await run();
}

document.addEventListener("input", event => {
  if (event.target.matches("#study input")) updateSettings();
});
document.addEventListener("submit", event => {
  event.preventDefault();
  run();
});
document.addEventListener("click", event => {
  const button = event.target.closest("button");
  if (!button) return;
  const data = button.dataset;
  if (data.mode && data.mode !== mode) {
    switchMode(data.mode);
    updateSettings();
  }
  if (data.format && !changed && !busy) run(data.format);
  if (data.lang && data.lang !== document.documentElement.lang) translate(data.lang);
  if (button.id === "theme") {
    const root = document.documentElement;
    root.dataset.theme = root.dataset.theme === "night" ? "day" : "night";
  }
});
