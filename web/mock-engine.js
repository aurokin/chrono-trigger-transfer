// Fake converter for designing and reviewing the page without Pyodide.
// app.js selects it only with ?mock=1. It never reads save contents: the platform comes
// from the file extension and the scenario from words in the file name, so any small file
// (or the "sample files" buttons) can drive every state:
//
//   source name contains   "finished"   -> slot 1 has finished the game (New Game+ ready,
//                                          save count above the DS maximum)
//                          "refuse"     -> convert returns a refusal
//                          "early"      -> DS -> SNES with nothing lost (the restoration file
//                                          still keeps DS map progress)
//   SNES name contains     "sfc"        -> a Japanese Super Famicom save: kana names when read
//                                          as Japan; as USA the party reads as plausible Latin
//                                          letters but versionCheck flags the other names (with a
//                                          signal suggesting Japan), and convert refuses in either
//                                          box, as the real converter does
//                          "mangled"    -> slot 1's names can't be read in either SNES version
//                                          (no suggested version); convert refuses in either box
//   DS name contains       "jp"         -> a Japanese DS save with kana names; its slots' game language
//                                          is Japanese (dsLanguage), so only the Japanese DS fits
//                          "garbled"    -> slot 1's names can't be read as DS text (versionCheck);
//                                          as the save to continue from it converts with a warning
//                          "sanctum"    -> slot 1 was saved inside a DS-only area: inspect admits it
//                                          (as the real engine does) and convert refuses with the
//                                          DS-only-area instruction
//                          "badbag"     -> slot 1's bag is damaged: one admission problem per entry;
//                                          usable only with "Keep the destination's story"
//   other DS saves' slots are set to English (dsLanguage), so their version matters only for kana
//   any save name contains "empty"      -> every slot is empty
//                          "unreadable" -> inspect fails (not a Chrono Trigger save)
//   restoration file name  "other"      -> convert refuses (the file belongs to another save)
//
// Query options: mockdelay=<ms> sets the fake loading time (default 2600),
// mockfail=1 makes loading fail, mockv1=1 answers in the contract v1 shape (no
// keepStorySource, versionCheck or sidecarHolds, warnings as strings, DS names full-width).
// Versions: inspect takes snesVersion ("usa" | "japan") and role, which labels its version signals;
// convert takes an optional version on source and destination and returns versionSignals, version
// warnings carrying their signal's fields, and version refusals with the primary signal on top. Names follow the real converter's rules: a USA/Europe DS or a USA SNES
// keeps its own names in place of kana, a Japanese SNES keeps its own in place of Latin letters,
// and each kept name is a loss with the original in the restoration file.
(() => {
  const params = new URLSearchParams(window.location.search);
  const loadDelay = Number(params.get("mockdelay") ?? 2600);
  const failLoad = params.get("mockfail") === "1";
  const v1 = params.get("mockv1") === "1";

  const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

  const platformOf = (filename) => {
    const name = filename.toLowerCase();
    if (name.endsWith(".srm")) return { platform: "snes", wrapper: "raw" };
    if (name.endsWith(".dsv")) return { platform: "ds", wrapper: "dsv" };
    if (name.endsWith(".sav")) return { platform: "ds", wrapper: "raw" };
    return null;
  };

  const READ_BOTH = ["usa", "japan"];
  const check = (overrides) => ({
    ok: true, problems: [], detail: null, signals: [],
    suggestedVersion: null, readableVersions: [], dsLanguage: null, dsVersionRequiredForKana: false,
    ...overrides,
  });

  const saved = (overrides) => ({
    state: "saved",
    party: ["Crono", "Marle", "Lucca"],
    leaderLevel: 1,
    playtime: "0:00",
    saveCount: 1,
    gold: 200,
    counter: "0x00",
    chapter: null,
    location: "save point",
    newGamePlus: false,
    finishedGame: false,
    completionProven: false,
    campaignSource: { ok: true, problems: [] },
    keepStorySource: { ok: true, problems: [] },
    versionCheck: check({ readableVersions: READ_BOTH }),
    ...overrides,
  });

  const blank = (state) => ({
    state,
    party: [],
    leaderLevel: 0,
    playtime: "0:00",
    saveCount: 0,
    gold: 0,
    counter: "0x00",
    chapter: null,
    location: "world",
    newGamePlus: false,
    finishedGame: false,
    campaignSource: {
      ok: false,
      problems: [state === "empty" ? "This slot is empty." : "No usable save in this slot (never saved, or unreadable)."],
    },
    versionCheck: { ok: null, problems: [], detail: null, signals: [] },
  });

  // Mock names for a Japanese save, as each SNES version reads them. Like the real independent
  // Japanese save, the USA reading of the party looks like Latin letters ("N!a" is いロノ); only the
  // engine's check of all eight names shows they don't fit. Slot 2 also has a byte USA can't read.
  const SFC_NAMES = {
    japan: [["いロノ", "マール", "ルッカ"], ["ロボ", "カエル", "エイラ"]],
    usa: [["N!a", "cE6", "jOM"], ["!<0x48>", "zO6", "OM2"]],
  };
  // A name clue as the engine reports it; inspect and convert add the role and the slot.
  const nameSignal = (platform, chosenVersion, suggestedVersion) =>
    ({ kind: "version", platform, chosenVersion, suggestedVersion, reason: "name_encoding" });

  // readableVersions and suggestedVersion don't depend on the version the save is read in.
  const SFC_CHECK = {
    japan: () => check({ readableVersions: ["japan"], suggestedVersion: "japan" }),
    usa: (names) => check({
      ok: false,
      problems: ["Some names cannot be read as the USA SNES version. If this save is from the Japanese Super Famicom, choose Japan."],
      detail: `Version check: SNES names contain bytes outside the USA name table (${names}). Save region is unconfirmed. (mock)`,
      signals: [nameSignal("snes", "usa", "japan")],
      readableVersions: ["japan"],
      suggestedVersion: "japan",
    }),
  };

  // Names neither SNES version can read (a damaged or unsupported save): no version is suggested.
  const mangledCheck = (snesVersion) => check({
    ok: false,
    problems: [snesVersion === "usa"
      ? "Some names cannot be read as the USA SNES version. If this save is from the Japanese Super Famicom, choose Japan."
      : "Some names cannot be read as the Japanese Super Famicom version. If this save is from the USA SNES version, choose USA."],
    detail: `Version check: SNES names contain bytes outside the ${snesVersion.toUpperCase()} name table (Crono, Lucca, Epoch). Save region is unconfirmed. (mock)`,
    signals: [nameSignal("snes", snesVersion, null)],
    readableVersions: [],
  });

  const sfcSlots = (snesVersion) => [
    saved({
      party: SFC_NAMES[snesVersion][0],
      versionCheck: SFC_CHECK[snesVersion]("Marle, Lucca, Robo, Frog, Magus, Epoch"),
      leaderLevel: 12,
      playtime: "4:31",
      saveCount: 14,
      gold: 2310,
      counter: "0x3C",
      chapter: "The Cathedral",
      location: "save point",
    }),
    saved({
      party: SFC_NAMES[snesVersion][1],
      versionCheck: SFC_CHECK[snesVersion]("Crono, Marle, Lucca, Robo, Frog, Ayla, Magus, Epoch"),
      leaderLevel: 33,
      playtime: "16:20",
      saveCount: 51,
      gold: 30100,
      counter: "0x9A",
      chapter: "Magus's Castle",
      location: "world",
    }),
    blank("empty"),
  ];

  const mangledSlots = (snesVersion) => [
    saved({
      party: ["Cr<0xEF>no", "Marle", "Lu<0xF3>ca"],
      versionCheck: mangledCheck(snesVersion),
      leaderLevel: 9,
      playtime: "3:12",
      saveCount: 11,
      gold: 1720,
      counter: "0x30",
      chapter: "The Courtroom",
      location: "save point",
    }),
    blank("empty"),
    blank("empty"),
  ];

  const snesSlots = (name) => [
    name.includes("finished")
      ? saved({
          party: ["Crono", "Ayla", "Magus"],
          leaderLevel: 71,
          playtime: "41:07",
          saveCount: 132,
          gold: 912400,
          counter: "0xD6",
          chapter: "The Day of Lavos",
          location: "world",
          newGamePlus: true,
          finishedGame: true,
          completionProven: true,
        })
      : saved({
          party: ["Crono", "Frog", "Robo"],
          leaderLevel: 38,
          playtime: "18:42",
          saveCount: 64,
          gold: 45130,
          counter: "0xA4",
          chapter: "The Blackbird",
          location: "save point",
        }),
    saved({
      party: ["Lucca", "Marle", "Ayla"],
      leaderLevel: 27,
      playtime: "11:05",
      saveCount: 39,
      gold: 18800,
      counter: "0x8C",
      chapter: "Medina Village",
      location: "field",
      campaignSource: {
        ok: false,
        problems: ["Not saved on the world map or at a save point."],
      },
      // Mock only: shows a slot that becomes usable with "Keep the destination's story".
      keepStorySource: { ok: true, problems: [] },
    }),
    blank("empty"),
  ];

  // DS saves store Latin names full-width; v2 engines normalize them for display.
  const dsName = (name) => (v1 ? [...name].map((ch) => String.fromCodePoint(ch.codePointAt(0) + 0xfee0)).join("") : name);

  // The DS slot's game language: Japanese exists only on the Japanese DS, which answers the version.
  const dsCheck = (name, overrides = {}) => {
    const japanese = name.includes("jp");
    return check({ dsLanguage: japanese ? "japanese" : "english", dsVersionRequiredForKana: !japanese, ...overrides });
  };

  const GARBLED_DS = (name) => dsCheck(name, {
    ok: false,
    problems: ["Some names cannot be read as supported DS text. Check that this is an in-game save from a supported DS version."],
    detail: "Version check: DS names contain invalid Shift_JIS bytes (Lucca, Epoch). Save region is unconfirmed. (mock)",
    signals: [nameSignal("ds", null, null)],
  });

  // A damaged bag: the engine reports one problem per bad entry, each with technical detail.
  const BAD_BAG = Array.from({ length: 12 }, (_, i) =>
    `This save's bag has an item with a missing item number or a quantity outside 1-99 (ds-raw inventory weapon[${i + 4}] ID 0x${(i + 1).toString(16)}: requires a nonzero ID and count 1..99)`);

  const dsSlots = (name) => [
    saved({
      party: name.includes("jp") ? ["クロノ", "マール"] : ["Crono", "Marle"].map(dsName),
      versionCheck: name.includes("garbled") ? GARBLED_DS(name) : dsCheck(name),
      ...(name.includes("badbag") ? { campaignSource: { ok: false, problems: BAD_BAG } } : {}),
      ...(name.includes("late") || name.includes("sanctum")
        ? { leaderLevel: 64, playtime: "52:10", saveCount: 99, gold: 640200, counter: "0xD5", chapter: "The Lost Sanctum", location: "save point", newGamePlus: true, finishedGame: true, completionProven: true }
        : { leaderLevel: 6, playtime: "1:58", saveCount: 7, gold: 1480, counter: "0x1E", chapter: "Guardia Forest", location: "world" }),
    }),
    blank("empty"),
    blank("invalid"),
  ];

  const MockSaveEngine = {
    // Not a release number: the page shows the version from the build manifest (assets/site-version.js).
    version: "mock",

    async load(onProgress) {
      const steps = [
        ["runtime", 0.15],
        ["runtime", 0.45],
        ["runtime", 0.8],
        ["package", 0.92],
      ];
      for (const [stage, fraction] of steps) {
        onProgress?.({ stage, fraction });
        await wait(loadDelay / (steps.length + 1));
      }
      if (failLoad) throw new Error("Mock: the Python runtime could not be downloaded (simulated network error).");
      onProgress?.({ stage: "ready", fraction: 1 });
    },

    async inspect({ bytes, filename, snesVersion = "usa", role = "source" }) {
      await wait(250);
      const kind = platformOf(filename);
      const name = filename.toLowerCase();
      if (!kind || name.includes("unreadable")) {
        return {
          ok: false,
          error: `This file is ${bytes.length.toLocaleString("en-US")} bytes and is not a Chrono Trigger save from either version.`,
        };
      }
      const slots = name.includes("empty")
        ? [blank("empty"), blank("empty"), blank("empty")]
        : kind.platform === "snes"
          ? name.includes("sfc") ? sfcSlots(snesVersion) : name.includes("mangled") ? mangledSlots(snesVersion) : snesSlots(name)
          : dsSlots(name);
      return {
        ok: true,
        ...kind,
        titleNewGamePlusUnlocked: name.includes("finished") || name.includes("late") || name.includes("sanctum"),
        slots: slots.map((slot, i) => {
          const { keepStorySource, versionCheck, completionProven, ...v1Slot } = slot;
          if (v1) return { index: i + 1, ...v1Slot };
          const signals = versionCheck.signals.map((signal) => ({ ...signal, role, slot: i + 1 }));
          return { index: i + 1, ...slot, versionCheck: { ...versionCheck, signals } };
        }),
      };
    },

    async convert({ source, destination, sidecar, keepDestinationStory, unlockNewGamePlus }) {
      await wait(900);
      const from = platformOf(source.filename);
      const to = platformOf(destination.filename);
      // The selected files' version clues, source first, as the real engine lists them.
      const clues = [[source, from, "source"], [destination, to, "destination"]].flatMap(([file, kind, role]) => fileClues(file, kind, role));
      const versionSignals = clues.map(({ signal }) => signal);
      const refusal = (fields) => (v1 ? fields : { ...fields, versionSignals });
      if (source.filename.toLowerCase().includes("refuse")) {
        return refusal({
          ok: false,
          error:
            "This save can't be continued on the other version yet: its story has reached a point the converter has not been validated for. To move your party and items without the story, turn on “Keep the destination’s story”.",
          detail:
            "ConversionRefused: campaign profile chrono_trigger.ds.campaign does not admit source counter 0xD7 (limit 0xD6).\n  source: slot 1, counter 0xD7, location field\n  fallback: --target-profile chrono_trigger.ds.default",
        });
      }
      if (sidecar?.filename.toLowerCase().includes("other")) {
        return refusal({
          ok: false,
          error:
            "The restoration file could not be used: it was made for a different or later playthrough of this slot (lineage play time 23:10 is ahead of the source, 18:42).",
          detail: "SidecarError: --sidecar-in does not bind: lineage play time 23:10 is ahead of the source (18:42).",
        });
      }
      // Unreadable SNES names stop the conversion: a source's can't be carried, and writing into a
      // destination read in the wrong version would garble its names in the game.
      const stop = clues.find(({ signal }) => signal.reason === "name_encoding" && signal.platform === "snes");
      if (stop) {
        const { signal } = stop;
        return refusal({
          ok: false,
          // Engines before the version checks gave only a generic message.
          error: v1
            ? "The conversion could not be completed. Check the selected slots and use a supported in-game save; see the details for the reason."
            : VERSION_REFUSALS[signal.suggestedVersion ?? "none"],
          detail: `warning: ${stop.detail}\nerror: cannot apply conversion plan with error-level issues: ${
            signal.role === "source"
              ? "canonical.progress.story_state: History transport requires complete character, equipment, name, tech, gold and save-count writes (mock)"
              : `canonical.names: The destination names cannot be read as SNES version ${signal.chosenVersion}. Converting with the wrong version can garble names in the game. (mock)`
          }`,
          ...(v1 ? {} : signal),
        });
      }
      const srcName = source.filename.toLowerCase();
      if (srcName.includes("sanctum")) {
        return refusal({
          ok: false,
          // The real engine (1.1.x) maps this to its save-point sentence; the mock shows the instruction
          // the converter itself gives, which the page is designed for.
          error: "This save was made inside a DS-only area (Arena of the Ages, Lost Sanctum or Dimensional Vortex). Leave the area, save on the world map or at another save point, and convert that save.",
          detail: "error: This save was made inside a DS-only area (Arena of the Ages, Lost Sanctum or Dimensional Vortex). Leave the area, save on the world map or at another save point, and convert that save. (mock)",
        });
      }
      const snesFile = from.platform === "snes" ? source : destination;
      const sfc = snesFile === source && srcName.includes("sfc");
      const direction = `${from.platform}-to-${to.platform}`;
      const stem = destination.filename.replace(/\.[^.]+$/, "");
      const ext = destination.filename.slice(destination.filename.lastIndexOf("."));
      const outputName = `${stem}-continued${ext}`;
      const toSnes = to.platform === "snes";
      const finished = srcName.includes("finished") || srcName.includes("late");
      const early = srcName.includes("early");
      const restored = Boolean(sidecar);

      // Kana names reach a DS slot only on the Japanese DS; with a slot not set to Japanese the real
      // engine needs the version to be chosen and refuses without it.
      const kanaSource = sfc || (from.platform === "ds" && srcName.includes("jp"));
      const japaneseSlot = destination.filename.toLowerCase().includes("jp");
      if (!toSnes && kanaSource && !japaneseSlot && !destination.version) {
        return refusal({
          ok: false,
          error: "The conversion could not be completed. Check the selected slots and use a supported in-game save; see the details for the reason.",
          detail: "error: These names use kana. Choose --ds-version japan for Japanese DS, or --ds-version usa (also Europe) to keep the destination names. (mock)",
        });
      }

      // The real report's groups, in its order; names drop out when they were kept from the destination,
      // and the engine appends "story" for a campaign conversion.
      let transferred = ["names", "resources", "party", "characters", "inventory", "progress", "options", "techs"];
      if (keepDestinationStory) transferred = transferred.filter((key) => key !== "party" && key !== "techs");
      if (restored && !toSnes) transferred.push("ds_history");
      if (!keepDestinationStory) transferred.push("story");

      const named = (reason) => (name, id) => ({ what: reason[0], detail: `${name} (0x${id}): ${reason[1]}` });
      const gear = named(["Some equipment cannot be used on the destination platform.", "DS-only gear unequipped on SNES; kept in the restoration sidecar"]);
      const bagItem = named(["DS-only items cannot be used on SNES; keep the restoration file.", "DS-only item has no SNES equivalent; kept in the restoration sidecar"]);
      const history = (detail) => ({ what: "DS-only records and progress stay behind on SNES; the restoration file brings them back on the return to DS.", detail });

      let losses = [];
      let sidecarHolds = [];
      let warnings = [];
      if (toSnes && early) {
        sidecarHolds = ["DS map exploration", "DS bestiary"];
        losses = [history("DS records: explored maps, bestiary unavailable on SNES; keep the restoration file for the return to DS")];
      } else if (toSnes) {
        losses = [
          gear("Master's Crown", "201B"), gear("Dreamseeker", "0060"), gear("Master's Crown", "201B"),
          ...[["Venus Bow", "0061"], ["Dreamreaper", "0064"], ["Apocalypse Arm", "0063"], ["Spellslinger", "0062"], ["Dragon Arm", "005E"],
            ["Judgment Scythe", "005F"], ["Turboshot", "005C"], ["Stardust Bow", "005B"], ["Dinoblade", "005D"], ["Icewyrm", "005A"],
            ["Elemental Aegis", "1026"], ["Regal Gown", "1025"]].map(([name, id]) => bagItem(name, id)),
          history("DS records: explored maps, area list, music list, bestiary, Extras unlocks unavailable on SNES; keep the restoration file for the return to DS"),
          history("Arena: monster present unavailable on SNES; keep the restoration file for the return to DS"),
          history("Lost Sanctum / Dimensional Vortex progress unavailable on SNES; keep the restoration file for the return to DS"),
        ];
        sidecarHolds = [
          "DS-only items: 12 entries", "DS-only gear unequipped for the SNES: Crono's helmet", "DS-only gear unequipped for the SNES: Crono's weapon",
          "DS-only gear unequipped for the SNES: Marle's helmet", "DS map exploration", "DS visited areas", "DS music history", "DS bestiary",
          "DS Extras unlocks", "DS Arena monster and progress", "DS bonus-dungeon progress",
        ];
        warnings = [{
          text: "Frog's technique data is unusual in this save; it is carried as it is.",
          detail: "canonical.characters.frog.techs: Frog's technique data is unusual in this save; it is carried as it is (mock)",
        }];
      } else {
        warnings = [{
          text: "This save point has no recorded way out to the world map on DS; the DS keeps the destination's map position copies",
          detail: "campaign: no recorded world entrance for field map 0x0F1 (mock); DS world-position copies preserved from the template",
        }];
        sidecarHolds = ["SNES bag order"];
        if (finished) {
          losses = [{ what: "The save count was limited to the destination game's maximum.", detail: "DS save count stops at 99 and clamps larger SNES values" }];
          sidecarHolds = ["The save count above the destination's maximum", "SNES bag order"];
        }
      }
      if (keepDestinationStory) {
        losses = [
          { what: "The destination's party was kept with its story.", detail: "active party membership differs or contains duplicates; preserve target because reserve roster and joined flags are not owned" },
          ...Array.from({ length: 5 }, () => ({ what: "A value was adjusted to fit the destination game; see the report for details.", detail: "Tech state retained because magic access differs from the target's story" })),
          ...losses,
        ];
      }

      // Names: kana reach only a Japanese destination; a Japanese SNES has no Latin letters.
      const nameFits = to.platform === "ds"
        ? !kanaSource || japaneseSlot || destination.version === "japan"
        : kanaSource ? destination.version === "japan" : destination.version !== "japan";
      if (!nameFits) {
        const why = kanaSource
          ? `name cannot be represented in ${to.platform === "ds" ? "DS" : "SNES"}: Japanese SFC name retained for an exact return; ${to.platform === "ds" ? "DS " : ""}destination is not Japan; preserving target name (mock)`
          : "SNES names allow at most five supported glyphs; unsupported SNES name character: 'C'; keeping destination name; original DS name stored in the restoration file (mock)";
        losses = [...losses, ...Array.from({ length: 8 }, () => ({ what: "Names that cannot be represented were kept from the destination.", detail: why }))];
        sidecarHolds = [...sidecarHolds, "Original names before text conversion"];
        transferred = transferred.filter((key) => key !== "names");
      }
      // The clues that didn't stop the conversion (DS names, an assumed USA reading) are warnings.
      warnings = [...warnings, ...clues.map(({ text, detail, signal }) => ({ text, detail, ...signal }))];

      let sidecarUsed = { status: "none", reason: "No restoration file was supplied." };
      if (sidecar) sidecarUsed = { status: "applied", reason: "The restoration file matched this return trip." };

      const newGamePlus = {
        requested: unlockNewGamePlus,
        applied: unlockNewGamePlus && finished,
        reason: !unlockNewGamePlus
          ? "Not requested."
          : finished
            ? "The game was finished, so this file's title screen now offers New Game +."
            : "the source shows no completed game; converted without the unlock",
      };
      // A finished playthrough going to a file whose title screen doesn't offer New Game+ yet.
      const destinationLocked = !destination.filename.toLowerCase().includes("finished");
      const newGamePlusNotCarried = !unlockNewGamePlus && finished && destinationLocked
        ? "New Game+ title unlock was not carried. Add --unlock-new-game-plus to carry the completed game's unlock."
        : null;

      const report = JSON.stringify({ mock: true, direction, keepDestinationStory, transferred, losses }, null, 2);
      const sidecarBytes = toSnes || sidecarHolds.length ? new TextEncoder().encode(JSON.stringify({ mock: true, schema_version: 2 })) : null;
      const summary = v1
        ? { transferred: transferred.filter((key) => key !== "options"), losses, warnings: warnings.map(() => "The converter recorded a caution; review the downloaded report."), newGamePlus, sidecarUsed }
        : {
            keptNames: !nameFits,
            keptDestinationStory: Boolean(keepDestinationStory),
            restorationNote: sidecar ? null : "No restoration file was used.",
            transferred, losses, warnings, sidecarHolds, newGamePlus, sidecarUsed, newGamePlusNotCarried,
          };

      return {
        ok: true,
        direction,
        output: { bytes: destination.bytes.slice(), filename: outputName },
        sidecar: sidecarBytes ? { bytes: sidecarBytes, filename: `${outputName}.saveconv.sidecar.json` } : null,
        report: { bytes: new TextEncoder().encode(report), filename: `${outputName}.report.json` },
        summary,
        ...(v1 ? {} : { versionSignals }),
      };
    },
  };

  const VERSION_REFUSALS = {
    japan: "The names in this save look like they are from the Japanese Super Famicom version. Choose 'Japan · Super Famicom' for this file and try again.",
    usa: "The names in this save do not fit the Japanese Super Famicom version. Choose 'USA · SNES' for this file and try again.",
    none: "The names in this save could not be read in the selected version. Check its version and save again in a supported game.",
  };
  const NAME_WARNING =
    "A selected save has names outside the validated text formats. USA/Japan SNES and USA/Europe/Japan DS are validated; its region is unconfirmed.";

  // Version clues for one selected file, each with the warning text and detail the engine pairs
  // with it. Only slot 1 of the mock's scenario saves has names that don't fit.
  function fileClues(file, kind, role) {
    const name = file.filename.toLowerCase();
    const at = { role, slot: file.slot };
    const clues = [];
    if (kind.platform === "snes") {
      const version = file.version ?? "usa";
      const check = file.slot !== 1 ? null
        : name.includes("sfc") ? SFC_CHECK[version]("Marle, Lucca, Robo, Frog, Magus, Epoch")
        : name.includes("mangled") ? mangledCheck(version) : null;
      for (const signal of check?.signals ?? []) {
        clues.push({ text: NAME_WARNING, detail: check.detail.replace("Version check:", `Version check: ${role} slot ${file.slot}:`), signal: { ...signal, ...at } });
      }
      if (!file.version) {
        clues.push({
          text: "Choose the SNES game's version. USA is assumed until you choose.",
          detail: `Version check: ${role} slot ${file.slot}: SNES name encoding defaults to USA; region cannot be detected reliably. (mock)`,
          signal: { kind: "version", platform: "snes", chosenVersion: "usa", suggestedVersion: null, reason: "assumed_version", ...at },
        });
      }
    } else if (name.includes("garbled") && file.slot === 1) {
      const signal = { ...nameSignal("ds", file.version ?? null, null), ...at };
      clues.push({ text: NAME_WARNING, detail: GARBLED_DS.detail.replace("Version check:", `Version check: ${role} slot 1:`), signal });
    }
    return clues;
  }

  window.MockSaveEngine = MockSaveEngine;
})();
