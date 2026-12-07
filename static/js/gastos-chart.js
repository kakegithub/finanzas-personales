/**
 * Gráficos del módulo de gastos:
 * - comparativa mensual de gastos fijos y opcionales (barras),
 * - reparto por categoría del mes (tarta),
 * - evolución de una plantilla concreta (línea) en su página de detalle.
 *
 * Los datos llegan desde Django con json_script para evitar inyección de HTML.
 */
(() => {
  "use strict";

  const money = new Intl.NumberFormat("es-ES", {
    style: "currency",
    currency: "EUR",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
  const axisMoney = new Intl.NumberFormat("es-ES", {
    style: "currency",
    currency: "EUR",
    maximumFractionDigits: 0,
  });

  const readPayload = (id) => {
    const node = document.getElementById(id);
    if (!node) return null;
    try {
      return JSON.parse(node.textContent);
    } catch (error) {
      console.error(`No se pudieron leer los datos de ${id}.`, error);
      return null;
    }
  };

  const baseScales = (textColor, gridColor) => ({
    x: {
      grid: { display: false },
      border: { display: false },
      ticks: {
        color: textColor,
        font: { family: "Inter", size: 11 },
        maxRotation: 0,
      },
    },
    y: {
      beginAtZero: true,
      border: { display: false },
      grid: { color: gridColor },
      ticks: {
        color: textColor,
        font: { family: "Inter", size: 11 },
        maxTicksLimit: 6,
        padding: 8,
        callback: (value) => axisMoney.format(value),
      },
    },
  });

  const tooltipStyle = (dark) => ({
    backgroundColor: dark ? "#0f172a" : "#ffffff",
    titleColor: dark ? "#f8fafc" : "#0f172a",
    bodyColor: dark ? "#cbd5e1" : "#334155",
    borderColor: dark ? "#334155" : "#e2e8f0",
    borderWidth: 1,
    padding: 12,
    cornerRadius: 12,
    usePointStyle: true,
  });

  const initCharts = () => {
    if (typeof window.Chart === "undefined") return;

    const evolucion = readPayload("datos-gastos-evolucion");
    const categorias = readPayload("datos-gastos-categorias");
    const gastoFijo = readPayload("datos-gasto-fijo");
    const canvasEvolucion = document.getElementById("grafico-gastos-evolucion");
    const canvasCategorias = document.getElementById("grafico-gastos-categorias");
    const canvasGastoFijo = document.getElementById("grafico-gasto-fijo");

    if (!evolucion && !categorias && !gastoFijo) return;

    const charts = [];

    const render = () => {
      while (charts.length) charts.pop().destroy();

      const dark = document.documentElement.classList.contains("dark");
      const textColor = dark ? "#94a3b8" : "#64748b";
      const gridColor = dark ? "rgba(148, 163, 184, 0.12)" : "rgba(100, 116, 139, 0.12)";
      const fixedColor = dark ? "#fbbf24" : "#d97706";
      const optionalColor = dark ? "#38bdf8" : "#0284c7";
      const emerald = dark ? "#34d399" : "#059669";

      if (evolucion && canvasEvolucion) {
        charts.push(
          new window.Chart(canvasEvolucion, {
            type: "bar",
            data: {
              labels: evolucion.labels,
              datasets: [
                {
                  label: "Fijos",
                  data: evolucion.fijos,
                  backgroundColor: fixedColor,
                  borderRadius: 6,
                  maxBarThickness: 22,
                },
                {
                  label: "Opcionales",
                  data: evolucion.opcionales,
                  backgroundColor: optionalColor,
                  borderRadius: 6,
                  maxBarThickness: 22,
                },
              ],
            },
            options: {
              responsive: true,
              maintainAspectRatio: false,
              interaction: { mode: "index", intersect: false },
              plugins: {
                legend: {
                  position: "bottom",
                  align: "start",
                  labels: {
                    color: textColor,
                    usePointStyle: true,
                    pointStyle: "rectRounded",
                    boxWidth: 14,
                    boxHeight: 8,
                    padding: 18,
                    font: { family: "Inter", size: 12, weight: "500" },
                  },
                },
                tooltip: {
                  ...tooltipStyle(dark),
                  callbacks: {
                    label: (context) =>
                      `${context.dataset.label}: ${money.format(context.parsed.y)}`,
                  },
                },
              },
              scales: baseScales(textColor, gridColor),
            },
          })
        );
      }

      if (categorias && canvasCategorias) {
        charts.push(
          new window.Chart(canvasCategorias, {
            type: "doughnut",
            data: {
              labels: categorias.labels,
              datasets: [
                {
                  data: categorias.valores,
                  backgroundColor: categorias.colores,
                  borderColor: dark ? "#0f172a" : "#ffffff",
                  borderWidth: 2,
                  hoverOffset: 6,
                },
              ],
            },
            options: {
              responsive: true,
              maintainAspectRatio: false,
              cutout: "62%",
              plugins: {
                legend: { display: false },
                tooltip: {
                  ...tooltipStyle(dark),
                  callbacks: {
                    label: (context) =>
                      `${context.label}: ${money.format(context.parsed)}`,
                  },
                },
              },
            },
          })
        );
      }

      if (gastoFijo && canvasGastoFijo) {
        const media = gastoFijo.media;
        charts.push(
          new window.Chart(canvasGastoFijo, {
            type: "line",
            data: {
              labels: gastoFijo.labels,
              datasets: [
                {
                  label: "Importe",
                  data: gastoFijo.importes,
                  borderColor: emerald,
                  backgroundColor: dark
                    ? "rgba(52, 211, 153, 0.15)"
                    : "rgba(16, 185, 129, 0.12)",
                  borderWidth: 2.5,
                  fill: true,
                  tension: 0.3,
                  pointRadius: 3,
                  pointHoverRadius: 5,
                  pointBackgroundColor: emerald,
                },
                {
                  label: "Media",
                  data: gastoFijo.labels.map(() => media),
                  borderColor: fixedColor,
                  borderWidth: 1.5,
                  borderDash: [5, 5],
                  fill: false,
                  pointRadius: 0,
                },
              ],
            },
            options: {
              responsive: true,
              maintainAspectRatio: false,
              interaction: { mode: "index", intersect: false },
              plugins: {
                legend: {
                  position: "bottom",
                  align: "start",
                  labels: {
                    color: textColor,
                    usePointStyle: true,
                    pointStyle: "line",
                    boxWidth: 26,
                    boxHeight: 3,
                    padding: 18,
                    font: { family: "Inter", size: 12, weight: "500" },
                  },
                },
                tooltip: {
                  ...tooltipStyle(dark),
                  callbacks: {
                    label: (context) =>
                      `${context.dataset.label}: ${money.format(context.parsed.y)}`,
                  },
                },
              },
              scales: baseScales(textColor, gridColor),
            },
          })
        );
      }
    };

    render();
    window.addEventListener("themechange", render);
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initCharts);
  } else {
    initCharts();
  }
})();
