/* The street on the learner's Home (templates/learning/_town.html, learning/town.py).
 *
 * Every house is a link to its page. Choosing one makes the pixel woman walk to its door first; then the colour of
 * the site opens from the door and the page follows. Without JavaScript, or with reduced motion, it is a plain link.
 *
 * Loaded once from base.html: hx-boost swaps the body without reloading scripts, so listeners sit on
 * the document and the street is set up again on htmx:load.
 */
(function () {
  if (window.herworldTown) return;
  window.herworldTown = true;
  var reduced = matchMedia("(prefers-reduced-motion: reduce)");
  var SPEED = .42, SHORTEST = 450, LONGEST = 1700, OPENING = 450; // pixels per millisecond, then milliseconds
  var walking = 0;    // number of the latest walk: starting another one ends it
  var going = null;   // the link she is on her way to
  var veil = null;

  function town() { return document.querySelector("[data-town]"); }

  // Where the street has to be scrolled to for a house to sit near the middle of the screen.
  function scrollFor(street, stop) {
    var box = stop.getBoundingClientRect();
    return Math.max(0, Math.min(street.scrollWidth - street.clientWidth,
      street.scrollLeft + box.left - street.getBoundingClientRect().left - (street.clientWidth - box.width) / 2));
  }

  function walk(street, stop, arrived) {
    var her = street.querySelector(".her"), mine = ++walking;
    var before = her.getBoundingClientRect().left + street.scrollLeft;
    her.style.transform = "";
    stop.parentNode.appendChild(her);
    var distance = her.getBoundingClientRect().left + street.scrollLeft - before;
    var from = street.scrollLeft, to = scrollFor(street, stop);
    her.classList.remove("is-walking", "is-back");
    if (reduced.matches || Math.abs(distance) < 2) { street.scrollLeft = to; if (arrived) arrived(); return; }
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
      if (part < 1) { requestAnimationFrame(step); return; }
      her.classList.remove("is-walking", "is-back");
      if (arrived) arrived();
    });
  }

  // The site's wine colour opens from a point, covers the change of page and fades once the next page is there.
  // It sits outside <body>, which htmx replaces and keeps copies of.
  function open(x, y, link) {
    clear();
    veil = document.createElement("div");
    veil.className = "town-veil";
    veil.style.setProperty("--x", x + "px");
    veil.style.setProperty("--y", y + "px");
    document.documentElement.appendChild(veil);
    var mine = veil;
    setTimeout(function () { follow(link); }, OPENING);
    setTimeout(function () { if (veil === mine) clear(); }, 6000); // a page that never comes must not leave it closed
  }
  function clear() {
    if (veil) veil.remove();
    veil = null;
  }
  function lift() {
    going = null;
    if (!veil) return;
    var old = veil;
    veil = null;
    old.classList.add("is-lifting");
    setTimeout(function () { old.remove(); }, 450);
  }

  function follow(link) {
    if (going !== link || !link.isConnected) { clear(); going = null; return; }
    link.herworldGo = true;
    link.click(); // htmx or the browser takes it from here
    link.herworldGo = false;
  }

  function setUp() {
    var street = town();
    if (!street || street.herworldReady) return;
    street.herworldReady = true;
    ["wheel", "pointerdown", "touchstart"].forEach(function (type) {
      street.addEventListener(type, function () { street.herworldFollow = false; }, { passive: true });
    });
    // She arrives from the house where she was last time.
    var here = street.querySelector("[data-here]"), her = street.querySelector(".her");
    var last = street.querySelector('[data-stop="' + street.getAttribute("data-from") + '"]');
    street.removeAttribute("data-from"); // so that Back does not play it again
    if (!here || !her) return;
    if (last && last !== here) {
      last.parentNode.appendChild(her);
      street.scrollLeft = scrollFor(street, last);
    }
    walk(street, here);
  }

  // Capture phase: before htmx turns the click into a page change. Ctrl or Cmd click still opens a tab.
  document.addEventListener("click", function (event) {
    var link = event.target.closest && event.target.closest("[data-stop], [data-enter]");
    if (!link || link.herworldGo || reduced.matches || event.button || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    event.stopPropagation();
    if (veil) return;
    var again = going === link; // a second click does not wait for her
    going = link;
    if (link.hasAttribute("data-enter")) {
      var box = link.getBoundingClientRect();
      open(event.clientX || box.left + box.width / 2, event.clientY || box.top + box.height / 2, link);
      return;
    }
    function enter() {
      var door = link.querySelector(".door").getBoundingClientRect();
      if (going === link && !veil) open(door.left + door.width / 2, door.top + door.height / 2, link);
    }
    if (again) { walking++; enter(); } else walk(town(), link, enter);
  }, true);

  document.addEventListener("htmx:load", setUp);
  document.addEventListener("htmx:afterSettle", lift); // the next page is in place
  ["htmx:historyRestore", "htmx:responseError", "htmx:sendError"].forEach(function (type) {
    document.addEventListener(type, function () { lift(); setUp(); });
  });
  window.addEventListener("pageshow", lift);
  setUp();
})();
