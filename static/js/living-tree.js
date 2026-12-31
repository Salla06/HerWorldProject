/* The cherry tree on Log in and Join (templates/accounts/_auth_base.html), on a learner's Home
 * (templates/learning/_tree.html) and on the welcome page (templates/core/home.html).
 *
 * 1. Petals: a few petals leave the branches, swing down like a leaf, rest on the ground and fade.
 * 2. "Stop movement" button: stops the petals and the swaying tree, and remembers the choice.
 * 3. Join form: the bud beside each part opens when that part is filled in. Decoration only: it
 *    never blocks the form, and the server checks every answer.
 * 4. Learner's Home: choosing a topic on the tree shows it in the panel below (from 1200px; on
 *    smaller screens topics are plain links), and a topic that has just opened is celebrated once.
 *    The questionnaire uses the same buds, one per question.
 * 5. Welcome page: the branch beside the five steps is drawn as she scrolls. Numbered steps in a
 *    lesson colour in the same way.
 * 6. Help: choosing an answer to "What do you need?" shows only that part of the list.
 * 7. About: the 49 flowers show the figure being read.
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
  // data-petals="once": no steady fall, only the handful asked for with canvas.herworldShed(x, y).
  function startPetals(canvas) {
    if (canvas.herworldPetals) return canvas.herworldPetals();
    var ctx = canvas.getContext("2d");
    var most = canvas.getAttribute("data-petals") === "once" ? 0 : MAX_PETALS;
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

    function add(x, y, push) {
      petals.push({
        x: x, y: y, vx: between(-push, push), vy: between(-push, push / 4),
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
      p.vx *= Math.exp(-dt * 2);
      p.vy *= Math.exp(-dt * 2);
      p.x += (swing * p.swing + wind + p.vx) * dt;
      p.y += (p.fall * (1.25 - .55 * Math.abs(swing)) + p.vy) * dt;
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
      if (petals.length < most && next < 0) { add(width * between(.02, .9), height * between(.05, .32), 0); next = between(.5, 1.6); }
      petals = petals.filter(function (p) { return p.rest < REST_SECONDS && p.x < width; });
      petals.forEach(function (p) { move(p, dt); draw(p); });
      if (!most && !petals.length) { running = false; return; }
      requestAnimationFrame(frame);
    }

    function run() {
      if (running || (!most && !petals.length) || still() || document.hidden || !visible) return;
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
    canvas.herworldShed = function (x, y) {
      if (still()) return;
      for (var i = 0; i < 22; i++) add(x, y, 120);
      run();
    };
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
    var texts = Array.from(part.querySelectorAll("textarea"));
    return answers.every(function (i) { return i.checkValidity(); }) &&
      texts.every(function (i) { return i.value.trim(); }) &&
      (!goals.length || goals.some(function (i) { return i.checked; })) &&
      (passwords.length < 2 || (passwords[0].value.length >= 8 && passwords[0].value === passwords[1].value));
  }
  function openBuds(scope) {
    scope.querySelectorAll("[data-part]").forEach(function (part) { part.classList.toggle("is-open", filled(part)); });
  }

  /* ---- Learner's Home ---- */
  var wide = matchMedia("(min-width: 1200px)");
  function pickers() { return Array.from(document.querySelectorAll("[data-pick]")); }
  function pick(link) {
    pickers().forEach(function (other) {
      other.setAttribute("aria-pressed", other === link ? "true" : "false");
      document.getElementById(other.getAttribute("data-pick")).hidden = other !== link;
    });
  }
  // On the drawing a topic is a button for the panel; in the list it is an ordinary link.
  function setPickers() {
    pickers().forEach(function (link) {
      if (wide.matches) {
        link.setAttribute("role", "button");
        link.setAttribute("aria-controls", link.getAttribute("data-pick"));
        link.setAttribute("aria-pressed", String(!document.getElementById(link.getAttribute("data-pick")).hidden));
      } else {
        ["role", "aria-controls", "aria-pressed"].forEach(function (name) { link.removeAttribute(name); });
      }
    });
  }
  // A light runs from the topic she passed to the one it opened, then petals fly.
  function celebrate() {
    var node = document.querySelector(".node[data-change=opened]:not([data-played])");
    if (!node || still()) return;
    node.setAttribute("data-played", "");
    var from = document.querySelector('.node[data-topic="' + node.getAttribute("data-after") + '"]');
    var sap = document.querySelector(".sap");
    if (wide.matches && from && from.dataset.x && node.dataset.x) {
      var x1 = +from.dataset.x, y1 = +from.dataset.y, x2 = +node.dataset.x, y2 = +node.dataset.y;
      sap.firstElementChild.setAttribute("d", "M" + x1 + " " + y1 + "Q" + ((x1 + x2) / 2 - 70) + " " + (Math.max(y1, y2) + 20) + " " + x2 + " " + y2);
      sap.classList.add("go");
    }
    setTimeout(function () {
      var canvas = document.querySelector("canvas[data-petals=once]");
      if (!canvas || !node.isConnected) return;
      var a = node.querySelector("svg").getBoundingClientRect(), c = canvas.getBoundingClientRect();
      canvas.herworldShed(a.left - c.left + a.width / 2, a.top - c.top + a.height / 2);
    }, 1900);
  }

  /* ---- Welcome page and numbered steps in lessons: the branch grows as she scrolls ---- */
  // It only ever grows: scrolling back up leaves it as it is.
  function growBranches() { document.querySelectorAll("[data-branch]").forEach(growBranch); }
  function growBranch(branch) {
    if (still()) { branch.classList.remove("is-growing"); return; }
    var box = branch.getBoundingClientRect();
    var length = Math.max(branch.herworldGrown || 0, Math.min(box.height + 40, innerHeight * .78 - box.top));
    branch.herworldGrown = length;
    branch.style.setProperty("--grown", length + "px");
    branch.classList.add("is-growing");
    Array.from(branch.children).forEach(function (step) {
      if (step.offsetTop + 110 < length) step.classList.add("is-open");
    });
  }
  var waiting = false;
  function onScroll() {
    if (waiting) return;
    waiting = true;
    requestAnimationFrame(function () { waiting = false; growBranches(); readFigure(); });
  }

  /* ---- A certificate she has just created: petals fall from its branch, once ---- */
  function shedForCertificate() {
    var canvas = document.querySelector("canvas[data-shed]");
    if (!canvas || still()) return;
    canvas.removeAttribute("data-shed");
    [[.1, .3], [.3, .16], [.55, .08]].forEach(function (at, i) {
      setTimeout(function () {
        if (canvas.isConnected) canvas.herworldShed(canvas.clientWidth * at[0], canvas.clientHeight * at[1]);
      }, 500 + i * 500);
    });
  }

  /* ---- About: the flowers show the figure nearest the middle of the screen ---- */
  function readFigure() {
    var field = document.querySelector("[data-figure]");
    if (!field) return;
    // On a phone the flowers stay at the top, so the reading line is lower.
    var line = innerHeight * (matchMedia("(min-width: 900px)").matches ? .5 : .72), best = 1, nearest = Infinity;
    document.querySelectorAll("[data-figure-text]").forEach(function (text) {
      var box = text.getBoundingClientRect(), distance = Math.abs(box.top + box.height / 2 - line);
      if (distance < nearest) { nearest = distance; best = text.getAttribute("data-figure-text"); }
    });
    if (field.getAttribute("data-figure") !== best) field.setAttribute("data-figure", best);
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
    title.scrollIntoView({ behavior: still() ? "auto" : "smooth" });
  }

  function setUp() {
    showMotion();
    growBranches();
    readFigure();
    showNeed(location.hash.slice(1));
    openBuds(document);
    document.querySelectorAll("canvas[data-petals]").forEach(startPetals);
    setPickers();
    celebrate();
    shedForCertificate();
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
  document.addEventListener("click", function (event) {
    var answer = event.target.closest && event.target.closest("[data-need]");
    if (answer && !event.ctrlKey && !event.metaKey && !event.shiftKey) choose(event, answer);
  }, true);
  // Capture phase: before htmx turns the click into a page change. Ctrl or Cmd click still opens a tab.
  document.addEventListener("click", function (event) {
    var link = event.target.closest && event.target.closest("[data-pick]");
    if (!link || !wide.matches || event.ctrlKey || event.metaKey || event.shiftKey) return;
    event.preventDefault();
    event.stopPropagation();
    pick(link);
  }, true);
  document.addEventListener("keydown", function (event) {
    var answer = event.key === " " && event.target.closest("[data-need]");
    if (answer) { choose(event, answer); return; }
    if (event.key !== " " || !wide.matches || !event.target.closest("[data-pick]")) return;
    event.preventDefault();
    pick(event.target.closest("[data-pick]"));
  });
  document.addEventListener("animationend", function (event) {
    if (event.animationName === "title-rise" && event.target.matches(":last-child")) root.classList.add("title-shown");
  });
  addEventListener("scroll", onScroll, { passive: true });
  addEventListener("resize", onScroll);
  wide.addEventListener("change", setUp);
  document.addEventListener("visibilitychange", setUp);
  document.addEventListener("htmx:load", setUp);
  document.addEventListener("htmx:historyRestore", setUp);
  window.addEventListener("pageshow", setUp); // after the Back button the browser may refill the form
  reduced.addEventListener("change", setUp);
  setUp();
})();
