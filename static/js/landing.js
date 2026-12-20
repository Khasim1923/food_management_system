// Public navigation
const toggle = document.getElementById("toggle-links");
const links = document.getElementById("links");

function showLinks(open) {
  toggle.setAttribute("aria-expanded", String(open));
  links.classList.toggle("expanded", open);
}
toggle.addEventListener("click", () =>
  showLinks(!links.classList.contains("expanded")),
);
document.addEventListener("click", (event) => {
  if (!toggle.contains(event.target)) showLinks(false);
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && links.classList.contains("expanded")) {
    showLinks(false);
    toggle.focus();
  }
});

const menuItems = [...links.querySelectorAll("a")];
function markSection() {
  let active = menuItems[0];
  for (const item of menuItems) {
    if (document.querySelector(item.hash).getBoundingClientRect().top <= 115)
      active = item;
  }
  if (
    window.innerHeight + window.scrollY >=
    document.documentElement.scrollHeight - 2
  ) {
    active = menuItems[menuItems.length - 1];
  }
  for (const item of menuItems) {
    if (item === active) item.setAttribute("aria-current", "location");
    else item.removeAttribute("aria-current");
  }
}
window.addEventListener("scroll", markSection, { passive: true });
markSection();

// This example compares two weights locally, without reading or writing database records.
const previous = document.getElementById("before");
const current = document.getElementById("after");
const result = document.getElementById("change");
const telugu = document.documentElement.lang === "te";

function compareWaste() {
  const first = Number(previous.value);
  const second = Number(current.value);
  const percent = Math.round((Math.abs(first - second) / first) * 1000) / 10;
  document.getElementById("before-kg").textContent = first + " kg";
  document.getElementById("after-kg").textContent = second + " kg";
  previous.setAttribute("aria-valuetext", first + " kg");
  current.setAttribute("aria-valuetext", second + " kg");
  if (first === second) {
    result.textContent = telugu ? "మార్పు లేదు" : "No change";
  } else if (second < first) {
    result.textContent = percent + (telugu ? "% తక్కువ వృథా" : "% less waste");
  } else {
    result.textContent = percent + (telugu ? "% ఎక్కువ వృథా" : "% more waste");
  }
}
previous.addEventListener("input", compareWaste);
current.addEventListener("input", compareWaste);
document.getElementById("reset-example").addEventListener("click", () => {
  previous.value = previous.defaultValue;
  current.value = current.defaultValue;
  compareWaste();
});
compareWaste();
