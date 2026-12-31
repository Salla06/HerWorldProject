/* The walk on the welcome page (templates/core/home.html, "The walk" in style.css).
 *
 * The page scrolls as usual: the stage stays on the screen and this file turns the position into a place in the town,
 * from stop 0 (her house, morning) to stop 5 (the square, evening). She rests at every stop, so that its text can be
 * read, and catches up at walking pace. style.css decides whether there is movement at all: without its sticky stage
 * (reduced motion) nothing here runs.
 *
 * Loaded once from base.html: hx-boost swaps the body without reloading scripts, so listeners sit on
 * the document and the walk is set up again on htmx:load.
 */
(function () {
  if (window.herworldWalk) return;
  window.herworldWalk = true;
  var LAST = 5, GAP = 270;          // stops; pixels of the drawing between two of them (style.css --gap, scripts/draw_walk.py)
  var REST = .22;                   // part of the way before and after each stop where she does not move
  var FASTEST = 1.6;                // stops per second
  var day = null;                   // the parts of the page, null when this page has no walk
  var at = 0, shown = 0, running = false, before = 0;

  function clamp(x, low, high) { return Math.max(low, Math.min(high, x)); }
  function moves() { return day && day.stage.isConnected && getComputedStyle(day.stage).position === "sticky"; }
  // Where the stage would be if it did not stick to the top of the screen.
  function stageTop() { return day.length.getBoundingClientRect().top - day.stage.offsetHeight; }
  function step() { return day.length.offsetHeight / LAST; }
  function scrolled() { return clamp((day.head - stageTop()) / step(), 0, LAST); }
  function place(position) {
    var stop = Math.min(LAST - 1, Math.floor(position)), part = clamp((position - stop - REST) / (1 - 2 * REST), 0, 1);
    return stop + part * part * (3 - 2 * part);
  }

  function measure() {
    day.head = parseFloat(getComputedStyle(day.stage).top) || 0;
    day.px = day.house.getBoundingClientRect().width / 104;
    day.wide = matchMedia("(min-width: 900px)").matches;
  }

  function draw(walking, direction) {
    // Above the walk stands the header: until it has scrolled away, the street is raised so that she can be seen.
    var hidden = day.wide ? clamp(stageTop() - day.head - day.px * 4 - 58, 0, day.stage.offsetHeight * .35) : 0;
    var evening = Math.max(0, at - 4), clear = clamp(at * 2, 0, 1);
    day.stage.style.setProperty("--lift", hidden + "px");
    day.street.style.transform = "translate3d(" + -at * GAP * day.px + "px,0,0)";
    day.far.style.transform = "translate3d(" + -at * innerWidth * .05 + "px,0,0)";
    day.roofs.style.transform = "translate3d(" + -at * GAP * day.px * .32 + "px,0,0)";
    day.far.style.opacity = evening ? 1 - .75 * evening : .28 + .72 * clear;
    day.roofs.style.opacity = evening ? .75 - .45 * evening : .3 + .45 * clear;
    day.skies.forEach(function (sky, i) { if (i) sky.style.opacity = clamp(at - i + 1, 0, 1); });
    day.fronts.forEach(function (front, i) {
      var closed = 1 - Math.round(12 * clamp(1.15 - Math.abs(at - (i >> 1) - 1) * 4.2, 0, 1)) / 12;
      front.style.transform = "scaleX(" + closed + ")";
      front.style.visibility = closed ? "" : "hidden";
    });
    day.says.forEach(function (say, i) { say.classList.toggle("is-on", Math.abs(at - i) < .03); });
    day.her.classList.toggle("is-walking", walking);
    day.her.classList.toggle("is-back", walking && direction < 0);
  }

  function write(position) {
    var near = Math.round(position), on = Math.abs(position - near) < .3 ? near : -1;
    var start = clamp((.28 - position) / .14, 0, 1);
    day.start.style.opacity = start;
    day.start.style.visibility = start ? "" : "hidden";
    day.cue.classList.toggle("is-off", position > .05);
    if (on !== shown) day.stops.forEach(function (stop, i) { stop.classList.toggle("is-on", i + 1 === on); });
    shown = on;
    day.buttons.forEach(function (button, i) {
      if (i === near) button.setAttribute("aria-current", "step"); else button.removeAttribute("aria-current");
      button.classList.toggle("is-past", i < near);
    });
  }

  function frame(now) {
    if (!moves()) { running = false; return; }
    var time = Math.min(.05, (now - before) / 1000), position = scrolled(), goal = place(position), left = goal - at;
    before = now;
    write(position);
    if (Math.abs(left) > 1.5) at = goal - 1.5 * Math.sign(left); // a long jump: she only walks the end of it
    var pace = clamp((goal - at) * 7, -FASTEST, FASTEST) * time;
    at = Math.abs(goal - at) < .002 ? goal : at + pace;
    draw(Math.abs(goal - at) > .012, left);
    if (at === goal) running = false; else requestAnimationFrame(frame);
  }
  function wake() {
    if (running || !moves()) return;
    running = true;
    before = performance.now();
    requestAnimationFrame(frame);
  }
  function settle() { // no walking: the window has another size, or the page came back with Back
    if (!day) return;
    if (!moves()) { day.start.style.opacity = day.start.style.visibility = ""; return; } // now the still version
    measure();
    at = place(scrolled());
    write(scrolled());
    draw(false, 0);
  }

  function setUp() {
    var root = document.querySelector("[data-day]");
    if (!root) { day = null; return; }
    if (day && day.root === root) return;
    var one = function (name) { return root.querySelector(name); };
    var all = function (name) { return Array.from(root.querySelectorAll(name)); };
    day = { root: root, stage: one(".day-stage"), length: one(".day-length"), start: one(".day-start"), street: one(".day-street"), house: one(".day-house"),
      far: one(".day-far"), roofs: one(".day-roofs"), her: one(".day-her"), cue: one(".day-cue"), skies: all(".day-sky"), fronts: all(".day-house i"),
      says: all(".day-say"), stops: all(".day-stops > li"), buttons: all("[data-day-stop]") };
    shown = null;
    settle();
    if (moves() && scrolled() === 0) { at = -.35; draw(true, 1); wake(); } // she walks in from the left
  }

  document.addEventListener("click", function (event) {
    var button = event.target.closest && event.target.closest("[data-day-stop]");
    if (!button || !moves()) return;
    var stop = Number(button.getAttribute("data-day-stop"));
    scrollTo({ top: scrollY + stageTop() - day.head + step() * stop + 1, behavior: "smooth" });
  });
  // With the keyboard, a link of a stop that is not on the screen brings its stop.
  document.addEventListener("focusin", function (event) {
    var stop = moves() && event.target.closest(".day-stops > li");
    if (stop && day.stops.indexOf(stop) + 1 !== Math.round(scrolled())) {
      scrollTo({ top: scrollY + stageTop() - day.head + step() * (day.stops.indexOf(stop) + 1), behavior: "smooth" });
    }
  });
  addEventListener("scroll", wake, { passive: true });
  addEventListener("resize", settle);
  matchMedia("(prefers-reduced-motion: reduce)").addEventListener("change", settle);
  document.addEventListener("htmx:load", setUp);
  document.addEventListener("htmx:historyRestore", setUp);
  setUp();
})();
