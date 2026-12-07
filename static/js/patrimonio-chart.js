/** Gráficos de patrimonio con datos serializados por Django mediante json_script. */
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

  const initCharts = () => {
    if (typeof window.Chart === "undefined") return;

    const tipos = readPayload("datos-patrimonio-tipos");
    const cuentas = readPayload("datos-patrimonio-cuentas");
    const evolucion = readPayload("datos-patrimonio-evolucion");
    const activo = readPayload("datos-patrimonio-activo");
    const charts = [];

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

    const scales = (textColor, gridColor) => ({
      x: {
        grid: { display: false },
        border: { display: false },
        ticks: { color: textColor, font: { family: "Inter", size: 11 } },
      },
      y: {
        beginAtZero: true,
        border: { display: false },
        grid: { color: gridColor },
        ticks: {
          color: textColor,
          font: { family: "Inter", size: 11 },
          maxTicksLimit: 6,
          callback: (value) => axisMoney.format(value),
        },
      },
    });

    const renderDonut = (canvasId, payload, dark) => {
      const canvas = document.getElementById(canvasId);
      if (!canvas || !payload?.labels?.length) return;
      charts.push(
        new window.Chart(canvas, {
          type: "doughnut",
          data: {
            labels: payload.labels,
            datasets: [
              {
                data: payload.valores,
                backgroundColor: payload.colores,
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
                  label: (context) => `${context.label}: ${money.format(context.parsed)}`,
                },
              },
            },
          },
        }),
      );
    };

    const renderLine = (canvasId, payload, dark, textColor, gridColor, label) => {
      const canvas = document.getElementById(canvasId);
      if (!canvas || !payload?.labels?.length) return;
      const color = dark ? "#a78bfa" : "#7c3aed";
      charts.push(
        new window.Chart(canvas, {
          type: "line",
          data: {
            labels: payload.labels,
            datasets: [
              {
                label,
                data: payload.valores,
                borderColor: color,
                backgroundColor: dark ? "rgba(167,139,250,.15)" : "rgba(124,58,237,.10)",
                borderWidth: 2.5,
                fill: true,
                tension: 0.3,
                pointRadius: 3,
                pointHoverRadius: 5,
                pointBackgroundColor: color,
              },
            ],
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: { mode: "index", intersect: false },
            plugins: {
              legend: { display: false },
              tooltip: {
                ...tooltipStyle(dark),
                callbacks: {
                  label: (context) => `${context.dataset.label}: ${money.format(context.parsed.y)}`,
                },
              },
            },
            scales: scales(textColor, gridColor),
          },
        }),
      );
    };

    const render = () => {
      while (charts.length) charts.pop().destroy();
      const dark = document.documentElement.classList.contains("dark");
      const textColor = dark ? "#94a3b8" : "#64748b";
      const gridColor = dark ? "rgba(148,163,184,.12)" : "rgba(100,116,139,.12)";
      renderDonut("grafico-patrimonio-tipos", tipos, dark);
      renderDonut("grafico-patrimonio-cuentas", cuentas, dark);
      renderLine("grafico-patrimonio-evolucion", evolucion, dark, textColor, gridColor, "Patrimonio");
      renderLine("grafico-patrimonio-activo", activo, dark, textColor, gridColor, "Valor");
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
