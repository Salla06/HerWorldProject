/* The street on the learner's Home (templates/learning/_town.html, learning/town.py).
 *
 * Choosing a building makes the pixel woman walk to it, and the panel under the street says what is
 * inside. Without JavaScript the buildings are plain links. With reduced motion she is simply there.
 *
 * Loaded once from base.html: hx-boost swaps the body without reloading scripts, so listeners sit on
 * the document and the street is set up again on htmx:load.
 */
(function () {
  if (window.herworldTown) return;
  window.herworldTown = true;
  var reduced = matchMedia("(prefers-reduced-motion: reduce)");
  var SPEED = .3, SHORTEST = 500, LONGEST = 2600; // pixels per millisecond, milliseconds
  var walking = 0; // number of the latest walk: starting another one ends it

  function town() { return document.querySelector("[data-town]"); }
  function stops(street) { return Array.from(street.querySelectorAll("[data-stop]")); }
  function chosen(street) { return street.querySelector('[data-stop][aria-current="true"]'); }

  // Where the street has to be scrolled to for a building to sit near the middle of the screen.
  function scrollFor(street, stop) {
    var box = stop.getBoundingClientRect();
    return Math.max(0, Math.min(street.scrollWidth - street.clientWidth,
      street.scrollLeft + box.left - street.getBoundingClientRect().left - (street.clientWidth - box.width) / 2));
  }

  function walk(street, stop, entry) {
    var her = street.querySelector(".her"), mine = ++walking;
    var before = entry === undefined ? her.getBoundingClientRect().left + street.scrollLeft : entry;
    her.style.transform = "";
    stop.parentNode.appendChild(her);
    var distance = her.getBoundingClientRect().left + street.scrollLeft - before;
    var from = street.scrollLeft, to = scrollFor(street, stop);
    her.classList.remove("is-walking", "is-back");
    if (reduced.matches || Math.abs(distance) < 2) { street.scrollLeft = to; return; }
    var length = Math.max(SHORTEST, Math.min(LONGEST, Math.abs(distance) / SPEED)), start = null;
    her.classList.add("is-walking");
    her.classList.toggle("is-back", distance < 0);
    her.style.transform = "translateX(" + -distance + "px)";
    street.herworldFollow = true; // until she scrolls the street herself
    requestAnimationFrame(function step(now) {
      if (mine !== walking || !street.isConnected) return;
      start = start === null ? now : start;
      var part = Math.min(1, (now - start) / length);
      her.style.transform = part < 1 ? "translateX(" + Math.round(-distance * (1 - part)) + "px)" : "";
      if (street.herworldFollow) street.scrollLeft = from + (to - from) * part;
      if (part < 1) requestAnimationFrame(step);
      else her.classList.remove("is-walking", "is-back");
    });
  }

  function choose(street, stop) {
    var id = stop.getAttribute("data-stop");
    stops(street).forEach(function (s) {
      if (s === stop) s.setAttribute("aria-current", "true"); else s.removeAttribute("aria-current");
      s.setAttribute("aria-pressed", String(s === stop));
    });
    document.querySelectorAll("[data-door]").forEach(function (door) { door.hidden = door.getAttribute("data-door") !== id; });
    showSteps(street);
    walk(street, stop);
  }

  function showSteps(street) {
    var all = stops(street), at = all.indexOf(chosen(street));
    document.querySelectorAll("[data-step]").forEach(function (button) {
      button.hidden = false;
      // Not `disabled`: the button she has just pressed must keep the keyboard focus at either end.
      button.setAttribute("aria-disabled", String(!all[at + Number(button.getAttribute("data-step"))]));
    });
  }

  // The hills and far roofs move more slowly than the street.
  function drift(street) {
    if (!reduced.matches) street.style.setProperty("--gone", street.scrollLeft + "px");
  }

  function setUp() {
    var street = town();
    if (!street || street.herworldReady) return;
    street.herworldReady = true;
    street.addEventListener("scroll", function () { drift(street); }, { passive: true });
    ["wheel", "pointerdown", "touchstart"].forEach(function (type) {
      street.addEventListener(type, function () { street.herworldFollow = false; }, { passive: true });
    });
    stops(street).forEach(function (s) {
      s.setAttribute("role", "button");
      s.setAttribute("aria-pressed", String(s === chosen(street)));
    });
    showSteps(street);
    // She arrives from where she stood last time, or from the start of the street on a first visit.
    var here = chosen(street), her = street.querySelector(".her");
    var last = street.querySelector('[data-stop="' + street.getAttribute("data-from") + '"]');
    street.removeAttribute("data-from"); // so that Back does not play it again
    if (last && last !== here) {
      last.parentNode.appendChild(her);
      street.scrollLeft = scrollFor(street, last);
    }
    walk(street, here, last ? undefined : street.getBoundingClientRect().left - her.offsetWidth);
    drift(street);
  }

  function pressed(event) {
    var street = town(), target = event.target.closest && event.target.closest("[data-stop], [data-step]");
    if (!street || !target) return;
    event.preventDefault();
    event.stopPropagation();
    if (target.hasAttribute("data-stop")) { choose(street, target); return; }
    var all = stops(street), next = all[all.indexOf(chosen(street)) + Number(target.getAttribute("data-step"))];
    if (next) choose(street, next);
  }

  // Capture phase: before htmx turns the click into a page change. Ctrl or Cmd click still opens a tab.
  document.addEventListener("click", function (event) {
    if (!event.ctrlKey && !event.metaKey && !event.shiftKey) pressed(event);
  }, true);
  document.addEventListener("keydown", function (event) {
    if (event.key === " " && event.target.closest && event.target.closest("[data-stop]")) pressed(event);
  });
  document.addEventListener("htmx:load", setUp);
  document.addEventListener("htmx:historyRestore", setUp);
  setUp();
})();
