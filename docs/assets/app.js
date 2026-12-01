const config = window.AULASENSE_CONFIG || { liveApiUrl: "" };
const apiBase = String(config.liveApiUrl || "").replace(/\/$/, "");

const controls = {
  temperature: document.querySelector("#temperature"),
  humidity: document.querySelector("#humidity"),
  light: document.querySelector("#light"),
};
const outputs = {
  temperature: document.querySelector("#temperatureOutput"),
  humidity: document.querySelector("#humidityOutput"),
  light: document.querySelector("#lightOutput"),
};
const advice = document.querySelector("#advice");
const adviceContext = document.querySelector("#adviceContext");
const adviceTitle = document.querySelector("#adviceTitle");
const adviceDetail = document.querySelector("#adviceDetail");
const modeStatus = document.querySelector("#modeStatus");
const modeDetail = document.querySelector("#modeDetail");
const modeButton = document.querySelector("#modeButton");
const environmentControls = document.querySelector("#environmentControls");
const comfortableButton = document.querySelector("#comfortableButton");
const footerMode = document.querySelector("#footerMode");
const ledButton = document.querySelector("#ledButton");
const deviceLed = document.querySelector("#deviceLed");
const ledStatus = document.querySelector("#ledStatus");

let liveReading = null;
let manualDemo = false;
let ledTimeout;

function setControlsDisabled(disabled) {
  Object.values(controls).forEach((control) => { control.disabled = disabled; });
  environmentControls.classList.toggle("is-live", disabled);
}

function setValues(reading) {
  controls.temperature.value = String(reading.temperature_c);
  controls.humidity.value = String(reading.humidity_pct);
  controls.light.value = String(reading.illuminance_lx);
}

function renderEnvironment() {
  const temperature = Number(controls.temperature.value);
  const humidity = Number(controls.humidity.value);
  const light = Number(controls.light.value);
  const hot = temperature >= 27;
  const humid = humidity >= 70;
  const ventilate = hot || humid;
  const lowLight = light < 300;

  outputs.temperature.value = `${temperature.toFixed(1)} °C`;
  outputs.humidity.value = `${humidity.toFixed(0)} %`;
  outputs.light.value = `${light.toFixed(0)} lx`;

  if (ventilate && lowLight) {
    advice.dataset.state = "attention";
    adviceContext.textContent = "Dos ajustes recomendados";
    adviceTitle.textContent = "Ventila y enciende una luz";
    adviceDetail.textContent = "La humedad o la temperatura están altas y la iluminación es insuficiente.";
  } else if (ventilate) {
    advice.dataset.state = "ventilate";
    adviceContext.textContent = "Calidad del ambiente";
    adviceTitle.textContent = "Conviene ventilar el espacio";
    adviceDetail.textContent = `${hot ? "La temperatura" : "La humedad"} supera el rango cómodo para estudiar.`;
  } else if (lowLight) {
    advice.dataset.state = "light";
    adviceContext.textContent = "Iluminación";
    adviceTitle.textContent = "Hace falta un poco más de luz";
    adviceDetail.textContent = "La lectura está por debajo de 300 lx. Acerca una lámpara o abre la cortina.";
  } else {
    advice.dataset.state = "good";
    adviceContext.textContent = "Todo en equilibrio";
    adviceTitle.textContent = "El espacio está listo para estudiar";
    adviceDetail.textContent = "Temperatura, humedad e iluminación se encuentran en rangos cómodos.";
  }
}

function showDemo(message = "Los controles permiten explorar distintos escenarios.") {
  manualDemo = true;
  setControlsDisabled(false);
  modeStatus.classList.remove("is-live");
  modeStatus.lastChild.textContent = " Modo demostración";
  modeDetail.textContent = message;
  footerMode.textContent = "Modo demostración sin credenciales privadas";
  if (liveReading) {
    modeButton.hidden = false;
    modeButton.textContent = "Volver a datos reales";
  }
}

function showLive(data) {
  liveReading = data.reading;
  if (manualDemo) return;
  setValues(liveReading);
  setControlsDisabled(true);
  renderEnvironment();
  modeStatus.classList.add("is-live");
  modeStatus.lastChild.textContent = " Datos reales en tiempo casi real";
  const age = Math.max(0, Math.round(Number(data.age_seconds || 0)));
  modeDetail.textContent = `Última lectura recibida hace ${age} s. Actualización automática cada 10 s.`;
  modeButton.hidden = false;
  modeButton.textContent = "Explorar simulación";
  footerMode.textContent = "Telemetría real servida mediante una API protegida";
}

async function refreshLiveData() {
  if (!apiBase) {
    showDemo("La API protegida aún no está configurada; puedes explorar escenarios simulados.");
    return;
  }
  try {
    const response = await fetch(`${apiBase}/api/status`, { cache: "no-store" });
    if (!response.ok) throw new Error("API unavailable");
    const data = await response.json();
    if (!data.reading) throw new Error("No reading");
    showLive(data);
  } catch (_) {
    if (!liveReading) showDemo("No fue posible consultar la lectura real; se mantiene la demostración interactiva.");
  }
}

Object.values(controls).forEach((control) => control.addEventListener("input", renderEnvironment));

comfortableButton.addEventListener("click", () => {
  setValues({ temperature_c: 23.5, humidity_pct: 52, illuminance_lx: 420 });
  renderEnvironment();
});

modeButton.addEventListener("click", () => {
  if (manualDemo && liveReading) {
    manualDemo = false;
    showLive({ reading: liveReading, age_seconds: 0 });
  } else {
    showDemo();
  }
});

ledButton.addEventListener("click", () => {
  window.clearTimeout(ledTimeout);
  deviceLed.classList.add("is-reminding");
  ledStatus.textContent = "LED amarillo: descanso recomendado";
  ledButton.textContent = "Aviso simulado";
  ledTimeout = window.setTimeout(() => {
    deviceLed.classList.remove("is-reminding");
    ledStatus.textContent = "LED verde: sistema conectado";
    ledButton.textContent = "Simular aviso del LED";
  }, 5000);
});

renderEnvironment();
refreshLiveData();
window.setInterval(refreshLiveData, 10000);
