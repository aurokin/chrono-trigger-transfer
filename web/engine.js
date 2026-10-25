/* The browser adapter owns runtime loading and byte transport, never conversion rules. */
(() => {
  "use strict";
  const baseURL = new URL(".", document.currentScript.src);
  const runtimeURL = "https://cdn.jsdelivr.net/pyodide/v314.0.7/full/";
  const runtimeIntegrity = "sha384-hYKrcQ7FiKU7f1c92md9N2eh7BoBVX4CPkNDfQyyVclsjZevvDOBUkajGcYk1EF8";
  let loading;
  let runtime;
  let inspectPython;
  let convertPython;
  let version = "1.0.0";
  let progress = { stage: "runtime", fraction: 0 };
  const listeners = new Set();

  function emit(stage, fraction) {
    progress = { stage, fraction };
    for (const listener of listeners) listener(progress);
  }

  async function initialize() {
    emit("runtime", 0);
    await new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = new URL("pyodide.js", runtimeURL).href;
      script.integrity = runtimeIntegrity;
      script.crossOrigin = "anonymous";
      script.onload = resolve;
      script.onerror = () => {
        script.remove();
        reject(new Error("Python could not be loaded. Check your connection and retry."));
      };
      document.head.append(script);
    });
    runtime = await window.loadPyodide({ indexURL: runtimeURL });
    emit("runtime", 1);
    emit("package", 0);
    const response = await fetch(new URL("manifest.json", baseURL));
    if (!response.ok) throw new Error("The converter manifest could not be loaded.");
    const manifest = await response.json();
    if (!/^saveconv-[\w.]+-py3-none-any\.whl$/.test(manifest.wheel) ||
        !/^[a-f0-9]{64}$/.test(manifest.sha256)) {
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
from saveconv.web import inspect, convert
`);
    } finally {
      runtime.FS.unlink(wheelPath);
    }
    version = runtime.runPython('version("saveconv")');
    inspectPython = runtime.runPython("lambda request: inspect(bytes(request['bytes']), request['filename'])");
    convertPython = runtime.runPython("lambda request: convert(**request)");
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
    const input = runtime.toPy(normalized);
    let output;
    try {
      output = method()(input);
      const result = output.toJs({
        dict_converter: entries => Object.fromEntries(
          entries.map(([key, value]) => [key, value ?? null]),
        ),
      });
      for (const key of ["output", "sidecar", "report"]) {
        if (result[key]) result[key].bytes = Uint8Array.from(result[key].bytes);
      }
      return result;
    } finally {
      output?.destroy();
      input.destroy();
    }
  }

  window.SaveEngine = Object.freeze({
    get version() { return version; },
    load,
    inspect: request => invoke(() => inspectPython, request),
    convert: request => invoke(() => convertPython, request),
  });
})();
