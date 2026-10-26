// Page logic for Chrono Trigger Save Transport.
// Talks to the converter only through the engine contract (window.SaveEngine, or
// window.MockSaveEngine with ?mock=1). Files are read into memory, handed to the engine,
// and results are offered as downloads; nothing is sent anywhere.
// Works with contract v1 and v2 engines: later fields (keepStorySource, sidecarHolds, structured
// warnings, per-slot versionCheck, version signals) are used when present, and their absence falls
// back to v1 behaviour. Version clues are read from the engine's structured signals, never its wording.
// Game versions: an SNES save can't say whether the USA or the Japanese (Super Famicom) game
// wrote it, and the version decides how its names are read, so the player chooses it per file;
// a DS destination also has a version, which only matters for names.
"use strict";

(() => {
  const params = new URLSearchParams(window.location.search);
  const useMock = params.get("mock") === "1";

  const $ = (selector, root = document) => root.querySelector(selector);

  const PLATFORM_NAME = { snes: "SNES", ds: "DS" };
  const SAVE_EXTENSIONS = [".srm", ".sav", ".dsv"];
  const MEMBER_COLORS = ["#c0841a", "#5b6ee1", "#2f9e8f", "#c4567a", "#7a5bd1", "#6e8f2f"];
  // Every `summary.transferred` key the engine reports (docs/implementation/web-page.md). The story
  // goes first because it is what a player checks first; the rest keep the engine's order.
  // `progress` is play time plus location, but play time only when the destination keeps its story.
  const MOVED_LABELS = {
    story: "Story and events",
    names: "Character and Epoch names",
    resources: "Gold and save count",
    party: "Party",
    characters: "Character stats and equipment",
    inventory: "Items",
    progress: "Play time and location",
    techs: "Learned techniques",
    ds_history: "Restored DS history",
  };
  const movedLabel = (key, keepDestinationStory) => {
    if (key === "progress" && keepDestinationStory) return "Play time";
    const label = MOVED_LABELS[key] ?? key.replaceAll("_", " ");
    return label.charAt(0).toUpperCase() + label.slice(1);
  };

  // Choices per platform. The first is the default; values are the engine's. `plan` is the short
  // form for the plan sentence, `name` the form for "the … version".
  const VERSIONS = {
    snes: [
      { value: "usa", label: "USA", sub: "SNES", plan: "USA", name: "USA SNES" },
      { value: "japan", label: "Japan", sub: "Super Famicom", plan: "Japan, Super Famicom", name: "Japanese Super Famicom" },
    ],
    ds: [
      { value: "usa", label: "USA", sub: "English, French", plan: "USA", name: "USA DS" },
      { value: "europe", label: "Europe", sub: "English, French", plan: "Europe", name: "European DS" },
      { value: "japan", label: "Japan", sub: "English, Japanese", plan: "Japan", name: "Japanese DS" },
    ],
  };
  const versionOf = (save) => VERSIONS[save.info?.platform]?.find((v) => v.value === save.version) ?? null;

  // version: the chosen game version (SNES "usa" | "japan"; DS "usa" | "europe" | "japan").
  // readings: SNES inspections per version, so a change shows at once and both name readings can be compared.
  const newSave = () => ({ file: null, bytes: null, info: null, error: null, slot: null, version: "usa", readings: {} });

  const state = {
    engine: null,
    engineState: "loading", // "loading" | "ready" | "error"
    engineStage: null,
    saves: { source: newSave(), destination: newSave() },
    sidecar: null, // { bytes, filename }
    refused: null, // the save a shown version refusal is about, so its panel can be marked
    busy: false,
    objectUrls: [],
  };

  const otherRole = (role) => (role === "source" ? "destination" : "source");
  const ROLE_NOUN = { source: "the save to continue from", destination: "the save to continue on" };
  // Where a save currently sits (files can be swapped while being read), or null once replaced.
  const roleOf = (save) => ["source", "destination"].find((role) => state.saves[role] === save) ?? null;
  const hasSaveExtension = (name) => SAVE_EXTENSIONS.some((ext) => name.toLowerCase().endsWith(ext));
  const isSidecarName = (name) => name.toLowerCase().endsWith(".json");
  const platformOf = (role) => state.saves[role].info?.platform ?? null;

  // The engine writes a name byte it can't read in the chosen version as "<0xE5>".
  const UNREADABLE = /<0x[0-9a-f]{2}>/gi;
  // The DS stores Latin names full-width ("Ｍａｒｌｅ"); v2 engines normalize them, v1 engines don't.
  const displayName = (name) => String(name ?? "").replace(UNREADABLE, "\uFFFD").normalize("NFKC").trim() || "?";
  const hasUnreadable = (names) => names.some((name) => /<0x[0-9a-f]{2}>/i.test(name));
  const hasKana = (names) => names.some((name) => /[\u3040-\u30ff\u4e00-\u9fff]/.test(name));
  const hasLatin = (names) => names.some((name) => /[A-Za-z\u00c0-\u024f]/.test(displayName(name)));
  const savedSlots = (info) => (info?.slots ?? []).filter((slot) => slot.state === "saved");

  const formatSize = (bytes) =>
    bytes < 1024 ? `${bytes} bytes` : `${Math.round(bytes / 1024).toLocaleString("en-US")} KB`;

  let pendingAnnouncement = 0;

  function announce(message) {
    const region = $("#announcer");
    window.clearTimeout(pendingAnnouncement);
    region.textContent = "";
    // A fresh text node after clearing makes screen readers repeat identical messages.
    pendingAnnouncement = window.setTimeout(() => { region.textContent = message; }, 50);
  }

  // Empties the live region (and drops a message still waiting to be set), for outcomes that are
  // spoken another way, such as a focused heading; emptying a polite region is not announced.
  function clearAnnouncement() {
    window.clearTimeout(pendingAnnouncement);
    $("#announcer").textContent = "";
  }

  // Chromium's stack starts with "Name: message"; Firefox's and Safari's are frames only. The
  // detail always leads with the message and keeps the stack when it adds frames.
  function errorDetail(error) {
    if (typeof error?.message !== "string") return String(error);
    const stack = typeof error.stack === "string" ? error.stack.trim() : "";
    if (!stack) return String(error);
    return stack.includes(error.message) ? stack : `${String(error)}\n${stack}`;
  }

  // ---------- Engine ----------

  function loadScript(src) {
    return new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = src;
      script.onload = resolve;
      script.onerror = () => reject(new Error(`Could not load ${src}.`));
      document.head.append(script);
    });
  }

  // The mock is used only when asked for with ?mock=1, never as a silent fallback:
  // a fake engine must not hand a player a fake save.
  async function obtainEngine() {
    if (useMock) {
      await loadScript("mock-engine.js");
      return window.MockSaveEngine;
    }
    if (!window.SaveEngine) await loadScript("engine.js");
    if (!window.SaveEngine) throw new Error("engine.js loaded but did not define window.SaveEngine.");
    return window.SaveEngine;
  }

  const STAGE_MESSAGES = {
    runtime: "Getting the converter ready. The first visit takes a few seconds; you can choose your files now.",
    package: "Almost ready: setting up the converter.",
  };

  function showProgress({ stage, fraction }) {
    $("#engine-bar-fill").style.width = `${Math.max(4, Math.round(fraction * 100))}%`;
    if (stage !== state.engineStage && STAGE_MESSAGES[stage]) {
      state.engineStage = stage;
      $("#engine-message").textContent = STAGE_MESSAGES[stage];
    }
  }

  async function startEngine() {
    try {
      state.engine = await obtainEngine();
      await state.engine.load(showProgress);
      state.engineState = "ready";
      $("#engine-message").textContent = "Converter ready. Everything runs here on your computer.";
      if (state.engine.version) $("#version").textContent = `Version ${state.engine.version}`;
      for (const role of ["source", "destination"]) {
        const save = state.saves[role];
        if (save.bytes && !save.info && !save.error) inspect(role);
      }
    } catch (error) {
      state.engineState = "error";
      $("#engine-message").textContent =
        "The converter couldn't start. Check your internet connection and reload the page. " +
        "(The first visit downloads the converter itself; your saves are never sent anywhere.)";
      $("#engine-error-detail").textContent = errorDetail(error);
      $("#engine-error").hidden = false;
    }
    $("#engine-status").dataset.state = state.engineState;
    render();
  }

  // ---------- Files ----------

  async function acceptFiles(role, fileList) {
    const files = [...fileList];
    const sidecar = files.find((file) => isSidecarName(file.name));
    const saves = files.filter((file) => !isSidecarName(file.name));
    if (sidecar) {
      await attachSidecar(sidecar);
      $("#options").open = true;
      announce(`Added ${sidecar.name} as the restoration file, under More options.`);
    }
    if (saves[0]) await acceptSave(role, saves[0]);
    // Two saves dropped together: the second fills the other box if it is still empty.
    if (saves[1] && !state.saves[otherRole(role)].file) await acceptSave(otherRole(role), saves[1]);
  }

  async function acceptSave(role, file) {
    const save = { ...newSave(), file };
    state.saves[role] = save;
    clearResult();
    if (!hasSaveExtension(file.name)) {
      save.error = { title: "Not a save file.", message: "Choose a file ending in .srm (SNES), .sav or .dsv (DS)." };
    } else {
      try {
        save.bytes = new Uint8Array(await file.arrayBuffer());
      } catch {
        save.error = { title: "Couldn't open this file.", message: "Check that it is still there and try again." };
      }
    }
    const current = roleOf(save);
    if (!current) return;
    buildSlots(current);
    render();
    if (save.bytes && state.engineState === "ready") await inspect(current);
  }

  // The role only labels the engine's signals; the page knows which panel a reading belongs to, so a
  // reading kept across a swap stays valid.
  async function readSave(save, version) {
    const role = roleOf(save) ?? "source";
    try {
      return await state.engine.inspect({ bytes: save.bytes, filename: save.file.name, snesVersion: version, role });
    } catch (error) {
      return { ok: false, error: `Something went wrong while reading it (${error?.message ?? error}).` };
    }
  }

  async function inspect(startRole) {
    const save = state.saves[startRole];
    const version = save.version;
    const info = await readSave(save, version);
    const role = roleOf(save);
    if (!role) return; // a newer file replaced this one meanwhile
    if (info.ok) {
      save.info = info;
      if (info.platform === "snes") save.readings[version] = info;
      if (role === "source") preselectSource();
      announce(`${save.file.name}: ${PLATFORM_NAME[info.platform]} save. ${usableSummary(role, info.slots)}`);
    } else {
      save.error = { title: "Can't use this file.", message: info.error };
    }
    buildSlots(role);
    render();
    if (info.ok && info.platform === "snes") readOtherVersions(save);
  }

  // Read an SNES save in the versions not chosen too, so each choice can show its reading of the
  // names. Quietly skipped on failure: the chosen reading is the one that counts.
  async function readOtherVersions(save) {
    for (const { value } of VERSIONS.snes) {
      if (save.readings[value]) continue;
      const info = await readSave(save, value);
      if (!roleOf(save)) return;
      if (info.ok && info.platform === "snes") save.readings[value] = info;
    }
    render();
  }

  // The SNES slots are read again in the chosen version; a DS choice only changes the request.
  async function chooseVersion(role, value) {
    const save = state.saves[role];
    if (save.version === value) return;
    save.version = value;
    clearResult();
    if (save.info.platform === "snes") {
      const reading = save.readings[value] ?? (await readSave(save, value));
      const current = roleOf(save);
      if (!current || save.version !== value) return; // replaced, or changed again meanwhile
      if (reading.ok && reading.platform === "snes") {
        save.readings[value] = reading;
        save.info = reading;
        const chosen = reading.slots.find((slot) => slot.index === save.slot);
        if (chosen && slotProblem(current, chosen)) save.slot = null;
        if (current === "source") preselectSource();
        announce(`Reading ${save.file.name} as the ${versionOf(save).name} version. ${usableSummary(current, reading.slots)}`);
      } else {
        save.error = { title: "Can't use this file.", message: reading.error };
      }
      buildSlots(current);
    }
    render();
  }

  async function attachSidecar(file) {
    clearResult();
    try {
      state.sidecar = { bytes: new Uint8Array(await file.arrayBuffer()), filename: file.name };
    } catch {
      state.sidecar = null;
      announce(`${file.name} couldn't be opened.`);
    }
    render();
  }

  // ---------- Slots ----------

  // Pick the only usable slot to continue from; the slot to replace is always the player's choice.
  // A chosen slot that stops being usable (the story option changed) is unchosen.
  function preselectSource() {
    const save = state.saves.source;
    if (!save.info) return;
    const chosen = save.info.slots.find((slot) => slot.index === save.slot);
    if (chosen && slotProblem("source", chosen)) save.slot = null;
    const usable = save.info.slots.filter((slot) => !slotProblem("source", slot));
    if (!save.slot && usable.length === 1) save.slot = usable[0].index;
  }

  const keepStory = () => $("#opt-keep-story").checked;

  // Which admission decides whether a slot can be continued from: v2 engines report a separate
  // one for "Keep the destination's story"; v1 engines only report the campaign one. An engine
  // that reports neither leaves the decision to convert(), which refuses plainly.
  const sourceAdmission = (slot) => (keepStory() && slot.keepStorySource) || slot.campaignSource || { ok: true, problems: [] };

  // A slot with no save in it (never saved, or unreadable) is ordinary, not an error.
  const isVacant = (slot) => slot.state === "empty" || slot.state === "invalid";

  function slotProblem(role, slot) {
    if (isVacant(slot)) {
      const what = slot.state === "empty" ? "Empty." : "No usable save in this slot (never saved, or unreadable).";
      return role === "source" ? what : `${what} To use it, make a normal in-game save here first.`;
    }
    const admission = role === "source" ? sourceAdmission(slot) : null;
    if (admission && !admission.ok) {
      if (!["world", "save point"].includes(slot.location)) {
        return "Not saved on the world map or at a save point. Load it in the game, save at one of those, then choose the file again.";
      }
      return (admission.problems ?? []).join(" ") || "This slot can't be continued from.";
    }
    return null;
  }

  function usableSummary(role, slots) {
    const usable = slots.filter((slot) => !slotProblem(role, slot)).length;
    if (usable === 0) return "None of its slots can be used.";
    return usable === slots.length ? "All 3 slots can be used." : `${usable} of 3 slots can be used.`;
  }

  const placeLabel = (location) =>
    location === "world" ? "World map" : location === "save point" ? "Save point" : "Elsewhere";

  function memberMark(rawName, index) {
    const name = displayName(rawName);
    const member = document.createElement("span");
    member.className = "member";
    const mark = document.createElement("span");
    mark.className = "member-mark";
    mark.setAttribute("aria-hidden", "true");
    const initial = [...name][0];
    mark.textContent = initial === "\uFFFD" ? "?" : initial.toUpperCase();
    const hue = [...name].reduce((sum, ch) => sum + ch.codePointAt(0), index) % MEMBER_COLORS.length;
    mark.style.setProperty("--mark", MEMBER_COLORS[hue]);
    member.append(mark, Object.assign(document.createElement("span"), { className: "member-name", textContent: name }));
    return member;
  }

  function stat(key, value) {
    const span = document.createElement("span");
    const label = document.createElement("span");
    label.className = "stat-key";
    label.textContent = key;
    span.append(label, String(value));
    return span;
  }

  function slotCard(role, slot) {
    const card = $("#slot-template").content.firstElementChild.cloneNode(true);
    const input = $("input", card);
    const problem = slotProblem(role, slot);
    input.name = `${role}-slot`;
    input.value = String(slot.index);
    input.disabled = Boolean(problem);
    input.checked = state.saves[role].slot === slot.index;
    card.classList.toggle("is-unusable", Boolean(problem));
    card.classList.toggle("is-vacant", isVacant(slot));
    $(".slot-num", card).textContent = `Slot ${slot.index}`;
    if (slot.state === "saved") {
      $(".slot-place", card).textContent = placeLabel(slot.location);
      $(".slot-party", card).append(...(slot.party ?? []).map(memberMark));
      const stats = [stat("Level", slot.leaderLevel ?? "?"), stat("Time", slot.playtime ?? "?")];
      if (slot.chapter) stats.push(stat("Chapter", slot.chapter));
      $(".slot-stats", card).append(...stats);
      const flags = [];
      if (slot.newGamePlus) flags.push("New Game+");
      if (slot.finishedGame) flags.push("Finished the game");
      $(".slot-flags", card).append(
        ...flags.map((text) => Object.assign(document.createElement("span"), { className: "flag", textContent: text })),
      );
    }
    $(".slot-reason", card).textContent = problem ?? "";
    input.addEventListener("change", () => {
      state.saves[role].slot = slot.index;
      clearResult();
      render();
    });
    return card;
  }

  function pendingCard(index) {
    const card = $("#slot-template").content.firstElementChild.cloneNode(true);
    card.classList.add("is-pending");
    $("input", card).remove();
    $(".slot-num", card).textContent = `Slot ${index}`;
    const bar = (width) => Object.assign(document.createElement("span"), { className: "skeleton", style: `width:${width}` });
    $(".slot-party", card).append(bar("70%"));
    $(".slot-stats", card).append(bar("45%"));
    card.setAttribute("aria-hidden", "true");
    return card;
  }

  // Slot cards are rebuilt only when a file's contents change, never on selection,
  // so arrow-key navigation inside the radio group keeps its focus.
  function buildSlots(role) {
    const save = state.saves[role];
    const panel = $(`#panel-${role}`);
    const fieldset = $(".slots", panel);
    const grid = $(".slot-grid", panel);
    const note = $(".slots-note", panel);
    const pending = Boolean(save.bytes && !save.info && !save.error);
    fieldset.hidden = !(save.info || pending);
    if (save.info) {
      grid.replaceChildren(...save.info.slots.map((slot) => slotCard(role, slot)));
      note.textContent =
        role === "destination"
          ? `${usableSummary(role, save.info.slots)} The slot you choose is replaced in the new copy.`
          : usableSummary(role, save.info.slots);
    } else if (pending) {
      grid.replaceChildren(pendingCard(1), pendingCard(2), pendingCard(3));
      note.textContent =
        state.engineState === "loading" ? "The slots appear as soon as the converter is ready." : "Reading the slots…";
    } else {
      grid.replaceChildren();
    }
    buildVersion(role);
  }

  // ---------- Game version ----------

  // An SNES save always shows the choice (it changes how the file is read). A DS save shows it only
  // as the save to continue on, because only the names written into it depend on the version.
  const versionChoices = (role) => {
    const platform = state.saves[role].info?.platform;
    if (platform === "snes") return VERSIONS.snes;
    return platform === "ds" && role === "destination" ? VERSIONS.ds : null;
  };

  // Rebuilt only when the set of choices changes, so focus survives choosing one.
  function buildVersion(role) {
    const save = state.saves[role];
    const panel = $(`#panel-${role}`);
    const fieldset = $(".version", panel);
    const choices = versionChoices(role);
    const key = choices ? `${save.info.platform}-${role}` : "";
    fieldset.hidden = !choices;
    if (fieldset.dataset.key === key && save === fieldset.saveRef) return;
    fieldset.dataset.key = key;
    fieldset.saveRef = save;
    const options = $(".version-options", panel);
    if (!choices) {
      options.replaceChildren();
      return;
    }
    const hint = $(".version-hint", panel);
    hint.replaceChildren();
    if (save.info.platform === "snes") {
      $("legend", fieldset).textContent = "Which version is this save from?";
      hint.append(
        "An SNES save doesn't record it, and it decides how names are read. ",
        Object.assign(document.createElement("a"), { href: "help.html#game-version", textContent: "More about versions" }),
        ".",
      );
    } else {
      $("legend", fieldset).textContent = "Which DS version is this save from?";
      hint.append("Only names depend on it: the Japanese version can also show names in kana.");
    }
    options.replaceChildren(...choices.map((choice) => {
      const option = $("#version-template").content.firstElementChild.cloneNode(true);
      const input = $("input", option);
      input.name = `${role}-version`;
      input.value = choice.value;
      input.checked = save.version === choice.value;
      input.setAttribute("aria-describedby", `${role}-version-hint`);
      $(".version-label", option).textContent = choice.label;
      $(".version-sub", option).textContent = choice.sub;
      input.addEventListener("change", () => chooseVersion(role, choice.value));
      return option;
    }));
  }

  // The names of one slot as each SNES version reads them: the chosen slot, else the first saved one.
  function nameReadings(save) {
    const index = save.slot ?? savedSlots(save.info)[0]?.index;
    const readings = VERSIONS.snes.map(({ value }) => ({
      value,
      names: save.readings[value]?.slots.find((slot) => slot.index === index && slot.state === "saved")?.party ?? null,
    }));
    const known = readings.filter((reading) => reading.names?.length);
    const differ = known.length > 1 && new Set(known.map((reading) => reading.names.join("\n"))).size > 1;
    return differ ? readings : [];
  }

  // A slot's name clues: the engine's versionCheck signals, which cover all seven names and the Epoch
  // and say which other SNES version (if any) reads every name. Older engines give only `ok`, and v1
  // engines only the party names, which help only when they hold bytes the engine couldn't read (the
  // Japanese party name いロノ reads as a plausible "N!a" in USA); their clue has no known suggestion.
  function nameClues(slot) {
    const check = slot.versionCheck;
    if (check?.signals) return check.signals.filter((signal) => signal.reason === "name_encoding");
    const fails = check ? check.ok === false : hasUnreadable(slot.party ?? []);
    return fails ? [{ suggestedVersion: undefined }] : [];
  }

  const misfitSlots = (info) => savedSlots(info).filter((slot) => nameClues(slot).length);

  // The SNES version that reads every name of the misfit slots, or null when neither does. Without
  // signals, assume the other version fits until its own reading says otherwise.
  function suggestedFor(save, misfits) {
    const suggestions = misfits.flatMap(nameClues).map((clue) => clue.suggestedVersion);
    if (!suggestions.includes(undefined)) {
      const value = suggestions.find(Boolean);
      return VERSIONS.snes.find((version) => version.value === value) ?? null;
    }
    const other = VERSIONS.snes.find(({ value }) => value !== save.version);
    const otherReading = save.readings[other.value];
    return otherReading && misfitSlots(otherReading).length ? null : other;
  }

  const joinWords = (words) => (words.length > 1 ? `${words.slice(0, -1).join(", ")} and ${words.at(-1)}` : words[0]);

  // A nudge before converting when names don't fit the chosen reading. The wording follows the
  // engine's own versionCheck problems but names this page's choices and the slots concerned.
  // The converter refuses to write into an SNES slot whose names it can't read, so the save to
  // continue on says so; a source's clue only sometimes stops the conversion.
  function misreadNote(save, role) {
    const misfits = misfitSlots(save.info);
    if (!misfits.length) return "";
    const several = misfits.length > 1;
    const whole = several && misfits.length === savedSlots(save.info).length;
    const where = whole ? "Some names in this save" : `Some names in slot${several ? "s" : ""} ${joinWords(misfits.map((slot) => slot.index))}`;
    if (save.info.platform === "ds") {
      return `${where} can't be read as DS text. Check that this is an in-game save from a supported DS version.`;
    }
    const target = whole ? "it" : several ? "those slots" : "that slot";
    const stops = role === "destination" ? `, so the converter won't write into ${target}` : "";
    const suggested = suggestedFor(save, misfits);
    if (!suggested) {
      return `${where} can't be read as either SNES version${stops}. Check that this is an in-game save from a supported version.`;
    }
    return `${where} can't be read as the ${versionOf(save).name} version${stops}. If this save is from the ${suggested.name}, choose ${suggested.label}.`;
  }

  // Advice when the names coming in can't be shown by the destination's version. It reads only the
  // party names the engine reports, so it is a hint, not a promise; the result lists what happened.
  function incomingNamesNote() {
    const { source, destination } = state.saves;
    const sourceSlot = source.info?.slots.find((slot) => slot.index === source.slot);
    const to = destination.info?.platform;
    if (!sourceSlot?.party?.length || !to || source.info.platform === to) return "";
    const names = sourceSlot.party;
    const keeps = "the slot keeps its own names in their place, and the restoration file keeps yours.";
    if (to === "ds" && destination.version !== "japan" && hasKana(names)) {
      return `Your names are in Japanese, which only the Japanese DS version can show. On this version ${keeps}`;
    }
    if (to === "snes" && destination.version === "usa" && hasKana(names)) {
      return `Your names are in Japanese, which only the Japanese Super Famicom version can show. On the USA version ${keeps}`;
    }
    if (to === "snes" && destination.version === "japan" && hasLatin(names)) {
      return `The Super Famicom version has no Latin letters for names, so ${keeps}`;
    }
    return "";
  }

  const setNote = (note, text) => {
    if (note.textContent !== text) note.textContent = text; // unchanged text isn't announced again
    note.hidden = !text;
  };

  function renderVersion(role) {
    const save = state.saves[role];
    const panel = $(`#panel-${role}`);
    const fieldset = $(".version", panel);
    // A file without a version choice (a DS save to continue from) still gets its names checked.
    setNote($(".names-note", panel), fieldset.hidden && save.info ? misreadNote(save, role) : "");
    if (fieldset.hidden) return;
    const readings = save.info.platform === "snes" ? nameReadings(save) : [];
    for (const option of fieldset.querySelectorAll(".version-option")) {
      const input = $("input", option);
      input.checked = save.version === input.value;
      input.disabled = state.busy;
      const names = readings.find((reading) => reading.value === input.value)?.names;
      const line = $(".version-names", option);
      line.replaceChildren();
      if (names) {
        line.append(
          Object.assign(document.createElement("span"), { className: "visually-hidden", textContent: "Names read as " }),
          ...names.flatMap((name, i) => [
            ...(i ? [" · "] : []),
            Object.assign(document.createElement("span"), { className: "version-name", textContent: displayName(name) }),
          ]),
        );
      }
    }
    const text = [misreadNote(save, role), role === "destination" ? incomingNamesNote() : ""].filter(Boolean).join(" ");
    setNote($(".version-note", panel), text);
  }

  // ---------- Rendering ----------

  function renderPanel(role) {
    const save = state.saves[role];
    const panel = $(`#panel-${role}`);
    const input = $(".file-input", panel);
    const badge = $(".platform-badge", panel);
    panel.classList.toggle("has-file", Boolean(save.file));
    panel.classList.toggle("has-error", Boolean(save.error));
    panel.classList.toggle("is-refused", Boolean(save.file) && state.refused === save);
    $(".file-card", panel).hidden = !save.file;
    $(".file-name", panel).textContent = save.file?.name ?? "";
    input.setAttribute("aria-label", save.file ? `Change ${ROLE_NOUN[role]} (now ${save.file.name})` : `Choose ${ROLE_NOUN[role]}`);
    input.disabled = state.busy;
    const platform = save.info?.platform;
    badge.dataset.platform = platform ?? (save.error ? "none" : "reading");
    badge.hidden = Boolean(save.error);
    badge.textContent = platform
      ? `${PLATFORM_NAME[platform]}${save.info.wrapper === "dsv" ? " · DeSmuME .dsv" : ""}`
      : "Reading…";
    const error = $(".panel-error", panel);
    error.hidden = !save.error;
    error.replaceChildren();
    if (save.error) {
      error.append(Object.assign(document.createElement("strong"), { textContent: save.error.title }), " ", save.error.message);
    }
    renderVersion(role);
  }

  function pairProblem() {
    const from = platformOf("source");
    const to = platformOf("destination");
    if (from && to && from === to) {
      const other = from === "snes" ? "DS" : "SNES";
      return `Both files are ${PLATFORM_NAME[from]} saves. The save to continue on must come from the other version (${other}).`;
    }
    return null;
  }

  function renderDirection() {
    const from = platformOf("source");
    const to = platformOf("destination");
    const set = Boolean(from && to && from !== to);
    $("#direction").classList.toggle("is-set", set);
    const text = $("#direction-text");
    text.replaceChildren();
    if (set) {
      text.append(
        Object.assign(document.createElement("span"), { textContent: `${PLATFORM_NAME[from]} → ${PLATFORM_NAME[to]}`, ariaHidden: "true" }),
        Object.assign(document.createElement("span"), { className: "visually-hidden", textContent: `Direction: ${PLATFORM_NAME[from]} to ${PLATFORM_NAME[to]}` }),
      );
    }
    $("#swap").disabled = state.busy || !(state.saves.source.file || state.saves.destination.file);
    const problem = pairProblem();
    $("#pair-error").hidden = !problem;
    $("#pair-error").textContent = problem ?? "";
  }

  function renderOptions() {
    const keep = $("#opt-keep-story").checked;
    const ngplus = $("#opt-ngplus").checked;
    const count = [keep, ngplus, Boolean(state.sidecar)].filter(Boolean).length;
    $("#options-count").textContent = count ? `${count} selected` : "";

    const source = state.saves.source;
    const sourceSlot = source.info?.slots.find((slot) => slot.index === source.slot);
    const note = $("#opt-ngplus-note");
    let message = "";
    if (state.saves.destination.info?.titleNewGamePlusUnlocked) {
      message = "The save you continue on already shows “New Game +” on its title screen.";
    } else if (sourceSlot && !sourceSlot.finishedGame) {
      message = `Slot ${sourceSlot.index} of ${source.file.name} hasn't finished the game, so this won't change anything.`;
    }
    note.hidden = !message;
    note.textContent = message;

    $("#sidecar-name").textContent = state.sidecar?.filename ?? "";
    $("#sidecar-remove").hidden = !state.sidecar;
    $("#sidecar-choose").textContent = state.sidecar ? "Choose a different file" : "Add restoration file";
    for (const control of [$("#opt-keep-story"), $("#opt-ngplus"), $("#sidecar-file")]) control.disabled = state.busy;
  }

  // Everything still needed before converting, in page order, with the control to focus.
  function missingSteps() {
    const missing = [];
    for (const role of ["source", "destination"]) {
      const save = state.saves[role];
      if (!save.file || save.error) missing.push({ text: ROLE_NOUN[role], focus: () => $(`#${role}-file`) });
      else if (!save.info) missing.push({ text: `the converter to read ${save.file.name}`, focus: null });
      else if (!save.info.slots.some((slot) => !slotProblem(role, slot))) {
        const text = role === "source" ? "a save with a slot you can continue from" : "a save with a normal in-game save in one of its slots";
        missing.push({ text, focus: () => $(`#${role}-file`) });
      } else if (!save.slot) {
        const slotNoun = role === "source" ? "a slot to continue from" : "a slot to put the playthrough in";
        missing.push({ text: slotNoun, focus: () => $(`#panel-${role} input[type=radio]:not(:disabled)`) ?? $(`#${role}-file`) });
      }
    }
    if (pairProblem()) missing.push({ text: "saves from two different versions", focus: () => $("#destination-file") });
    return missing;
  }

  function renderPlan() {
    const button = $("#convert");
    const label = $("#convert-label");
    const plan = $("#plan");
    const missing = missingSteps();
    const to = platformOf("destination");
    const ready = missing.length === 0 && state.engineState === "ready";

    button.setAttribute("aria-disabled", String(!ready || state.busy));
    button.classList.toggle("is-busy", state.busy);
    label.textContent = state.busy ? "Converting…" : to && !pairProblem() ? `Convert to ${PLATFORM_NAME[to]}` : "Convert";

    plan.replaceChildren();
    if (missing.length) {
      const joined = joinWords(missing.map((step) => step.text));
      const waitingOnly = missing.every((step) => !step.focus);
      plan.append(Object.assign(document.createElement("span"), {
        className: "plan-missing",
        textContent: waitingOnly ? `Waiting for ${joined}.` : `Still needed: ${joined}.`,
      }));
      return;
    }
    if (state.engineState === "loading") {
      plan.textContent = "Everything is chosen. Waiting for the converter to finish getting ready…";
      return;
    }
    if (state.engineState === "error") {
      plan.textContent = "The converter couldn't start, so converting isn't possible right now. Reload the page to try again.";
      return;
    }
    const { source, destination } = state.saves;
    const strong = (text) => Object.assign(document.createElement("strong"), { textContent: text });
    // The versions are named here because they are easy to leave at the default without looking.
    const versioned = (role) => {
      const save = state.saves[role];
      const version = versionChoices(role) ? versionOf(save) : null;
      return version ? `${save.file.name} (${version.plan})` : save.file.name;
    };
    plan.append(
      "Continue ", strong(`slot ${source.slot}`), ` of ${versioned("source")} on the ${PLATFORM_NAME[to]} version, in `,
      strong(`slot ${destination.slot}`), ` of ${versioned("destination")}. You'll get a new copy to download; your files stay as they are.`,
    );
    const extras = [];
    if ($("#opt-keep-story").checked) extras.push("Keeping the destination's story.");
    if ($("#opt-ngplus").checked) extras.push("Unlocking “New Game +” if possible.");
    if (state.sidecar) extras.push(`Using the restoration file ${state.sidecar.filename}.`);
    if (extras.length) plan.append(" ", extras.join(" "));
  }

  function render() {
    renderPanel("source");
    renderPanel("destination");
    renderDirection();
    renderOptions();
    renderPlan();
  }

  // ---------- Convert and results ----------

  function clearResult() {
    for (const url of state.objectUrls) URL.revokeObjectURL(url);
    state.objectUrls = [];
    $("#result").hidden = true;
    state.refused = null;
  }

  function offerDownload(link, file, nameElement) {
    const url = URL.createObjectURL(new Blob([file.bytes], { type: "application/octet-stream" }));
    state.objectUrls.push(url);
    link.href = url;
    link.download = file.filename;
    if (nameElement) nameElement.textContent = `${file.filename} · ${formatSize(file.bytes.length)}`;
  }

  const listItem = (text, detail) => {
    const item = document.createElement("li");
    item.append(text);
    if (detail) item.append(Object.assign(document.createElement("span"), { className: "detail", textContent: detail }));
    return item;
  };

  function sentence(text) {
    return /[.!?]$/.test(text) ? text : `${text}.`;
  }

  async function convert() {
    const missing = missingSteps();
    if (missing.length || state.engineState !== "ready" || state.busy) {
      const first = missing.find((step) => step.focus);
      first?.focus()?.focus();
      return;
    }
    // The files as sent, so the result can find them even if the panels change meanwhile.
    const saves = { ...state.saves };
    // The version is sent wherever the page shows the choice, so the default is a visible choice too.
    const selected = (role) => {
      const save = state.saves[role];
      const file = { bytes: save.bytes, filename: save.file.name, slot: save.slot };
      return versionChoices(role) ? { ...file, version: save.version } : file;
    };
    const request = {
      source: selected("source"),
      destination: selected("destination"),
      sidecar: state.sidecar,
      keepDestinationStory: $("#opt-keep-story").checked,
      unlockNewGamePlus: $("#opt-ngplus").checked,
    };
    state.busy = true;
    clearResult();
    render();
    announce("Converting…");
    let result;
    try {
      result = await state.engine.convert(request);
    } catch (error) {
      result = {
        ok: false,
        error: "The converter ran into an unexpected problem.",
        detail: errorDetail(error),
      };
    }
    state.busy = false;
    state.refused = result.kind === "version" ? saves[result.role] ?? null : null;
    render();
    showResult(result, request, saves);
  }

  function showResult(result, request, saves) {
    const section = $("#result");
    const title = $("#result-title");
    section.classList.toggle("is-success", result.ok);
    section.classList.toggle("is-failure", !result.ok);
    $("#result-success").hidden = !result.ok;
    $("#result-failure").hidden = result.ok;
    if (result.ok) fillSuccess(result, request, saves);
    else {
      title.textContent = "This save couldn't be converted";
      const message = $("#failure-message");
      message.replaceChildren();
      // The engine's version message says "this save"; the page names the file it is about.
      const about = result.kind === "version" ? saves[result.role] : null;
      if (about?.file) {
        message.append(Object.assign(document.createElement("strong"), { textContent: about.file.name }), ` (${ROLE_NOUN[result.role]}): `);
      }
      message.append(result.error ?? "");
      // The engine's message already says which version to choose; the button makes it one click.
      const fix = versionFix(result, saves);
      $("#failure-fix").hidden = !fix;
      if (fix) {
        const button = $("#failure-fix-button");
        button.textContent = `Choose ${fix.version.label} · ${fix.version.sub} for ${fix.save.file.name}`;
        button.onclick = async () => {
          const role = roleOf(fix.save);
          if (!role) return;
          await chooseVersion(role, fix.version.value);
          $(`#panel-${role} .version input[value="${fix.version.value}"]`)?.focus();
        };
      }
      $("#failure-detail").textContent = result.detail ?? "";
      $(".failure-detail").hidden = !result.detail;
    }
    section.hidden = false;
    // The focused heading speaks the outcome, so "Converting…" is withdrawn rather than replaced.
    clearAnnouncement();
    title.focus();
  }

  // A version refusal carries its signal on the result itself: which file (`role`), the version it
  // was read in and the one that reads all its names (`suggestedVersion`, null when none does).
  // The switch is offered only while that file is still shown and still read in that version.
  function versionFix(result, saves) {
    if (result.kind !== "version" || result.reason !== "name_encoding") return null;
    const save = saves[result.role];
    if (!save || !roleOf(save) || save.info?.platform !== result.platform || save.version !== result.chosenVersion) return null;
    const version = VERSIONS[result.platform]?.find((choice) => choice.value === result.suggestedVersion);
    return version ? { save, version } : null;
  }

  // The engine's name warning says "a selected save"; the page names the file and the fix instead.
  // Other warnings, and version notes it has no wording for (an assumed USA reading), stay as sent.
  function nameWarning(warning, saves) {
    if (warning.kind !== "version" || warning.reason !== "name_encoding") return null;
    const file = saves[warning.role]?.file?.name;
    if (!file) return null;
    if (warning.platform === "ds") {
      return `Some names in ${file} can't be read as DS text. Check that it is an in-game save from a supported DS version.`;
    }
    const chosen = VERSIONS.snes.find((choice) => choice.value === warning.chosenVersion);
    const suggested = VERSIONS.snes.find((choice) => choice.value === warning.suggestedVersion);
    if (!chosen || !suggested) {
      return `Some names in ${file} can't be read as either SNES version. Check that it is an in-game save from a supported version.`;
    }
    return `${file} is set to the ${chosen.name} version, but some of its names don't fit it. ` +
      `If it comes from the ${suggested.name}, choose ${suggested.label} under the file and convert again.`;
  }

  // The same loss can be reported once per name; show it once with a count.
  function groupLosses(losses) {
    const groups = new Map();
    for (const loss of losses) {
      const key = `${loss.what}\n${loss.detail ?? ""}`;
      groups.set(key, { ...loss, count: (groups.get(key)?.count ?? 0) + 1 });
    }
    return [...groups.values()];
  }

  // v1 engines send warnings as strings; v2 engines send { text, detail }.
  const asWarning = (warning) => (typeof warning === "string" ? { text: warning, detail: null } : warning);

  function technicalDetail(text) {
    const details = document.createElement("details");
    details.className = "inline-detail";
    details.append(
      Object.assign(document.createElement("summary"), { textContent: "Technical detail" }),
      Object.assign(document.createElement("pre"), { textContent: text }),
    );
    return details;
  }

  function fillSuccess(result, request, saves) {
    const [fromKey, toKey] = result.direction.split("-to-");
    const from = PLATFORM_NAME[fromKey];
    const to = PLATFORM_NAME[toKey];
    const summary = result.summary ?? {};
    const losses = summary.losses ?? [];
    const holds = summary.sidecarHolds ?? [];
    $("#result-title").textContent = `Ready to continue on ${to}`;
    $("#result-lede").textContent =
      `Slot ${request.destination.slot} of the new file holds your playthrough from slot ${request.source.slot} of ` +
      `${request.source.filename}. Its other slots are copied unchanged from ${request.destination.filename}.`;

    offerDownload($("#download-output"), result.output, $("#download-output-name"));
    offerDownload($("#download-report"), result.report);
    $("#result-grid").classList.toggle("has-sidecar", Boolean(result.sidecar));
    $("#sidecar-callout").hidden = !result.sidecar;
    if (result.sidecar) {
      offerDownload($("#download-sidecar"), result.sidecar, $("#download-sidecar-name"));
      $("#sidecar-intro").textContent = holds.length
        ? `It keeps what the ${to} version has no place for:`
        : `It keeps details the ${to} version has no place for.`;
      $("#sidecar-holds").replaceChildren(...holds.map((text) => listItem(text)));
      $("#sidecar-holds").hidden = holds.length === 0;
      $("#sidecar-keep").textContent =
        `Keep it in the same folder as the converted save. If you bring this playthrough back to ${from}, ` +
        "add it under “More options” and those details are put back.";
    }

    const transferred = summary.transferred ?? [];
    const moved = transferred.includes("story") ? ["story", ...transferred.filter((key) => key !== "story")] : transferred;
    $("#moved-list").replaceChildren(...moved.map((key) => listItem(movedLabel(key, request.keepDestinationStory))));
    let noLoss = `Nothing. Everything moved has a place in the ${to} version.`;
    if (result.sidecar) noLoss = `Nothing. What the ${to} version has no place for is kept in the restoration file.`;
    $("#losses-list").replaceChildren(
      ...(losses.length
        ? groupLosses(losses).map((loss) => listItem(sentence(loss.what) + (loss.count > 1 ? ` (${loss.count} times)` : ""), loss.detail))
        : [listItem(noLoss)]),
    );

    const notes = (summary.warnings ?? []).map(asWarning).map((warning) => {
      const item = listItem(nameWarning(warning, saves) ?? sentence(warning.text));
      if (warning.detail) item.append(technicalDetail(warning.detail));
      return item;
    });
    const { newGamePlus, sidecarUsed } = summary;
    if (newGamePlus?.requested) {
      notes.push(listItem(newGamePlus.applied ? "“New Game +” unlocked." : "“New Game +” was not unlocked.", newGamePlus.reason));
    }
    if (sidecarUsed?.status === "applied") notes.push(listItem("Restoration file used.", sidecarUsed.reason));
    if (sidecarUsed?.status === "ignored") notes.push(listItem("Restoration file not used.", sidecarUsed.reason));
    $("#notes-list").replaceChildren(...notes);
    $("#notes-block").hidden = notes.length === 0;
    $("#result-grid").classList.toggle("has-notes", notes.length > 0);

    const slot = request.destination.slot;
    $("#check-list").replaceChildren(
      listItem(`Back up the ${to} save file you are replacing, then put the converted save in its place (rename it to match if your emulator needs that).`),
      listItem(`Start the ${to} version and load slot ${slot}.`),
      listItem("Check that the chapter, place and party are where you left off, and look over equipment and items."),
      listItem("Make a normal save in the game, then load that save again."),
      listItem("Keep your original files until you've played on for a while."),
    );
  }

  function startOver() {
    clearResult();
    state.saves = { source: newSave(), destination: newSave() };
    state.sidecar = null;
    $("#opt-keep-story").checked = false;
    $("#opt-ngplus").checked = false;
    $("#options").open = false;
    buildSlots("source");
    buildSlots("destination");
    render();
    $("#step1-title").scrollIntoView({ block: "start" });
    $("#source-file").focus();
  }

  function swapSaves() {
    const { source, destination } = state.saves;
    state.saves = { source: destination, destination: source };
    // A slot chosen to continue from may not be usable as a destination and the reverse.
    for (const role of ["source", "destination"]) {
      const save = state.saves[role];
      const slot = save.info?.slots.find((s) => s.index === save.slot);
      if (slot && slotProblem(role, slot)) save.slot = null;
    }
    clearResult();
    buildSlots("source");
    buildSlots("destination");
    render();
    announce("Swapped the two files.");
  }

  // ---------- Wiring ----------

  function wirePanel(role) {
    const panel = $(`#panel-${role}`);
    const input = $(".file-input", panel);
    input.addEventListener("change", async () => {
      if (input.files.length) await acceptFiles(role, input.files);
      input.value = ""; // so choosing the same file again still fires "change"
    });
    let depth = 0; // dragenter/leave fire for every child element
    panel.addEventListener("dragenter", (event) => {
      event.preventDefault();
      depth += 1;
      panel.classList.add("is-dragover");
    });
    panel.addEventListener("dragleave", () => {
      depth = Math.max(0, depth - 1);
      if (!depth) panel.classList.remove("is-dragover");
    });
    panel.addEventListener("dragover", (event) => event.preventDefault());
    panel.addEventListener("drop", async (event) => {
      event.preventDefault();
      depth = 0;
      panel.classList.remove("is-dragover");
      if (!state.busy && event.dataTransfer?.files.length) await acceptFiles(role, event.dataTransfer.files);
    });
  }

  function wireMockSamples() {
    $("#mock-banner").hidden = false;
    const fake = (name, size) => new File([new Uint8Array(size)], name);
    const samples = {
      forward: [fake("chrono.srm", 8192), fake("chrono-ds.sav", 65536), null],
      reverse: [fake("chrono-ds.sav", 65536), fake("chrono.srm", 8192), null],
      early: [fake("chrono-ds-early.sav", 65536), fake("chrono.srm", 8192), null],
      sfc: [fake("chrono-sfc.srm", 8192), fake("chrono-ds-jp.sav", 65536), null],
      jpds: [fake("chrono-ds-jp.sav", 65536), fake("chrono.srm", 8192), null],
      garbled: [fake("chrono-ds-garbled.sav", 65536), fake("chrono.srm", 8192), null],
      tosfc: [fake("chrono-ds.sav", 65536), fake("chrono-sfc.srm", 8192), null],
      mangled: [fake("chrono-ds.sav", 65536), fake("chrono-mangled.srm", 8192), null],
      return: [fake("chrono-continued.srm", 8192), fake("chrono-ds.dsv", 65658), fake("chrono-continued.srm.saveconv.sidecar.json", 2048)],
      finished: [fake("chrono-finished.srm", 8192), fake("chrono-ds.sav", 65536), null],
      refuse: [fake("chrono-refuse.srm", 8192), fake("chrono-ds.sav", 65536), null],
      wrongsidecar: [fake("chrono-continued.srm", 8192), fake("chrono-ds.sav", 65536), fake("other.srm.saveconv.sidecar.json", 2048)],
      problems: [fake("chrono-unreadable.srm", 12288), fake("chrono-empty.sav", 65536), null],
      same: [fake("chrono.srm", 8192), fake("other.srm", 8192), null],
    };
    for (const button of document.querySelectorAll("[data-sample]")) {
      button.addEventListener("click", async () => {
        const [source, destination, sidecar] = samples[button.dataset.sample];
        startOver();
        if (sidecar) {
          await attachSidecar(sidecar);
          $("#options").open = true;
        }
        await Promise.all([acceptSave("source", source), acceptSave("destination", destination)]);
      });
    }
  }

  wirePanel("source");
  wirePanel("destination");
  // Stop a file dropped outside the boxes from replacing the page.
  window.addEventListener("dragover", (event) => event.preventDefault());
  window.addEventListener("drop", (event) => event.preventDefault());

  $("#swap").addEventListener("click", swapSaves);
  $("#convert").addEventListener("click", convert);
  $("#start-over").addEventListener("click", startOver);
  $("#opt-keep-story").addEventListener("change", () => {
    // Which source slots can be used depends on this option (v2 engines).
    preselectSource();
    buildSlots("source");
    clearResult();
    render();
  });
  $("#opt-ngplus").addEventListener("change", () => {
    clearResult();
    render();
  });
  $("#sidecar-file").addEventListener("change", async (event) => {
    const file = event.target.files[0];
    if (file) await attachSidecar(file);
    event.target.value = "";
  });
  $("#sidecar-remove").addEventListener("click", () => {
    state.sidecar = null;
    clearResult();
    render();
    $("#sidecar-file").focus();
  });

  if (useMock) wireMockSamples();
  render();
  startEngine();
})();
