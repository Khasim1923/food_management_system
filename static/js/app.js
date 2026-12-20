const $ = (selector) => document.querySelector(selector);
const te = document.documentElement.lang === "te";
function drawer(open) {
  $("#drawer").classList.toggle("show", open);
  $("#shade").hidden = !open;
  $("#open").setAttribute("aria-expanded", open);
  (open ? $("#close") : $("#open")).focus();
}
$("#open")?.addEventListener("click", () => drawer(true));
["#shade", "#close"].forEach((s) =>
  $(s)?.addEventListener("click", () => drawer(false)),
);
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && $("#drawer.show")) drawer(false);
});
$("#eye")?.addEventListener("click", () => {
  const input = $("#id_password");
  input.type = input.type === "password" ? "text" : "password";
  $("#eye").setAttribute("aria-pressed", input.type === "text");
  $("#eye").setAttribute(
    "aria-label",
    input.type === "text" ? "Hide password" : "Show password",
  );
});
document
  .querySelectorAll("[data-dismiss]")
  .forEach((b) => (b.onclick = () => b.parentElement.remove()));
$("#print")?.addEventListener("click", () => window.print());
const dialog = $("#confirm");
document.addEventListener("submit", (e) => {
  const b = e.submitter;
  if (!b?.dataset.confirm || b.dataset.ready) return;
  e.preventDefault();
  $("#question").textContent = b.dataset.confirm;
  $("#detail").textContent = b.dataset.detail || "";
  $("#no").onclick = () => dialog.close();
  $("#yes").onclick = () => {
    dialog.close();
    b.dataset.ready = "1";
    b.form.requestSubmit(b);
    delete b.dataset.ready;
  };
  dialog.showModal();
});
const calc = () => {
  let [p, s, r, t] = ["prepared", "served", "reusable", "plate"].map((key) =>
    Number($("#id_" + key).value),
  );
  const d = p - s - r + t;
  $("#discard").textContent =
    p > 0 && s + r <= p && t <= s
      ? d.toFixed(2) + " kg · " + ((100 * d) / p).toFixed(1) + "%"
      : "—";
};
if ($("#discard")) {
  document.addEventListener("input", calc);
  calc();
}
document.querySelectorAll("[data-end]").forEach((el) => {
  const update = () => {
    const left = Math.ceil((Date.parse(el.dataset.end) - Date.now()) / 1000);
    el.textContent =
      left > 0
        ? (te ? "మిగిలిన సమయం " : "Closes in ") +
          Math.floor(left / 60) +
          "m " +
          (left % 60) +
          "s"
        : te
          ? "ముగిసింది"
          : "Closed";
  };
  update();
  setInterval(update, 1000);
});

// Refresh booking availability while a page remains open across a cutoff.
function updateBookingWindows() {
  const now = Date.now();
  document.querySelectorAll('form[data-booking-deadline]').forEach(form => {
    if (now >= Date.parse(form.dataset.bookingDeadline)) {
      form.hidden = true;
      form.querySelectorAll('button,select').forEach(el => el.disabled = true);
      const card = form.closest('.meal');
      const status = card?.querySelector('.deadline-closed');
      if (status) status.hidden = false;
      const badge = card?.querySelector('[data-booking-open-badge]');
      if (badge) { badge.textContent = 'Closed'; badge.classList.add('grey'); }
    }
  });
  document.querySelectorAll('[data-reminder-deadline]').forEach(el => {
    const deadline = Date.parse(el.dataset.reminderDeadline);
    el.hidden = !(now >= deadline - 30*60*1000 && now < deadline);
  });
  const last = document.body.dataset.lastBookingDeadline;
  if (last && now >= Date.parse(last)) {
    document.querySelectorAll('[data-booking-label]').forEach(el => el.textContent = el.dataset.bookingLabel);
  }
  const rollover = document.body.dataset.dayRollover;
  if (rollover && now >= Date.parse(rollover)) {
    // GET only: refresh dated menus rather than leave yesterday's booking controls visible.
    window.location.reload();
  }
}
updateBookingWindows();
setInterval(updateBookingWindows, 1000);
document.addEventListener('visibilitychange', () => { if (!document.hidden) updateBookingWindows(); });
