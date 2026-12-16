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
        src: item.src, poster: item.poster, muted: true, loop: true,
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

/* Hero: the wild boar clip, running by itself. */
const heroItem = items.find((i) => i.id === "boar_video_01");
const hero = feed($("hero-stage"));
hero.show(heroItem, { dim: true });
if (calm) hero.video().controls = true;
$("hero-caption").textContent = `${heroItem.title}. Real detections from the model, replayed.`;

/* Replay console */
let current = null;
const logged = new Set();

const player = feed($("stage"), (name, item) => {
  $("verdict").replaceChildren(
    el("strong", { textContent: `Alert: ${name}. ` }),
    NOTES[item.id] ?? "A snapshot would be saved and logged.",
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

/* Results: one square per tested file. */
const counts = { correct: 18, unnamed: 3, missed: 2, false: 2, quiet: 15 };
$("tally").append(...Object.entries(counts).flatMap(([kind, n]) =>
  Array.from({ length: n }, () => el("i", { className: kind }))));

$("credits").append(...items.map((item) => el("li", {},
  el("a", { href: item.credit.page, target: "_blank", rel: "noopener", textContent: item.title }),
  `: ${item.credit.author}, ${item.credit.licence}`,
)));
