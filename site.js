"use strict";
// No libraries and no HTML strings: text from visitors or links is only ever set as textContent.
const $ = (selector, from = document) => from.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];
const store = (area, key, value) => {
  try {
    const box = window[area];
    if (value === undefined) return box.getItem(key);
    box.setItem(key, value);
  } catch { /* storage is blocked: the site still works, it just forgets */ }
  return null;
};

// Theme
const themeButton = $("[data-theme-toggle]");
const showTheme = () => themeButton.setAttribute("aria-pressed", document.documentElement.dataset.theme === "dark");
themeButton.addEventListener("click", () => {
  const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = next;
  store("localStorage", "theme", next);
  showTheme();
});
showTheme();

// Mobile menu
const menuButton = $(".tool.menu");
const setMenu = (open) => {
  menuButton.setAttribute("aria-expanded", open);
  $("#menu").classList.toggle("open", open);
};
menuButton.addEventListener("click", () => setMenu(menuButton.getAttribute("aria-expanded") !== "true"));
$("#menu").addEventListener("click", (event) => { if (event.target.closest("a")) setMenu(false); });
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && menuButton.getAttribute("aria-expanded") === "true") {
    setMenu(false);
    menuButton.focus();
  }
});

// Dialogs
$$("dialog").forEach((dialog) => {
  dialog.addEventListener("click", (event) => {
    if (event.target === dialog || event.target.closest("[data-close]")) dialog.close();
  });
});
const confirmDialog = $("#confirm");
const ask = (title, text, yes, action) => {
  $("#confirm-title").textContent = title;
  $("#confirm-text").textContent = text;
  const button = $("[data-yes]", confirmDialog);
  button.textContent = yes;
  button.onclick = () => { confirmDialog.close(); action(); };
  confirmDialog.showModal();
};

// Search
const searchDialog = $("#search");
const status = $("#search-status");
const home = new URL(".", document.currentScript?.src || $('script[src$="site.js"]').src);
let entries = null;
const search = () => {
  const words = $("#q").value.toLowerCase().split(/\s+/).filter(Boolean);
  $("#search-results").replaceChildren();
  if (!entries) return;
  if (!words.length) { status.textContent = ""; return; }
  const found = entries
    .map((entry) => ({ entry, title: entry.title.toLowerCase(), text: entry.text.toLowerCase() }))
    .filter(({ title, text }) => words.every((word) => title.includes(word) || text.includes(word)))
    .sort((a, b) => words.some((w) => b.title.includes(w)) - words.some((w) => a.title.includes(w)))
    .slice(0, 8);
  status.textContent = found.length
    ? `${found.length} ${found.length === 1 ? "result" : "results"}`
    : "Nothing matches. Try a shorter word.";
  for (const { entry, text } of found) {
    const link = document.createElement("a");
    link.href = new URL(entry.url, home);
    link.textContent = entry.title;
    link.addEventListener("click", () => searchDialog.close());
    const at = Math.max(0, text.indexOf(words[0]) - 40);
    const excerpt = document.createElement("span");
    excerpt.textContent = (at ? "…" : "") + entry.text.slice(at, at + 110) + "…";
    const item = document.createElement("li");
    item.append(link, excerpt);
    $("#search-results").append(item);
  }
};
const openSearch = async () => {
  searchDialog.showModal();
  $("#q").focus();
  if (entries) return;
  status.textContent = "Loading";
  status.classList.add("loading");
  try {
    const response = await fetch(new URL("search.json", home));
    if (!response.ok) throw new Error(response.status);
    entries = await response.json();
    status.textContent = "";
    search();
  } catch {
    status.textContent = "Search could not load. Check your connection, then close and reopen it.";
  } finally {
    status.classList.remove("loading");
  }
};
$("[data-search]").addEventListener("click", openSearch);
$("#q").addEventListener("input", search);
document.addEventListener("keydown", (event) => {
  const typing = event.target.closest?.("input, textarea, select, dialog");
  if (event.key === "/" && !typing && !event.ctrlKey && !event.metaKey) { event.preventDefault(); openSearch(); }
});

// Copy buttons
$$("[data-copy]").forEach((button) => {
  const label = $("span", button);
  const original = label.textContent;
  label.setAttribute("aria-live", "polite");
  button.addEventListener("click", async () => {
    const source = $(button.dataset.copy);
    const text = source.value ?? source.textContent;
    try {
      if (!text.trim()) throw new Error("empty");
      await navigator.clipboard.writeText(text.trim());
      label.textContent = "Copied";
    } catch (error) {
      label.textContent = error.message === "empty" ? "Nothing to copy" : "Copy failed";
    }
    setTimeout(() => { label.textContent = original; }, 2000);
  });
});

// Scroll position: back to top and reading progress
const toTop = $(".to-top");
const reading = $(".reading");
const onScroll = () => {
  toTop.hidden = scrollY < 900;
  if (reading) reading.value = (100 * scrollY) / Math.max(1, document.documentElement.scrollHeight - innerHeight);
};
addEventListener("scroll", onScroll, { passive: true });
onScroll();

// Privacy notice
const notice = $("#notice");
notice.hidden = store("localStorage", "notice") === "closed";
$("button", notice).addEventListener("click", () => { notice.hidden = true; store("localStorage", "notice", "closed"); });

// Campaign label from links such as ?utm_source=resume. Only simple labels are accepted.
const label = new URLSearchParams(location.search).get("utm_source");
if (label && /^[a-z0-9_-]{1,30}$/i.test(label)) store("sessionStorage", "source", label);

// Contact form
const form = $("#contact-form");
if (form) {
  const { topic, message } = form.elements;
  const result = $("#form-status");
  const rules = [
    [topic, () => (topic.value ? "" : "Choose a topic.")],
    [message, () => (message.value.trim().length >= 20 ? "" : "Write at least 20 characters.")],
  ];
  const check = ([field, rule]) => {
    const problem = rule();
    $(`#${field.id}-error`).textContent = problem;
    field.setAttribute("aria-invalid", Boolean(problem));
    return !problem;
  };
  const count = () => { $("#message-count").textContent = `${message.value.length.toLocaleString("en-US")} of 1,500 characters`; };
  const say = (kind, text) => { result.className = `status ${kind}`; result.textContent = text; };
  rules.forEach((rule) => rule[0].addEventListener("input", () => {
    if (rule[0].getAttribute("aria-invalid") === "true") check(rule);
  }));
  message.addEventListener("input", count);
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const bad = rules.filter((rule) => !check(rule));
    if (bad.length) {
      say("bad", `Fix ${bad.length === 1 ? "the field" : "the fields"} marked above, then continue.`);
      bad[0][0].focus();
      return;
    }
    say("", "");
    ask("Open GitHub with this message?", "GitHub will show your message for review. It becomes public if you post it there.",
      "Open GitHub", () => {
        const source = store("sessionStorage", "source");
        const url = new URL("https://github.com/cobean33/cobean33.github.io/issues/new");
        url.searchParams.set("title", `${topic.value}: message from the website`);
        url.searchParams.set("body", message.value.trim() + (source ? `\n\nFound via: ${source}` : ""));
        window.open(url, "_blank", "noopener");
        say("good", "GitHub should be open in a new tab. Post the message there to send it. If no tab opened, allow pop-ups and try again.");
      });
  });
  let sure = false;
  form.addEventListener("reset", (event) => {
    if (message.value.trim() && !sure) {
      event.preventDefault();
      ask("Clear your message?", "The text you wrote will be deleted.", "Clear message", () => { sure = true; form.reset(); });
      return;
    }
    sure = false;
    say("", "");
    rules.forEach(([field]) => { field.removeAttribute("aria-invalid"); $(`#${field.id}-error`).textContent = ""; });
    setTimeout(count);
  });
}
