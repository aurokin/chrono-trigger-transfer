// Outside links shown on the converter and help pages, kept in one place.
// Set a URL to show its link; leave it null to hide it. While the repository is private,
// everything a player needs ships with the site (help.html), so these stay null.
"use strict";

(() => {
  const SITE_LINKS = {
    project: null, // source code and issue tracker, e.g. "https://github.com/<owner>/<repo>"
    manual: null, // full operator guide for the command-line tool
    releaseNotes: null, // release notes: evidence and remaining gaps
  };

  // Elements with data-site-link="<key>" start hidden; a configured key fills in and shows them.
  // Put the attribute on the element to hide as a whole (a link, or a sentence containing it).
  function applySiteLinks() {
    for (const element of document.querySelectorAll("[data-site-link]")) {
      const url = SITE_LINKS[element.dataset.siteLink];
      if (!url) continue;
      const link = element.matches("a") ? element : element.querySelector("a");
      if (link) link.href = url;
      element.hidden = false;
    }
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", applySiteLinks);
  else applySiteLinks();
})();
