"use strict";
const one = (selector, root = document) => root.querySelector(selector);
const all = (selector, root = document) => root.querySelectorAll(selector);
const tr = (en, id) => document.documentElement.lang === "id" ? id : en;
let mode = "example";
let view = "impact";
let manualTheme = null;
let changed = false;
let busy = false;
let timer;
let requestController;
let generation = 0;
let replay = null;
let recordIndex = 0;
let step = 1;
let tablePage = 0;
let playerTimer = null;
const pageSize = 5;

function setSetup(open) {
  one("#settings-panel").hidden = !open;
  one("#setup-toggle").setAttribute("aria-expanded", String(open));
}
function setTheme() {
  const theme = manualTheme || (view === "playback" ? "night" : "day");
  document.documentElement.dataset.theme = theme;
  const button = one("#theme");
  button.textContent = theme === "night" ? "☾" : "☀";
  button.setAttribute("aria-pressed", String(theme === "night"));
}
function stopPlayback() {
  if (playerTimer !== null) clearInterval(playerTimer);
  playerTimer = null;
  const button = one("#play");
  if (button) {
    button.textContent = "▶";
    button.setAttribute("aria-label", tr("Play replay","Putar ulang"));
    button.setAttribute("aria-pressed","false");
  }
}
function setView(next, focus = false) {
  if (!["impact","playback","report"].includes(next)) return;
  if (next !== "playback") stopPlayback();
  view = next;
  all("[data-screen]").forEach(screen => screen.hidden = screen.dataset.screen !== view);
  all(".view-nav [data-view]").forEach(button => {
    if (button.dataset.view === view) button.setAttribute("aria-current","page");
    else button.removeAttribute("aria-current");
  });
  const heading = one("#screen-title");
  heading.textContent = heading.dataset[view];
  setTheme();
  if (focus) heading.focus();
}
function updateControls() {
  one("#results").hidden = changed;
  one("#pending").hidden = !changed;
  all("[data-format]").forEach(button => button.disabled = changed || busy);
  const submit = one("#study .primary");
  submit.disabled = busy;
  submit.textContent = busy ? submit.dataset.busy : submit.dataset.label;
}
function switchMode(next) {
  if (next !== "example" && next !== "files") return;
  if (next !== mode) {
    mode = next;
    stopPlayback();
    mode === "files" && setSetup(true);
    setView("impact");
    // Clear file selections when leaving the upload workflow.
    if (mode === "example") all("#files input[type=file]").forEach(input => input.value = "");
  }
  all("[data-mode]").forEach(button => {
    const key = button.dataset.mode;
    button.setAttribute("aria-pressed", String(key === mode));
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
function cancelRequest() {
  ++generation;
  clearTimeout(timer);
  requestController?.abort();
  requestController = null;
  busy = false;
}
function updateSettings() {
  cancelRequest();
  stopPlayback();
  replay = null;
  // Clear any prior report before the next computation. No stale results/export.
  changed = true;
  updateControls();
  one("#error").hidden = true;
  one("#age-output").textContent = one("#age").value;
  refreshFiles();
  if (mode === "example") timer = setTimeout(() => run(), 180);
}
function startRecording(index, navigate = true) {
  if (!replay || index < 0 || index >= replay.rows.length) return;
  stopPlayback();
  recordIndex = index;
  step = 1;
  updatePlayback();
  if (navigate) setView("playback", true);
}
function statusLabel(visible) {
  return visible === true
    ? tr("Eligible", "Masuk")
    : visible === false ? tr("Excluded","Keluar") : tr("Unknown","Tidak diketahui");
}
function statusCell(visible) {
  const item = document.createElement("span");
  item.className = "status-token " + (visible === true ? "eligible" : visible === false ? "excluded" : "unknown");
  const symbol = document.createElement("span");
  symbol.className = "symbol";
  symbol.setAttribute("aria-hidden","true");
  symbol.textContent = visible === true ? "✓" : visible === false ? "−" : "?";
  item.append(symbol, document.createTextNode(statusLabel(visible)));
  return item;
}
function renderAffected() {
  if (!replay) return;
  const tbody = one("#affected-rows");
  const q = (one("#respondent-search").value || "").trim().toUpperCase();
  const affected = replay.rows.map((row,index) => ({row,index})).filter(({row}) =>
    ["left","entered","unknown"].includes(row.flow) && row.id.includes(q)
  );
  const pages = Math.max(1, Math.ceil(affected.length / pageSize));
  tablePage = Math.max(0, Math.min(tablePage, pages - 1));
  const slice = affected.slice(tablePage * pageSize,(tablePage + 1) * pageSize);
  tbody.replaceChildren();
  for (const {row,index} of slice) {
    const trEl = document.createElement("tr");
    for (const value of [row.id, row.age + " " + tr("years","tahun"), statusCell(row.before_visible), statusCell(row.after_visible)]) {
      const td = document.createElement("td");
      if (typeof value === "string") td.textContent = value;
      else td.append(value);
      trEl.append(td);
    }
    const td = document.createElement("td");
    const button = document.createElement("button");
    button.type = "button"; button.className = "row-open"; button.dataset.record = String(index);
    button.textContent = "▷ " + tr("Replay","Putar ulang");
    button.setAttribute("aria-label",tr("Replay ","Putar ulang ") + row.id);
    td.append(button); trEl.append(td);
    tbody.append(trEl);
  }
  if (!slice.length) {
    const row = document.createElement("tr");
    const cell = document.createElement("td");
    cell.colSpan = 5; cell.textContent = tr("No matching affected records.","Tidak ada responden terdampak yang cocok.");
    row.append(cell); tbody.append(row);
  }
  one("#affected-count").textContent = affected.length
    ? `${tablePage * pageSize + 1}–${tablePage * pageSize + slice.length} / ${affected.length}`
    : "0";
  one("#previous-page").disabled = tablePage === 0;
  one("#next-page").disabled = tablePage + 1 >= pages;
}
function answer(value) {
  return value === "yes" ? tr("Yes","Ya") : value === "no" ? tr("No","Tidak") : "—";
}
function ruleStatus(status, visible) {
  if (visible === false) return tr("Question skipped","Pertanyaan dilewati");
  if (visible === null) return tr("Eligibility unknown","Kelayakan belum diketahui");
  if (status === "valid") return tr("Valid answer","Jawaban valid");
  if (status === "missing") return tr("No historical answer","Jawaban historis kosong");
  return tr("Requires review","Perlu tinjauan");
}
function updatePlayback() {
  if (!replay) return;
  const row = replay.rows[recordIndex];
  if (!row) return;
  one("#record-id").textContent = row.id;
  one("#previous-record").disabled = recordIndex === 0;
  one("#next-record").disabled = recordIndex === replay.rows.length - 1;
  const ageStep = step === 1;
  const questionStep = step === 2;
  one("#step-badge").textContent = step === 0 ? tr("START","MULAI") : step === 3 ? tr("END","AKHIR") : "Q0" + step;
  one("#question-title").textContent = [
    tr("Historical record","Rekaman historis"),
    tr("What is your age?","Berapa usia Anda?"),
    tr("Did you work last week?","Apakah Anda bekerja minggu lalu?"),
    tr("Eligibility outcome","Hasil kelayakan")
  ][step];
  one("#answer-text").textContent = ageStep || step === 0
    ? row.age + " " + tr("years","tahun")
    : questionStep ? answer(row.before_value) : row.id;
  for (const side of ["before","after"]) {
    const visible = row[side + "_visible"];
    const status = row[side + "_status"];
    const minimum = side === "before" ? 15 : replay.age_limit;
    one("#" + side + "-rule").textContent = questionStep
      ? (visible === true ? answer(row[side + "_value"]) : "—")
      : tr("Age ", "Usia ") + minimum + "–24 " + tr("years","tahun");
    const label = questionStep
      ? ruleStatus(status,visible)
      : visible === true ? tr("Eligible","Memenuhi syarat")
      : visible === false ? tr("Not eligible","Tidak memenuhi syarat")
      : tr("Eligibility unknown","Kelayakan belum diketahui");
    one("#" + side + "-state").textContent = label;
    one("#" + side + "-symbol").textContent = visible === true ? "✓" : visible === false ? "−" : "?";
    const result = one("#" + side + "-state").parentElement;
    result.classList.toggle("excluded", visible === false);
    result.classList.toggle("unknown", visible === null);
    one("#" + side + "-next").textContent = ageStep && visible === true
      ? tr("Continue to Q02 →","Lanjut ke Q02 →")
      : ageStep && visible === false ? tr("Indicator question skipped","Pertanyaan indikator dilewati")
      : questionStep ? tr("Recorded status from the engine","Status rekaman dari engine")
      : tr("Same historical record","Rekaman historis yang sama");
  }
  if (row.flow === "left") {
    one("#decision-reason").textContent = tr("Respondent age ", "Usia responden ") + row.age +
      tr(" years is below the revised minimum of ", " tahun di bawah batas baru ") + replay.age_limit + tr(" years."," tahun.");
  } else if (row.flow === "kept") {
    one("#decision-reason").textContent = tr("The respondent meets both age rules. The same historical answer remains eligible.", "Responden memenuhi kedua aturan usia. Jawaban historis yang sama tetap memenuhi syarat.");
  } else {
    one("#decision-reason").textContent = tr("Eligibility state derived from the engine's original and revised rule decisions.", "Status kelayakan berasal dari keputusan aturan awal dan revisi pada engine.");
  }
  one("#seek").value = String(step);
  one("#prev-step").disabled = step === 0;
  one("#next-step").disabled = step === 3;
  all("[data-step]").forEach(button => {
    if (Number(button.dataset.step) === step) button.setAttribute("aria-current","step");
    else button.removeAttribute("aria-current");
  });
}
function moveStep(next) {
  step = Math.max(0,Math.min(3,next));
  updatePlayback();
}
function play() {
  if (!replay) return;
  if (playerTimer !== null) {stopPlayback();return;}
  if (step === 3) moveStep(0);
  const button = one("#play");
  button.textContent = "Ⅱ";
  button.setAttribute("aria-pressed","true");
  button.setAttribute("aria-label",tr("Pause playback","Jeda putar ulang"));
  playerTimer = setInterval(() => {
    moveStep(step + 1);
    if (step === 3) stopPlayback();
  }, 1700 / Number(one("#speed").value));
}
function hydrate() {
  stopPlayback();
  replay = null;
  const template = one("#replay-data");
  if (template && mode === "example") {
    // Only bundled synthetic data are emitted by the backend. Do not parse
    // or retain any uploaded raw values, including on mode changes.
    replay = JSON.parse(template.content.textContent);
    const first = replay.rows.findIndex(row => ["left","entered","unknown"].includes(row.flow));
    recordIndex = first < 0 ? 0 : first;
    tablePage = 0;
    step = 1;
    renderAffected();
    updatePlayback();
  }
  const fragment = one(".studio-fragment");
  one("#form-versions").textContent = fragment?.dataset.formVersions || "—";
  one(".crumb span").textContent = mode === "example" ? tr("Youth employment survey","Survei ketenagakerjaan pemuda") : tr("Imported study","Studi unggahan");
  setView(view);
}
async function run(format = "fragment") {
  clearTimeout(timer);
  const form = one("#study");
  if (!form.reportValidity()) {setSetup(true);form.reportValidity();return;}
  const data = new FormData(form);
  const ticket = ++generation;
  requestController?.abort();
  const controller = new AbortController();
  requestController = controller;
  data.set("lang", document.documentElement.lang);
  data.set("mode", mode);
  data.set("fmt", format);
  busy = true;
  updateControls();
  const error = one("#error");
  error.hidden = true;
  try {
    const res = await fetch("/run", {method:"POST", body:data, signal:controller.signal, headers:{"X-Replay":"studio"}});
    if (ticket !== generation) return;
    if (!res.ok) {
      let detail = res.statusText;
      try {detail = (await res.json()).detail || detail;} catch (_) {}
      throw Error(detail);
    }
    if (format === "fragment") {
      const doc = new DOMParser().parseFromString(await res.text(),"text/html");
      if (ticket !== generation) return;
      const fragment = one(".studio-fragment",doc);
      if (!fragment || fragment.querySelector("script,iframe,object,embed")) throw Error(tr("Invalid report fragment","Fragmen laporan tidak valid"));
      one("#results").replaceChildren(document.importNode(fragment,true));
      changed = false;
      hydrate();
      if (mode === "files") setSetup(false);
    } else {
      const blob = await res.blob();
      if (ticket !== generation) return;
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = format === "review-bundle" ? "surveyreplay.review.json" : "surveyreplay." + format;
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 10000);
    }
  } catch (err) {
    if (ticket !== generation || err.name === "AbortError") return;
    error.hidden = false;
    error.textContent = error.dataset.label + " · " + err.message;
    if (format === "fragment") setSetup(true);
  } finally {
    if (ticket === generation) {
      requestController = null;
      busy = false;
      updateControls();
    }
  }
}
async function translate(lang) {
  cancelRequest();
  stopPlayback();
  const ticket = generation;
  const controller = new AbortController();
  requestController = controller;
  try {
    const page = await fetch("/?lang=" + encodeURIComponent(lang),{signal:controller.signal});
    if (!page.ok) return;
    const doc = new DOMParser().parseFromString(await page.text(),"text/html");
    if (ticket !== generation) return;
    const old = one("#study");
    const target = one("#study",doc);
    for (const field of old.querySelectorAll("input")) {
      const newField = target.elements.namedItem(field.name);
      if (!newField) continue;
      if (field.type === "file") newField.files = field.files;
      else if (field.type === "checkbox") newField.checked = field.checked;
      else newField.value = field.value;
    }
    document.documentElement.lang = lang;
    document.title = doc.title;
    document.body.replaceWith(doc.body);
    history.replaceState(null,"","?lang=" + encodeURIComponent(lang));
    switchMode(mode);
    setView(view);
    setSetup(mode === "files");
    updateSettings();
  } catch (err) {
    if (err.name !== "AbortError") {
      const error = one("#error");
      error.hidden = false;
      error.textContent = err.message;
    }
  }
}
document.addEventListener("input", event => {
  if (event.target.matches("#study input")) updateSettings();
  if (event.target.id === "respondent-search") {tablePage=0;renderAffected();}
  if (event.target.id === "seek") {stopPlayback();moveStep(Number(event.target.value));}
});
document.addEventListener("change", event => {
  if (event.target.id === "speed" && playerTimer !== null) {stopPlayback();play();}
});
document.addEventListener("submit", event => {
  if (event.target.id !== "study") return;
  event.preventDefault();
  run();
});
document.addEventListener("click", event => {
  const button = event.target.closest("button");
  if (!button) return;
  const data = button.dataset;
  if (data.mode) {
    if (data.mode !== mode) {switchMode(data.mode);updateSettings();}
    else setSetup(true);
  }
  if (data.format && !changed && !busy) run(data.format);
  if (data.lang && data.lang !== document.documentElement.lang) translate(data.lang);
  if (data.view) setView(data.view,true);
  if (data.setup) {setSetup(true);one("#settings-heading").scrollIntoView({block:"nearest"});}
  if (data.jump) {setView("impact");one("#respondents").focus();one("#respondents").scrollIntoView({block:"start"});}
  if (data.record !== undefined) startRecording(Number(data.record));
  if (data.step !== undefined) {stopPlayback();moveStep(Number(data.step));}
  const actions = {
    "theme": () => {manualTheme = document.documentElement.dataset.theme === "night" ? "day" : "night";setTheme();},
    "setup-toggle": () => setSetup(one("#settings-panel").hidden),
    "close-setup": () => {setSetup(false);one("#setup-toggle").focus();},
    "previous-page": () => {tablePage--;renderAffected();},
    "next-page": () => {tablePage++;renderAffected();},
    "previous-record": () => startRecording(recordIndex-1,false),
    "next-record": () => startRecording(recordIndex+1,false),
    "play": play,
    "prev-step": () => {stopPlayback();moveStep(step-1);},
    "next-step": () => {stopPlayback();moveStep(step+1);}
  };
  if (actions[button.id]) actions[button.id]();
});
hydrate();
updateControls();
