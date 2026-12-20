/* Quiz page: ask before leaving a quiz half-way (project lead's spec, 19 Dec 2026).
 *
 * "Leave quiz" is a real link, so it still works without JavaScript. With JavaScript it
 * opens the page's <dialog> instead. One delegated listener on the document, installed once:
 * with hx-boost this script runs again on every quiz page it is swapped into.
 */
(function () {
  if (window.herworldQuizLeave) return;
  window.herworldQuizLeave = true;

  document.addEventListener("click", function (event) {
    var leave = event.target.closest("[data-leave-quiz]");
    var dialog = document.getElementById("leave-quiz-dialog");
    if (leave && dialog && typeof dialog.showModal === "function") {
      event.preventDefault();
      event.stopPropagation();
      dialog.showModal();
      return;
    }
    if (event.target.closest("[data-stay]") && dialog) {
      dialog.close();
    }
  }, true);
})();
