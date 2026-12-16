"use strict";
/* Intro, smooth scrolling and scroll effects. The page is complete without this file:
   everything here animates *from* a hidden state to what is already there.
   Uses $, el, calm, CUTOUTS, pieces, place and heroSpread from app.js. */
(() => {
  const root = document.documentElement;

  /* Scatter the pixels of a cut-out into points, centred in a w by h box. */
  function dots(image, count, w, h) {
    const scale = Math.min(w / image.naturalWidth, h / image.naturalHeight);
    const cw = Math.max(1, Math.round(image.naturalWidth * scale));
    const ch = Math.max(1, Math.round(image.naturalHeight * scale));
    const pad = Object.assign(document.createElement("canvas"), { width: cw, height: ch });
    const ctx = pad.getContext("2d", { willReadFrequently: true });
    ctx.drawImage(image, 0, 0, cw, ch);
    const { data } = ctx.getImageData(0, 0, cw, ch); // fails on file://
    const points = [];
    for (let tries = 0; points.length < count && tries < count * 30; tries++) {
      const x = Math.random() * cw;
      const y = Math.random() * ch;
      if (data[((y | 0) * cw + (x | 0)) * 4 + 3] > 150) points.push([x + (w - cw) / 2, y + (h - ch) / 2]);
    }
    return points;
  }

  const load = (name) =>
    new Promise((resolve, reject) => {
      const image = new Image();
      image.onload = () => resolve(image);
      image.onerror = reject;
      image.src = CUTOUTS[name].src;
    });

  /* A canvas of dots that flows from one animal shape into the next. */
  function cloud(canvas, names, count) {
    const ctx = canvas.getContext("2d");
    const parts = Array.from({ length: count }, () => ({
      x: Math.random(), y: Math.random(), tx: Math.random(), ty: Math.random(), drift: Math.random() * Math.PI * 2,
    }));
    let images = [];
    let shape = 0;
    let running = false;
    let w = 0;
    let h = 0;

    function aim() {
      if (!images.length || !w || !h) return;
      try {
        const points = dots(images[shape], count, w, h);
        parts.forEach((p, i) => {
          const [x, y] = points[i % points.length];
          p.tx = x / w;
          p.ty = y / h;
        });
      } catch {
        /* opened from disk: the dots stay scattered */
      }
    }
    function size() {
      const ratio = Math.min(devicePixelRatio || 1, 2);
      w = canvas.clientWidth;
      h = canvas.clientHeight;
      canvas.width = w * ratio;
      canvas.height = h * ratio;
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
      aim();
    }
    function frame(time) {
      if (!running) return;
      ctx.clearRect(0, 0, w, h);
      parts.forEach((p, i) => {
        p.x += (p.tx - p.x) * (0.03 + (i % 7) * 0.006);
        p.y += (p.ty - p.y) * (0.03 + (i % 5) * 0.008);
        ctx.fillStyle = i % 3 ? "#c5d4e8" : "#dff4a6";
        ctx.fillRect(p.x * w + Math.sin(time / 700 + p.drift) * 1.6, p.y * h + Math.cos(time / 900 + p.drift) * 1.6, 2, 2);
      });
      requestAnimationFrame(frame);
    }
    const ready = Promise.all(names.map(load)).then((all) => {
      images = all;
      size();
    });
    addEventListener("resize", size);
    return {
      ready,
      size,
      show(index) {
        if (index === shape) return;
        shape = index;
        aim();
      },
      run(on) {
        if (on === running) return;
        running = on;
        if (on) {
          if (!w) size();
          requestAnimationFrame(frame);
        }
      },
    };
  }

  /* Finale: the animals circle the last card. */
  (function orbit() {
    const field = $("orbit");
    const names = ["bear_01", "deer_01", "leopard_night_02", "monkey_03", "wild_boar_03", "tiger_cub",
      "elephant_01", "monkey_02", "leopard_01", "deer_03", "bear_03", "wild_boar_01"];
    const ring = names.map((name, i) => {
      const image = el("img", { src: CUTOUTS[name].src, alt: "" });
      field.append(image);
      return { image, angle: (i / names.length) * Math.PI * 2 };
    });
    let visible = false;
    let last = 0;
    function draw(time) {
      const dt = Math.min(0.05, (time - last) / 1000);
      last = time;
      const w = field.clientWidth;
      const h = field.clientHeight;
      const size = Math.min(210, Math.max(80, w * 0.14));
      ring.forEach((item) => {
        if (!calm) item.angle += 0.05 * dt;
        const x = w / 2 + Math.cos(item.angle) * (w / 2 - size / 2) - size / 2;
        const y = h / 2 + Math.sin(item.angle) * (h / 2 - size / 2) - size / 2;
        item.image.style.cssText = `width:${size}px;height:${size}px;transform:translate3d(${x}px,${y}px,0)`;
      });
      if (visible && !calm) requestAnimationFrame(draw);
    }
    new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting;
      if (visible) requestAnimationFrame(draw);
    }).observe(field);
  })();

  /* How it works: the cloud changes shape as each step scrolls past. */
  const shapes = ["elephant_01", "leopard_night_02", "bear_01"];
  const stage = cloud($("particles"), shapes, innerWidth < 700 ? 1100 : 2200);
  new IntersectionObserver(([entry]) => stage.run(entry.isIntersecting && !calm)).observe($("particles"));
  const steps = [...document.querySelectorAll(".step")];
  const stepWatch = new IntersectionObserver(
    (entries) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        const index = steps.indexOf(entry.target);
        stage.show(index);
        $("latin").textContent = CUTOUTS[shapes[index]].species;
        steps.forEach((step, i) => step.classList.toggle("on", i === index));
      }
    },
    { rootMargin: "-55% 0px -35% 0px" },
  );
  steps.forEach((step) => stepWatch.observe(step));

  /* Without the libraries, or with reduced motion, stop here. */
  const intro = $("intro-film");
  if (calm || !window.gsap || !window.ScrollTrigger) {
    intro.hidden = true;
    $("replay-intro").hidden = true;
    return;
  }
  gsap.registerPlugin(ScrollTrigger);

  let lenis = null;
  if (window.Lenis) {
    lenis = new Lenis({ lerp: 0.085 });
    root.classList.add("lenis-on");
    lenis.on("scroll", ScrollTrigger.update);
    gsap.ticker.add((time) => lenis.raf(time * 1000));
    gsap.ticker.lagSmoothing(0);
    $("log").setAttribute("data-lenis-prevent", "");
    document.querySelectorAll('a[href^="#"]').forEach((link) =>
      link.addEventListener("click", (event) => {
        const id = link.getAttribute("href");
        const target = id === "#" || id === "#top" ? 0 : document.querySelector(id);
        if (target === null) return;
        event.preventDefault();
        lenis.scrollTo(target, { duration: 1.4 });
      }),
    );
  }

  /* Headline: letters rise one after another, read out as one sentence. */
  const headline = document.querySelector(".hero h1");
  headline.setAttribute("aria-label", headline.textContent.replace(/\s+/g, " ").trim());
  (function split(node) {
    for (const child of [...node.childNodes]) {
      if (child.nodeType !== Node.TEXT_NODE) {
        split(child);
        continue;
      }
      const words = child.textContent.split(/(\s+)/).map((word) => {
        if (!word.trim()) return document.createTextNode(word);
        const box = el("span", { className: "word-box", ariaHidden: "true" });
        box.append(...[...word].map((c) => el("span", { className: "char", textContent: c })));
        return box;
      });
      child.replaceWith(...words);
    }
  })(headline);

  const enter = gsap.timeline({ paused: true })
    .from(".hero .char", { yPercent: 110, duration: 0.9, stagger: 0.025, ease: "expo.out" }, 0.1)
    .from(".hero-copy > :not(h1)", { y: 24, autoAlpha: 0, duration: 0.8, stagger: 0.08, ease: "expo.out" }, 0.4)
    .from("#wild", { scale: 0.35, autoAlpha: 0, duration: 1.6, ease: "expo.out" }, 0);

  /* Intro film: dots become animals, then the page opens. */
  const film = cloud($("intro-dots"), ["wild_boar_03", "leopard_night_02", "elephant_01", "bear_01"], innerWidth < 700 ? 1200 : 2600);
  const captions = ["A camera is watching.", "Something moves.", "It gets a box.", "It gets a name."];
  let reel = null;

  function finish() {
    reel?.kill();
    film.run(false);
    intro.hidden = true;
    lenis?.start();
    enter.play(0);
    try { sessionStorage.setItem("nw-intro", "1"); } catch { /* private mode */ }
  }

  function play() {
    reel?.kill();
    intro.hidden = false;
    lenis?.scrollTo(0, { immediate: true, force: true });
    lenis?.stop();
    enter.pause(0);
    gsap.set(intro, { clipPath: "circle(150% at 50% 50%)" });
    gsap.set("#intro-end", { autoAlpha: 0 });
    gsap.set(".intro-stage", { autoAlpha: 1 });
    film.size();
    film.run(true);
    const count = { s: 0 };
    reel = gsap.timeline({ onComplete: finish });
    captions.forEach((text, i) => {
      reel.call(() => {
        $("intro-cap").textContent = text;
        film.show(i);
        intro.querySelectorAll(".axis li").forEach((li, n) => li.classList.toggle("on", n <= i));
      }, null, i * 1.2 + 0.01);
    });
    reel
      .fromTo(".axis .head", { scaleX: 0 }, { scaleX: 1, duration: 4.4, ease: "none" }, 0)
      .fromTo(count, { s: 0 }, {
        s: 4, duration: 4.4, ease: "none",
        onUpdate: () => { $("intro-count").textContent = count.s.toFixed(1); },
      }, 0)
      .to(".intro-stage", { autoAlpha: 0, duration: 0.5 }, 4.8)
      .to("#intro-end", { autoAlpha: 1, duration: 0.3 }, 5.1)
      .fromTo("#intro-end .rise span", { yPercent: 110 }, { yPercent: 0, duration: 0.8, stagger: 0.08, ease: "expo.out" }, 5.1)
      .to(intro, { clipPath: "circle(0% at 50% 50%)", duration: 0.9, ease: "expo.inOut" }, 6.6);
    $("skip").focus();
  }

  $("skip").addEventListener("click", finish);
  addEventListener("keydown", (event) => { if (event.key === "Escape" && !intro.hidden) finish(); });
  $("replay-intro").addEventListener("click", play);

  let seen = false;
  try { seen = sessionStorage.getItem("nw-intro") === "1"; } catch { /* private mode */ }
  if (seen || location.hash) enter.play(0);
  else {
    intro.hidden = false;
    film.ready.then(play, finish);
  }

  /* Hero: pinned while the animals fly outwards. */
  gsap.timeline({
    scrollTrigger: { trigger: ".hero", start: "top top", end: "+=70%", pin: true, scrub: 1 },
  })
    .fromTo(heroSpread, { value: 1 }, {
      value: 2.1, ease: "power1.in", immediateRender: false,
      onUpdate: () => pieces.forEach((p) => place(p, 0)),
    }, 0)
    .fromTo(".hero-copy", { opacity: 1, scale: 1 }, { opacity: 0, scale: 0.86, immediateRender: false }, 0);

  /* Statement: words light up as you read down. */
  const statement = document.querySelector(".intro p");
  statement.innerHTML = statement.textContent.trim().split(/\s+/).map((w) => `<span>${w}</span>`).join(" ");
  gsap.fromTo(statement.children, { opacity: 0.15 }, {
    opacity: 1, stagger: 0.1,
    scrollTrigger: { trigger: statement, start: "top 85%", end: "bottom 45%", scrub: true },
  });

  /* Stats strips: faster while you scroll, one of them backwards. */
  const back = $("marquee-back");
  back.append(...[...back.children].map((li) => li.cloneNode(true)));
  if (lenis) {
    const strips = [...document.querySelectorAll(".marquee ul")];
    lenis.on("scroll", ({ velocity }) => {
      const rate = 1 + Math.min(6, Math.abs(velocity) / 6);
      strips.forEach((strip) => strip.getAnimations().forEach((a) => { a.playbackRate = rate; }));
    });
  }

  /* Panels open out, headings rise, big claims wipe in, pictures pop. */
  for (const panel of document.querySelectorAll(".how, .finale")) {
    gsap.fromTo(panel, { clipPath: "inset(6% 3% 0% 3% round 8px)" }, {
      clipPath: "inset(0% 0% 0% 0% round 0px)", ease: "none",
      scrollTrigger: { trigger: panel, start: "top bottom", end: "top 25%", scrub: true },
    });
  }
  for (const heading of document.querySelectorAll("main h2:not(#miss, .finale footer h2)")) {
    gsap.from(heading, { y: 80, autoAlpha: 0, duration: 1.2, ease: "expo.out", scrollTrigger: { trigger: heading, start: "top 90%" } });
  }
  for (const line of document.querySelectorAll("[data-wipe]")) {
    gsap.fromTo(line, { clipPath: "inset(0 100% 0 0)" }, {
      clipPath: "inset(0 0% 0 0)", duration: 1, ease: "expo.inOut", scrollTrigger: { trigger: line, start: "top 88%" },
    });
  }
  for (const picture of document.querySelectorAll(".claim figure")) {
    gsap.from(picture, { scale: 0.3, rotation: -20, autoAlpha: 0, duration: 1.2, ease: "back.out(1.6)", scrollTrigger: { trigger: picture, start: "top 85%" } });
  }

  /* Watch list: on a wide screen, scrolling down moves the cards sideways. */
  gsap.matchMedia().add("(min-width: 961px)", () => {
    const cards = $("cards");
    root.classList.add("pin-cards");
    const distance = () => Math.max(0, cards.scrollWidth - innerWidth);
    gsap.to(cards, {
      x: () => -distance(), ease: "none",
      scrollTrigger: { trigger: "#animals", start: "top top", end: () => `+=${distance()}`, pin: true, scrub: 1, invalidateOnRefresh: true },
    });
    return () => root.classList.remove("pin-cards");
  });

  /* Results: the big number lands and counts up, the bars fill. */
  gsap.from(".score", { scale: 2.6, autoAlpha: 0, duration: 1.1, ease: "expo.out", scrollTrigger: { trigger: ".score", start: "top 80%" } });
  const tally = { n: 0 };
  gsap.to(tally, {
    n: 18, duration: 1.6, ease: "power2.out", snap: { n: 1 },
    onUpdate: () => { $("score-n").textContent = tally.n; },
    scrollTrigger: { trigger: ".score", start: "top 80%" },
  });
  for (const bar of document.querySelectorAll(".meter i")) {
    gsap.from(bar, { scaleX: 0, transformOrigin: "left", duration: 1.2, ease: "expo.out", scrollTrigger: { trigger: bar, start: "top 90%" } });
  }

  const line = document.querySelector("#chart .line");
  if (line) {
    const length = line.getTotalLength();
    gsap.fromTo(line, { strokeDasharray: length, strokeDashoffset: length }, {
      strokeDashoffset: 0, ease: "none",
      scrollTrigger: { trigger: "#chart", start: "top 80%", end: "bottom 55%", scrub: 1 },
    });
  }

  /* "It can still miss a leopard": scattered letters come together. */
  const miss = $("miss");
  miss.setAttribute("aria-label", miss.textContent);
  miss.innerHTML = miss.textContent.split(" ").map((word) =>
    `<span class="word-box" aria-hidden="true">${[...word].map((c) => `<span class="char">${c}</span>`).join("")}</span>`).join(" ");
  gsap.fromTo(miss.querySelectorAll(".char"), {
    x: () => gsap.utils.random(-0.4, 0.4) * innerWidth,
    y: () => gsap.utils.random(-220, 220),
    rotation: () => gsap.utils.random(-90, 90),
    opacity: 0,
  }, {
    x: 0, y: 0, rotation: 0, opacity: 1, ease: "power3.out",
    scrollTrigger: { trigger: miss, start: "top 95%", end: "top 45%", scrub: 0.6, invalidateOnRefresh: true },
  });

  /* Thin progress line under the menu bar. */
  gsap.to("#progress", { scaleX: 1, ease: "none", scrollTrigger: { start: 0, end: "max", scrub: true } });

  addEventListener("load", () => ScrollTrigger.refresh());
})();
