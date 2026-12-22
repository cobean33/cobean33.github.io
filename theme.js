// Runs before the page is drawn, so the saved theme never flashes.
(() => {
  const root = document.documentElement;
  root.classList.add("js");
  let saved = null;
  try { saved = localStorage.getItem("theme"); } catch { /* storage is blocked */ }
  const dark = saved ? saved === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
  root.dataset.theme = dark ? "dark" : "light";
})();
