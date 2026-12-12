(() => {
  const system = matchMedia("(prefers-color-scheme: dark)");
  let mode = "auto";
  try { mode = localStorage.getItem("theme") || mode; } catch {}
  if (!["light", "dark", "auto"].includes(mode)) mode = "auto";
  function apply() {
    const dark = mode === "auto" ? system.matches : mode === "dark";
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    document.querySelector('meta[name="theme-color"]').content = dark ? "#101425" : "#fafbff";
  }
  apply();
  system.addEventListener("change", apply);
  document.addEventListener("DOMContentLoaded", () => {
    const select = document.querySelector("#theme");
    select.value = mode;
    select.addEventListener("change", () => {
      mode = select.value;
      apply();
      try { localStorage.setItem("theme", mode); } catch {}
    });
  });
})();
