/* The browser adapter owns runtime loading and byte transport, never conversion rules. */
(() => {
  "use strict";
  const inWorker = typeof document === "undefined";
  const baseURL = new URL(".", inWorker ? self.location.href : document.currentScript.src);

  if (!inWorker) {
    let worker;
    let loading;
    let nextId = 0;
    let version = "1.1.0";
    let progress = { stage: "runtime", fraction: 0 };
    const listeners = new Set();
    const pending = new Map();

    function startWorker() {
      const instance = new Worker(new URL("engine.js", baseURL), { type: "module" });
      worker = instance;
      instance.onmessage = ({ data }) => {
        if (data.progress) {
          progress = data.progress;
          for (const listener of listeners) listener(progress);
          return;
        }
        const request = pending.get(data.id);
        if (!request) return;
        pending.delete(data.id);
        if (data.error) request.reject(new Error(data.error));
        else request.resolve(data.result);
      };
      instance.onerror = event => {
        event.preventDefault();
        if (worker !== instance) return;
        instance.terminate();
        worker = undefined;
        loading = undefined;
        for (const request of pending.values()) {
          request.reject(new Error("The converter stopped unexpectedly. Please retry."));
        }
        pending.clear();
      };
    }

    function request(method, payload) {
      if (!worker) startWorker();
      const id = ++nextId;
      return new Promise((resolve, reject) => {
        pending.set(id, { resolve, reject });
        // Clone input buffers: the page still owns its original uploaded bytes.
        try {
          worker.postMessage({ id, method, payload });
        } catch (error) {
          pending.delete(id);
          reject(error);
        }
      });
    }

    async function load(onProgress) {
      if (onProgress) {
        listeners.add(onProgress);
        onProgress(progress);
      }
      try {
        if (!loading) {
          loading = request("load").then(result => { version = result.version; return result; }).catch(error => {
            worker?.terminate();
            worker = undefined;
            loading = undefined;
            progress = { stage: "runtime", fraction: 0 };
            throw error;
          });
        }
        return await loading;
      } finally {
        if (onProgress) listeners.delete(onProgress);
      }
    }

    async function invoke(method, payload) {
      await load();
      return request(method, payload);
    }

    window.SaveEngine = Object.freeze({
      get version() { return version; },
      load,
      inspect: (bytes, filename, options = {}) => invoke("inspect", { bytes, filename, ...options }),
      convert: async (sourceBytes, destinationBytes, options = {}) => {
        const source = { bytes: sourceBytes, filename: options.sourceFilename || "source.sav", slot: options.sourceSlot ?? 1 };
        const destination = { bytes: destinationBytes, filename: options.destinationFilename || "destination.sav", slot: options.destinationSlot ?? 1 };
        // Python assigns version choices to the SNES file and the DS destination.
        const result = await invoke("convert", {
          source, destination,
          snesVersion: options.snesVersion,
          dsVersion: options.dsVersion,
          sidecar: options.restorationFile,
          keepDestinationStory: options.keepDestinationStory ?? false,
          unlockNewGamePlus: options.unlockNewGamePlus ?? false,
          preview: options.preview ?? false,
        });
        const publicResult = Object.fromEntries([
          "tool", "status", "direction", "source", "destination", "output", "moved", "kept",
          "losses", "warnings", "notes", "restorationFile", "newGamePlus", "refusal", "text",
          "technical", "versionSignals",
        ].filter(key => key in result).map(key => [key, result[key]]));
        return { ...publicResult, outputArtifact: result.outputArtifact ?? null,
          restorationArtifact: result.sidecar ?? null, reportArtifact: result.report ?? null };
      },
    });
    return;
  }
  const runtimeURL = "https://cdn.jsdelivr.net/pyodide/v314.0.7/full/";
  const runtimeIntegrity = "sha384-hYKrcQ7FiKU7f1c92md9N2eh7BoBVX4CPkNDfQyyVclsjZevvDOBUkajGcYk1EF8";
  let loading;
  let runtime;
  let inspectPython;
  let convertPython;
  let version = "1.1.0";
  let progress = { stage: "runtime", fraction: 0 };
  const listeners = new Set();

  function emit(stage, fraction) {
    progress = { stage, fraction };
    for (const listener of listeners) listener(progress);
  }

  async function initialize() {
    emit("runtime", 0);
    const loaderResponse = await fetch(new URL("pyodide.js", runtimeURL), {
      integrity: runtimeIntegrity,
      mode: "cors",
      credentials: "omit",
    });
    if (!loaderResponse.ok) throw new Error("Python could not be loaded. Check your connection and retry.");
    // Execute precisely the integrity-checked bytes, rather than fetching the script twice.
    const loaderURL = URL.createObjectURL(new Blob([await loaderResponse.arrayBuffer()], {
      type: "text/javascript",
    }));
    try {
      await import(loaderURL);
    } finally {
      URL.revokeObjectURL(loaderURL);
    }
    runtime = await self.loadPyodide({ indexURL: runtimeURL });
    emit("runtime", 1);
    emit("package", 0);
    const response = await fetch(new URL("manifest.json", baseURL));
    if (!response.ok) throw new Error("The converter manifest could not be loaded.");
    const manifest = await response.json();
    if (!/^saveconv-[\w.]+-py3-none-any\.whl$/.test(manifest.wheel) ||
        !/^[a-f0-9]{64}$/.test(manifest.sha256) || typeof manifest.version !== "string") {
      throw new Error("The converter manifest is invalid.");
    }
    const wheelResponse = await fetch(new URL(manifest.wheel, baseURL));
    if (!wheelResponse.ok) throw new Error("The converter package could not be loaded.");
    const wheel = new Uint8Array(await wheelResponse.arrayBuffer());
    const digest = await crypto.subtle.digest("SHA-256", wheel);
    const actual = Array.from(new Uint8Array(digest), b => b.toString(16).padStart(2, "0")).join("");
    if (actual !== manifest.sha256) throw new Error("The converter package failed its integrity check.");
    await runtime.loadPackage("micropip");
    // Install exactly the verified, same-origin wheel. deps=False prevents PyPI access.
    const wheelPath = `/tmp/${manifest.wheel}`;
    runtime.FS.writeFile(wheelPath, wheel);
    try {
      await runtime.runPythonAsync(`
import micropip
await micropip.install("emfs:${wheelPath}", deps=False)
from importlib.metadata import version
from saveconv.web import inspect, browser_convert
`);
    } finally {
      runtime.FS.unlink(wheelPath);
    }
    version = runtime.runPython('version("saveconv")');
    if (version !== manifest.version) throw new Error("The converter version does not match its manifest.");
    // snesVersion ("usa" or "japan") selects the SNES name codec; SNES saves cannot say which.
    inspectPython = runtime.runPython(
      "lambda request: inspect(bytes(request['bytes']), request['filename'], request.get('snesVersion', 'usa'), role=request.get('role', 'source'))",
    );
    convertPython = runtime.runPython("lambda request: browser_convert(**request)");
    emit("package", 1);
    emit("ready", 1);
  }

  async function load(onProgress) {
    if (onProgress) {
      listeners.add(onProgress);
      onProgress(progress);
    }
    try {
      if (!loading) loading = initialize().catch(error => {
        loading = undefined;
        throw error;
      });
      await loading;
    } finally {
      if (onProgress) listeners.delete(onProgress);
    }
  }

  async function invoke(method, request) {
    await load();
    // Uint8Array -> Python memoryview uses Pyodide's buffer conversion, without base64.
    const normalized = { ...request };
    // JavaScript null has a distinct JsNull representation in current Pyodide.
    // Omitting the optional sidecar selects the Python API's None default.
    if (normalized.sidecar == null) delete normalized.sidecar;
    for (const key of ["snesVersion", "dsVersion"]) {
      if (normalized[key] == null) delete normalized[key];
    }
    const input = runtime.toPy(normalized);
    let output;
    try {
      output = method()(input);
      const result = output.toJs({
        dict_converter: entries => Object.fromEntries(
          entries.map(([key, value]) => [key, value ?? null]),
        ),
      });
      for (const key of ["outputArtifact", "sidecar", "report"]) {
        if (result[key]) result[key].bytes = Uint8Array.from(result[key].bytes);
      }
      return result;
    } finally {
      output?.destroy();
      input.destroy();
    }
  }

  self.onmessage = async ({ data: { id, method, payload } }) => {
    try {
      let result;
      if (method === "load") {
        await load(update => self.postMessage({ progress: update }));
        result = { version };
      } else if (method === "inspect") {
        result = await invoke(() => inspectPython, payload);
      } else if (method === "convert") {
        result = await invoke(() => convertPython, payload);
      } else {
        throw new Error("Unknown converter operation.");
      }
      const transfers = ["outputArtifact", "sidecar", "report"]
        .filter(key => result[key]).map(key => result[key].bytes.buffer);
      self.postMessage({ id, result }, transfers);
    } catch (error) {
      self.postMessage({ id, error: error.message || String(error) });
    }
  };
})();
