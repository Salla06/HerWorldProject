/* Three small helpers. The page is complete without them.
 *
 * 1. Lessons: the line beside numbered steps colours in as she reads (`rich` in core/templatetags/herworld.py).
 * 2. Help: choosing an answer to "What do you need?" shows only that part of the list.
 * 3. After an update of the site: forget the pages htmx kept for the Back button, made for the old styles.
 *
 * Loaded once from base.html: hx-boost swaps the body without reloading scripts, so listeners sit on
 * the document and pages are set up again on htmx:load.
 */
(function () {
  if (window.herworldPages) return;
  window.herworldPages = true;
  var reduced = matchMedia("(prefers-reduced-motion: reduce)");

  /* ---- After an update (core/assets.py) ---- */
  try {
    var version = document.body.getAttribute("hx-headers");
    if (sessionStorage.getItem("herworld-version") !== version) {
      sessionStorage.removeItem("htmx-history-cache");
      sessionStorage.setItem("herworld-version", version);
    }
  } catch (e) { /* storage switched off: htmx keeps no pages either */ }

  /* ---- Numbered steps ---- */
  // The line only ever grows: scrolling back up leaves it as it is.
  function drawSteps(list) {
    if (reduced.matches) { list.classList.remove("is-growing"); return; }
    var box = list.getBoundingClientRect();
    var length = Math.max(list.herworldGrown || 0, Math.min(box.height + 40, innerHeight * .78 - box.top));
    list.herworldGrown = length;
    list.style.setProperty("--grown", length + "px");
    list.classList.add("is-growing");
    Array.from(list.children).forEach(function (step) {
      if (step.offsetTop + 40 < length) step.classList.add("is-open");
    });
  }
  function drawAllSteps() { document.querySelectorAll("[data-steps]").forEach(drawSteps); }
  var waiting = false;
  function onScroll() {
    if (waiting) return;
    waiting = true;
    requestAnimationFrame(function () { waiting = false; drawAllSteps(); });
  }

  /* ---- Help: one question first ---- */
  // Every part is in the page. Without JavaScript all of them show and the answers are plain links.
  function showNeed(id) {
    var help = document.querySelector("[data-needs]");
    if (!help) return null;
    var answer = Array.from(help.querySelectorAll("[data-need]")).find(function (a) { return a.hash === "#" + id; });
    if (!answer && help.classList.contains("is-asking")) return null;
    help.classList.add("is-asking");
    var need = answer ? answer.getAttribute("data-need") : "";
    help.querySelectorAll("[data-need]").forEach(function (a) {
      a.setAttribute("role", "button");
      a.setAttribute("aria-pressed", String(a === answer));
    });
    help.querySelectorAll("[data-for]").forEach(function (part) {
      part.classList.toggle("is-shown", need === "all" || part.getAttribute("data-for").split(" ").indexOf(need) > -1);
    });
    return answer;
  }
  function choose(event, answer) {
    event.preventDefault();
    event.stopPropagation();
    showNeed(answer.hash.slice(1));
    history.replaceState(history.state, "", answer.hash); // so that Back from a guide finds the same list
    var title = Array.from(document.querySelectorAll(".is-shown h2")).find(function (h) { return h.offsetParent; });
    if (!title) return;
    // The emergency numbers cover the top of the screen, and their height depends on the language.
    var bar = document.querySelector(".sos");
    bar.parentNode.style.setProperty("--sos", bar.offsetHeight + parseFloat(getComputedStyle(bar).top) + 24 + "px");
    title.tabIndex = -1;
    title.focus({ preventScroll: true });
    title.scrollIntoView({ behavior: reduced.matches ? "auto" : "smooth" });
  }
  function setUp() {
    drawAllSteps();
    showNeed(location.hash.slice(1));
  }

  // Capture phase: before htmx turns the click into a page change. Ctrl or Cmd click still opens a tab.
  document.addEventListener("click", function (event) {
    var answer = event.target.closest && event.target.closest("[data-need]");
    if (answer && !event.ctrlKey && !event.metaKey && !event.shiftKey) choose(event, answer);
  }, true);
  document.addEventListener("keydown", function (event) {
    var answer = event.key === " " && event.target.closest("[data-need]");
    if (answer) choose(event, answer);
  });
  addEventListener("scroll", onScroll, { passive: true });
  addEventListener("resize", onScroll);
  document.addEventListener("htmx:load", setUp);
  document.addEventListener("htmx:historyRestore", setUp);
  reduced.addEventListener("change", setUp);
  setUp();
})();
