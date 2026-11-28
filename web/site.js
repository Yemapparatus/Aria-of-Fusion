/* The site's own facts, filled in by the lead or by the release build (m14-web.md W4; docs/design/m16-web-page.md 5).
   Every page loads this first. Empty values are shown as "to be announced"; nothing here is sent anywhere. */
window.AOF_SITE = {
  // This release's own source archive (GPL-3.0-or-later): the release writes "source.zip", which about.html links
  // beside the public repository. Empty in development.
  source: "",
  // This release's name, shown in the footer (e.g. "r3-1"). Empty: the builder's data version alone is shown.
  release: "",
  // The address of the release that made seed codes with a given data version (each release stays online at its own
  // address, m14-web.md 2), or null when unknown. The release build replaces this with its table.
  releaseAddress: function (dataVersion) { return null; },
};
