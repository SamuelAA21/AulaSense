function jsonResponse(body, status, origin) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      "content-type": "application/json; charset=utf-8",
      "cache-control": "no-store",
      "access-control-allow-origin": origin,
      "access-control-allow-methods": "GET, OPTIONS",
      "access-control-allow-headers": "content-type",
      "vary": "Origin",
    },
  });
}

function parseCsvLine(line) {
  const values = [];
  let current = "";
  let quoted = false;
  for (let index = 0; index < line.length; index += 1) {
    const character = line[index];
    if (character === '"') {
      if (quoted && line[index + 1] === '"') {
        current += '"';
        index += 1;
      } else {
        quoted = !quoted;
      }
    } else if (character === "," && !quoted) {
      values.push(current);
      current = "";
    } else {
      current += character;
    }
  }
  values.push(current);
  return values;
}

function parseLatestReading(csv) {
  const rows = csv
    .split(/\r?\n/)
    .filter((line) => line.trim() && !line.startsWith("#"))
    .map(parseCsvLine);
  if (rows.length < 2) return null;

  const header = rows[0];
  const data = rows.at(-1);
  const row = Object.fromEntries(header.map((name, index) => [name, data[index]]));
  const temperature = Number(row.temperature_c);
  const humidity = Number(row.humidity_pct);
  const illuminance = Number(row.illuminance_lx);
  if (![temperature, humidity, illuminance].every(Number.isFinite)) return null;

  return {
    device_id: row.device_id || "aulasense-esp32-01",
    room_id: row.room_id || "room1",
    timestamp: row._time,
    temperature_c: temperature,
    humidity_pct: humidity,
    illuminance_lx: illuminance,
  };
}

export function buildRecommendation(reading, ageSeconds) {
  if (!reading || !Number.isFinite(ageSeconds) || ageSeconds > 35) {
    return {
      state: "offline",
      title: "No hay una lectura reciente",
      detail: "Comprueba que el ESP32 y el procesador Cloud estén conectados.",
    };
  }
  const ventilate = reading.temperature_c >= 27 || reading.humidity_pct >= 70;
  const lowLight = reading.illuminance_lx < 300;
  if (ventilate && lowLight) {
    return { state: "attention", title: "Ventila y enciende una luz", detail: "La temperatura o la humedad están altas y la iluminación es insuficiente." };
  }
  if (ventilate) {
    return { state: "ventilate", title: "Conviene ventilar el espacio", detail: "La temperatura o la humedad superan el rango cómodo para estudiar." };
  }
  if (lowLight) {
    return { state: "light", title: "Hace falta un poco más de luz", detail: "La iluminación está por debajo de 300 lx." };
  }
  return { state: "good", title: "El espacio está listo para estudiar", detail: "Las tres lecturas están en rangos cómodos." };
}

async function queryInflux(env) {
  const flux = `
from(bucket: ${JSON.stringify(env.INFLUX_BUCKET)})
  |> range(start: -10m)
  |> filter(fn: (r) => r._measurement == "environmental")
  |> filter(fn: (r) => r._field == "temperature_c" or r._field == "humidity_pct" or r._field == "illuminance_lx")
  |> pivot(rowKey: ["_time", "device_id", "room_id"], columnKey: ["_field"], valueColumn: "_value")
  |> sort(columns: ["_time"], desc: true)
  |> limit(n: 1)
  |> keep(columns: ["_time", "device_id", "room_id", "temperature_c", "humidity_pct", "illuminance_lx"])
`;
  const endpoint = new URL("/api/v2/query", env.INFLUX_URL);
  endpoint.searchParams.set("org", env.INFLUX_ORG);
  const response = await fetch(endpoint, {
    method: "POST",
    headers: {
      authorization: `Token ${env.INFLUX_TOKEN}`,
      accept: "application/csv",
      "content-type": "application/vnd.flux",
    },
    body: flux,
  });
  if (!response.ok) throw new Error(`InfluxDB query failed: ${response.status}`);
  return parseLatestReading(await response.text());
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const allowedOrigin = env.ALLOWED_ORIGIN || "https://samuelaa21.github.io";
    if (request.method === "OPTIONS") return jsonResponse({ ok: true }, 204, allowedOrigin);
    if (request.method !== "GET") return jsonResponse({ error: "method_not_allowed" }, 405, allowedOrigin);
    if (url.pathname === "/health") return jsonResponse({ ok: true }, 200, allowedOrigin);
    if (url.pathname !== "/api/status") return jsonResponse({ error: "not_found" }, 404, allowedOrigin);

    try {
      const reading = await queryInflux(env);
      const timestamp = reading?.timestamp ? Date.parse(reading.timestamp) : NaN;
      const ageSeconds = Number.isFinite(timestamp) ? Math.max(0, (Date.now() - timestamp) / 1000) : null;
      return jsonResponse(
        {
          reading,
          age_seconds: ageSeconds === null ? null : Math.round(ageSeconds * 10) / 10,
          recommendation: buildRecommendation(reading, ageSeconds),
        },
        200,
        allowedOrigin,
      );
    } catch (error) {
      console.error("Unable to query telemetry", error);
      return jsonResponse({ error: "telemetry_unavailable" }, 503, allowedOrigin);
    }
  },
};
