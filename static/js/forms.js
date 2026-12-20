/* Show / hide password buttons (the "eye" in every password field).
 *
 * templates/includes/field.html renders the button with the `hidden` attribute, so a visitor
 * without JavaScript never sees a button that does nothing. This script reveals the buttons and
 * switches the field between type="password" and type="text".
 *
 * Loaded once from base.html. hx-boost swaps the page body without reloading scripts, so the
 * click listener is delegated to the document and the buttons are revealed again on htmx:load.
 */
(function () {
  if (window.herworldPasswordReveal) return;
  window.herworldPasswordReveal = true;

  function revealButtons(root) {
    (root || document).querySelectorAll("button[data-reveal][hidden]").forEach(function (btn) {
      btn.hidden = false;
    });
  }

  document.addEventListener("click", function (event) {
    var btn = event.target.closest("button[data-reveal]");
    if (!btn) return;
    var input = document.getElementById(btn.getAttribute("data-reveal"));
    if (!input) return;
    var show = input.type === "password";
    input.type = show ? "text" : "password";
    btn.setAttribute("aria-pressed", show ? "true" : "false");
    btn.setAttribute("aria-label", btn.getAttribute(show ? "data-label-hide" : "data-label-show"));
  });

  // Before the form is sent, put every field back to hidden text, so that the browser
  // does not offer to remember the password as ordinary text.
  document.addEventListener("submit", function (event) {
    event.target.querySelectorAll("button[data-reveal][aria-pressed=true]").forEach(function (btn) {
      var input = document.getElementById(btn.getAttribute("data-reveal"));
      if (input) input.type = "password";
      btn.setAttribute("aria-pressed", "false");
      btn.setAttribute("aria-label", btn.getAttribute("data-label-show"));
    });
  }, true);

  document.addEventListener("DOMContentLoaded", function () { revealButtons(); });
  document.addEventListener("htmx:load", function (event) { revealButtons(event.target); });
  revealButtons();
})();
