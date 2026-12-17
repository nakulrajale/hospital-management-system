// Mobile menu
document.getElementById("menu-btn")?.addEventListener("click", () => {
  document.getElementById("menu").classList.toggle("open");
});

// Ask before destructive actions
document.querySelectorAll("form[data-confirm]").forEach((form) => {
  form.addEventListener("submit", (event) => {
    if (!confirm(form.dataset.confirm)) event.preventDefault();
  });
});
