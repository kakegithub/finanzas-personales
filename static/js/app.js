/**
 * Interacciones ligeras de la interfaz: tema, menú móvil, mensajes y ayudas
 * de formulario. Sin dependencias más allá de Lucide, que se carga aparte.
 */
(() => {
  "use strict";

  const THEME_KEY = "finanzas-theme";
  const root = document.documentElement;

  const systemPrefersDark = () =>
    window.matchMedia("(prefers-color-scheme: dark)").matches;

  const setTheme = (dark, persist = true) => {
    root.classList.toggle("dark", dark);
    if (persist) {
      localStorage.setItem(THEME_KEY, dark ? "dark" : "light");
    }
    window.dispatchEvent(
      new CustomEvent("themechange", { detail: { dark } })
    );
  };

  const initTheme = () => {
    const stored = localStorage.getItem(THEME_KEY);
    const dark = stored ? stored === "dark" : systemPrefersDark();
    setTheme(dark, false);
  };

  const initThemeButtons = () => {
    document.querySelectorAll("[data-theme-toggle]").forEach((button) => {
      button.addEventListener("click", () => {
        setTheme(!root.classList.contains("dark"));
      });
    });
  };

  const initSidebar = () => {
    const sidebar = document.querySelector("[data-sidebar]");
    const overlay = document.querySelector("[data-sidebar-overlay]");
    if (!sidebar || !overlay) return;

    const setOpen = (open) => {
      sidebar.classList.toggle("-translate-x-full", !open);
      overlay.classList.toggle("hidden", !open);
      document.body.classList.toggle("overflow-hidden", open);
      document.querySelectorAll("[data-sidebar-open]").forEach((button) => {
        button.setAttribute("aria-expanded", String(open));
      });
    };

    document.querySelectorAll("[data-sidebar-open]").forEach((button) => {
      button.addEventListener("click", () => setOpen(true));
    });
    document.querySelectorAll("[data-sidebar-close]").forEach((button) => {
      button.addEventListener("click", () => setOpen(false));
    });
    overlay.addEventListener("click", () => setOpen(false));

    sidebar.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", () => {
        if (window.innerWidth < 1024) setOpen(false);
      });
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") setOpen(false);
    });

    window.addEventListener("resize", () => {
      if (window.innerWidth >= 1024) {
        document.body.classList.remove("overflow-hidden");
        overlay.classList.add("hidden");
      }
    });
  };

  const initAutoSubmit = () => {
    document.querySelectorAll("[data-auto-submit]").forEach((form) => {
      form.querySelectorAll("select").forEach((select) => {
        select.addEventListener("change", () => {
          if (typeof form.requestSubmit === "function") {
            form.requestSubmit();
          } else {
            form.submit();
          }
        });
      });
    });
  };

  const initMessages = () => {
    document.querySelectorAll("[data-message]").forEach((message) => {
      const dismiss = () => {
        message.classList.add("opacity-0", "translate-y-1");
        window.setTimeout(() => message.remove(), 200);
      };
      const button = message.querySelector("[data-message-close]");
      if (button) button.addEventListener("click", dismiss);
      window.setTimeout(dismiss, 7000);
    });
  };

  const initPasswordToggles = () => {
    document.querySelectorAll("[data-password-toggle]").forEach((button) => {
      const targetId = button.getAttribute("aria-controls");
      const input = targetId ? document.getElementById(targetId) : null;
      if (!input) return;

      button.addEventListener("click", () => {
        const show = input.type === "password";
        input.type = show ? "text" : "password";
        button.setAttribute("aria-pressed", String(show));
        button.setAttribute(
          "aria-label",
          show ? "Ocultar contraseña" : "Mostrar contraseña"
        );
        button.querySelectorAll("svg").forEach((icon, index) => {
          icon.classList.toggle("hidden", index === (show ? 0 : 1));
        });
      });
    });
  };

  const parseLocalizedAmount = (raw) => {
    const clean = String(raw).replace(/[^\d.,-]/g, "").trim();
    if (!clean) return Number.NaN;
    const lastComma = clean.lastIndexOf(",");
    const lastDot = clean.lastIndexOf(".");
    if (lastComma > -1 && lastDot > -1) {
      return lastComma > lastDot
        ? Number(clean.replace(/\./g, "").replace(",", "."))
        : Number(clean.replace(/,/g, ""));
    }
    if (lastComma > -1) return Number(clean.replace(",", "."));
    return Number(clean);
  };

  const initAmountPreview = () => {
    const form = document.querySelector("[data-form-ingreso]");
    if (!form) return;

    const amountInput = form.querySelector("[data-importe]");
    const totalEl = document.querySelector("[data-preview-total]");
    const reserveEl = document.querySelector("[data-preview-reserva]");
    const availableEl = document.querySelector("[data-preview-disponible]");
    const percentage = Number(form.dataset.porcentaje || "10");
    if (!amountInput || !totalEl || !reserveEl || !availableEl) return;

    const money = new Intl.NumberFormat("es-ES", {
      style: "currency",
      currency: "EUR",
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    });

    const update = () => {
      const amount = parseLocalizedAmount(amountInput.value);
      if (!Number.isFinite(amount) || amount <= 0) {
        totalEl.textContent = "—";
        reserveEl.textContent = "—";
        availableEl.textContent = "—";
        return;
      }
      const reserve =
        Math.round((amount * percentage) / 100 * 100 + Number.EPSILON) / 100;
      totalEl.textContent = money.format(amount);
      reserveEl.textContent = money.format(reserve);
      availableEl.textContent = money.format(amount - reserve);
    };

    amountInput.addEventListener("input", update);
    update();
  };

  const init = () => {
    initTheme();
    initThemeButtons();
    initSidebar();
    initAutoSubmit();
    initMessages();
    initPasswordToggles();
    initAmountPreview();

    if (window.lucide && typeof window.lucide.createIcons === "function") {
      window.lucide.createIcons();
    }
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
