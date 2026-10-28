// The version shown in the footers of the converter and help pages. It comes from the one place a
// release sets it: the wheel named in the build's manifest.json (scripts/build_web.py builds it from
// pyproject.toml), the same package the engine installs. No page or engine file carries the number.
"use strict";

(() => {
  const WHEEL_NAME = /^saveconv-([\w.]+)-py3-none-any\.whl$/;

  // Elements with data-site-version start hidden (so nothing claims a version before it is known,
  // and pages served without a build, such as web/ with ?mock=1, show none). Put the separator
  // inside the element; its [data-site-version-number] child receives the number.
  async function showSiteVersion() {
    const labels = document.querySelectorAll("[data-site-version]");
    if (!labels.length) return;
    try {
      const response = await fetch("manifest.json");
      if (!response.ok) return;
      const version = WHEEL_NAME.exec((await response.json()).wheel)?.[1];
      if (!version) return;
      for (const label of labels) {
        label.querySelector("[data-site-version-number]").textContent = version;
        label.hidden = false;
      }
    } catch {
      // No manifest, or not JSON: the label stays hidden.
    }
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", showSiteVersion);
  else showSiteVersion();
})();
