document.addEventListener("DOMContentLoaded", () => {
  const input = document.querySelector("[data-preview-input]");
  if (input) input.addEventListener("change", () => {
    const file = input.files && input.files[0];
    const wrap = document.querySelector(".preview-wrap");
    const img = document.getElementById("photo-preview");
    if (!file) { wrap.hidden = true; return; }
    if (!file.type.startsWith("image/")) { alert("Please choose an image file."); input.value = ""; wrap.hidden = true; return; }
    img.src = URL.createObjectURL(file);
    wrap.hidden = false;
  });
  document.querySelectorAll("form[data-confirm]").forEach(form => {
    form.addEventListener("submit", event => {
      if (!confirm(form.dataset.confirm)) event.preventDefault();
    });
  });
});
