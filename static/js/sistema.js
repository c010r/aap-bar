(() => {
    const ready = (callback) => {
        if (document.readyState === "loading") {
            document.addEventListener("DOMContentLoaded", callback, { once: true });
            return;
        }
        callback();
    };

    ready(() => {
        const bootstrapApi = window.bootstrap;

        document.querySelectorAll(".mensajes-flash .alert").forEach((alert) => {
            if (!bootstrapApi?.Alert) return;
            const isPersistent = alert.classList.contains("alert-danger") || alert.classList.contains("alert-warning");
            if (isPersistent) return;
            window.setTimeout(() => {
                bootstrapApi.Alert.getOrCreateInstance(alert).close();
            }, 5200);
        });

        document.querySelectorAll("#sidebarMovil .sidebar-link").forEach((link) => {
            link.addEventListener("click", () => {
                if (!bootstrapApi?.Offcanvas) return;
                const sidebar = document.getElementById("sidebarMovil");
                const instance = bootstrapApi.Offcanvas.getInstance(sidebar);
                instance?.hide();
            });
        });

        document.querySelectorAll(".app-table").forEach((table) => {
            if (table.closest(".comanda-items-table")) return;
            const headers = Array.from(table.querySelectorAll("thead th")).map((header) => header.textContent.trim());
            if (!headers.length) return;
            table.classList.add("card-table");
            table.closest(".table-responsive")?.classList.add("card-table-wrap");
            table.querySelectorAll("tbody tr").forEach((row) => {
                Array.from(row.children).forEach((cell, index) => {
                    if (cell.hasAttribute("colspan")) return;
                    cell.dataset.label = headers[index] || "";
                });
            });
        });

        document.querySelectorAll(".filter-panel input, .filter-panel select").forEach((field) => {
            const update = () => {
                field.classList.toggle("has-value", Boolean(field.value));
            };
            update();
            field.addEventListener("input", update);
            field.addEventListener("change", update);
        });

        const menuTabs = Array.from(document.querySelectorAll(".public-menu-tabs a"));
        if (menuTabs.length && "IntersectionObserver" in window) {
            const byId = new Map(menuTabs.map((link) => [link.hash.slice(1), link]));
            const setActive = (id) => {
                menuTabs.forEach((link) => {
                    const isActive = link.hash === `#${id}`;
                    link.classList.toggle("active", isActive);
                    if (isActive) {
                        link.setAttribute("aria-current", "true");
                    } else {
                        link.removeAttribute("aria-current");
                    }
                });
            };
            const observer = new IntersectionObserver((entries) => {
                const visible = entries
                    .filter((entry) => entry.isIntersecting)
                    .sort((a, b) => b.intersectionRatio - a.intersectionRatio)[0];
                if (visible && byId.has(visible.target.id)) {
                    setActive(visible.target.id);
                }
            }, {
                rootMargin: "-96px 0px -55% 0px",
                threshold: [0.15, 0.4, 0.7],
            });
            document.querySelectorAll(".public-menu-section[id]").forEach((section) => observer.observe(section));
        }

        document.querySelectorAll("form").forEach((form) => {
            form.addEventListener("submit", (event) => {
                const submitter = event.submitter || form.querySelector('button[type="submit"]:not([form])');
                if (!submitter || submitter.dataset.loading === "false") return;
                submitter.classList.add("is-loading");
                submitter.setAttribute("aria-busy", "true");
            });
        });

        const firstInvalid = document.querySelector(".invalid-feedback.d-block, .is-invalid");
        if (firstInvalid) {
            const field = firstInvalid.closest(".mb-3, .col-12, .col-md-6, .col-lg-4, .col-lg-8")?.querySelector("input, select, textarea");
            field?.focus({ preventScroll: true });
            firstInvalid.scrollIntoView({ block: "center", behavior: "smooth" });
        }
    });
})();
