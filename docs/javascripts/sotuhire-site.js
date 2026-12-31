// The example on the home page: confirming a fact moves its mark on the strip. Nothing is stored
// and nothing leaves the page; without JavaScript the example simply stays still.
for (const sheet of document.querySelectorAll("[data-sotu-proof]")) {
  const facts = [...sheet.querySelectorAll(".sotu-facts li")];
  const marks = sheet.querySelectorAll(".sotu-strip i");
  const count = sheet.querySelector(".sotu-count");

  facts.forEach((fact, index) => {
    const button = fact.querySelector("button");
    if (!button) return;
    const name = fact.querySelector("b").textContent;
    button.setAttribute("aria-label", `${button.textContent} ${name}`);
    button.hidden = false;
    button.addEventListener("click", () => {
      fact.dataset.kind = marks[index].dataset.kind = "proven";
      const note = fact.querySelector("span");
      note.textContent = note.dataset.after;
      button.remove();
      const proven = facts.filter((other) => other.dataset.kind === "proven").length;
      const words = proven === 1 ? count.dataset.one : count.dataset.many;
      count.textContent = `${words.replace("{n}", proven)}, ${count.dataset.of.replace("{n}", facts.length)}`;
      // Focus would fall back to the top of the page with the button gone.
      const waiting = facts.map((other) => other.querySelector("button")).find(Boolean);
      if (waiting) waiting.focus();
      else {
        count.tabIndex = -1;
        count.focus();
      }
    });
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
