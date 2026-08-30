(() => {
  const root = document.documentElement;
  const savedTheme = localStorage.getItem("da-theme");
  if (savedTheme === "dark" || savedTheme === "light") root.dataset.theme = savedTheme;

  const button = document.querySelector("[data-theme-toggle]");
  if (!button) return;
  const updateLabel = () => {
    const dark = root.dataset.theme === "dark";
    button.textContent = dark ? "Light mode" : "Dark mode";
    button.setAttribute("aria-pressed", String(dark));
  };
  button.addEventListener("click", () => {
    root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
    localStorage.setItem("da-theme", root.dataset.theme);
    updateLabel();
  });
  updateLabel();
})();
