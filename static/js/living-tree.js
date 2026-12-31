/* The cherry tree on Log in and Join (templates/accounts/_auth_base.html).
 *
 * 1. Petals: a few petals leave the branches, swing down like a leaf, rest on the ground and fade.
 * 2. "Stop movement" button: stops the petals and the swaying tree, and remembers the choice.
 * 3. Join form: the bud beside each part opens when that part is filled in. Decoration only: it
 *    never blocks the form, and the server checks every answer.
 *
 * Nothing moves when the device asks for reduced motion, when the tab is hidden, or when the tree
 * is off screen. Loaded once from base.html: hx-boost swaps the body without reloading scripts, so
 * listeners sit on the document and pages are set up again on htmx:load.
 */
(function () {
  if (window.herworldLivingTree) return;
  window.herworldLivingTree = true;

  var KEY = "herworld-motion";
  var root = document.documentElement;
  var reduced = matchMedia("(prefers-reduced-motion: reduce)");
  var COLOURS = ["#F8D3E1", "#F3C4D8", "#FFF4F8", "#EDAFC9"];
  var MAX_PETALS = 16;
  var REST_SECONDS = 5; // how long a petal lies on the ground before it has faded away
  var PETAL = new Path2D("M0 0C-5.2-2.6-6-8.6-2.4-10.8L0-9.2 2.4-10.8C6-8.6 5.2-2.6 0 0Z");
  var stopped = false;
  try { stopped = localStorage.getItem(KEY) === "off"; } catch (e) { /* storage blocked: movement stays on */ }

  function between(a, b) { return a + Math.random() * (b - a); }
  function still() { return stopped || reduced.matches; }

  /* ---- Petals ---- */
  function startPetals(canvas) {
    if (canvas.herworldPetals) return canvas.herworldPetals();
    var ctx = canvas.getContext("2d");
    var petals = [], width = 0, height = 0;
    var running = false, visible = true, last = 0, next = 0, wind = 0, gust = 3;

    function resize() {
      var ratio = Math.min(2, window.devicePixelRatio || 1);
      width = canvas.clientWidth;
      height = canvas.clientHeight;
      canvas.width = width * ratio;
      canvas.height = height * ratio;
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    }

    function add() {
      petals.push({
        x: width * between(.02, .9), y: height * between(.05, .32),
        size: between(1, 1.7), fall: between(20, 36),
        swing: between(18, 44), pace: between(1.1, 1.8), phase: between(0, 6.3),
        angle: between(0, 6.3), spin: between(-.3, .3), flip: between(0, 6.3),
        land: height - between(8, 42), rest: 0,
        colour: COLOURS[Math.floor(Math.random() * COLOURS.length)]
      });
    }

    function move(p, dt) {
      if (p.y >= p.land) { p.rest += dt; return; }
      // Like a pendulum: fastest sideways in the middle of a swing, sinking most at its ends.
      p.phase += p.pace * dt;
      var swing = Math.cos(p.phase);
      p.x += (swing * p.swing + wind) * dt;
      p.y += p.fall * (1.25 - .55 * Math.abs(swing)) * dt;
      p.angle += (swing * .9 + p.spin) * dt;
      p.flip += dt * 1.3;
    }

    function draw(p) {
      ctx.save();
      ctx.translate(p.x, p.y);
      ctx.rotate(p.angle + Math.sin(p.phase) * .5);
      ctx.scale(p.size, p.size * (p.rest ? .45 : .35 + .65 * Math.abs(Math.cos(p.flip))));
      // Fades out on the ground, and before the edge so that no petal crosses the form.
      ctx.globalAlpha = Math.max(0, Math.min(1, (REST_SECONDS - p.rest) / 2, (width - p.x) / 60));
      ctx.fillStyle = p.colour;
      ctx.fill(PETAL);
      ctx.strokeStyle = "rgba(184, 59, 104, .45)";
      ctx.lineWidth = .5;
      ctx.stroke(PETAL);
      ctx.restore();
    }

    function frame(now) {
      ctx.clearRect(0, 0, width, height);
      if (!canvas.isConnected || still() || document.hidden || !visible) {
        running = false;
        if (!canvas.isConnected) observer.disconnect();
        return;
      }
      var dt = Math.min(.05, Math.max(0, (now - last) / 1000));
      last = now;
      gust -= dt;
      if (gust < 0) { wind = between(18, 44); gust = between(7, 14); }
      wind *= Math.exp(-dt * .45);
      next -= dt;
      if (petals.length < MAX_PETALS && next < 0) { add(); next = between(.5, 1.6); }
      petals = petals.filter(function (p) { return p.rest < REST_SECONDS && p.x < width; });
      petals.forEach(function (p) { move(p, dt); draw(p); });
      requestAnimationFrame(frame);
    }

    function run() {
      if (running || still() || document.hidden || !visible) return;
      running = true;
      last = performance.now();
      requestAnimationFrame(frame);
    }

    var observer = new ResizeObserver(resize);
    observer.observe(canvas);
    new IntersectionObserver(function (entries) {
      visible = entries[entries.length - 1].isIntersecting;
      run();
    }).observe(canvas);
    canvas.herworldPetals = run;
    resize();
    run();
  }

  /* ---- Stop / start button ---- */
  function showMotion() {
    root.classList.toggle("motion-off", stopped);
    document.querySelectorAll("button[data-motion]").forEach(function (button) {
      button.hidden = reduced.matches; // nothing moves, so there is nothing to stop
      var label = button.getAttribute(stopped ? "data-label-start" : "data-label-stop");
      button.setAttribute("aria-label", label);
      button.title = label;
    });
  }

  /* ---- Join: a part is complete when every answer it needs is there ---- */
  function filled(part) {
    var answers = Array.from(part.querySelectorAll("input[required], select[required]"));
    var goals = Array.from(part.querySelectorAll(".options input"));
    var passwords = Array.from(part.querySelectorAll(".password-wrap input"));
    return answers.every(function (i) { return i.checkValidity(); }) &&
      (!goals.length || goals.some(function (i) { return i.checked; })) &&
      (passwords.length < 2 || (passwords[0].value.length >= 8 && passwords[0].value === passwords[1].value));
  }
  function openBuds(scope) {
    scope.querySelectorAll("[data-part]").forEach(function (part) { part.classList.toggle("is-open", filled(part)); });
  }

  function setUp() {
    showMotion();
    openBuds(document);
    document.querySelectorAll("canvas[data-petals]").forEach(startPetals);
  }

  document.addEventListener("input", function (event) {
    var part = event.target.closest("[data-part]");
    if (part) openBuds(part.parentNode);
  });
  document.addEventListener("click", function (event) {
    if (!event.target.closest("button[data-motion]")) return;
    stopped = !stopped;
    try { localStorage.setItem(KEY, stopped ? "off" : "on"); } catch (e) { /* the choice lasts for this page only */ }
    setUp();
  });
  document.addEventListener("visibilitychange", setUp);
  document.addEventListener("htmx:load", setUp);
  document.addEventListener("htmx:historyRestore", setUp);
  window.addEventListener("pageshow", setUp); // after the Back button the browser may refill the form
  reduced.addEventListener("change", setUp);
  setUp();
})();
