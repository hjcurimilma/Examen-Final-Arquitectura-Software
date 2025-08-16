const API_URL = "http://192.168.1.11:8000/optimizar";

const tbody = document.getElementById("tbody-proyectos");
const addBtn = document.getElementById("btn-agregar");
const calcBtn = document.getElementById("btn-calcular");
const clearBtn = document.getElementById("btn-limpiar");
const capacidadEl = document.getElementById("capacidad");
const errorEl = document.getElementById("error");
const resultCard = document.getElementById("result-card");
const chartCanvas = document.getElementById("chart");

let chart;

function filaProyecto(nombre="", peso="", ganancia="") {
  const tr = document.createElement("tr");
  tr.innerHTML = `
    <td><input type="text" placeholder="Ej: A" value="${nombre}"/></td>
    <td><input type="number" min="0" placeholder="Ej: 2000" value="${peso}"/></td>
    <td><input type="number" min="0" placeholder="Ej: 1500" value="${ganancia}"/></td>
    <td><button class="danger">X</button></td>
  `;
  tr.querySelector("button").addEventListener("click", () => tr.remove());
  return tr;
}

function ejemplo() {
  // Carga ejemplo del enunciado (A,B,C,D)
  capacidadEl.value = 10000;
  tbody.appendChild(filaProyecto("A",2000,1500));
  tbody.appendChild(filaProyecto("B",4000,3500));
  tbody.appendChild(filaProyecto("C",5000,4000));
  tbody.appendChild(filaProyecto("D",3000,2500));
}

function leerTabla() {
  const rows = [...tbody.querySelectorAll("tr")];
  return rows.map(r => {
    const [nombre, peso, ganancia] = r.querySelectorAll("input");
    return {
      nombre: nombre.value.trim(),
      peso: peso.value ? Number(peso.value) : NaN,
      ganancia: ganancia.value ? Number(ganancia.value) : NaN,
    };
  });
}

function validarEntrada(capacidad, objetos) {
  if (!Number.isInteger(capacidad) || capacidad < 0) {
    throw new Error("La capacidad debe ser un entero ≥ 0.");
  }
  if (!Array.isArray(objetos) || objetos.length === 0) {
    throw new Error("Agrega al menos un proyecto.");
  }
  objetos.forEach((o, i) => {
    if (!o.nombre) throw new Error(`El proyecto #${i+1} debe tener nombre.`);
    if (!Number.isInteger(o.peso) || o.peso < 0) throw new Error(`El costo (peso) del proyecto "${o.nombre}" debe ser entero ≥ 0.`);
    if (!Number.isInteger(o.ganancia) || o.ganancia < 0) throw new Error(`La ganancia del proyecto "${o.nombre}" debe ser entero ≥ 0.`);
  });
}

function renderResultado(res, objetos) {
  const { seleccionados, ganancia_total, peso_total } = res;

  // Card
  resultCard.innerHTML = `
    <div>
      <p><strong>Seleccionados:</strong> ${
        seleccionados.length ? seleccionados.map(n => `<span class="badge">${n}</span>`).join(" ") : "—"
      }</p>
      <p><strong>Ganancia total:</strong> ${ganancia_total}</p>
      <p><strong>Peso total:</strong> ${peso_total}</p>
    </div>
  `;

  // Gráfico (opcional): barras de ganancia por proyecto
  try {
    const labels = objetos.map(o => o.nombre);
    const dataGan = objetos.map(o => o.ganancia);
    const selSet = new Set(seleccionados);

    const bg = dataGan.map((_, i) => selSet.has(labels[i]) ? "rgba(34,197,94,0.6)" : "rgba(148,163,184,0.4)");
    const border = dataGan.map((_, i) => selSet.has(labels[i]) ? "rgba(34,197,94,1.0)" : "rgba(148,163,184,0.8)");

    if (chart) chart.destroy();
    chart = new Chart(chartCanvas, {
      type: "bar",
      data: {
        labels,
        datasets: [{
          label: "Ganancia",
          data: dataGan,
          backgroundColor: bg,
          borderColor: border,
          borderWidth: 1
        }]
      },
      options: {
        responsive: true,
        scales: { y: { beginAtZero: true } }
      }
    });
  } catch (e) {
    console.warn("No se pudo renderizar el gráfico:", e);
  }
}

addBtn.addEventListener("click", () => tbody.appendChild(filaProyecto()));
clearBtn.addEventListener("click", () => {
  capacidadEl.value = "";
  tbody.innerHTML = "";
  resultCard.innerHTML = "<p>Calcula para ver resultados…</p>";
  errorEl.textContent = "";
  if (chart) { chart.destroy(); chart = null; }
});

calcBtn.addEventListener("click", async () => {
  errorEl.textContent = "";
  try {
    const capacidad = Number(capacidadEl.value);
    const objetos = leerTabla();
    validarEntrada(capacidad, objetos);

    const resp = await fetch(API_URL, {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({ capacidad, objetos })
    });

    if (!resp.ok) {
      const err = await resp.json().catch(() => ({}));
      throw new Error(err.detail || "Error en el servidor");
    }
    const data = await resp.json();
    renderResultado(data, objetos);
  } catch (e) {
    errorEl.textContent = e.message || String(e);
  }
});

// Cargar ejemplo por defecto
ejemplo();
