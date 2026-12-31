// The home page. Nothing is stored and nothing leaves the page; without JavaScript every part stays
// still, whole and readable.

// The example: confirming a fact moves its mark on the strip, and it can be undone.
for (const sheet of document.querySelectorAll("[data-sotu-proof]")) {
  const facts = [...sheet.querySelectorAll(".sotu-facts li")];
  const marks = sheet.querySelectorAll(".sotu-strip i");
  const count = sheet.querySelector(".sotu-count");

  facts.forEach((fact, index) => {
    const button = fact.querySelector("button");
    if (!button) return;
    const name = fact.querySelector("b").textContent;
    const note = fact.querySelector("span");
    const words = {
      pending: [button.textContent, note.textContent],
      proven: [count.dataset.undo, note.dataset.after],
    };
    const show = (kind) => {
      fact.dataset.kind = marks[index].dataset.kind = kind;
      [button.textContent, note.textContent] = words[kind];
      button.setAttribute("aria-label", `${button.textContent}: ${name}`);
    };
    show("pending");
    button.hidden = false;
    button.addEventListener("click", () => {
      show(fact.dataset.kind === "pending" ? "proven" : "pending");
      const proven = facts.filter((other) => other.dataset.kind === "proven").length;
      const total = proven === 1 ? count.dataset.one : count.dataset.many;
      count.textContent = `${total.replace("{n}", proven)}, ${count.dataset.of.replace("{n}", facts.length)}`;
    });
  });
}

// The story: the step whose words are being read sets the scene.
const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
for (const story of still ? [] : document.querySelectorAll("[data-sotu-story]")) {
  const steps = [...story.querySelectorAll(".sotu-story__steps li")];
  const states = story.querySelectorAll("[data-4]");
  const go = (step) => {
    story.dataset.step = step;
    for (const state of states) state.textContent = state.dataset[step] || "";
    steps.forEach((item, index) => item.classList.toggle("is-read", index < step));
  };
  story.classList.add("is-live");
  go(1);
  const reading = new IntersectionObserver(
    (seen) => {
      for (const { isIntersecting, target } of seen) {
        if (isIntersecting) go(steps.indexOf(target) + 1);
      }
    },
    // the line where the words are: the middle, or below the scene on a phone
    { rootMargin: window.innerWidth < 960 ? "-66% 0px -33% 0px" : "-55% 0px -44% 0px" },
  );
  steps.forEach((step) => reading.observe(step));
}

// The screens: a name for each one, and the one on show is marked.
for (const screens of document.querySelectorAll("[data-sotu-screens]")) {
  const track = screens.querySelector(".sotu-screens__track");
  const slides = [...track.children];
  const names = document.createElement("div");
  names.className = "sotu-screens__names";
  const buttons = slides.map((slide) => {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = slide.dataset.name;
    button.addEventListener("click", () => {
      const start = parseFloat(getComputedStyle(track).scrollPaddingInlineStart) || 0;
      const left = track.scrollLeft + slide.getBoundingClientRect().left - track.getBoundingClientRect().left;
      track.scrollTo({ left: left - start, behavior: still ? "auto" : "smooth" });
    });
    return button;
  });
  names.append(...buttons);
  screens.prepend(names);
  const mark = () => {
    const atEnd = track.scrollLeft + track.clientWidth >= track.scrollWidth - 4;
    const start = track.getBoundingClientRect().left;
    const near = slides.map((slide) => Math.abs(slide.getBoundingClientRect().left - start));
    const current = atEnd ? slides.length - 1 : near.indexOf(Math.min(...near));
    buttons.forEach((button, index) => button.setAttribute("aria-current", index === current));
  };
  track.addEventListener("scroll", mark, { passive: true });
  mark();
}

// The measurement: the errors show up when the person gets there.
for (const figure of still ? [] : document.querySelectorAll(".sotu-measure")) {
  figure.classList.add("is-waiting");
  new IntersectionObserver(
    (seen, watcher) => {
      if (!seen.some((entry) => entry.isIntersecting)) return;
      figure.classList.remove("is-waiting");
      watcher.disconnect();
    },
    { threshold: 0.6 },
  ).observe(figure.querySelector("svg"));
}

// SotuHire is installed on a computer: a phone offers to send the address there.
for (const note of document.querySelectorAll("[data-sotu-share]")) {
  if (!navigator.share || !window.matchMedia("(hover: none) and (max-width: 60em)").matches) continue;
  note.hidden = false;
  note.querySelector("button").addEventListener("click", () => {
    const url = document.querySelector("link[rel=canonical]")?.href || location.href;
    navigator.share({ title: note.dataset.title, url }).catch(() => {});
  });
}

// A table wider than the screen scrolls sideways; the keyboard has to reach it too.
const wide = new ResizeObserver((boxes) => {
  for (const { target } of boxes) {
    const scrolls = target.scrollWidth > target.clientWidth;
    if (scrolls) target.tabIndex = 0;
    else target.removeAttribute("tabindex");
  }
});
const watch = () =>
  document.querySelectorAll(".md-typeset__scrollwrap").forEach((box) => wide.observe(box));
// The theme wraps the tables after this script has run.
new MutationObserver(watch).observe(document.querySelector("article") || document.body, {
  childList: true,
  subtree: true,
});
watch();

// The theme's search is a dialog without a name.
const search = document.querySelector(".md-search[role='dialog']");
search?.setAttribute("aria-label", search.querySelector("input").placeholder);

// Checklists come out as boxes without a name.
for (const box of document.querySelectorAll(".task-list-item input[type='checkbox']")) {
  box.setAttribute("aria-label", box.closest("li").textContent.trim().slice(0, 120));
}

// A chapter of the tour plays in the player of the page. Without JavaScript the link opens the
// video at that moment.
for (const link of document.querySelectorAll("[data-sotu-seek]")) {
  link.addEventListener("click", (event) => {
    const film = document.getElementById(link.dataset.sotuSeek);
    event.preventDefault();
    film.currentTime = Number(link.dataset.at);
    film.play();
    film.focus();
    film.scrollIntoView({ block: "center" });
  });
}
