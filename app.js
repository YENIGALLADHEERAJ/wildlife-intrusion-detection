"use strict";

const { items } = window.DATA;
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const $ = (id) => document.getElementById(id);

// What to say about each sample once the model has looked at it.
const NOTES = {
  leopard_01: "No alert. The model missed this leopard, which is one of its two misses.",
  night_01: "A false alarm: this small animal is not on the watch list.",
  none_dog_01: "No alert. A pet dog is ignored.",
  none_cow_02: "No alert. Cattle are ignored.",
  none_field_02: "No alert. Nothing but seedlings.",
  none_video_01: "No alert. A cow is livestock, so it is ignored.",
  elephant_03: "Some of these elephants are too small for the model to name.",
};

function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
}

/* A camera feed: media, detection boxes, alert banner and status line. */
function feed(stage, onAlert) {
  let token = 0;
  let video = null;

  function show(item, { dim = false } = {}) {
    const mine = ++token;
    video?.pause();
    video = null;
    stage.classList.remove("alarm");
    stage.style.aspectRatio = item.ratio;
    stage.style.width = `min(100%, ${(74 * item.ratio).toFixed(1)}vh)`;

    const layer = el("div");
    const banner = el("div", { className: "banner" });
    const clock = el("span", { textContent: item.type === "video" ? "0:00" : "PHOTO" });
    const hud = el("div", { className: "hud" }, el("span", { textContent: item.title }), clock);

    let media;
    if (item.type === "video") {
      media = video = el("video", {
        src: item.src, poster: item.poster ?? "", muted: true, loop: true,
        playsInline: true, autoplay: !calm, preload: "auto",
      });
      media.setAttribute("aria-label", item.title);
    } else {
      media = el("img", { src: item.src, alt: item.title });
    }
    if (dim) media.classList.add("dim");
    stage.replaceChildren(media, layer, banner, hud);

    const draw = (boxes) => {
      const key = JSON.stringify(boxes);
      if (layer.dataset.key === key) return;
      const fresh = layer.childElementCount === 0;
      layer.dataset.key = key;
      layer.replaceChildren(...boxes.map(({ name, box: [x, y, w, h], score }) => {
        const node = el("div", { className: "box" }, el("span", { textContent: `${name} ${Math.round(score * 100)}%` }));
        node.style.cssText = `left:${x * 100}%;top:${y * 100}%;width:${w * 100}%;height:${h * 100}%`;
        if (y < 0.16) node.classList.add("low");
        if (x > 0.6) node.classList.add("right");
        if (!fresh) node.style.animation = "none";
        return node;
      }));
    };

    const raise = (name) => {
      banner.textContent = `Warning: ${name}`;
      stage.classList.add("alarm");
      onAlert?.(name, item);
    };

    if (item.type === "photo") {
      const reveal = () => {
        if (mine !== token) return;
        draw(item.boxes);
        item.alerts.forEach((a) => raise(a.name));
      };
      if (calm) reveal();
      else {
        stage.append(el("div", { className: "scan" }));
        setTimeout(reveal, 650);
      }
      return;
    }

    let fired = new Set();
    let last = 0;
    const tick = () => {
      if (mine !== token) return;
      const now = video.currentTime;
      if (now < last) { // the clip looped
        fired = new Set();
        stage.classList.remove("alarm");
      }
      last = now;
      const frame = item.timeline.findLast((f) => f.t <= now + 0.05);
      draw(now > 0 && frame ? frame.boxes : []);
      item.alerts.forEach((a, i) => {
        if (now >= a.t && !fired.has(i)) { fired.add(i); raise(a.name); }
      });
      clock.textContent = `0:${String(Math.floor(now)).padStart(2, "0")}`;
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }

  return { show, video: () => video };
}

/* Siren, only when the visitor turns it on. */
let audio = null;
function siren() {
  if ($("sound").getAttribute("aria-pressed") !== "true") return;
  audio ??= new AudioContext();
  const osc = audio.createOscillator();
  const gain = audio.createGain();
  const start = audio.currentTime;
  osc.type = "square";
  gain.gain.value = 0.05;
  for (let i = 0; i < 6; i++) osc.frequency.setValueAtTime(i % 2 ? 1200 : 800, start + i * 0.3);
  osc.connect(gain).connect(audio.destination);
  osc.start(start);
  osc.stop(start + 1.8);
}

const { CUTOUTS } = window;

/* Hero: animals and leaves circle the headline. Grab one to throw it. */
const hero = document.querySelector(".hero");
const wild = $("wild");
// Always open on the first screen, so the animals are what a visitor sees first.
if (!location.hash) history.scrollRestoration = "manual";
const tag = $("tag");
const pieces = [];
let held = null;
let paused = calm;

// Our own tropical leaves: a palm frond of tapering leaflets, or a broad split leaf.
function leaf(index) {
  const id = `leaf${index}`;
  const [dark, light, vein] = [["#0b4a45", "#2f9c5c", "#dff4a6"], ["#14603f", "#7fbf5a", "#f2d577"],
    ["#0f5a4f", "#3fae86", "#f6c95c"]][index % 3];
  const fill = `<defs><linearGradient id="${id}" x1="0" y1="1" x2="1" y2="0"><stop offset="0" stop-color="${dark}"/><stop offset="1" stop-color="${light}"/></linearGradient></defs>`;
  let shape = "";
  if (index % 4 !== 2) {
    for (let i = 0; i < 13; i++) {
      const t = i / 13;
      const x = 14 + t * 150;
      const y = 172 - t * 150 - Math.sin(t * Math.PI) * 26;
      const long = 30 + Math.sin((t + 0.08) * Math.PI) * 58;
      for (const side of [-1, 1]) {
        shape += `<path transform="translate(${x} ${y}) rotate(${-45 + side * (58 - t * 26)})" fill="url(#${id})" d="M0 0C10 ${-9 * side} ${long * 0.55} ${-13 * side} ${long} 0C${long * 0.6} ${5 * side} ${long * 0.25} ${7 * side} 0 0Z"/>`;
      }
    }
    shape += `<path d="M6 180Q70 70 176 14" fill="none" stroke="${vein}" stroke-width="3" stroke-linecap="round"/>`;
  } else {
    shape = `<g transform="translate(20 0) scale(.78 1)"><path fill="url(#${id})" d="M98 176C40 170 6 122 12 76C16 40 48 12 98 6C148 12 182 40 186 76C192 100 180 120 164 130L128 112L156 140C142 156 128 166 118 170L108 138L104 176Z M14 96L62 100L18 116Z M184 66L138 82L186 90Z"/>`;
    for (const [x, y] of [[36, 52], [30, 92], [46, 138], [162, 48], [176, 92], [146, 142]]) {
      shape += `<path d="M99 ${y + 18}Q${(99 + x) / 2} ${y - 4} ${x} ${y}" fill="none" stroke="${vein}" stroke-width="1.6" opacity=".8"/>`;
    }
    shape += `<path d="M99 184Q102 90 98 14" fill="none" stroke="${vein}" stroke-width="3" stroke-linecap="round"/></g>`;
  }
  return `<svg viewBox="0 0 190 190">${fill}${shape}</svg>`;
}

// reach: how far out (fraction of the half-screen), size as a fraction of the screen's shorter side,
// speed in radians a second
const RINGS = [
  { reach: 0.66, size: 0.17, speed: -0.02, count: 5 },
  { reach: 1.14, size: 0.3, speed: 0.012, plants: true, count: 16 },
  { reach: 1, size: 0.23, speed: 0.016, count: 13 },
];
const heroSpread = { value: 1 };
// Every animal appears once. The decor_ ones are not on the watch list.
const ORDER = ["deer_01", "decor_kingfisher_1", "monkey_03", "decor_lemur_2", "tiger_cub",
  "decor_turtle_1", "wild_boar_03", "decor_crocodile_2", "deer_03", "leopard_01", "decor_buffalo_1",
  "decor_giraffe_3", "bear_01", "leopard_night_02", "elephant_01", "decor_rhino_2", "bear_03", "wild_boar_01"];

let next = 0;
RINGS.forEach((ring, r) => {
  for (let i = 0; i < ring.count; i++) {
    const node = el("div", { className: ring.plants ? "piece plant" : "piece animal" });
    let animal = null;
    if (ring.plants) node.innerHTML = leaf(i);
    else {
      animal = CUTOUTS[ORDER[next % ORDER.length]];
      node.append(el("img", { src: animal.src, alt: "", draggable: false }));
      if (next % 3 === 1) node.firstChild.style.scale = "-1 1";
      next++;
    }
    node.style.zIndex = r;
    wild.append(node);
    pieces.push({ node, ring, animal, z: r, angle: (i / ring.count) * Math.PI * 2 + r * 0.45,
      vary: 0.86 + ((i * 37 + r * 11) % 10) / 34, free: false, x: 0, y: 0, vx: 0, vy: 0, turn: 0, spin: 0 });
  }
});

let width = 0;
let height = 0;
function resize() {
  width = hero.clientWidth;
  height = hero.clientHeight;
  // A phone screen is tall and narrow, so size from the width with a little extra.
  const base = Math.min(height, width * 1.25);
  for (const p of pieces) {
    p.size = p.ring.size * p.vary * base;
    p.node.style.width = p.node.style.height = `${p.size}px`;
  }
}

// Where a piece belongs: a walk around a rectangle. A reach of 1 touches the screen edge
// from inside, so animals are always fully visible; leaves may hang over it.
function home(p) {
  const inset = p.animal ? p.size / 2 + 4 : 0;
  const ax = (width / 2 - inset) * p.ring.reach * heroSpread.value;
  const ay = (height / 2 - inset) * p.ring.reach * heroSpread.value;
  let along = ((((p.angle / (Math.PI * 2)) % 1) + 1) % 1) * 4 * (ax + ay);
  let x, y;
  if (along < 2 * ax) [x, y] = [along - ax, -ay];
  else if ((along -= 2 * ax) < 2 * ay) [x, y] = [ax, along - ay];
  else if ((along -= 2 * ay) < 2 * ax) [x, y] = [ax - along, ay];
  else [x, y] = [-ax, ay - (along - 2 * ax)];
  return [width / 2 + x - p.size / 2, height / 2 + y - p.size / 2];
}

function fly(p, dt) {
  if (p === held) return;
  p.vy += 2000 * dt;
  p.x += p.vx * dt;
  p.y += p.vy * dt;
  p.turn += p.spin * dt;
  const right = width - p.size;
  const floor = height - p.size;
  if (p.x < 0 || p.x > right) { p.x = Math.min(Math.max(p.x, 0), right); p.vx *= -0.7; p.spin *= -0.8; }
  if (p.y < 0) { p.y = 0; p.vy *= -0.6; }
  if (p.y > floor) {
    p.y = floor;
    p.vy = Math.abs(p.vy) < 90 ? 0 : p.vy * -0.6;
    p.vx *= 0.86;
    p.spin *= 0.7;
  }
  p.age += dt;
  p.still = Math.abs(p.vx) + Math.abs(p.vy) < 40 ? p.still + dt : 0;
  if (p.still > 1.2 || p.age > 6) p.back = Math.min(1, p.back + dt / 1.1); // glide home
}

function place(p, dt) {
  p.angle += p.ring.speed * dt;
  let [x, y] = home(p);
  let turn = p.animal ? Math.sin(p.angle * 9) * 4 : (p.angle * 180) / Math.PI;
  y += p.animal ? Math.sin(p.angle * 23) * 6 : 0; // a gentle bob
  if (p.free) {
    fly(p, dt);
    const ease = p.back < 0.5 ? 2 * p.back ** 2 : 1 - (-2 * p.back + 2) ** 2 / 2;
    x = p.x + (x - p.x) * ease;
    y = p.y + (y - p.y) * ease;
    turn = p.turn * (1 - ease);
    if (p.back >= 1) { p.free = false; p.node.style.zIndex = p.z; }
  }
  p.atX = x;
  p.atY = y;
  p.node.style.transform = `translate3d(${x}px, ${y}px, 0) rotate(${turn}deg)`;
}

function lift(p) {
  Object.assign(p, { free: true, x: p.atX, y: p.atY, vx: 0, vy: 0, turn: 0, spin: 0, age: 0, still: 0, back: 0 });
  p.node.style.zIndex = 9; // above the headline while it flies
}

function toss(p) {
  p.vx = (Math.random() - 0.5) * 900;
  p.vy = -900 - Math.random() * 400;
  p.spin = p.vx * 0.25;
}

const pieceAt = (target) => pieces.find((p) => p.animal && p.node === target.closest?.(".animal"));
let press = null;

wild.addEventListener("pointerdown", (event) => {
  const piece = pieceAt(event.target);
  if (!piece || event.button > 0) return;
  press = { piece, x: event.clientX, y: event.clientY, lastX: event.clientX, lastY: event.clientY, at: event.timeStamp, moved: false };
  if (event.pointerType !== "touch" && !calm) {
    event.preventDefault();
    lift(piece);
    held = piece;
    piece.node.classList.add("held");
    if (paused) setPaused(false); // a throw needs the clock running
  }
});

addEventListener("pointermove", (event) => {
  if (held && press) {
    const dt = Math.max(8, event.timeStamp - press.at) / 1000;
    const dx = event.clientX - press.lastX;
    const dy = event.clientY - press.lastY;
    held.x += dx;
    held.y += dy;
    held.turn += dx * 0.08;
    held.vx = held.vx * 0.6 + (dx / dt) * 0.4;
    held.vy = held.vy * 0.6 + (dy / dt) * 0.4;
    Object.assign(press, { lastX: event.clientX, lastY: event.clientY, at: event.timeStamp, moved: true });
  }
  if (event.pointerType === "mouse") {
    // The name label follows the cursor.
    const piece = held ?? pieceAt(event.target);
    tag.classList.toggle("on", Boolean(piece));
    if (!piece) return;
    tag.textContent = piece.animal.species;
    const x = event.clientX + 16 + tag.offsetWidth > innerWidth ? event.clientX - 16 - tag.offsetWidth : event.clientX + 16;
    tag.style.transform = `translate(${x}px, ${Math.min(event.clientY + 16, innerHeight - 40)}px)`;
  }
});

addEventListener("pointerup", (event) => {
  if (!press) return;
  const { piece, moved, x, y } = press;
  press = null;
  if (event.pointerType === "touch") {
    if (Math.hypot(event.clientX - x, event.clientY - y) > 10) return;
    tag.textContent = piece.animal.species;
    tag.style.transform = `translate(${Math.max(8, event.clientX - 60)}px, ${event.clientY - 48}px)`;
    tag.classList.add("on");
    setTimeout(() => tag.classList.remove("on"), 1400);
    if (calm) return;
    if (paused) setPaused(false);
    lift(piece);
    toss(piece);
  } else if (held) {
    held.node.classList.remove("held");
    held = null;
    if (!moved) toss(piece);
    else {
      const limit = (v) => Math.max(-3500, Math.min(3500, v));
      piece.vx = limit(piece.vx);
      piece.vy = limit(piece.vy);
      piece.spin = piece.vx * 0.25;
    }
  }
});
addEventListener("pointercancel", () => {
  held?.node.classList.remove("held");
  held = null;
  press = null;
});

function setPaused(value) {
  paused = value;
  $("still").textContent = paused ? "Play motion" : "Pause motion";
}
$("still").addEventListener("click", () => setPaused(!paused));
$("still").hidden = calm;
setPaused(calm);

let visible = true;
new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; }).observe(hero);
let previous = 0;
function frame(now) {
  const dt = Math.min(0.05, (now - previous) / 1000);
  previous = now;
  if (visible && !paused) pieces.forEach((p) => place(p, dt));
  requestAnimationFrame(frame);
}

resize();
pieces.forEach((p) => place(p, 0));
// The hero's size changes after the scrollbar and fonts arrive, so watch the element itself.
new ResizeObserver(() => { resize(); pieces.forEach((p) => place(p, 0)); }).observe(hero);
requestAnimationFrame(frame);

const title = document.title;
document.addEventListener("visibilitychange", () => {
  document.title = document.hidden ? "Still watching…" : title;
});

/* Replay console */
let current = null;
const logged = new Set();

const player = feed($("stage"), (name, item) => {
  $("verdict").replaceChildren(
    el("strong", { textContent: `Alert: ${name}. ` }),
    NOTES[item.id] ?? item.note ?? "A snapshot would be saved and logged.",
  );
  siren();
  const key = `${item.id}:${name}`;
  if (logged.has(key)) return; // one log row per animal and sample
  logged.add(key);
  $("log-empty").hidden = true;
  $("log").prepend(el("li", {},
    el("img", { src: item.thumb, alt: "" }),
    el("div", {},
      el("b", { textContent: name }),
      el("small", { textContent: `${new Date().toLocaleTimeString()} · ${item.title}` }),
    ),
  ));
});

function pick(item) {
  const quiet = item.alerts.length === 0;
  const note = NOTES[item.id] ?? "No alert.";
  current = item;
  if (item.type === "photo") $("verdict").textContent = "Scanning…";
  else $("verdict").textContent = quiet ? note : "Watching. The animal has to show up twice before an alert.";
  player.show(item);
  if (item.type === "photo" && quiet) {
    setTimeout(() => {
      if (current === item) $("verdict").textContent = note;
    }, calm ? 0 : 700);
  }
  const video = player.video();
  $("pause").disabled = !video;
  $("pause").textContent = video && calm ? "Play" : "Pause";
  const { author, licence, page } = item.credit;
  Object.assign($("credit"), { href: page, textContent: `${author} · ${licence}` });
  document.querySelectorAll(".strip button").forEach((b) =>
    b.setAttribute("aria-current", String(b.dataset.id === item.id)));
}

$("strip").append(...items.map((item) => {
  const button = el("button", { type: "button" },
    el("img", { src: item.thumb, alt: "" }),
    item.type === "video" ? `Clip: ${item.title}` : item.title,
  );
  button.dataset.id = item.id;
  button.addEventListener("click", () => {
    pick(item);
    // On a phone the camera view sits above the thumbnails.
    $("stage").scrollIntoView({ block: "nearest" });
  });
  return button;
}));

$("pause").addEventListener("click", () => {
  const video = player.video();
  if (!video) return;
  if (video.paused) video.play(); else video.pause();
  $("pause").textContent = video.paused ? "Play" : "Pause";
});

$("sound").addEventListener("click", () => {
  const on = $("sound").getAttribute("aria-pressed") !== "true";
  $("sound").setAttribute("aria-pressed", String(on));
  $("sound").textContent = on ? "Siren on" : "Siren off";
  if (on) siren();
});

// Start the console once it scrolls into view, so the log stays meaningful.
new IntersectionObserver((entries, observer) => {
  if (!entries[0].isIntersecting) return;
  observer.disconnect();
  if (!current) pick(items.find((i) => i.id === "leopard_night_02"));
}, { threshold: 0.3 }).observe($("stage").parentElement);

/* Upload: the file is analysed on a Hugging Face server; boxes are drawn here. */
const SPACE = "YDHEERAJ/wildfence";
const CLIENT = "https://cdn.jsdelivr.net/npm/@gradio/client@2.9.0/dist/index.min.js";
const FILM_ICON = "data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 56 42'><rect width='56' height='42' fill='%230f3163'/><path d='M22 12l16 9-16 9z' fill='%23dff4a6'/></svg>";
let uploads = 0;

async function analyse(file) {
  const status = $("upload-status");
  const input = $("file");
  if (file.size > 40 * 1024 * 1024) {
    status.textContent = "That file is over 40 MB. Try a smaller one.";
    return;
  }
  const video = file.type.startsWith("video/");
  input.disabled = true;
  const started = Date.now();
  const clock = setInterval(() => {
    const seconds = Math.round((Date.now() - started) / 1000);
    status.textContent = seconds < 20
      ? `Analysing ${file.name}… ${seconds}s`
      : `Still working… ${seconds}s. The server can be slow to wake up.`;
  }, 500);
  try {
    const { Client, handle_file } = await import(CLIENT);
    const server = await Client.connect(SPACE);
    const { data } = await server.predict("/analyze", { path: handle_file(file) });
    const result = data[0];
    if (result.error) throw new Error(result.error);
    const src = URL.createObjectURL(file);
    const item = {
      ...result,
      id: `upload-${++uploads}`,
      title: file.name,
      src,
      thumb: video ? FILM_ICON : src,
      ratio: result.width / result.height,
      note: "Found in your file.",
    };
    current = item;
    $("verdict").textContent = item.alerts.length
      ? "Watching your clip…"
      : "No warning: none of the seven listed animals was found.";
    player.show(item);
    const playing = player.video();
    $("pause").disabled = !playing;
    $("pause").textContent = playing && calm ? "Play" : "Pause";
    $("credit").removeAttribute("href");
    $("credit").textContent = "Your file";
    document.querySelectorAll(".strip button").forEach((b) => b.setAttribute("aria-current", "false"));
    status.textContent = `Done in ${Math.round((Date.now() - started) / 1000)}s.`;
    $("stage").scrollIntoView({ block: "nearest" });
  } catch (error) {
    const message = String(error?.message ?? error);
    status.textContent = /quota/i.test(message)
      ? "The free server has reached today's limit. Try again tomorrow, or pick a sample."
      : /(Cannot open|seconds long)/.test(message)
        ? message
        : "The server could not analyse that file. It may be busy; try again in a minute.";
  } finally {
    clearInterval(clock);
    input.disabled = false;
    input.value = "";
  }
}

$("file").addEventListener("change", () => { if ($("file").files[0]) analyse($("file").files[0]); });
const view = document.querySelector(".view");
view.addEventListener("dragover", (event) => event.preventDefault());
view.addEventListener("drop", (event) => {
  event.preventDefault();
  const file = event.dataTransfer.files[0];
  if (file && !$("file").disabled) analyse(file);
});

/* Menu */
function setMenu(open) {
  $("menu").hidden = !open;
  $("menu-button").setAttribute("aria-expanded", String(open));
}
$("menu-button").addEventListener("click", () => setMenu($("menu").hidden));
$("menu").addEventListener("click", () => setMenu(false));
addEventListener("keydown", (event) => { if (event.key === "Escape") setMenu(false); });

/* The stats strip needs a second copy to loop without a gap. */
if (!calm) $("marquee").append(...[...$("marquee").children].map((li) => li.cloneNode(true)));

/* Step pictures */
document.querySelectorAll("figure[data-cut]").forEach((figure) => {
  const animal = CUTOUTS[figure.dataset.cut];
  figure.append(
    el("img", { src: animal.src, alt: "", width: animal.width, height: animal.height }),
    el("figcaption", { textContent: figure.dataset.label }),
  );
});

/* Watch list: one field sheet per animal, with its own test results. */
const SHEETS = [
  // name, latin, cut-out, accent, named, of, on video, note
  ["Elephant", "Elephas maximus", "elephant_01", "var(--rose)", 2, 3, false, "The third, seen from far above, was only \"unidentified\"."],
  ["Wild boar", "Sus scrofa", "wild_boar_01", "var(--sky)", 4, 4, true, "Three photos and a clip taken at dusk."],
  ["Monkey", "Macaca and other primates", "monkey_03", "var(--lime)", 2, 3, false, "One was only \"unidentified\"."],
  ["Deer", "Cervidae", "deer_01", "var(--amber)", 4, 4, true, "Three photos and a dashboard-camera clip."],
  ["Bear", "Ursidae", "bear_03", "var(--rose)", 3, 3, false, "All brown bears, in daylight."],
  ["Leopard", "Panthera pardus", "leopard_night_02", "var(--sky)", 1, 4, false, "The weakest: two missed, one only \"unidentified\"."],
  ["Tiger", "Panthera tigris", "tiger_cub", "var(--lime)", 2, 2, false, "Both white tigers behind a fence."],
];
const row = (term, value) => el("div", {}, el("dt", { textContent: term }), el("dd", {}, value));
$("cards").append(...SHEETS.map(([name, latin, cutName, accent, named, of, video, note], i) => {
  const animal = CUTOUTS[cutName];
  const card = el("article", { className: "card" },
    el("header", {}, el("span", { textContent: `Specimen 0${i + 1}` }), el("span", { textContent: "Wildfence field sheet" })),
    el("div", { className: "plate" }, el("img", { src: animal.src, alt: name, width: animal.width, height: animal.height })),
    el("h3", { textContent: name }),
    el("dl", {},
      row("Species", el("em", { textContent: latin })),
      row("Named", el("span", { className: "chip", textContent: `${named} of ${of}` })),
      row("Tested on", video ? "photos and video" : "photos"),
    ),
    el("p", { textContent: note }),
    el("footer", {}, el("span", { textContent: `No. 0${i + 1} / 07` }), el("em", { textContent: latin })),
  );
  card.style.setProperty("--accent", accent);
  return card;
}));

/* Results */
const STAGES = ["Found", "Named", "Seen on video"];
$("rows").append(...SHEETS.map(([name, latin, cutName, , named, of, video, note]) => {
  const bar = el("div", { className: "stage3" });
  bar.append(...[true, named > 0, video].map((on) => el("i", { className: on ? "on" : "" })));
  return el("li", {},
    el("div", { className: "title" }, el("h3", { textContent: name }), el("em", { textContent: latin })),
    el("p", { textContent: note }),
    el("div", {}, bar, el("div", { className: "labels" }, ...STAGES.map((s) => el("span", { textContent: s })))),
    el("img", { src: CUTOUTS[cutName].src, alt: "" }),
  );
}));

$("bars").append(...[...SHEETS].sort((a, b) => b[4] / b[5] - a[4] / a[5]).map(([name, , , accent, named, of]) => {
  const fill = el("i");
  fill.style.cssText = `width:${(100 * named) / of}%;--fill:${accent}`;
  return el("li", {}, el("b", { textContent: `${named}/${of}` }),
    el("div", {}, el("div", { className: "meter" }, fill), el("span", { textContent: name })));
}));

(function chart() {
  const clip = items.find((i) => i.id === "boar_video_01");
  const counts = clip.timeline.map((f) => [f.t, f.boxes.length]);
  const end = counts.at(-1)[0];
  const top = Math.max(...counts.map((c) => c[1]));
  const x = (t) => 30 + (t / end) * 505;
  const y = (n) => 250 - (n / top) * 220;
  let out = "";
  for (let n = 0; n <= top; n++) out += `<path class="grid" d="M30 ${y(n)}H550"/><text x="8" y="${y(n) + 4}">${n}</text>`;
  for (let t = 0; t <= end; t += 3) out += `<text x="${x(t) - 6}" y="274">${t}s</text>`;
  out += `<path class="line" d="M${counts.map(([t, n]) => `${x(t)} ${y(n)}`).join("L")}"/>`;
  const alert = clip.alerts[0].t;
  out += `<path class="mark" d="M${x(alert)} 20V250"/><text class="warn" x="${x(alert) + 6}" y="26">warning raised</text>`;
  $("chart").innerHTML = out;
})();

/* Credits */
const creditLine = (title, { page, author, licence }) => el("li", {},
  el("a", { href: page, target: "_blank", rel: "noopener", textContent: title }),
  `: ${author}, ${licence}`,
);
$("credits").append(
  ...items.map((item) => creditLine(item.title, item.credit)),
  ...Object.entries(CUTOUTS).map(([name, animal]) =>
    creditLine(`Cut-out ${name.replaceAll("_", " ")}`, animal.credit)),
);
