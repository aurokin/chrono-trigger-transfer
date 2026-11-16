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
    options: "Game settings: battle and message speed, battle mode, cursor memory, window background",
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

  // version: the chosen game version (SNES "usa" | "japan"; DS "usa" | "europe" | "japan" with engines
  // that don't report the slot's language). versionTouched: the player chose it, so the page never
  // changes it by itself. dsChoice: the answer to the DS question asked only for kana names (null until
  // answered). readings: SNES inspections per version, so a change shows at once and both name
  // readings can be compared.
  const newSave = () => ({
    file: null, bytes: null, info: null, error: null, slot: null,
    version: "usa", versionTouched: false, dsChoice: null, readings: {},
  });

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
    let info = await readSave(save, save.version);
    let role = roleOf(save);
    if (!role) return; // a newer file replaced this one meanwhile
    let how = "";
    if (info.ok && info.platform === "snes") {
      save.readings[save.version] = info;
      // When only one SNES version reads every name, the file is read in that one from the start.
      const only = onlyReadableVersion(info, role);
      if (only && only !== save.version && !save.versionTouched) {
        const reading = await readSave(save, only);
        role = roleOf(save);
        if (!role) return;
        if (reading.ok && reading.platform === "snes" && !save.versionTouched) {
          save.version = only;
          save.readings[only] = reading;
          info = reading;
        }
      }
      if (only && only === save.version) how = `, read as the ${versionOf({ info, version: only }).name} version (only it reads every name)`;
    }
    if (info.ok) {
      save.info = info;
      preselect(role);
      announce(`${save.file.name}: ${PLATFORM_NAME[info.platform]} save${how}. ${usableSummary(role, info.slots)}`);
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
    save.versionTouched = true;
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
        preselect(current);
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

  // When only one slot can be used, it is chosen, in either box: there is nothing to decide, and the
  // slot note says so (for the save to continue on, that this slot is replaced in the new copy). A
  // chosen slot that stops being usable (the story option or the version changed) is unchosen.
  function preselect(role) {
    const save = state.saves[role];
    if (!save.info) return;
    const chosen = save.info.slots.find((slot) => slot.index === save.slot);
    if (chosen && slotProblem(role, chosen)) save.slot = null;
    const usable = usableSlots(role, save.info);
    if (!save.slot && usable.length === 1) save.slot = usable[0].index;
  }

  const usableSlots = (role, info) => info.slots.filter((slot) => !slotProblem(role, slot));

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
      // The engine can report one problem per bag entry (a damaged bag gave 173); the first one says
      // what is wrong, the count says how much.
      const problems = [...new Set(admission.problems ?? [])];
      if (!problems.length) return "This slot can't be continued from.";
      const more = problems.length - 1;
      return more ? `${sentence(problems[0])} ${more} more problem${more > 1 ? "s" : ""} like it.` : problems[0];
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

  // The note above the slot cards. A slot chosen because it is the only usable one says so; on the save
  // to continue on it also says that the slot is replaced, and only in the new copy.
  function slotsNote(role, save) {
    const usable = usableSlots(role, save.info);
    const only = usable.length === 1 && save.slot === usable[0].index ? usable[0].index : null;
    if (role === "source") {
      return only ? `Only slot ${only} can be continued from, so it is chosen.` : usableSummary(role, save.info.slots);
    }
    if (only) return `Only slot ${only} holds a save, so it is chosen. It is replaced in the new copy; your file stays as it is.`;
    return `${usableSummary(role, save.info.slots)} The slot you choose is replaced in the new copy; your file stays as it is.`;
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
      note.textContent = slotsNote(role, save);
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

  // The SNES versions that read every name of the slots that matter: the usable ones (null when the
  // engine doesn't say, or no slot is usable). readableVersions doesn't depend on the version chosen.
  function readableVersions(info, role) {
    const slots = savedSlots(info).filter((slot) => !slotProblem(role, slot));
    if (!slots.length || !slots.every((slot) => Array.isArray(slot.versionCheck?.readableVersions))) return null;
    return VERSIONS.snes.map(({ value }) => value).filter((value) => slots.every((slot) => slot.versionCheck.readableVersions.includes(value)));
  }

  const onlyReadableVersion = (info, role) => {
    const readable = readableVersions(info, role);
    return readable?.length === 1 ? readable[0] : null;
  };

  // DS version. USA and Europe convert alike and the Japanese DS differs only in showing kana names, so
  // the page asks only when kana names are coming in and the destination slot's game language isn't
  // Japanese (only the Japanese DS has Japanese, so that answers the question). Engines that don't report
  // the slot's language get the old three-way choice.
  const reportsDsLanguage = (info) => savedSlots(info).some((slot) => slot.versionCheck && "dsLanguage" in slot.versionCheck);
  const chosenSlot = (save) => save.info?.slots.find((slot) => slot.index === save.slot) ?? null;
  // A Japanese Super Famicom save's names are kana; nothing else brings kana to a DS save.
  const kanaIncoming = () => state.saves.source.info?.platform === "snes" && state.saves.source.version === "japan";

  // "legacy" (three-way choice), "unknown" (no slot chosen yet), "japanese" (the slot's language says
  // Japanese DS), "ask" (kana coming into a slot that may be USA, European or Japanese), "same" (the
  // version changes nothing).
  function dsMode() {
    const save = state.saves.destination;
    if (save.info?.platform !== "ds") return null;
    if (!reportsDsLanguage(save.info)) return "legacy";
    const slot = chosenSlot(save);
    if (!slot || slot.state !== "saved") return "unknown";
    if (slot.versionCheck?.dsLanguage === "japanese") return "japanese";
    return kanaIncoming() && slot.versionCheck?.dsVersionRequiredForKana !== false ? "ask" : "same";
  }

  // The DS version sent with the request (a DS save to continue on only). Without a question, "usa"
  // stands for all three, as the converter treats them alike.
  function dsVersion() {
    const mode = dsMode();
    if (mode === "legacy") return state.saves.destination.version;
    if (mode === "japanese") return "japan";
    if (mode === "ask") return state.saves.destination.dsChoice;
    return "usa";
  }

  const DS_ASK = [
    { value: "japan", label: "Japan", sub: "Your kana names move in", plan: "Japan" },
    { value: "usa", label: "USA or Europe", sub: "It keeps its own names; the restoration file keeps yours", plan: "USA or Europe" },
  ];

  // The choices a file shows. An SNES save always shows them (they change how the file is read). A DS
  // save shows them only as the save to continue on, and with current engines only when they matter.
  function versionChoices(role) {
    const platform = state.saves[role].info?.platform;
    if (platform === "snes") return VERSIONS.snes;
    if (platform !== "ds" || role !== "destination") return null;
    const mode = dsMode();
    return mode === "legacy" ? VERSIONS.ds : mode === "ask" ? DS_ASK : null;
  }

  // The version the plan sentence names for a file, or null.
  function plannedVersion(role) {
    const save = state.saves[role];
    if (save.info?.platform === "snes") return versionOf(save);
    if (role !== "destination" || save.info?.platform !== "ds") return null;
    const mode = dsMode();
    if (mode === "legacy") return versionOf(save);
    if (mode === "japanese") return VERSIONS.ds.find((v) => v.value === "japan");
    if (mode === "ask") return DS_ASK.find((v) => v.value === save.dsChoice) ?? null;
    return null;
  }

  const isChosen = (role, value) => {
    const save = state.saves[role];
    return dsMode() === "ask" && role === "destination" ? save.dsChoice === value : save.version === value;
  };

  // Rebuilt only when the set of choices changes, so focus survives choosing one.
  function buildVersion(role) {
    const save = state.saves[role];
    const panel = $(`#panel-${role}`);
    const fieldset = $(".version", panel);
    const choices = versionChoices(role);
    const key = choices ? `${save.info.platform}-${role}-${choices === DS_ASK ? "ask" : "all"}` : "";
    fieldset.hidden = !choices;
    if (fieldset.dataset.key === key && save === fieldset.saveRef) return;
    fieldset.dataset.key = key;
    fieldset.saveRef = save;
    const options = $(".version-options", panel);
    if (!choices) {
      options.replaceChildren();
      return;
    }
    $("legend", fieldset).textContent = save.info.platform === "snes" ? "Which version is this save from?" : "Which DS version is this save from?";
    options.replaceChildren(...choices.map((choice) => {
      const option = $("#version-template").content.firstElementChild.cloneNode(true);
      const input = $("input", option);
      input.name = `${role}-version`;
      input.value = choice.value;
      input.checked = isChosen(role, choice.value);
      input.setAttribute("aria-describedby", `${role}-version-hint`);
      $(".version-label", option).textContent = choice.label;
      $(".version-sub", option).textContent = choice.sub;
      input.addEventListener("change", () => {
        if (choices === DS_ASK) chooseDsAnswer(choice.value);
        else chooseVersion(role, choice.value);
      });
      return option;
    }));
  }

  function chooseDsAnswer(value) {
    state.saves.destination.dsChoice = value;
    clearResult();
    render();
  }

  // The hint under the legend, which is also each radio's description. For an SNES save it says what the
  // engine found: one version reads every name (and was chosen for it), both do, or neither is known.
  function versionHint(role) {
    const save = state.saves[role];
    const link = () => Object.assign(document.createElement("a"), { href: "help.html#game-version", textContent: "More about versions" });
    if (save.info.platform === "ds") {
      if (dsMode() === "ask") return ["Your names are in kana, which only the Japanese DS version can show. This decides whether they move."];
      return ["Only names depend on it: the Japanese version can also show names in kana."];
    }
    const readable = readableVersions(save.info, role);
    // The check covers the slots that can be used; other saved slots get their own name note.
    const usable = savedSlots(save.info).filter((slot) => !slotProblem(role, slot));
    const where = usable.length === savedSlots(save.info).length
      ? "this save"
      : `slot${usable.length > 1 ? "s" : ""} ${joinWords(usable.map((slot) => slot.index))}`;
    if (readable?.length === 1) {
      const only = VERSIONS.snes.find((v) => v.value === readable[0]);
      const other = VERSIONS.snes.find((v) => v.value !== readable[0]);
      const chosen = save.version === only.value && !save.versionTouched ? ", so it is chosen" : "";
      return [`Only the ${only.name} version reads every name in ${where}${chosen}. If the save is from the ${other.name} version, choose ${other.label}. `, link(), "."];
    }
    if (readable?.length === 2) return [`Both versions read the names in ${where}. Choose the one that shows the names you gave. `, link(), "."];
    return ["An SNES save doesn't record it, and it decides how names are read. ", link(), "."];
  }

  // A quiet line, in place of a question, saying which DS version the page assumes and why it is safe.
  function dsQuietLine(role) {
    if (role !== "destination") return "";
    const mode = dsMode();
    const slot = chosenSlot(state.saves.destination);
    if (mode === "japanese") return `Japanese DS version: slot ${slot.index} is set to Japanese, which only that version has.`;
    if (mode === "same") return "Any DS version: USA, European and Japanese DS saves take these names the same way.";
    return "";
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
    // With current engines the DS question itself says this, and only when it matters.
    if (to === "ds" && dsMode() === "legacy" && destination.version !== "japan" && hasKana(names)) {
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
    buildVersion(role);
    setNote($(".version-quiet", panel), save.info ? dsQuietLine(role) : "");
    // A file without a version choice (a DS save to continue from) still gets its names checked.
    setNote($(".names-note", panel), fieldset.hidden && save.info ? misreadNote(save, role) : "");
    if (fieldset.hidden) return;
    const hint = $(".version-hint", panel);
    const parts = versionHint(role);
    const hintText = parts.map((part) => (typeof part === "string" ? part : part.textContent)).join("");
    if (hint.textContent !== hintText) hint.replaceChildren(...parts);
    const readings = save.info.platform === "snes" ? nameReadings(save) : [];
    for (const option of fieldset.querySelectorAll(".version-option")) {
      const input = $("input", option);
      input.checked = isChosen(role, input.value);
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

  // The title-screen New Game+ choice is offered next to Convert when it would take effect: the engine
  // proves the chosen slot finished the game (`completionProven`) and the save to continue on doesn't
  // show the choice yet. Otherwise it stays under More options with a note, as for older engines.
  function ngplusOffer() {
    const { source, destination } = state.saves;
    const slot = chosenSlot(source);
    if (!slot?.completionProven || destination.info?.titleNewGamePlusUnlocked !== false || pairProblem()) return null;
    return { slot, source, destination };
  }

  const NGPLUS_HELP =
    "Your playthrough's own New Game+ progress always moves. This also adds the “New Game +” choice to the " +
    "destination file's title screen, which normally appears only after finishing the game on that file. " +
    "It only takes effect when the slot you continue from has finished the game.";

  function renderNgplus() {
    const offer = ngplusOffer();
    const option = $("#ngplus-option");
    const box = $("#ngplus-offer");
    if (offer && option.parentElement !== box) box.append(option);
    if (!offer && option.parentElement === box) $("#options-body").insertBefore(option, $("#sidecar-option"));
    if (box.hidden === Boolean(offer)) {
      box.hidden = !offer;
      $("#ngplus-offer-status").textContent = offer
        ? `Slot ${offer.slot.index} has finished the game. You can also unlock “New Game +” on the new copy's title screen, just above Convert.`
        : "";
    }
    const help = offer
      ? `Slot ${offer.slot.index} of ${offer.source.file.name} has finished the game, but ${offer.destination.file.name} doesn't offer ` +
        "“New Game +” on its title screen yet. Tick this to add it to the new copy's title screen. The title screen belongs " +
        `to the whole file, not to ${offer.destination.slot ? `slot ${offer.destination.slot}` : "one slot"}, and the other slots' saves stay as they are. ` +
        "Your playthrough's own New Game+ progress moves either way."
      : NGPLUS_HELP;
    if ($("#opt-ngplus-help").textContent !== help) $("#opt-ngplus-help").textContent = help;
    $("#opt-ngplus-label").textContent = offer ? "Also unlock “New Game +” on the title screen" : "Unlock “New Game +” on the title screen";
    return offer;
  }

  function renderOptions() {
    const offer = renderNgplus();
    const keep = $("#opt-keep-story").checked;
    const ngplus = $("#opt-ngplus").checked && !offer;
    const count = [keep, ngplus, Boolean(state.sidecar)].filter(Boolean).length;
    $("#options-count").textContent = count ? `${count} selected` : "";

    const source = state.saves.source;
    const sourceSlot = source.info?.slots.find((slot) => slot.index === source.slot);
    const note = $("#opt-ngplus-note");
    let message = "";
    if (offer) {
      message = "";
    } else if (state.saves.destination.info?.titleNewGamePlusUnlocked) {
      message = "The save you continue on already shows “New Game +” on its title screen.";
    } else if (sourceSlot && !sourceSlot.finishedGame) {
      message = `Slot ${sourceSlot.index} of ${source.file.name} hasn't finished the game, so this won't change anything.`;
    } else if (sourceSlot?.completionProven === false) {
      message = `The converter can't confirm that slot ${sourceSlot.index} of ${source.file.name} finished the game, so this may not change anything.`;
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
    else if (dsMode() === "ask" && !state.saves.destination.dsChoice) {
      missing.push({ text: `the DS version of ${state.saves.destination.file.name}`, focus: () => $("#panel-destination .version input") });
    }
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
      const version = plannedVersion(role);
      return version ? `${save.file.name} (${version.plan})` : save.file.name;
    };
    plan.append(
      "Continue ", strong(`slot ${source.slot}`), ` of ${versioned("source")} on the ${PLATFORM_NAME[to]} version, in `,
      strong(`slot ${destination.slot}`), ` of ${versioned("destination")}. You'll get a new copy to download; your files stay as they are.`,
    );
    const extras = [];
    if ($("#opt-keep-story").checked) extras.push("Keeping the destination's story.");
    if ($("#opt-ngplus").checked) extras.push(ngplusOffer() ? "Unlocking “New Game +” on the new copy's title screen." : "Unlocking “New Game +” if possible.");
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
    // The version goes with every SNES file and with a DS save to continue on (the page's stated
    // assumption where it doesn't ask), so the converter never has to guess one.
    const selected = (role) => {
      const save = state.saves[role];
      const file = { bytes: save.bytes, filename: save.file.name, slot: save.slot };
      if (save.info.platform === "snes") return { ...file, version: save.version };
      return role === "destination" ? { ...file, version: dsVersion() } : file;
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

  // The engine reports one loss per item or name, all with the same `what`. They are shown as one line
  // per `what`, with their details once each (and how often, for items).
  function groupLosses(losses) {
    const groups = new Map();
    for (const loss of losses) {
      const group = groups.get(loss.what) ?? { what: loss.what, details: new Map() };
      const detail = loss.detail ?? "";
      group.details.set(detail, (group.details.get(detail) ?? 0) + 1);
      groups.set(loss.what, group);
    }
    return [...groups.values()];
  }

  // The engine's item losses read "Master's Crown (0x201B): DS-only gear unequipped on SNES; …" (the CLI
  // reads them the same way). When every detail of a group has that form and one reason, the group shows
  // the reason once and the item names as a list; anything else is shown as sent.
  const ITEM_DETAIL = /^(.+?) \(0x[0-9A-Fa-f]{2,4}\): (.+)$/;
  function itemList(details) {
    const parsed = [...details].map(([detail, count]) => ({ match: ITEM_DETAIL.exec(detail), count }));
    if (!parsed.every(({ match }) => match) || new Set(parsed.map(({ match }) => match[2])).size !== 1) return null;
    const names = new Map();
    for (const { match, count } of parsed) names.set(match[1], (names.get(match[1]) ?? 0) + count);
    return { reason: parsed[0].match[2], names: [...names].map(([name, count]) => (count > 1 ? `${name} (${count})` : name)) };
  }

  // Long lists show their first entries and keep the rest behind "Show N more". `render` turns a list
  // of entries into one element; `first` (default `render`) renders the visible part.
  const SHOWN = 6;
  function withMore(entries, render, first = render) {
    if (entries.length <= SHOWN + 1) return [first(entries)];
    const more = document.createElement("details");
    more.className = "more";
    more.append(
      Object.assign(document.createElement("summary"), { textContent: `Show ${entries.length - SHOWN} more` }),
      render(entries.slice(SHOWN)),
    );
    return [first(entries.slice(0, SHOWN)), more];
  }

  const inlineNames = (names) => Object.assign(document.createElement("span"), { className: "loss-items", textContent: names.join(", ") });
  const itemsLine = (names) => {
    const line = inlineNames(names);
    line.prepend(Object.assign(document.createElement("span"), { className: "stat-key", textContent: "Items:" }), " ");
    return line;
  };
  function subList(entries) {
    const list = document.createElement("ul");
    list.className = "sub-list";
    list.append(...entries.map((text) => listItem(text)));
    return list;
  }

  function lossItem(group) {
    const item = listItem(sentence(group.what));
    const details = [...group.details.keys()].filter(Boolean);
    if (details.length === 1) {
      item.append(Object.assign(document.createElement("span"), { className: "detail", textContent: details[0] }));
      return item;
    }
    const items = itemList(group.details);
    if (items) {
      item.append(Object.assign(document.createElement("span"), { className: "detail", textContent: sentence(items.reason) }));
      item.append(...withMore(items.names, inlineNames, itemsLine));
    } else if (details.length) {
      item.append(...withMore(details, subList));
    }
    return item;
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

  // What the save continued on keeps, in the converter's terms: its story with "Keep the destination's
  // story", its own names where yours can't be shown, its DS-only content unless a restoration file
  // brought yours back, and always the settings only its version has.
  function keptFromDestination(summary, toKey, keptStory, hasSidecar) {
    const to = PLATFORM_NAME[toKey];
    const kept = [];
    if (keptStory) kept.push("Its story: chapter, place and party members");
    if (summary.keptNames) kept.push(hasSidecar ? "Its own names in place of yours (the restoration file keeps yours)" : "Its own names in place of yours");
    if (toKey === "ds" && summary.sidecarUsed?.status !== "applied") kept.push("Its DS-only content: Arena of the Ages, Lost Sanctum and Extras");
    kept.push(`Its button layout and the settings only the ${to} version has`);
    return kept;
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
      $("#sidecar-holds").replaceChildren(...withMore(holds, subList));
      $("#sidecar-holds").hidden = holds.length === 0;
      $("#sidecar-keep").textContent =
        `Keep it in the same folder as the converted save. If you bring this playthrough back to ${from}, ` +
        "add it under “More options” and those details are put back.";
    }

    const keptStory = summary.keptDestinationStory ?? request.keepDestinationStory;
    const transferred = summary.transferred ?? [];
    const moved = transferred.includes("story") ? ["story", ...transferred.filter((key) => key !== "story")] : transferred;
    $("#moved-list").replaceChildren(...moved.map((key) => listItem(movedLabel(key, keptStory))));
    $("#stayed-title").textContent = `What stayed from ${request.destination.filename}`;
    $("#stayed-list").replaceChildren(...keptFromDestination(summary, toKey, keptStory, Boolean(result.sidecar)).map((text) => listItem(text)));
    let noLoss = `Nothing. Everything moved has a place in the ${to} version.`;
    if (result.sidecar) noLoss = `Nothing. What the ${to} version has no place for is kept in the restoration file.`;
    $("#losses-list").replaceChildren(...(losses.length ? groupLosses(losses).map(lossItem) : [listItem(noLoss)]));

    const notes = (summary.warnings ?? []).map(asWarning).map((warning) => {
      const item = listItem(nameWarning(warning, saves) ?? sentence(warning.text));
      if (warning.detail) item.append(technicalDetail(warning.detail));
      return item;
    });
    const { newGamePlus, sidecarUsed } = summary;
    if (newGamePlus?.requested) {
      notes.push(listItem(newGamePlus.applied ? "“New Game +” unlocked." : "“New Game +” was not unlocked.", newGamePlus.reason));
    }
    if (summary.newGamePlusNotCarried) {
      const note = listItem(
        "“New Game +” stays off on the new copy's title screen.",
        "Your playthrough finished the game, but that choice belongs to the file, not the slot. To add it, tick the New Game+ choice above Convert and convert again.",
      );
      note.append(technicalDetail(summary.newGamePlusNotCarried));
      notes.push(note);
    }
    if (sidecarUsed?.status === "applied") notes.push(listItem("Restoration file used.", sidecarUsed.reason));
    if (sidecarUsed?.status === "ignored") notes.push(listItem("Restoration file not used.", sidecarUsed.reason));
    if (summary.restorationNote) {
      notes.push(listItem(
        "No restoration file was used.",
        `If this playthrough was on the ${to} version before, add the restoration file from that earlier conversion under “More options” and convert again.`,
      ));
    }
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
    for (const role of ["source", "destination"]) preselect(role);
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
      sfcusa: [fake("chrono-sfc.srm", 8192), fake("chrono-ds.sav", 65536), null],
      late: [fake("chrono-ds-late.sav", 65536), fake("chrono.srm", 8192), null],
      sanctum: [fake("chrono-ds-sanctum.sav", 65536), fake("chrono.srm", 8192), null],
      badbag: [fake("chrono-ds-badbag.sav", 65536), fake("chrono.srm", 8192), null],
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
    preselect("source");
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
