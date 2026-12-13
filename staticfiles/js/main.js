/* ======================================================================
   Dance Inline Alicante — main.js (ES6+ sin dependencias externas)
   Reveals, navbar, menú móvil, soporte progresivo de <dialog> + Invoker
   Commands, galería, encuestas interactivas, formset dinámico y toasts.
   ====================================================================== */
(() => {
  "use strict";

  const prefersReducedMotion = window.matchMedia(
    "(prefers-reduced-motion: reduce)"
  ).matches;

  /* ------------------------------------------------------------------
     1. Reveal on scroll (IntersectionObserver)
     ------------------------------------------------------------------ */
  const initReveal = () => {
    const elements = document.querySelectorAll(".reveal");
    if (!elements.length) return;

    if (prefersReducedMotion || !("IntersectionObserver" in window)) {
      elements.forEach((el) => el.classList.add("reveal--visible"));
      return;
    }

    const io = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          entry.target.classList.add("reveal--visible");
          io.unobserve(entry.target);
        });
      },
      { threshold: 0.1, rootMargin: "0px 0px -24px 0px" }
    );
    elements.forEach((el) => io.observe(el));
  };

  /* ------------------------------------------------------------------
     2. Navbar: estado "scrolled"
     ------------------------------------------------------------------ */
  const initNavbar = () => {
    const bar = document.querySelector("[data-navbar-bar]");
    if (!bar) return;

    const update = () => {
      bar.toggleAttribute("data-scrolled", window.scrollY > 16);
    };
    window.addEventListener("scroll", update, { passive: true });
    update();
  };

  /* ------------------------------------------------------------------
     3. Menú móvil
     ------------------------------------------------------------------ */
  const initMenu = () => {
    const toggle = document.querySelector("[data-menu-toggle]");
    const panel = document.querySelector("[data-menu-panel]");
    if (!toggle || !panel) return;

    const iconOpen = toggle.querySelector("[data-icon-open]");
    const iconClose = toggle.querySelector("[data-icon-close]");

    const setAbierto = (abierto) => {
      panel.classList.toggle("hidden", !abierto);
      toggle.setAttribute("aria-expanded", String(abierto));
      const sr = toggle.querySelector("span.sr-only");
      if (sr) sr.textContent = abierto ? "Cerrar menú" : "Abrir menú";
      iconOpen?.classList.toggle("hidden", abierto);
      iconClose?.classList.toggle("hidden", !abierto);
    };

    toggle.addEventListener("click", () => {
      setAbierto(panel.classList.contains("hidden"));
    });

    panel.querySelectorAll("[data-menu-link]").forEach((link) => {
      link.addEventListener("click", () => setAbierto(false));
    });

    document.addEventListener("keydown", (event) => {
      if (event.key !== "Escape" || panel.classList.contains("hidden")) return;
      setAbierto(false);
      toggle.focus();
    });
  };

  /* ------------------------------------------------------------------
     4. Toggle de visibilidad de contraseña
     ------------------------------------------------------------------ */
  const initPasswordToggles = () => {
    document.querySelectorAll("[data-toggle-password]").forEach((btn) => {
      const targetId = btn.getAttribute("data-target");
      const input = targetId ? document.getElementById(targetId) : null;
      if (!input) return;

      const eyeOpen = btn.querySelector("[data-eye-open]");
      const eyeClosed = btn.querySelector("[data-eye-closed]");

      btn.addEventListener("click", () => {
        const showing = input.type === "text";
        input.type = showing ? "password" : "text";
        btn.setAttribute("aria-pressed", String(!showing));
        btn.setAttribute(
          "aria-label",
          showing ? "Mostrar contraseña" : "Ocultar contraseña"
        );
        eyeOpen?.classList.toggle("hidden", !showing);
        eyeClosed?.classList.toggle("hidden", showing);
      });
    });
  };

  /* ------------------------------------------------------------------
     5. Soporte progresivo para <dialog closedby="any"> e Invoker Commands
     ------------------------------------------------------------------ */
  const initDialogSupport = () => {
    // Fallback de light-dismiss usando pointerdown + pointerup + rect
    if (!("closedBy" in HTMLDialogElement.prototype)) {
      const isOutside = (event, dialog) => {
        const rect = dialog.getBoundingClientRect();
        return (
          event.clientX < rect.left ||
          event.clientX > rect.right ||
          event.clientY < rect.top ||
          event.clientY > rect.bottom
        );
      };

      document.querySelectorAll('dialog[closedby="any"]').forEach((dialog) => {
        let pressedOutside = false;
        dialog.addEventListener("pointerdown", (event) => {
          pressedOutside = isOutside(event, dialog);
        });
        dialog.addEventListener("pointerup", (event) => {
          if (pressedOutside && isOutside(event, dialog)) {
            dialog.close();
          }
          pressedOutside = false;
        });
      });
    }

    // Fallback ligero para Invoker Commands (commandfor / command)
    if (!("commandForElement" in HTMLButtonElement.prototype)) {
      document.addEventListener("click", (event) => {
        const trigger = event.target.closest("button[commandfor][command]");
        if (!trigger) return;

        const targetId = trigger.getAttribute("commandfor");
        const command = trigger.getAttribute("command");
        const target = targetId ? document.getElementById(targetId) : null;
        if (!(target instanceof HTMLDialogElement)) return;

        if (command === "show-modal" && !target.open) {
          target.showModal();
        } else if (command === "close" && target.open) {
          target.close();
        }
      });
    }
  };

  /* ------------------------------------------------------------------
     6. Galería en <dialog> nativo (solo socios)
     ------------------------------------------------------------------ */
  const initGaleria = () => {
    const dialog = document.querySelector("dialog[data-galeria]");
    const dataScript = document.getElementById("galeria-data");
    if (!dialog || !dataScript) return;

    let medias;
    try {
      medias = JSON.parse(dataScript.textContent);
    } catch {
      return;
    }
    if (!Array.isArray(medias) || !medias.length) return;

    const botonPrev = dialog.querySelector("[data-galeria-prev]");
    const botonNext = dialog.querySelector("[data-galeria-next]");
    const contador = dialog.querySelector("[data-galeria-counter]");
    const caption = dialog.querySelector("[data-galeria-caption]");
    const contenedorMedia = dialog.querySelector("[data-galeria-media]");

    let indice = 0;

    const mediasVisibles = () => medias.filter((m) => m && m.src);

    const limpiarMedia = () => {
      const video = contenedorMedia.querySelector("video");
      if (video) {
        video.pause();
        video.removeAttribute("src");
        video.load();
      }
      contenedorMedia.replaceChildren();
    };

    const render = () => {
      const lista = mediasVisibles();
      if (!lista.length) return;
      const media = lista[indice];

      limpiarMedia();
      if (media.tipo === "video") {
        const video = document.createElement("video");
        video.src = media.src;
        video.muted = true;
        video.autoplay = true;
        video.controls = true;
        video.playsInline = true;
        video.className = "max-h-[75dvh] max-w-full";
        video.setAttribute(
          "aria-label",
          media.titulo || "Vídeo de las quedadas"
        );
        contenedorMedia.appendChild(video);
        video.play().catch(() => {});
      } else {
        const img = document.createElement("img");
        img.src = media.src;
        img.alt = media.titulo || "Foto de las quedadas";
        img.className = "max-h-[75dvh] max-w-full object-contain";
        contenedorMedia.appendChild(img);
      }

      if (contador) {
        contador.textContent = `${media.tipo === "video" ? "Vídeo" : "Foto"} ${
          indice + 1
        } de ${lista.length}`;
      }
      if (caption) {
        caption.textContent = media.titulo || "";
      }
    };

    const abrir = (index) => {
      const lista = mediasVisibles();
      indice = Math.min(Math.max(0, index), lista.length - 1);
      render();
      dialog.showModal();
    };

    const paso = (delta) => {
      const total = mediasVisibles().length;
      indice = (indice + delta + total) % total;
      render();
    };

    document.querySelectorAll("[data-gallery-open]").forEach((boton) => {
      boton.addEventListener("click", () => {
        const index = Number.parseInt(
          boton.getAttribute("data-gallery-index") ?? "0",
          10
        );
        abrir(Number.isNaN(index) ? 0 : index);
      });
    });

    dialog.addEventListener("close", limpiarMedia);

    dialog.addEventListener("keydown", (event) => {
      if (event.key === "ArrowLeft") paso(-1);
      else if (event.key === "ArrowRight") paso(1);
    });

    botonPrev?.addEventListener("click", () => paso(-1));
    botonNext?.addEventListener("click", () => paso(1));
  };

  /* ------------------------------------------------------------------
     7. Encuestas interactivas (AJAX progresivo + apertura por ?encuesta=)
     ------------------------------------------------------------------ */
  const initEncuestas = () => {
    // Auto-apertura si viene ?encuesta=<id> en la URL
    const autoDialog = document.querySelector(
      'dialog[data-encuesta-dialog][data-auto-open="true"]'
    );
    if (autoDialog instanceof HTMLDialogElement && !autoDialog.open) {
      autoDialog.showModal();
      const url = new URL(window.location.href);
      url.searchParams.delete("encuesta");
      window.history.replaceState({}, "", url.toString());
    }

    document.querySelectorAll("form[data-encuesta-form]").forEach((form) => {
      const encuestaId = form.getAttribute("data-encuesta-id");
      const statusBox = form.querySelector("[data-encuesta-status]");
      const submitBtn = form.querySelector("[data-encuesta-submit]");
      const modalTotal = form.querySelector("[data-encuesta-modal-total]");

      const mostrarEstado = (mensaje, esError) => {
        if (!statusBox) return;
        statusBox.textContent = mensaje;
        statusBox.className = esError
          ? "rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-semibold text-red-900"
          : "rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-semibold text-emerald-900";
      };

      form.addEventListener("submit", async (event) => {
        event.preventDefault();

        const marcadas = form.querySelectorAll('input[name="opciones"]:checked');
        if (!marcadas.length) {
          mostrarEstado(
            "⚠ Debes seleccionar al menos una opción antes de enviar tu voto.",
            true
          );
          const primerInput = form.querySelector('input[name="opciones"]');
          primerInput?.focus();
          return;
        }

        if (submitBtn) {
          submitBtn.disabled = true;
          submitBtn.dataset.prevText = submitBtn.textContent;
          submitBtn.textContent = "Guardando voto...";
        }

        try {
          const response = await fetch(form.action, {
            method: "POST",
            body: new FormData(form),
            headers: {
              "X-Requested-With": "XMLHttpRequest",
              Accept: "application/json",
            },
            credentials: "same-origin",
          });

          const data = await response.json();
          if (!response.ok || !data.ok) {
            mostrarEstado(
              `⚠ ${data.error || "No se pudo registrar tu voto."}`,
              true
            );
            return;
          }

          mostrarEstado(`✓ ${data.mensaje}`, false);

          // Actualizar barras de resultados dentro del modal
          if (data.mostrar_resultados && Array.isArray(data.opciones)) {
            data.opciones.forEach((op) => {
              const meta = form.querySelector(`[data-opcion-meta="${op.id}"]`);
              const track = form.querySelector(
                `[data-opcion-track="${op.id}"]`
              );
              const bar = form.querySelector(`[data-opcion-bar="${op.id}"]`);
              if (meta) {
                meta.textContent = `${op.votos} ${
                  op.votos === 1 ? "voto" : "votos"
                } (${op.porcentaje}%)`;
                meta.classList.remove("hidden");
              }
              if (track) track.classList.remove("hidden");
              if (bar) bar.style.width = `${op.porcentaje}%`;
            });
          }

          // Actualizar contadores y badges en el modal, landing y quedada
          const total = data.total_votos ?? 0;
          if (modalTotal) {
            modalTotal.textContent = `Participación actual: ${total} ${
              total === 1 ? "socio" : "socios"
            }`;
          }

          if (encuestaId) {
            document
              .querySelectorAll(`[data-encuesta-card-badge="${encuestaId}"]`)
              .forEach((badge) => {
                badge.textContent = "✓ Ya has votado";
                badge.classList.remove(
                  "bg-amber-100",
                  "text-amber-900",
                  "bg-white",
                  "text-brand-800"
                );
                badge.classList.add("bg-emerald-100", "text-emerald-800");
              });

            document
              .querySelectorAll(`[data-encuesta-card-cta="${encuestaId}"]`)
              .forEach((cta) => {
                cta.textContent = "Ver resultados y mi voto";
              });

            const numOpciones = form.querySelectorAll(
              'input[name="opciones"]'
            ).length;
            document
              .querySelectorAll(`[data-encuesta-card-count="${encuestaId}"]`)
              .forEach((counterEl) => {
                counterEl.textContent = `${total} ${
                  total === 1
                    ? "socio ha participado"
                    : "socios han participado"
                } · ${numOpciones} opciones`;
              });
          }

          if (submitBtn) {
            submitBtn.dataset.prevText = "Actualizar mi voto";
          }
        } catch {
          mostrarEstado(
            "⚠ Error de conexión al guardar tu voto. Inténtalo de nuevo.",
            true
          );
        } finally {
          if (submitBtn) {
            submitBtn.disabled = false;
            submitBtn.textContent =
              submitBtn.dataset.prevText || "Actualizar mi voto";
          }
        }
      });
    });
  };

  /* ------------------------------------------------------------------
     8. Formset dinámico de opciones (panel de administración)
     ------------------------------------------------------------------ */
  const initOptionFormset = () => {
    const container = document.querySelector("[data-option-formset]");
    if (!container) return;

    const list = container.querySelector("[data-option-list]");
    const template = container.querySelector("template[data-option-template]");
    const addBtn = container.querySelector("[data-add-option]");
    const totalFormsInput = container.querySelector(
      'input[name$="-TOTAL_FORMS"]'
    );
    if (!list || !template || !addBtn || !totalFormsInput) return;

    const bindRemove = (row) => {
      const btn = row.querySelector("[data-remove-option]");
      if (!btn || btn.dataset.bound === "true") return;
      btn.dataset.bound = "true";

      btn.addEventListener("click", () => {
        const deleteCheckbox = row.querySelector('input[name$="-DELETE"]');
        if (deleteCheckbox) {
          deleteCheckbox.checked = true;
        }
        row.classList.add("hidden");
      });
    };

    list.querySelectorAll("[data-option-row]").forEach(bindRemove);

    addBtn.addEventListener("click", () => {
      const idx = Number.parseInt(totalFormsInput.value, 10) || 0;
      const fragment = template.content.cloneNode(true);

      fragment
        .querySelectorAll("[name], [id], label[for]")
        .forEach((element) => {
          if (element.hasAttribute("name")) {
            element.setAttribute(
              "name",
              element.getAttribute("name").replace(/__prefix__/g, String(idx))
            );
          }
          if (element.hasAttribute("id")) {
            element.setAttribute(
              "id",
              element.getAttribute("id").replace(/__prefix__/g, String(idx))
            );
          }
          if (element.hasAttribute("for")) {
            element.setAttribute(
              "for",
              element.getAttribute("for").replace(/__prefix__/g, String(idx))
            );
          }
        });

      const newRow = fragment.querySelector("[data-option-row]");
      const ordenInput = fragment.querySelector('input[name$="-orden"]');
      if (ordenInput && !ordenInput.value) {
        ordenInput.value = String(idx);
      }

      list.appendChild(fragment);
      totalFormsInput.value = String(idx + 1);

      if (newRow) {
        bindRemove(newRow);
        const textInput = newRow.querySelector('input[name$="-texto"]');
        textInput?.focus();
      }
    });
  };

  /* ------------------------------------------------------------------
     9. Toasts con cierre manual y autodescarga
     ------------------------------------------------------------------ */
  const initToasts = () => {
    document.querySelectorAll("[data-toast]").forEach((toast) => {
      const cerrar = () => {
        if (toast.dataset.closing === "true") return;
        toast.dataset.closing = "true";
        toast.style.transition = "opacity 0.3s ease, transform 0.3s ease";
        toast.style.opacity = "0";
        toast.style.transform = "translateY(-8px)";
        window.setTimeout(() => toast.remove(), 320);
      };

      const closeBtn = toast.querySelector("[data-toast-close]");
      closeBtn?.addEventListener("click", cerrar);

      const ttl = Number.parseInt(toast.getAttribute("data-ttl") ?? "4500", 10);
      window.setTimeout(cerrar, Number.isNaN(ttl) ? 4500 : ttl);
    });
  };

  /* ------------------------------------------------------------------
     10. Gestión de consentimiento de cookies (AEPD / LSSI-CE / RGPD)
     ------------------------------------------------------------------ */
  const initCookieConsent = () => {
    const COOKIE_NAME = "danceinline_cookie_consent";
    const CONSENT_VERSION = 1;
    const MAX_AGE_SECONDS = 31536000; // 12 meses

    const banner = document.querySelector("[data-cookie-banner]");
    const dialog = document.querySelector("dialog[data-cookie-dialog]");
    const toggleExternos = document.querySelector('[data-cookie-toggle="externos"]');
    const statusNodes = document.querySelectorAll("[data-cookie-status-text]");

    const readConsent = () => {
      const pairs = document.cookie ? document.cookie.split(";") : [];
      for (const pair of pairs) {
        const idx = pair.indexOf("=");
        if (idx === -1) continue;
        const name = pair.slice(0, idx).trim();
        if (name !== COOKIE_NAME) continue;
        try {
          const parsed = JSON.parse(decodeURIComponent(pair.slice(idx + 1).trim()));
          if (
            parsed &&
            parsed.v === CONSENT_VERSION &&
            typeof parsed.externos === "boolean"
          ) {
            return {
              v: CONSENT_VERSION,
              necesarios: true,
              externos: parsed.externos,
              ts: typeof parsed.ts === "string" ? parsed.ts : null,
            };
          }
        } catch {
          return null;
        }
      }
      return null;
    };

    const applyEmbeds = (consent) => {
      document.querySelectorAll("[data-cookie-embed]").forEach((container) => {
        const category = container.getAttribute("data-cookie-embed");
        const src = container.getAttribute("data-embed-src");
        const title = container.getAttribute("data-embed-title") || "Contenido externo";
        const placeholder = container.querySelector("[data-embed-placeholder]");
        const slot = container.querySelector("[data-embed-slot]");
        if (!category || !src || !slot) return;

        const allowed = Boolean(consent && consent[category] === true);
        if (allowed) {
          if (!slot.querySelector("iframe")) {
            const iframe = document.createElement("iframe");
            iframe.src = src;
            iframe.title = title;
            iframe.width = "400";
            iframe.height = "176";
            iframe.className = "h-44 w-full border-0";
            iframe.loading = "lazy";
            iframe.referrerPolicy = "no-referrer-when-downgrade";
            slot.appendChild(iframe);
          }
          slot.classList.remove("hidden");
          placeholder?.classList.add("hidden");
        } else {
          slot.replaceChildren();
          slot.classList.add("hidden");
          placeholder?.classList.remove("hidden");
        }
      });
    };

    const updateStatusText = (consent) => {
      if (!statusNodes.length) return;
      let text;
      if (!consent) {
        text =
          "Pendiente de elección: solo cookies técnicas necesarias activas (Google Maps bloqueado).";
      } else if (consent.externos) {
        text =
          "Cookies técnicas necesarias + contenido externo de terceros (Google Maps) aceptados.";
      } else {
        text =
          "Solo cookies técnicas necesarias activas (contenido externo de terceros rechazado).";
      }
      statusNodes.forEach((node) => {
        node.textContent = text;
      });
    };

    const syncToggles = (consent) => {
      if (toggleExternos instanceof HTMLInputElement) {
        toggleExternos.checked = Boolean(consent && consent.externos === true);
      }
    };

    const writeConsent = ({ externos }) => {
      const consent = {
        v: CONSENT_VERSION,
        necesarios: true,
        externos: Boolean(externos),
        ts: new Date().toISOString(),
      };
      const secureFlag = window.location.protocol === "https:" ? "; Secure" : "";
      document.cookie = `${COOKIE_NAME}=${encodeURIComponent(
        JSON.stringify(consent)
      )}; Max-Age=${MAX_AGE_SECONDS}; Path=/; SameSite=Lax${secureFlag}`;

      if (banner) banner.hidden = true;
      syncToggles(consent);
      updateStatusText(consent);
      applyEmbeds(consent);

      if (dialog instanceof HTMLDialogElement && dialog.open) {
        dialog.close();
      }

      document.dispatchEvent(
        new CustomEvent("danceinline:cookie-consent", { detail: consent })
      );
    };

    // Estado inicial al cargar la página
    const current = readConsent();
    if (!current && banner) {
      banner.hidden = false;
    }
    syncToggles(current);
    updateStatusText(current);
    applyEmbeds(current);

    // Sincronizar toggles al abrir el configurador (el modal lo abre commandfor / initDialogSupport)
    document.querySelectorAll("[data-cookie-open-settings]").forEach((btn) => {
      btn.addEventListener("click", () => {
        syncToggles(readConsent());
      });
    });

    // Aceptar todas
    document.querySelectorAll("[data-cookie-accept-all]").forEach((btn) => {
      btn.addEventListener("click", () => {
        writeConsent({ externos: true });
      });
    });

    // Rechazar no esenciales
    document.querySelectorAll("[data-cookie-reject-all]").forEach((btn) => {
      btn.addEventListener("click", () => {
        writeConsent({ externos: false });
      });
    });

    // Guardar preferencias granulares desde el modal
    document.querySelectorAll("[data-cookie-save]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const externos =
          toggleExternos instanceof HTMLInputElement ? toggleExternos.checked : false;
        writeConsent({ externos });
      });
    });

    // Aceptar categoría concreta desde un bloque embebido (ej. Google Maps en footer)
    document.querySelectorAll("[data-cookie-accept-category]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const category = btn.getAttribute("data-cookie-accept-category");
        const existing = readConsent() || { externos: false };
        if (category === "externos") {
          writeConsent({ externos: true });
        } else {
          writeConsent({ externos: Boolean(existing.externos) });
        }
      });
    });
  };

  const init = () => {
    initReveal();
    initNavbar();
    initMenu();
    initPasswordToggles();
    initDialogSupport();
    initGaleria();
    initEncuestas();
    initOptionFormset();
    initToasts();
    initCookieConsent();
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
