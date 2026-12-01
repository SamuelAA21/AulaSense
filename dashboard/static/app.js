const els = {
  connection: document.querySelector("#connection"),
  connectionText: document.querySelector("#connectionText"),
  recommendation: document.querySelector("#recommendation"),
  adviceEyebrow: document.querySelector("#adviceEyebrow"),
  adviceTitle: document.querySelector("#adviceTitle"),
  adviceDetail: document.querySelector("#adviceDetail"),
  temperature: document.querySelector("#temperature"),
  humidity: document.querySelector("#humidity"),
  illuminance: document.querySelector("#illuminance"),
  lastReading: document.querySelector("#lastReading"),
  phaseLabel: document.querySelector("#phaseLabel"),
  timerValue: document.querySelector("#timerValue"),
  timerCaption: document.querySelector("#timerCaption"),
  timerRing: document.querySelector("#timerRing"),
  startButton: document.querySelector("#startButton"),
  resetButton: document.querySelector("#resetButton"),
  testLedButton: document.querySelector("#testLedButton"),
  toast: document.querySelector("#toast"),
};

const DURATIONS = { focus: 25 * 60, break: 5 * 60 };
const STORAGE_KEY = "aulasense-focus-timer-v1";
let timer = loadTimer();
let tickHandle = null;

function loadTimer() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY));
    if (saved && ["focus", "break"].includes(saved.phase)) {
      return {
        phase: saved.phase,
        remaining: Number(saved.remaining) || DURATIONS[saved.phase],
        running: Boolean(saved.running),
        endsAt: Number(saved.endsAt) || null,
      };
    }
  } catch (_) { /* Un estado corrupto simplemente se reinicia. */ }
  return { phase: "focus", remaining: DURATIONS.focus, running: false, endsAt: null };
}

function persistTimer() {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(timer));
}

function showValue(element, value, digits = 1) {
  element.textContent = typeof value === "number" ? value.toFixed(digits) : "—";
}

async function refreshStatus() {
  try {
    const response = await fetch("/api/status", { cache: "no-store" });
    if (!response.ok) throw new Error("status unavailable");
    const data = await response.json();
    const live = data.mqtt_connected && data.age_seconds !== null && data.age_seconds <= 35;
    els.connection.classList.toggle("is-live", live);
    els.connectionText.textContent = live ? "ESP32 en línea" : (data.mqtt_connected ? "Esperando lectura" : "MQTT desconectado");

    const advice = data.recommendation;
    els.recommendation.dataset.state = advice.state;
    els.adviceEyebrow.textContent = advice.eyebrow;
    els.adviceTitle.textContent = advice.title;
    els.adviceDetail.textContent = advice.detail;

    const reading = data.reading || {};
    showValue(els.temperature, reading.temperature_c);
    showValue(els.humidity, reading.humidity_pct, 0);
    showValue(els.illuminance, reading.illuminance_lx, 0);
    els.lastReading.textContent = data.age_seconds === null
      ? "Sin lecturas recientes"
      : `Última lectura hace ${Math.max(0, Math.round(data.age_seconds))} s`;
  } catch (_) {
    els.connection.classList.remove("is-live");
    els.connectionText.textContent = "Interfaz sin conexión";
  }
}

function remainingNow() {
  if (!timer.running || !timer.endsAt) return timer.remaining;
  return Math.max(0, Math.ceil((timer.endsAt - Date.now()) / 1000));
}

function renderTimer() {
  timer.remaining = remainingNow();
  const minutes = Math.floor(timer.remaining / 60);
  const seconds = timer.remaining % 60;
  const total = DURATIONS[timer.phase];
  const elapsed = total - timer.remaining;
  els.timerValue.textContent = `${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`;
  els.timerValue.setAttribute("aria-label", `${minutes} minutos y ${seconds} segundos`);
  els.timerRing.style.setProperty("--progress", `${Math.max(0, Math.min(360, elapsed / total * 360))}deg`);
  els.phaseLabel.textContent = timer.phase === "focus" ? "Sesión de enfoque" : "Pausa de recuperación";
  els.timerCaption.textContent = timer.running ? (timer.phase === "focus" ? "mantén el ritmo" : "respira y muévete") : "listo para empezar";
  els.startButton.textContent = timer.running ? "Pausar" : (timer.remaining < total ? "Continuar" : "Empezar");
  persistTimer();
}

async function sendReminder(durationSeconds, successMessage) {
  try {
    const response = await fetch("/api/reminder", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ duration_seconds: durationSeconds }),
    });
    const data = await response.json();
    if (!response.ok || !data.ok) throw new Error(data.message || "No se pudo enviar");
    els.toast.textContent = successMessage;
  } catch (_) {
    els.toast.textContent = "No se pudo activar el LED. Revisa la conexión MQTT.";
  }
  window.setTimeout(() => { els.toast.textContent = ""; }, 4500);
}

function completePhase() {
  if (timer.phase === "focus") {
    sendReminder(45, "Sesión terminada: LED amarillo activado.");
    timer = { phase: "break", remaining: DURATIONS.break, running: false, endsAt: null };
  } else {
    timer = { phase: "focus", remaining: DURATIONS.focus, running: false, endsAt: null };
    els.toast.textContent = "Pausa terminada. Puedes iniciar una nueva sesión.";
  }
  window.clearInterval(tickHandle);
  tickHandle = null;
  renderTimer();
}

function tick() {
  renderTimer();
  if (timer.running && timer.remaining <= 0) completePhase();
}

function startTicking() {
  window.clearInterval(tickHandle);
  tickHandle = window.setInterval(tick, 250);
}

els.startButton.addEventListener("click", () => {
  if (timer.running) {
    timer.remaining = remainingNow();
    timer.running = false;
    timer.endsAt = null;
    window.clearInterval(tickHandle);
    tickHandle = null;
  } else {
    timer.running = true;
    timer.endsAt = Date.now() + timer.remaining * 1000;
    startTicking();
  }
  renderTimer();
});

els.resetButton.addEventListener("click", () => {
  window.clearInterval(tickHandle);
  tickHandle = null;
  timer = { phase: "focus", remaining: DURATIONS.focus, running: false, endsAt: null };
  renderTimer();
});

els.testLedButton.addEventListener("click", () => sendReminder(10, "Prueba enviada: mira el LED del ESP32."));

if (timer.running) {
  if (remainingNow() <= 0) completePhase();
  else startTicking();
}
renderTimer();
refreshStatus();
window.setInterval(refreshStatus, 2000);
