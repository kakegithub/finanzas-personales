/**
 * Gráfico de evolución mensual de ingresos y reserva.
 * Los datos llegan desde Django con json_script para evitar inyección de HTML.
 */
(() => {
  "use strict";

  const initChart = () => {
    const dataNode = document.getElementById("datos-grafico");
    const canvas = document.getElementById("grafico-evolucion");
    if (!dataNode || !canvas || typeof window.Chart === "undefined") return;

    let payload;
    try {
      payload = JSON.parse(dataNode.textContent);
    } catch (error) {
      console.error("No se pudieron leer los datos del gráfico.", error);
      return;
    }

    const ctx = canvas.getContext("2d");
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

    let chart = null;

    const render = () => {
      const dark = document.documentElement.classList.contains("dark");
      const textColor = dark ? "#94a3b8" : "#64748b";
      const gridColor = dark ? "rgba(148, 163, 184, 0.12)" : "rgba(100, 116, 139, 0.12)";
      const incomeColor = dark ? "#34d399" : "#059669";
      const reserveColor = dark ? "#fbbf24" : "#d97706";
      const height = canvas.parentElement?.clientHeight || 320;

      const gradient = ctx.createLinearGradient(0, 0, 0, height);
      gradient.addColorStop(0, dark ? "rgba(52, 211, 153, 0.28)" : "rgba(16, 185, 129, 0.20)");
      gradient.addColorStop(1, "rgba(16, 185, 129, 0)");

      if (chart) chart.destroy();

      chart = new window.Chart(ctx, {
        type: "line",
        data: {
          labels: payload.labels,
          datasets: [
            {
              label: "Ingresos",
              data: payload.total,
              borderColor: incomeColor,
              backgroundColor: gradient,
              borderWidth: 2.5,
              fill: true,
              tension: 0.35,
              pointRadius: 0,
              pointHoverRadius: 4,
              pointHoverBackgroundColor: incomeColor,
              pointHoverBorderColor: dark ? "#020617" : "#ffffff",
              pointHoverBorderWidth: 2,
            },
            {
              label: "Reserva",
              data: payload.reserva,
              borderColor: reserveColor,
              backgroundColor: reserveColor,
              borderWidth: 2,
              borderDash: [5, 5],
              fill: false,
              tension: 0.35,
              pointRadius: 0,
              pointHoverRadius: 4,
              pointHoverBackgroundColor: reserveColor,
              pointHoverBorderColor: dark ? "#020617" : "#ffffff",
              pointHoverBorderWidth: 2,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          animation: { duration: 500 },
          interaction: { mode: "index", intersect: false },
          plugins: {
            legend: {
              position: "bottom",
              align: "start",
              labels: {
                color: textColor,
                usePointStyle: true,
                pointStyle: "line",
                boxWidth: 28,
                boxHeight: 3,
                padding: 20,
                font: { family: "Inter", size: 12, weight: "500" },
              },
            },
            tooltip: {
              backgroundColor: dark ? "#0f172a" : "#ffffff",
              titleColor: dark ? "#f8fafc" : "#0f172a",
              bodyColor: dark ? "#cbd5e1" : "#334155",
              borderColor: dark ? "#334155" : "#e2e8f0",
              borderWidth: 1,
              padding: 12,
              cornerRadius: 12,
              usePointStyle: true,
              callbacks: {
                label: (context) =>
                  `${context.dataset.label}: ${money.format(context.parsed.y)}`,
              },
            },
          },
          scales: {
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
          },
        },
      });
    };

    render();
    window.addEventListener("themechange", render);
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initChart);
  } else {
    initChart();
  }
})();
