/* "Copy message" buttons of templates/includes/copy_message.html.
 *
 * Installed once (hx-boost runs this script again on every page that includes it). Uses the
 * Clipboard API, falling back to selecting the text so she can copy it by hand.
 */
(function () {
  function reveal() {
    document.querySelectorAll("[data-copy][hidden]").forEach(function (b) { b.hidden = false; });
  }
  reveal();
  if (window.herworldCopyMessage) return;
  window.herworldCopyMessage = true;
  document.addEventListener("htmx:afterSettle", reveal);

  document.addEventListener("click", function (event) {
    var button = event.target.closest("[data-copy]");
    if (!button) return;
    var box = button.closest("[data-copy-message]");
    var field = document.getElementById(button.getAttribute("data-copy"));
    var status = box && box.querySelector(".copy-status");
    if (!field) return;
    function done() { if (status) status.textContent = status.getAttribute("data-copied-text"); }
    function selectOnly() { field.focus(); field.select(); }
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(field.value).then(done, selectOnly);
    } else {
      selectOnly();
      try { if (document.execCommand("copy")) done(); } catch (e) { /* text stays selected */ }
    }
  });
})();
