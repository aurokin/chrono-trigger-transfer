/* Chrono Trigger Save Transport, "Two Eras".
 *
 * The page is the two machines side by side as two eras: SNES always on the left, DS always on
 * the right (SNES first when stacked). A wire runs from the slot that continues, through a gate
 * in the crossing, to the slot it replaces.
 * Conversion rules live in the engine (engine.js, docs/implementation/web-page.md); this file
 * only decides where things are shown. Engine sentences are rendered verbatim. Every sentence
 * this page writes itself is in COPY, so the wording can be reviewed in one place
 * (web/DESIGN.md lists them).
 */
"use strict";

(() => {
  const PLATFORMS = ["snes", "ds"];

  // ---------------------------------------------------------------- page-authored copy
  const COPY = {
    platform: { snes: "SNES", ds: "Nintendo DS" },
    short: { snes: "SNES", ds: "DS" },
    blankRole: { snes: "or Super Famicom", ds: "USA, Europe or Japan" },
    accepts: { snes: "A .srm battery save", ds: "A .sav battery save, or a DeSmuME .dsv" },
    choose: { snes: "Choose SNES save", ds: "Choose DS save" },
    chooseAnother: "Choose another file",
    remove: "Remove",
    role: {
      source: "The game you're continuing",
      destination: "Continues here",
      doneSource: "Your original file",
      doneDestination: "New copy, ready to load",
    },
    wrapper: { raw: "battery save", dsv: "DeSmuME .dsv" },
    savedGames: n => (n === 1 ? "1 saved game" : `${n} saved games`),
    titleUnlocked: "New Game+ on the title screen",
    dropHint: "Or drop both files anywhere on this page. Each goes to its own side.",
    wrongSide: (name, p) => `${name} is a ${COPY.short[p]} save, so it is on the ${COPY.short[p]} side.`,
    unreadableHeading: "This file can't be read",
    askDirection: "Which game do you want to keep playing?",
    askDirectionHint: "Both files have saved games, and this page can't tell which one you are playing now.",
    askDirectionNgPlus: "Both files have saved games. New Game+ starts the play time again, so play time can't show which one you are playing now.",
    askChoice: { snes: "The SNES game", ds: "The DS game" },
    continuing: (src, dst) => `Continuing your ${COPY.short[src]} game on the ${COPY.short[dst]}.`,
    continued: (src, dst) => `Your ${COPY.short[src]} game now continues on the ${COPY.short[dst]}.`,
    reason: {
      only: p => `This page chose the direction: only the ${COPY.short[p]} file has a saved game.`,
      playtime: p => `This page chose the direction: the ${COPY.short[p]} file has the longer play time.`,
    },
    reverse: "Reverse",
    reverseName: (src, dst) => `Reverse: continue the ${COPY.short[dst]} game on the ${COPY.short[src]} instead`,
    wire: (src, s, dst, d) => `${COPY.short[src]} slot ${s} → ${COPY.short[dst]} slot ${d}`,
    wireBroken: "Can't cross yet",
    wireDone: d => `Now in slot ${d}`,
    chooseSourceSlot: n => `${n} saved games in this file. Which one are you continuing?`,
    chooseSourceSlotNgPlus: "New Game+ starts the play time again, so this page did not choose one.",
    chooseSourceFirst: "Choose the saved game you are continuing to see what moves.",
    chooseDestinationSlot: "Which slot should the new copy replace?",
    slotName: n => `Slot ${n}`,
    tag: {
      finished: "Finished game",
      ngPlus: "New Game+",
      source: dst => `Continues on the ${COPY.short[dst]}`,
      destination: "Replaced in the new copy",
      blocked: "Can't be converted yet",
      doneSource: dst => `Continued on the ${COPY.short[dst]}`,
      doneNew: "New: load this slot",
      doneSame: "Unchanged",
    },
    location: { world: "world map", "save point": "save point" },
    snesQuestion: "Which SNES game is this save from?",
    snesValues: { usa: "USA SNES", japan: "Japanese Super Famicom" },
    dsQuestion: "Which DS game will you play this on?",
    dsValues: { japan: "Japanese DS", usa: "USA or Europe DS" },
    refusalHeading: "Can't convert this yet",
    chooseOtherSlot: "Choose another slot",
    chooseRestoration: "Choose restoration file",
    removeRestoration: "Remove restoration file",
    restorationHeading: "Restoration file",
    restorationNone: "None added. Add the one from this game's earlier trip, if it had one.",
    restorationAdded: name => `Added: ${name}`,
    addRestoration: "Add restoration file",
    staysHeading: p => `Stays on ${COPY.short[p]}`,
    keptHeading: "Kept from this save",
    notesHeading: "About the new copy",
    returns: "Returns with the restoration file",
    staysLost: "Does not come back",
    itemSummary: (kinds, total) => `${kinds} kinds, ${total} in all`,
    movesHeading: "Moves across",
    movedHeading: "Moved across",
    beforeConvert: "Before you convert",
    checking: "Checking what moves…",
    convert: "Convert",
    converting: "Converting…",
    makes: name => `Makes a new file, ${name}. Your files are not changed.`,
    notReady: "Not ready to convert: see “Can't convert this yet”.",
    optionsHeading: "Other choices",
    unlock: "Unlock New Game+ on this file's title screen",
    keepStory: "Keep this save's story and location",
    keepStoryHint: "Keeps its story, location and available party. Items are still replaced.",
    downloadsHeading: "Your new files",
    downloadSave: "Download save",
    downloadRestoration: "Download restoration file",
    newSave: (p, size) => `New ${COPY.short[p]} save · ${size}`,
    restorationKind: size => `Restoration file · ${size}`,
    restorationExplains: (src, dst) =>
      `The restoration file holds what the ${COPY.short[dst]} save cannot store. ` +
      `Keep it with the new save. When you bring this game back to the ${COPY.short[src]}, ` +
      `add it here and what stayed behind returns.`,
    returnTrip: (src, dst) =>
      `To come back: choose the ${COPY.short[dst]} save you played on, a ${COPY.short[src]} save to continue on, ` +
      `and add this restoration file.`,
    originals: "Both of your original files are unchanged.",
    nextHeading: "Next",
    fullSummary: "Full summary, as the command-line tool prints it",
    report: "Download detailed report (JSON)",
    changeChoices: "Change choices",
    startOver: "Start over",
    engineStage: {
      runtime: "Getting the converter ready in this tab: Python runtime (about 14 MB on the first visit).",
      package: "Getting the converter ready in this tab: converter package.",
      ready: "Runs in this tab. Your saves are never uploaded.",
    },
    engineFailed: "The converter could not start in this tab.",
    engineFailedHint: "Your files are still here. Check the connection, then try again.",
    engineBroke: "The converter stopped with an internal error.",
    engineBrokeHint: "This is a fault in the converter, not in your files. Your files are still here.",
    technical: "Technical detail",
    retry: "Try again",
    prep: [
      ["Save first", "In the game you want to keep playing, save on the world map or at a save point, then close the game."],
      ["Both sides need a save", "The other platform's file needs a normal save in the slot that will be replaced. How far it is in the story does not matter."],
      ["Battery saves only", "Emulator save states do not work. The page makes a new copy; your files are not changed."],
    ],
    announce: {
      read: (p, n) => `${COPY.short[p]} save read: ${COPY.savedGames(n)}.`,
      preview: "Preview updated.",
      refused: message => `Can't convert this yet. ${message}`,
      converted: "Converted. Download the new save and the restoration file.",
      convertedNoRestoration: "Converted. Download the new save.",
    },
  };

  // ---------------------------------------------------------------- state
  const state = {
    engine: { status: "loading", stage: "runtime", error: null },
    files: { snes: null, ds: null }, // {name, bytes, info, slot, busy}
    fileError: { snes: null, ds: null }, // {name, message}
    notice: { snes: null, ds: null }, // page-authored placement notice
    pairRefusal: null, // {side, refusal}: two files from one platform
    direction: null, // "snes-to-ds" | "ds-to-snes"
    directionReason: null, // "only" | "playtime" | "chosen"
    askReason: null, // why the page asks for the direction: "ngplus" | null
    snesVersion: null,
    dsVersion: null,
    keepStory: false,
    unlock: false,
    restoration: null, // {name, bytes}
    plan: null,
    planBusy: false,
    converting: false,
    result: null,
    outputInfo: null,
  };
  const openDetails = new Set();
  let planSeq = 0;

  const $ = id => document.getElementById(id);
  const sourceOf = dir => (dir === "snes-to-ds" ? "snes" : "ds");
  const otherOf = p => (p === "snes" ? "ds" : "snes");
  const src = () => sourceOf(state.direction);
  const dst = () => otherOf(src());
  const roleOf = p => (!state.direction ? null : p === src() ? "source" : "destination");

  function phase() {
    if (state.result) return "done";
    const loaded = PLATFORMS.filter(p => state.files[p]?.info).length;
    if (loaded === 0) return "empty";
    if (loaded === 1) return "partial";
    return state.direction ? "preview" : "ask";
  }

  // ---------------------------------------------------------------- DOM helpers
  function h(tag, props, ...kids) {
    const el = document.createElement(tag);
    for (const [key, value] of Object.entries(props ?? {})) {
      if (value == null || value === false) continue;
      if (key === "class") el.className = value;
      else if (key === "text") el.textContent = value;
      else if (key.startsWith("on")) el.addEventListener(key.slice(2), value);
      else el.setAttribute(key, value === true ? "" : String(value));
    }
    for (const kid of kids.flat(Infinity)) {
      if (kid == null || kid === false) continue;
      el.append(kid instanceof Node ? kid : String(kid));
    }
    return el;
  }

  function button(label, onclick, props = {}) {
    return h("button", { type: "button", class: "btn", ...props, onclick }, label);
  }

  /* Re-rendering replaces whole regions. Elements carrying data-key keep focus across renders,
     and <details> carrying data-key keep their open state. */
  function keepFocus(fn) {
    const key = document.activeElement?.dataset?.key;
    fn();
    if (!key) return;
    const again = document.querySelector(`[data-key="${CSS.escape(key)}"]`);
    if (again && again !== document.activeElement) again.focus({ preventScroll: true });
  }

  function details(key, summary, body, openByDefault) {
    const el = h("details", { "data-key": key, class: "more" }, h("summary", {}, summary), body);
    el.open = openDetails.has(key) || (openByDefault && !openDetails.has(`closed:${key}`));
    el.addEventListener("toggle", () => {
      openDetails.delete(el.open ? `closed:${key}` : key);
      openDetails.add(el.open ? key : `closed:${key}`);
    });
    return el;
  }

  function announce(text) {
    const region = $("announce");
    region.textContent = "";
    // A fresh text node after a tick makes repeated messages announce again.
    setTimeout(() => { region.textContent = text; }, 50);
  }

  const wide = () => matchMedia("(min-width: 52.01rem)").matches;
  const kb = bytes => (bytes < 1024 ? `${bytes} B` : `${Math.round(bytes / 1024)} KB`);
  const minutes = t => {
    const m = /^(\d+):(\d\d)$/.exec(t ?? "");
    return m ? Number(m[1]) * 60 + Number(m[2]) : -1;
  };
  const savedSlots = info => info.slots.filter(s => s.state === "saved");
  /* New Game+ restarts the play clock (and the story counter), so play time ranks saved games
     only when none of those compared is in New Game+. */
  const ngPlusAmong = slots => slots.length > 1 && slots.some(s => s.newGamePlus);
  /* The saved game the page preselects as the source: the only one, else the one with the
     longest play time. Null when New Game+ makes play time meaningless; the page then asks. */
  const furthest = info => {
    const saved = savedSlots(info);
    if (ngPlusAmong(saved)) return null;
    return saved.reduce((best, s) => (!best || minutes(s.playtime) > minutes(best.playtime) ? s : best), null);
  };

  // ---------------------------------------------------------------- engine
  async function startEngine() {
    state.engine = { status: "loading", stage: "runtime", error: null };
    renderEngine();
    try {
      await SaveEngine.load(progress => {
        state.engine.stage = progress.stage;
        renderEngine();
      });
      state.engine.status = "ready";
    } catch (error) {
      engineFailed(error);
    }
    renderEngine();
  }

  /* Two kinds of engine exception, both distinct from a refusal: the engine could not load
     (network, integrity), or a call into a loaded engine threw. */
  function engineFailed(error, during = state.engine.status === "ready" ? "call" : "load") {
    state.engine = { status: "failed", during, stage: null, error: error?.message || String(error) };
    state.planBusy = false;
    renderEngine();
  }

  function renderEngine() {
    const status = $("engine-status");
    const failure = $("engine-failure");
    const stage = state.engine.status === "ready" ? "ready" : state.engine.stage;
    status.textContent = COPY.engineStage[stage] ?? COPY.engineStage.ready;
    status.classList.toggle("working", state.engine.status === "loading");
    if (state.engine.status !== "failed") {
      failure.hidden = true;
      failure.replaceChildren();
      return;
    }
    failure.hidden = false;
    const call = state.engine.during === "call";
    failure.replaceChildren(
      h("h2", {}, call ? COPY.engineBroke : COPY.engineFailed),
      call ? h("p", {}, COPY.engineBrokeHint) : h("p", { class: "verbatim" }, state.engine.error),
      call ? details("technical", COPY.technical, h("pre", { class: "summary" }, state.engine.error), false) : h("p", {}, COPY.engineFailedHint),
      button(COPY.retry, retryEngine, { "data-key": "retry" }),
    );
  }

  async function retryEngine() {
    if (state.engine.during === "call") {
      state.engine = { status: "ready", stage: "ready", error: null };
      renderEngine();
      refreshPlan();
      return;
    }
    await startEngine();
    if (state.engine.status !== "ready") return;
    // Re-read anything that failed to read while the engine was down, then preview again.
    for (const p of PLATFORMS) if (state.files[p] && !state.files[p].info) await inspectSide(p);
    afterFilesChanged();
  }

  // ---------------------------------------------------------------- files
  async function readFiles(fileList, hintSide) {
    const files = [...fileList];
    const restoration = files.find(f => /\.json$/i.test(f.name));
    if (restoration) await setRestoration(restoration);
    const saves = files.filter(f => f !== restoration).slice(0, 2);
    if (!saves.length) return;
    clearResult();
    state.pairRefusal = null;
    for (const p of PLATFORMS) state.notice[p] = null;
    const read = await Promise.all(saves.map(async f => ({ name: f.name, bytes: new Uint8Array(await f.arrayBuffer()) })));
    let inspected;
    try {
      inspected = await Promise.all(read.map(r => SaveEngine.inspect(r.bytes, r.name, inspectOptions())));
    } catch (error) {
      engineFailed(error);
      return;
    }
    const placed = [];
    read.forEach((file, i) => {
      const info = inspected[i];
      if (!info.ok) {
        const side = hintSide ?? (read.length === 2 ? PLATFORMS[i] : "snes");
        state.fileError[side] = { name: file.name, message: info.error };
        return;
      }
      placed.push({ ...file, info });
    });
    if (placed.length === 2 && placed[0].info.platform === placed[1].info.platform) {
      // Two files from one platform: show the engine's own refusal on the side still missing.
      const [a, b] = placed;
      let plan;
      try {
        plan = await SaveEngine.convert(a.bytes, b.bytes, { sourceFilename: a.name, destinationFilename: b.name, preview: true });
      } catch (error) {
        engineFailed(error);
        return;
      }
      placed.pop();
      if (plan.status === "refused") state.pairRefusal = { side: otherOf(a.info.platform), refusal: plan.refusal };
    }
    for (const file of placed) {
      const p = file.info.platform;
      state.fileError[p] = null;
      state.files[p] = { name: file.name, bytes: file.bytes, info: file.info, slot: null };
      if (hintSide && hintSide !== p && placed.length === 1) state.notice[p] = COPY.wrongSide(file.name, p);
      announce(COPY.announce.read(p, savedSlots(file.info).length));
    }
    if (placed.length && state.directionReason !== "chosen") state.direction = null;
    afterFilesChanged();
    focusNextStep();
  }

  /* The control that was used to choose a file is replaced once the file is read; move focus to
     what comes next so keyboard users keep their place. */
  function focusNextStep() {
    if (document.activeElement && document.activeElement !== document.body) return;
    const missing = PLATFORMS.find(p => !state.files[p]);
    const target = missing
      ? document.querySelector(`[data-key="pick-${missing}"]`)
      : document.querySelector('[data-key="ask-snes"]') ?? $("direction");
    target?.focus();
  }

  function inspectOptions(p = "snes") {
    const role = roleOf(p) ?? "source";
    return state.snesVersion ? { role, snesVersion: state.snesVersion } : { role };
  }

  async function inspectSide(p) {
    const file = state.files[p];
    if (!file) return;
    try {
      const info = await SaveEngine.inspect(file.bytes, file.name, inspectOptions(p));
      if (info.ok) file.info = info;
    } catch (error) {
      engineFailed(error, "call");
    }
  }

  function removeFile(p) {
    state.files[p] = null; // release the bytes; the engine never kept them
    state.fileError[p] = null;
    state.notice[p] = null;
    state.pairRefusal = null;
    state.direction = null;
    state.directionReason = null;
    if (p === "snes") state.snesVersion = null;
    if (p === "ds") state.dsVersion = null;
    clearResult();
    afterFilesChanged();
    document.querySelector(`[data-key="pick-${p}"]`)?.focus();
  }

  async function setRestoration(file) {
    state.restoration = { name: file.name, bytes: new Uint8Array(await file.arrayBuffer()) };
  }

  function pick(input, side) {
    input.dataset.side = side ?? "";
    input.value = "";
    input.click();
  }

  // ---------------------------------------------------------------- direction and slots
  /* Which game continues is this page's proposal, never the engine's: the only file with a saved
     game, else the file whose furthest slot has more play time. A saved game in New Game+ in
     either file, equal times, unknown times, or a story counter that disagrees with play time
     mean the page asks instead ({ask} names why, for the hint). */
  function proposeDirection() {
    const snes = state.files.snes.info;
    const ds = state.files.ds.info;
    const ss = savedSlots(snes);
    const dd = savedSlots(ds);
    if (ss.length && !dd.length) return { direction: "snes-to-ds", reason: "only" };
    if (dd.length && !ss.length) return { direction: "ds-to-snes", reason: "only" };
    if (!ss.length) return { ask: null };
    if (ngPlusAmong([...ss, ...dd])) return { ask: "ngplus" };
    const ps = minutes(furthest(snes).playtime);
    const pd = minutes(furthest(ds).playtime);
    if (ps < 0 || pd < 0 || ps === pd) return { ask: null };
    const story = slots => Math.max(...slots.map(s => parseInt(s.counter ?? "0", 16) || 0));
    const leader = ps > pd ? "snes" : "ds";
    if (story(leader === "snes" ? ss : dd) < story(leader === "snes" ? dd : ss)) return { ask: null };
    return { direction: leader === "snes" ? "snes-to-ds" : "ds-to-snes", reason: "playtime" };
  }

  function settleSlots() {
    if (!state.direction) return;
    const s = state.files[src()];
    const d = state.files[dst()];
    const sourceOk = slot => slot?.state === "saved";
    const destinationOk = slot => slot?.destination.ok;
    if (!sourceOk(s.info.slots[(s.slot ?? 0) - 1])) {
      s.slot = savedSlots(s.info).length ? furthest(s.info)?.index ?? null : 1;
    }
    if (!destinationOk(d.info.slots[(d.slot ?? 0) - 1])) {
      d.slot = d.info.slots.find(destinationOk)?.index ?? savedSlots(d.info)[0]?.index ?? 1;
    }
  }

  function chooseDirection(direction, reason) {
    const asked = !state.direction;
    state.direction = direction;
    state.directionReason = reason;
    settleSlots();
    clearResult();
    refreshPlan();
    // Answering the question replaces its buttons: go on to the slot question, or the direction.
    if (asked) (state.files[src()].slot ? $("direction") : document.querySelector(`#side-${src()} .slots input`))?.focus();
  }

  function afterFilesChanged() {
    if (state.files.snes?.info && state.files.ds?.info) {
      if (!state.direction) {
        const proposal = proposeDirection();
        state.askReason = proposal.ask ?? null;
        if (proposal.direction) {
          state.direction = proposal.direction;
          state.directionReason = proposal.reason;
        }
      }
      settleSlots();
    }
    refreshPlan();
  }

  // ---------------------------------------------------------------- preview and conversion
  function conversionOptions(preview) {
    const s = state.files[src()];
    const d = state.files[dst()];
    const options = {
      sourceFilename: s.name,
      destinationFilename: d.name,
      sourceSlot: s.slot,
      destinationSlot: d.slot,
      keepDestinationStory: state.keepStory,
      unlockNewGamePlus: state.unlock,
      preview,
    };
    if (state.snesVersion) options.snesVersion = state.snesVersion;
    if (state.dsVersion) options.dsVersion = state.dsVersion;
    if (state.restoration) options.restorationFile = { bytes: state.restoration.bytes, filename: state.restoration.name };
    return options;
  }

  /* The preview is automatic: any change of file, slot, direction, version or option re-runs it.
     Only the latest request is shown. */
  async function refreshPlan() {
    const seq = ++planSeq;
    state.plan = null;
    if (phase() !== "preview" || !state.files[src()].slot) {
      state.planBusy = false;
      render();
      return;
    }
    state.planBusy = true;
    render();
    try {
      const plan = await SaveEngine.convert(state.files[src()].bytes, state.files[dst()].bytes, conversionOptions(true));
      if (seq !== planSeq) return;
      state.plan = plan;
      announce(plan.status === "refused" ? COPY.announce.refused(plan.refusal.message) : COPY.announce.preview);
    } catch (error) {
      if (seq !== planSeq) return;
      engineFailed(error, "call");
    }
    state.planBusy = false;
    render();
  }

  async function convert() {
    if (state.converting || state.plan?.status !== "preview") return;
    state.converting = true;
    render();
    try {
      const result = await SaveEngine.convert(state.files[src()].bytes, state.files[dst()].bytes, conversionOptions(false));
      if (result.status === "converted") {
        state.result = result;
        // Show the destination side as it now is: inspect the new bytes.
        const versionOption = dst() === "snes" && result.destination?.version ? { snesVersion: result.destination.version } : {};
        const info = await SaveEngine.inspect(result.outputArtifact.bytes, result.outputArtifact.filename, { role: "destination", ...versionOption });
        state.outputInfo = info.ok ? info : null;
        announce(result.restorationArtifact ? COPY.announce.converted : COPY.announce.convertedNoRestoration);
      } else {
        state.plan = result;
        announce(COPY.announce.refused(result.refusal?.message ?? ""));
      }
    } catch (error) {
      engineFailed(error, "call");
    }
    state.converting = false;
    render();
    if (state.result) $("downloads-heading")?.focus();
  }

  function clearResult() {
    state.result = null;
    state.outputInfo = null;
  }

  function download(artifact, type = "application/octet-stream") {
    if (!artifact) return;
    const url = URL.createObjectURL(new Blob([artifact.bytes], { type }));
    const link = h("a", { href: url, download: artifact.filename });
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  // ---------------------------------------------------------------- where engine output belongs
  const actionsOf = x => x?.actions ?? [];
  const hasAction = (x, kind) => actionsOf(x).some(a => a.kind === kind);

  /* Warnings that carry a version action are drawn by their question. The rest sit beside the
     file their subject names; only warnings about the conversion as a whole (subject null) stay
     above Convert. */
  function looseWarnings(side) {
    const subject = side == null ? null : roleOf(side);
    return (state.plan?.warnings ?? []).filter(w =>
      !hasAction(w, "choose_snes_version") && !hasAction(w, "choose_ds_version") && (w.subject ?? null) === subject);
  }

  function warningBlock(warnings) {
    if (!warnings.length) return null;
    return h("div", { class: "warnings" }, h("h3", {}, COPY.beforeConvert), warnings.map(w => h("p", { class: "verbatim" }, w.text)));
  }

  /* The SNES version the engine used without being told: the selected slot's codec when it
     says "USA SNES is assumed". The question shows it as the selected answer. */
  function assumedSnesVersion() {
    const slot = state.files.snes.info.slots[state.files.snes.slot - 1];
    const signals = [...(state.plan?.versionSignals ?? []), ...(slot?.versionCheck?.signals ?? [])];
    return signals.find(sig => sig.platform === "snes" && sig.reason === "assumed_version")?.chosenVersion ?? null;
  }
  const SAVE_REFUSALS = new Set(["ds_only_area", "damaged_bag", "save_point", "story_position", "techniques", "empty_slot", "invalid_slot"]);

  /* A refusal is shown next to the thing it is about: a slot, a version question, the
     restoration file, or (when it names none of these) the crossing between the sides. */
  function refusalPlace(refusal) {
    const slotAction = actionsOf(refusal).find(a => a.kind === "choose_slot");
    if (slotAction) return { side: slotAction.role === "destination" ? dst() : src(), where: "slots" };
    if (hasAction(refusal, "choose_snes_version")) return { side: "snes", where: "ask" };
    if (hasAction(refusal, "choose_ds_version")) return { side: "ds", where: "ask" };
    if (refusal.kind === "restoration_file" || hasAction(refusal, "add_restoration_file")) return { side: src(), where: "restoration" };
    if (refusal.kind === "version") return { side: "snes", where: "ask" };
    if (SAVE_REFUSALS.has(refusal.kind)) {
      const dSlot = state.files[dst()].info.slots[state.files[dst()].slot - 1];
      const sSlot = state.files[src()].info.slots[state.files[src()].slot - 1];
      const aboutDestination = dSlot?.destination.kind === refusal.kind && sSlot?.campaignSource.kind !== refusal.kind;
      return { side: aboutDestination ? dst() : src(), where: "slots" };
    }
    return { side: null, where: "crossing" };
  }

  /* The preview is the final eligibility check: a slot that inspection already marks as
     unusable (a save inside a DS-only area, a damaged bag) is previewed anyway, and the preview
     refuses with the same message and next step as the slot's inspection check. */
  function activeRefusal() {
    if (phase() !== "preview") return null;
    return state.plan?.status === "refused" ? state.plan.refusal : null;
  }

  function refusalHere(side, where) {
    const refusal = activeRefusal();
    if (!refusal) return null;
    const place = refusalPlace(refusal);
    return place.side === side && place.where === where ? refusal : null;
  }

  function refusalBlock(refusal, extra) {
    return h("div", { class: "refusal", role: "group", "aria-labelledby": "refusal-heading" },
      h("h3", { id: "refusal-heading" }, COPY.refusalHeading),
      h("p", { class: "verbatim" }, refusal.message),
      refusal.nextStep ? h("p", { class: "verbatim next" }, refusal.nextStep) : null,
      extra,
      actionControls(actionsOf(refusal)),
    );
  }

  /* Structured actions become controls. Version choices and the New Game+ checkbox are drawn by
     the question they belong to; CLI-only and unknown kinds have no browser control. */
  function actionControls(actions) {
    const controls = [];
    for (const action of actions) {
      if (action.kind === "choose_slot") {
        const side = action.role === "destination" ? dst() : src();
        const choices = selectableSlots(side);
        if (choices.length > 1) controls.push(button(COPY.chooseOtherSlot, () => focusSlots(side), { class: "btn line", "data-key": `act-slot-${side}` }));
        else controls.push(button(COPY.choose[side], () => pick($("pick-save"), side), { class: "btn line", "data-key": `act-file-${side}` }));
      } else if (action.kind === "add_restoration_file") {
        controls.push(button(COPY.chooseRestoration, () => pick($("pick-restoration")), { class: "btn line", "data-key": "act-restoration" }));
        if (state.restoration) controls.push(button(COPY.removeRestoration, removeRestoration, { class: "btn line", "data-key": "act-restoration-remove" }));
      }
    }
    return controls.length ? h("div", { class: "acts" }, controls) : null;
  }

  function removeRestoration() {
    state.restoration = null;
    clearResult();
    refreshPlan();
    $("restoration-heading")?.focus();
  }

  function focusSlots(side) {
    const group = document.querySelector(`#side-${side} .slots input:checked`) ?? document.querySelector(`#side-${side} .slots input`);
    group?.focus();
  }

  function selectableSlots(side) {
    const info = state.files[side]?.info;
    if (!info) return [];
    return info.slots.filter(s => (roleOf(side) === "destination" ? s.destination.ok : s.state === "saved"));
  }

  // ---------------------------------------------------------------- render: sides
  function render() {
    const ph = phase();
    const bench = $("bench");
    bench.dataset.phase = ph;
    bench.dataset.direction = state.direction ?? "";
    keepFocus(() => {
      const fill = (id, kids) => $(id).replaceChildren(...kids.filter(Boolean));
      for (const p of PLATFORMS) fill(`side-${p}`, renderSide(p, ph));
      fill("crossing", renderCrossing(ph));
      fill("commit", renderCommit(ph));
      fill("prep", ph === "empty" ? renderPrep() : []);
    });
    $("prep").hidden = ph !== "empty";
    scheduleWire();
  }

  function renderSide(p, ph) {
    return [sideHead(p, ph), sideFile(p, ph), sideAsk(p, ph), sideSlots(p, ph), sideLedger(p, ph)];
  }

  function sideHead(p, ph) {
    const role = roleOf(p);
    let sub = COPY.blankRole[p];
    if (ph === "done") sub = role === "destination" ? COPY.role.doneDestination : COPY.role.doneSource;
    else if (ph === "preview") sub = COPY.role[role];
    return h("h2", { class: "platform r1", id: `${p}-name` }, COPY.platform[p], h("small", {}, sub));
  }

  function sideFile(p, ph) {
    const file = state.files[p];
    if (ph === "done" && roleOf(p) === "destination") {
      return h("p", { class: "fileline r2" },
        h("b", { class: "filename" }, state.result.outputArtifact.filename),
        h("span", {}, ` made from ${file.name}`));
    }
    if (!file) {
      return h("div", { class: "picker r2" },
        h("p", {}, COPY.accepts[p]),
        button(COPY.choose[p], () => pick($("pick-save"), p), { class: "btn line", "data-key": `pick-${p}` }));
    }
    const info = file.info;
    const meta = [COPY.wrapper[info.wrapper] ?? info.wrapper, COPY.savedGames(savedSlots(info).length)];
    if (info.titleNewGamePlusUnlocked) meta.push(COPY.titleUnlocked);
    return h("div", { class: "fileline r2" },
      h("p", {}, h("b", { class: "filename" }, file.name), " ", h("span", { class: "meta" }, meta.join(" · "))),
      ph === "done" ? null : h("p", { class: "file-acts" },
        button(COPY.chooseAnother, () => pick($("pick-save"), p), { class: "btn link", "data-key": `replace-${p}`, "aria-label": `${COPY.chooseAnother} (${COPY.short[p]})` }),
        button(COPY.remove, () => removeFile(p), { class: "btn link", "data-key": `remove-${p}`, "aria-label": `${COPY.remove} ${file.name}` })),
    );
  }

  function sideAsk(p, ph) {
    const kids = [];
    if (state.notice[p]) kids.push(h("p", { class: "notice" }, state.notice[p]));
    const error = state.fileError[p];
    if (error) {
      kids.push(h("div", { class: "refusal" },
        h("h3", {}, COPY.unreadableHeading),
        h("p", {}, h("b", { class: "filename" }, error.name)),
        h("p", { class: "verbatim" }, error.message)));
    }
    if (state.pairRefusal?.side === p) kids.push(refusalBlock(state.pairRefusal.refusal));
    if (ph === "preview") {
      if (p === "snes") kids.push(snesQuestion());
      if (p === "ds") kids.push(dsQuestion());
      kids.push(warningBlock(looseWarnings(p)));
    }
    kids.push(slotQuestion(p, ph));
    return h("div", { class: "ask r3" }, kids);
  }

  /* The SNES version question appears only when the engine asks (an action, or names that the
     selected version cannot read); once answered it stays, so the answer can be changed. While
     the engine assumes a version, that version is shown selected: it is what the preview used. */
  function snesQuestion() {
    const plan = state.plan;
    const refusal = refusalHere("snes", "ask");
    const warning = plan?.warnings?.find(w => hasAction(w, "choose_snes_version"));
    const slot = state.files.snes.info.slots[state.files.snes.slot - 1];
    const unreadable = slot?.versionCheck?.ok === false ? slot.versionCheck.problems : [];
    if (!refusal && !warning && !unreadable.length && !state.snesVersion) return null;
    const why = refusal ? null : warning ? [warning.text] : unreadable;
    const selected = state.snesVersion ?? assumedSnesVersion();
    const fieldset = choiceSet("snes-version", COPY.snesQuestion, COPY.snesValues, selected, value => {
      state.snesVersion = value;
      clearResult();
      inspectSide("snes").then(refreshPlan);
    }, why);
    return refusal ? refusalBlock(refusal, fieldset) : fieldset;
  }

  function dsQuestion() {
    const refusal = refusalHere("ds", "ask");
    const warning = state.plan?.warnings?.find(w => hasAction(w, "choose_ds_version"));
    if (!refusal && !warning && !state.dsVersion) return null;
    const fieldset = choiceSet("ds-version", COPY.dsQuestion, COPY.dsValues, state.dsVersion, value => {
      state.dsVersion = value;
      clearResult();
      refreshPlan();
    }, refusal ? null : warning ? [warning.text] : null);
    return refusal ? refusalBlock(refusal, fieldset) : fieldset;
  }

  function choiceSet(key, legend, values, current, onchange, why) {
    const hintId = `${key}-why`;
    return h("fieldset", { class: "choice", "aria-describedby": why?.length ? hintId : null },
      h("legend", {}, legend),
      why?.length ? h("p", { class: "verbatim hint", id: hintId }, why.join(" ")) : null,
      h("div", { class: "seg" }, Object.entries(values).map(([value, label]) =>
        h("label", { class: current === value ? "on" : null },
          h("input", { type: "radio", name: key, value, checked: current === value, "data-key": `${key}-${value}`, onchange: () => onchange(value) }),
          label))));
  }

  function sideSlots(p, ph) {
    const file = state.files[p];
    if (!file) {
      return h("div", { class: "slots", "aria-hidden": "true" },
        [1, 2, 3].map(n => h("div", { class: "slot blank" }, h("span", { class: "n" }, n))));
    }
    const info = ph === "done" && roleOf(p) === "destination" && state.outputInfo ? state.outputInfo : file.info;
    const role = roleOf(p);
    const interactive = ph === "preview" && selectableSlots(p).length > 1;
    const blocked = refusalHere(p, "slots");
    const group = h("div", interactive
      ? { class: "slots", role: "radiogroup", "aria-labelledby": `${p}-slots-q`, "aria-describedby": role === "source" && !file.slot ? `${p}-slots-why` : null }
      : { class: "slots" });
    group.append(...info.slots.map(slot => slotCard(p, slot, { ph, role, interactive, blocked })));
    return group;
  }

  // The slot question labels the radio group; it ends the row above the slots.
  function slotQuestion(p, ph) {
    const count = selectableSlots(p).length;
    if (ph !== "preview" || count < 2) return null;
    const source = roleOf(p) === "source";
    const text = source ? COPY.chooseSourceSlot(count) : COPY.chooseDestinationSlot;
    const unchosen = source && !state.files[p].slot;
    return [
      h("p", { class: "slots-q", id: `${p}-slots-q` }, text),
      unchosen ? h("p", { class: "hint", id: `${p}-slots-why` }, COPY.chooseSourceSlotNgPlus) : null,
    ];
  }

  function slotCard(p, slot, { ph, role, interactive, blocked }) {
    const file = state.files[p];
    const selected = role && slot.index === file.slot;
    const selectable = interactive && (role === "destination" ? slot.destination.ok : slot.state === "saved");
    const classes = ["slot"];
    const tags = [];
    if (slot.newGamePlus) tags.push(COPY.tag.ngPlus);
    else if (slot.finishedGame) tags.push(COPY.tag.finished);
    let roleTag = null;
    if (ph === "preview" && selected) {
      if (blocked) { classes.push("blocked"); roleTag = COPY.tag.blocked; }
      else if (role === "source") { classes.push("src"); roleTag = COPY.tag.source(dst()); }
      else { classes.push("dst"); roleTag = COPY.tag.destination; }
    }
    if (ph === "done") {
      if (role === "source" && selected) { classes.push("src"); roleTag = COPY.tag.doneSource(dst()); }
      if (role === "destination") {
        const isNew = slot.index === state.result.output?.loadSlot;
        if (isNew) classes.push("new");
        if (slot.state === "saved") roleTag = isNew ? COPY.tag.doneNew : COPY.tag.doneSame;
      }
    }
    if (slot.state !== "saved") classes.push("none");
    if (selectable) classes.push("pickable");

    const stats = [];
    if (slot.leaderLevel != null) stats.push(`Lv ${slot.leaderLevel}`);
    if (slot.playtime) stats.push(slot.playtime);
    if (slot.gold != null) stats.push(`${slot.gold.toLocaleString("en-US")} G`);
    if (slot.location) stats.push(COPY.location[slot.location] ?? slot.location);
    const problem = slot.state === "saved" ? null : (role === "destination" ? slot.destination : slot.campaignSource).problems[0];

    const body = h("div", { class: "who-wrap" },
      slot.state === "saved"
        ? [h("span", { class: "who", lang: "" }, slot.party.join(", ")), h("span", { class: "stats" }, stats.join(" · "))]
        : h("span", { class: "who verbatim" }, problem ?? ""),
      tags.length || roleTag ? h("span", { class: "tags" },
        tags.map(t => h("span", { class: "tag" }, t)),
        roleTag ? h("span", { class: "tag role" }, roleTag) : null) : null);
    const numeral = h("span", { class: "n" }, h("span", { class: "sr-only" }, COPY.slotName(slot.index)), h("span", { "aria-hidden": "true" }, slot.index));

    if (!selectable) return h("div", { class: classes.join(" "), "data-slot": slot.index }, numeral, body);
    return h("label", { class: classes.join(" "), "data-slot": slot.index },
      h("input", {
        type: "radio", name: `${p}-slot`, value: slot.index, checked: selected,
        "data-key": `slot-${p}-${slot.index}`,
        onchange: () => {
          file.slot = slot.index;
          clearResult();
          refreshPlan();
        },
      }),
      numeral, body);
  }

  // ---------------------------------------------------------------- render: ledgers under the slots
  function sideLedger(p, ph) {
    const role = roleOf(p);
    const kids = [];
    const report = ph === "done" ? state.result : state.plan;
    const blocked = refusalHere(p, "slots");
    if (blocked) kids.push(refusalBlock(blocked));
    if ((ph === "preview" || ph === "done") && role === "source") {
      if (report && report.status !== "refused") kids.push(lossLedger(p, report));
      kids.push(restorationControl(ph));
    }
    if ((ph === "preview" || ph === "done") && role === "destination") {
      if (ph === "done") kids.push(downloads(), nextStep());
      if (report && report.status !== "refused") kids.push(notesLedger(report), keptLedger(report));
      kids.push(destinationOptions(ph));
      if (ph === "done") kids.push(resultFooter());
    }
    return h("div", { class: "ledger r7" }, kids);
  }

  function restorationControl(ph) {
    const report = ph === "done" ? state.result : state.plan;
    const refusal = refusalHere(src(), "restoration");
    const rf = report?.restorationFile;
    const kids = [h("h3", { id: "restoration-heading", tabindex: "-1", "data-key": "restoration-heading" }, COPY.restorationHeading)];
    if (refusal) {
      kids.push(h("p", {}, COPY.restorationAdded(state.restoration?.name ?? "")));
      kids.push(refusalBlock(refusal));
      return h("div", { class: "restoration" }, kids);
    }
    if (rf?.note) kids.push(h("p", { class: "verbatim" }, rf.note));
    else kids.push(h("p", { class: "hint" }, state.restoration ? COPY.restorationAdded(state.restoration.name) : COPY.restorationNone));
    if (ph === "preview") {
      const acts = [];
      if (state.restoration) acts.push(button(COPY.removeRestoration, removeRestoration, { class: "btn line small", "data-key": "restoration-remove" }));
      else acts.push(button(COPY.addRestoration, () => pick($("pick-restoration")), { class: "btn line small", "data-key": "restoration-add" }));
      kids.push(h("div", { class: "acts" }, acts));
    }
    return h("div", { class: "restoration" }, kids);
  }

  function itemList(key, items) {
    const total = items.reduce((n, i) => n + i.count, 0);
    const list = h("ul", { class: "items" }, items.map(i =>
      h("li", {}, h("span", { class: "item-name" }, i.name), h("span", { class: "item-count" }, i.count > 1 ? `×${i.count}` : ""))));
    if (items.length <= 6) return list;
    return details(key, COPY.itemSummary(items.length, total), list, wide());
  }

  function lossLedger(p, report) {
    if (!report.losses.length) return null;
    return h("div", { class: "losses" },
      h("h3", { class: "stay" }, COPY.staysHeading(p)),
      report.losses.map((loss, i) => h("div", { class: "loss" },
        h("p", { class: "verbatim" }, loss.what),
        h("p", { class: `marker ${loss.restorable ? "returns" : "lost"}` }, loss.restorable ? COPY.returns : COPY.staysLost),
        loss.items?.length ? itemList(`loss-${i}-${loss.kind}`, loss.items) : null)));
  }

  function keptLedger(report) {
    if (!report.kept.length) return null;
    return h("div", { class: "kept" },
      h("h3", {}, COPY.keptHeading),
      h("ul", { class: "plain" }, report.kept.map(k => h("li", { class: "verbatim" }, k.what))));
  }

  /* Engine notes describe the new copy itself (DS bonus areas, the Extras of a finished game),
     so they get their own block rather than sitting under "Kept from this save". */
  function notesLedger(report) {
    if (!report.notes.length) return null;
    return h("div", { class: "notes" },
      h("h3", {}, COPY.notesHeading),
      h("ul", { class: "plain" }, report.notes.map(n => h("li", { class: "verbatim" }, n.text))));
  }

  function destinationOptions(ph) {
    if (ph !== "preview") {
      const ng = state.result?.newGamePlus;
      return ng?.carried && ng.text ? h("p", { class: "verbatim" }, ng.text) : null;
    }
    const plan = state.plan;
    const s = state.files[src()].info.slots[state.files[src()].slot - 1];
    const offered = state.unlock || hasAction(plan?.newGamePlus, "enable_new_game_plus_unlock")
      || (s?.completionProven && !state.files[dst()].info.titleNewGamePlusUnlocked);
    const ngText = plan?.newGamePlus?.text && plan.newGamePlus.text !== "Not requested." ? plan.newGamePlus.text : null;
    const opts = [];
    if (offered) {
      opts.push(checkbox("opt-unlock", COPY.unlock, state.unlock, ngText, v => { state.unlock = v; }));
    }
    opts.push(checkbox("opt-keep", COPY.keepStory, state.keepStory, COPY.keepStoryHint, v => { state.keepStory = v; }));
    return h("div", { class: "options" }, h("h3", {}, COPY.optionsHeading), opts);
  }

  function checkbox(key, label, checked, hint, set) {
    const hintId = `${key}-hint`;
    return h("label", { class: "opt" },
      h("input", {
        type: "checkbox", checked, "data-key": key, "aria-describedby": hint ? hintId : null,
        onchange: event => { set(event.target.checked); clearResult(); refreshPlan(); },
      }),
      h("span", {}, h("b", {}, label), hint ? h("small", { id: hintId }, hint) : null));
  }

  function nextStep() {
    const load = state.result.output?.loadInstruction;
    return load ? h("div", { class: "next-step" }, h("h3", {}, COPY.nextHeading), h("p", { class: "verbatim strong" }, load)) : null;
  }

  function downloads() {
    const r = state.result;
    const s = src();
    const d = dst();
    return h("div", { class: "downloads" },
      h("h3", { id: "downloads-heading", tabindex: "-1" }, COPY.downloadsHeading),
      h("div", { class: "dl" },
        h("p", {}, h("b", { class: "filename" }, r.outputArtifact.filename), h("span", {}, COPY.newSave(d, kb(r.outputArtifact.bytes.length)))),
        button(COPY.downloadSave, () => download(r.outputArtifact), { "data-key": "dl-save" })),
      r.restorationArtifact ? h("div", { class: "dl" },
        h("p", {}, h("b", { class: "filename" }, r.restorationArtifact.filename), h("span", {}, COPY.restorationKind(kb(r.restorationArtifact.bytes.length)))),
        button(COPY.downloadRestoration, () => download(r.restorationArtifact, "application/json"), { "data-key": "dl-restoration" }),
        h("p", { class: "dl-note" }, COPY.restorationExplains(s, d)),
        h("p", { class: "dl-note" }, COPY.returnTrip(s, d))) : null,
      h("p", { class: "hint" }, COPY.originals));
  }

  function resultFooter() {
    const r = state.result;
    return h("div", { class: "result-foot" },
      details("full-summary", COPY.fullSummary, h("pre", { class: "summary verbatim" }, r.text), false),
      h("p", { class: "acts" },
        r.reportArtifact ? button(COPY.report, () => download(r.reportArtifact, "application/json"), { class: "btn link", "data-key": "dl-report" }) : null));
  }

  // ---------------------------------------------------------------- render: crossing and commit
  function renderCrossing(ph) {
    if (ph === "empty" || ph === "partial") return [h("p", { class: "drop-hint" }, COPY.dropHint)];
    if (ph === "ask") {
      return [h("div", { class: "ask-direction", role: "group", "aria-labelledby": "ask-direction" },
        h("h2", { id: "ask-direction" }, COPY.askDirection),
        h("p", { class: "hint" }, state.askReason === "ngplus" ? COPY.askDirectionNgPlus : COPY.askDirectionHint),
        PLATFORMS.map(p => button(COPY.askChoice[p], () => chooseDirection(p === "snes" ? "snes-to-ds" : "ds-to-snes", "chosen"), { class: "btn line", "data-key": `ask-${p}` })))];
    }
    const s = src();
    const d = dst();
    const kids = [h("h2", { class: "direction", id: "direction", tabindex: "-1", "data-key": "direction" }, ph === "done" ? COPY.continued(s, d) : COPY.continuing(s, d))];
    if (ph === "preview") {
      if (COPY.reason[state.directionReason]) kids.push(h("p", { class: "hint" }, COPY.reason[state.directionReason](s)));
      kids.push(button(COPY.reverse, () => chooseDirection(state.direction === "snes-to-ds" ? "ds-to-snes" : "snes-to-ds", "chosen"),
        { class: "btn line reverse", "data-key": "reverse", "aria-label": COPY.reverseName(s, d) }));
    }
    if (!state.files[s].slot) return kids;
    const refused = Boolean(activeRefusal());
    const line = ph === "done" ? COPY.wireDone(state.result.output?.loadSlot ?? state.files[d].slot)
      : refused ? COPY.wireBroken : COPY.wire(s, state.files[s].slot, d, state.files[d].slot);
    kids.push(h("p", { class: `route ${refused ? "broken" : ""}`, "data-arrow": state.direction === "snes-to-ds" ? "down" : "up" },
      h("span", { class: "route-line", "aria-hidden": "true" }), h("span", { class: "route-text" }, line)));
    return kids;
  }

  function renderCommit(ph) {
    if (ph !== "preview" && ph !== "done") return [];
    if (ph === "done") {
      return [
        h("h3", {}, COPY.movedHeading),
        h("ul", { class: "moves" }, state.result.moved.map(m => h("li", { class: "verbatim" }, m.what))),
        h("div", { class: "acts stack" },
          button(COPY.changeChoices, () => { clearResult(); refreshPlan(); }, { class: "btn line", "data-key": "change" }),
          button(COPY.startOver, startOver, { class: "btn line", "data-key": "start-over" })),
      ];
    }
    const plan = state.plan;
    // A refusal about the conversion as a whole (not a slot, file or question) takes Convert's place.
    const general = refusalHere(null, "crossing");
    if (general) return [refusalBlock(general)];
    if (activeRefusal()) return [h("p", { class: "hint" }, COPY.notReady)];
    if (state.engine.status === "failed") return [];
    if (!state.files[src()].slot) return [h("p", { class: "hint" }, COPY.chooseSourceFirst)];
    if (state.planBusy || !plan) return [h("p", { class: "checking", role: "status" }, COPY.checking)];
    return [
      h("h3", {}, COPY.movesHeading),
      h("ul", { class: "moves" }, plan.moved.map(m => h("li", { class: "verbatim" }, m.what))),
      warningBlock(looseWarnings(null)),
      button(state.converting ? COPY.converting : COPY.convert, convert, { class: "btn go", "data-key": "convert", disabled: state.converting, "aria-describedby": "makes" }),
      h("p", { class: "hint", id: "makes" }, COPY.makes(plan.output?.file ?? "")),
    ];
  }

  function renderPrep() {
    return COPY.prep.map(([title, text]) => h("p", {}, h("b", {}, title), text));
  }

  function startOver() {
    for (const p of PLATFORMS) { state.files[p] = null; state.fileError[p] = null; state.notice[p] = null; }
    Object.assign(state, {
      pairRefusal: null, direction: null, directionReason: null, askReason: null, snesVersion: null, dsVersion: null,
      keepStory: false, unlock: false, restoration: null, plan: null,
    });
    clearResult();
    openDetails.clear();
    render();
    document.querySelector('[data-key="pick-snes"]')?.focus();
  }

  // ---------------------------------------------------------------- the wire
  /* On wide screens the wire is an SVG curve from the continuing slot's inner edge to the
     replaced slot's inner edge, measured from the layout, passing through a gate of three rings
     at its midpoint. It is redrawn on resize, font load and every render. Stacked (phone)
     layouts use the short vertical route in the crossing, where the stylesheet draws the gate. */
  let wireFrame = 0;
  function scheduleWire() {
    cancelAnimationFrame(wireFrame);
    wireFrame = requestAnimationFrame(drawWire);
  }

  function drawWire() {
    const svg = $("wire");
    const label = $("wire-label");
    const ph = phase();
    svg.replaceChildren();
    label.hidden = true;
    if (!wide() || (ph !== "preview" && ph !== "done")) return;
    const s = src();
    const d = dst();
    const from = document.querySelector(`#side-${s} [data-slot="${state.files[s].slot}"]`);
    const toSlot = ph === "done" ? state.result.output?.loadSlot ?? state.files[d].slot : state.files[d].slot;
    const to = document.querySelector(`#side-${d} [data-slot="${toSlot}"]`);
    if (!from || !to) return;
    const box = $("bench").getBoundingClientRect();
    const a = from.getBoundingClientRect();
    const b = to.getBoundingClientRect();
    const rightward = s === "snes";
    const x1 = (rightward ? a.right : a.left) - box.left;
    const x2 = (rightward ? b.left : b.right) - box.left;
    const y1 = a.top + a.height / 2 - box.top;
    const y2 = b.top + b.height / 2 - box.top;
    const mid = (x1 + x2) / 2;
    const ns = "http://www.w3.org/2000/svg";
    const path = document.createElementNS(ns, "path");
    const head = rightward ? -12 : 12;
    const x2line = x2 + head;
    path.setAttribute("d", `M ${x1} ${y1} C ${mid} ${y1}, ${mid} ${y2}, ${x2line} ${y2}`);
    const refused = Boolean(activeRefusal());
    const pending = ph === "preview" && !state.plan && !refused;
    svg.setAttribute("class", `wire ${refused ? "broken" : ""} ${pending ? "pending" : ""}`);
    // The gate: three rings round the curve's midpoint, drawn over the wire so it passes
    // through them. The stylesheet closes it (dashed amber, no inner ring) when refused.
    const cy = (y1 + y2) / 2;
    [[22, 40], [15, 30], [8, 20]].forEach(([rx, ry], i) => {
      const ring = document.createElementNS(ns, "ellipse");
      ring.setAttribute("cx", mid);
      ring.setAttribute("cy", cy);
      ring.setAttribute("rx", rx);
      ring.setAttribute("ry", ry);
      ring.setAttribute("class", `gate gate-${i + 1}`);
      svg.append(ring);
    });
    if (refused) {
      // Leave a gap in the middle of the curve and mark it.
      const length = path.getTotalLength?.() ?? Math.abs(x2 - x1);
      path.setAttribute("stroke-dasharray", `${length * 0.38} ${length * 0.24} ${length}`);
      const cross = document.createElementNS(ns, "text");
      cross.setAttribute("x", mid);
      cross.setAttribute("y", cy + 12);
      cross.setAttribute("class", "cross");
      cross.textContent = "×";
      svg.append(cross);
    }
    svg.prepend(path);
    if (!refused) {
      const arrow = document.createElementNS(ns, "path");
      arrow.setAttribute("class", "head");
      arrow.setAttribute("d", `M ${x2} ${y2} L ${x2line} ${y2 - 8} L ${x2line} ${y2 + 8} Z`);
      svg.append(arrow);
    }
    label.textContent = $("crossing").querySelector(".route-text")?.textContent ?? "";
    // Between slots in one row the label hangs under the gate. Between rows it sits above the
    // upper end, as the curve and the gate fill the space below.
    const under = Math.abs(y1 - y2) < 2;
    label.className = `wire-label ${refused ? "broken" : ""} ${under ? "under" : ""}`;
    label.style.left = `${Math.round(mid)}px`;
    label.style.top = `${Math.round(under ? cy + 46 : Math.min(y1, y2) - 10)}px`;
    label.hidden = false;
  }

  // ---------------------------------------------------------------- wiring up
  function init() {
    const pickSave = $("pick-save");
    pickSave.addEventListener("change", () => {
      if (pickSave.files.length) readFiles(pickSave.files, pickSave.dataset.side || null);
    });
    const pickRestoration = $("pick-restoration");
    pickRestoration.addEventListener("change", async () => {
      const file = pickRestoration.files[0];
      if (!file) return;
      await setRestoration(file);
      clearResult();
      refreshPlan();
      $("restoration-heading")?.focus();
    });

    // Drop anywhere: each save goes to its own side; a .json file is taken as the restoration file.
    const veil = $("drop-veil");
    let depth = 0;
    const hasFiles = event => [...(event.dataTransfer?.types ?? [])].includes("Files");
    document.addEventListener("dragenter", event => {
      if (!hasFiles(event)) return;
      depth += 1;
      document.body.classList.add("dragging");
    });
    document.addEventListener("dragleave", () => {
      depth = Math.max(0, depth - 1);
      if (!depth) document.body.classList.remove("dragging");
    });
    document.addEventListener("dragover", event => {
      if (hasFiles(event)) event.preventDefault();
    });
    document.addEventListener("drop", event => {
      if (!hasFiles(event)) return;
      event.preventDefault();
      depth = 0;
      document.body.classList.remove("dragging");
      const side = event.target.closest?.(".side")?.id?.replace("side-", "") ?? null;
      readFiles(event.dataTransfer.files, state.files.snes && state.files.ds ? side : null);
    });
    veil.addEventListener("click", () => document.body.classList.remove("dragging"));

    new ResizeObserver(scheduleWire).observe($("bench"));
    document.fonts?.addEventListener?.("loadingdone", scheduleWire);
    document.fonts?.ready?.then(scheduleWire);
    matchMedia("(min-width: 52.01rem)").addEventListener("change", render);

    render();
    renderEngine();
    startEngine();
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
