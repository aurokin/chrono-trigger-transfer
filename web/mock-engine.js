// Fake converter for designing and reviewing the page without Pyodide.
// app.js selects it only with ?mock=1. It never reads save contents: the platform comes
// from the file extension and the scenario from words in the file name, so any small file
// (or the "sample files" buttons) can drive every state:
//
//   source name contains   "finished"   -> slot 1 has finished the game (New Game+ ready)
//                          "refuse"     -> convert returns a refusal
//   any save name contains "empty"      -> every slot is empty
//                          "unreadable" -> inspect fails (not a Chrono Trigger save)
//   restoration file name  "other"      -> the file is ignored (belongs to another save)
//
// Query options: mockdelay=<ms> sets the fake loading time (default 2600),
// mockfail=1 makes loading fail.
(() => {
  const params = new URLSearchParams(window.location.search);
  const loadDelay = Number(params.get("mockdelay") ?? 2600);
  const failLoad = params.get("mockfail") === "1";

  const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

  const platformOf = (filename) => {
    const name = filename.toLowerCase();
    if (name.endsWith(".srm")) return { platform: "snes", wrapper: "raw" };
    if (name.endsWith(".dsv")) return { platform: "ds", wrapper: "dsv" };
    if (name.endsWith(".sav")) return { platform: "ds", wrapper: "raw" };
    return null;
  };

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
    campaignSource: { ok: true, problems: [] },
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
      problems: [state === "empty" ? "This slot is empty." : "This slot's data does not pass the game's checksum."],
    },
  });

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
    }),
    blank("empty"),
  ];

  const dsSlots = () => [
    saved({
      party: ["Crono", "Marle"],
      leaderLevel: 6,
      playtime: "1:58",
      saveCount: 7,
      gold: 1480,
      counter: "0x1E",
      chapter: "Guardia Forest",
      location: "world",
    }),
    blank("empty"),
    blank("invalid"),
  ];

  const MockSaveEngine = {
    version: "1.0.0",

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

    async inspect({ bytes, filename }) {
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
          ? snesSlots(name)
          : dsSlots();
      return {
        ok: true,
        ...kind,
        titleNewGamePlusUnlocked: kind.platform === "snes" && name.includes("finished"),
        slots: slots.map((slot, i) => ({ index: i + 1, ...slot })),
      };
    },

    async convert({ source, destination, sidecar, keepDestinationStory, unlockNewGamePlus }) {
      await wait(900);
      const from = platformOf(source.filename);
      const to = platformOf(destination.filename);
      if (source.filename.toLowerCase().includes("refuse")) {
        return {
          ok: false,
          error:
            "This save can't be continued on the other version yet: its story has reached a point the converter has not been validated for. To move your party and items without the story, turn on “Keep the destination’s story”.",
          detail:
            "ConversionRefused: campaign profile chrono_trigger.ds.campaign does not admit source counter 0xD7 (limit 0xD6).\n  source: slot 1, counter 0xD7, location field\n  fallback: --target-profile chrono_trigger.ds.default",
        };
      }
      const direction = `${from.platform}-to-${to.platform}`;
      const stem = destination.filename.replace(/\.[^.]+$/, "");
      const ext = destination.filename.slice(destination.filename.lastIndexOf("."));
      const outputName = `${stem}-continued${ext}`;
      const toSnes = to.platform === "snes";

      const transferred = keepDestinationStory
        ? ["characters", "techniques", "equipment", "inventory", "gold", "play time"]
        : ["story", "location", "party", "characters", "techniques", "equipment", "inventory", "key items", "gold", "play time"];
      const losses = toSnes
        ? [
            { what: "3 DS-only items left out of the bag", detail: "Kept in the restoration file; they return to the bag on a trip back to DS." },
            { what: "DS-only gear taken off Lucca", detail: "Her stats were recalculated for the gear she still wears. The gear is kept in the restoration file." },
            { what: "DS bestiary and map progress", detail: "SNES has no place for it. Kept in the restoration file." },
          ]
        : [];
      const warnings = toSnes ? [] : ["Your SNES save count (132) is above the DS maximum of 99; it shows as 99 on DS."];

      let sidecarUsed = { status: "none", reason: "No restoration file was added." };
      if (sidecar) {
        sidecarUsed = sidecar.filename.toLowerCase().includes("other")
          ? { status: "ignored", reason: "This restoration file belongs to a different save (its play time is ahead of this one), so it was not used." }
          : { status: "applied", reason: "Restored 4 DS-only items and Lucca's gear from your earlier trip." };
      }

      const finished = source.filename.toLowerCase().includes("finished");
      const newGamePlus = {
        requested: unlockNewGamePlus,
        applied: unlockNewGamePlus && finished,
        reason: !unlockNewGamePlus
          ? "Not requested."
          : finished
            ? "“New Game +” now appears on this file's title screen."
            : "Not unlocked: the chosen slot has not finished the game.",
      };

      const report = JSON.stringify({ mock: true, direction, keepDestinationStory, transferred, losses }, null, 2);
      const sidecarBytes = toSnes ? new TextEncoder().encode(JSON.stringify({ mock: true, schema_version: 2 })) : null;

      return {
        ok: true,
        direction,
        output: { bytes: destination.bytes.slice(), filename: outputName },
        sidecar: sidecarBytes ? { bytes: sidecarBytes, filename: `${outputName}.saveconv.sidecar.json` } : null,
        report: { bytes: new TextEncoder().encode(report), filename: `${outputName}.report.json` },
        summary: { transferred, losses, warnings, newGamePlus, sidecarUsed },
      };
    },
  };

  window.MockSaveEngine = MockSaveEngine;
})();
