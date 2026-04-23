const fs = require("fs");
const { test, expect } = require("@playwright/test");

const baseUrl = process.env.UX_BASE_URL || "http://127.0.0.1:8000";
const publicMenuUrl = process.env.UX_PUBLIC_MENU_URL || "http://menu.localhost:8000/";
const storageState = process.env.UX_STORAGE_STATE;

const pages = [
  { name: "login", url: `${baseUrl}/login/`, auth: false },
  { name: "public-menu", url: publicMenuUrl, auth: false },
  { name: "dashboard", url: `${baseUrl}/dashboard/`, auth: true },
  { name: "reportes", url: `${baseUrl}/reportes/`, auth: true },
  { name: "comandas", url: `${baseUrl}/comandas/`, auth: true },
  { name: "cocina", url: `${baseUrl}/comandas/cocina/`, auth: true },
  { name: "productos", url: `${baseUrl}/productos/`, auth: true },
  { name: "usuario-form", url: `${baseUrl}/usuarios/nuevo/`, auth: true },
  { name: "reserva-form", url: `${baseUrl}/reservas/nueva/`, auth: true },
];

const viewports = [
  { name: "desktop", viewport: { width: 1440, height: 1000 } },
  { name: "mobile", viewport: { width: 390, height: 844 } },
];

test.describe("UX smoke audit", () => {
  for (const viewportConfig of viewports) {
    for (const pageConfig of pages) {
      test(`${pageConfig.name} ${viewportConfig.name}`, async ({ browser }) => {
        const context = await browser.newContext({
          viewport: viewportConfig.viewport,
          storageState: pageConfig.auth && storageState && fs.existsSync(storageState) ? storageState : undefined,
        });
        const page = await context.newPage();
        await page.goto(pageConfig.url, { waitUntil: "networkidle" });

        const audit = await page.evaluate(() => {
          const parseRgb = (value) => {
            const match = value.match(/rgba?\((\d+),\s*(\d+),\s*(\d+)(?:,\s*([0-9.]+))?\)/);
            if (!match) return null;
            return {
              r: Number(match[1]),
              g: Number(match[2]),
              b: Number(match[3]),
              a: match[4] === undefined ? 1 : Number(match[4]),
            };
          };

          const luminance = ({ r, g, b }) => {
            const convert = (channel) => {
              const value = channel / 255;
              return value <= 0.03928 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
            };
            return 0.2126 * convert(r) + 0.7152 * convert(g) + 0.0722 * convert(b);
          };

          const contrastRatio = (foreground, background) => {
            const fg = luminance(foreground);
            const bg = luminance(background);
            return (Math.max(fg, bg) + 0.05) / (Math.min(fg, bg) + 0.05);
          };

          const findBackground = (element) => {
            let current = element;
            while (current) {
              const color = parseRgb(window.getComputedStyle(current).backgroundColor);
              if (color && color.a > 0.95) return color;
              current = current.parentElement;
            }
            return { r: 255, g: 255, b: 255, a: 1 };
          };

          const doc = document.documentElement;
          const body = document.body;
          const overflow = Math.max(doc.scrollWidth, body.scrollWidth) - doc.clientWidth;
          const smallControls = Array.from(document.querySelectorAll(".btn, button, input, select, textarea"))
            .filter((element) => {
              const rect = element.getBoundingClientRect();
              const style = window.getComputedStyle(element);
              return rect.width > 0
                && rect.height > 0
                && style.visibility !== "hidden"
                && style.display !== "none"
                && (rect.width < 30 || rect.height < 30);
            })
            .map((element) => ({
              tag: element.tagName.toLowerCase(),
              text: (element.textContent || element.getAttribute("aria-label") || element.getAttribute("title") || "").trim(),
              width: Math.round(element.getBoundingClientRect().width),
              height: Math.round(element.getBoundingClientRect().height),
            }));

          const contrastFailures = Array.from(document.querySelectorAll(".btn, .badge, .form-label, .page-header h1, .panel-title h2"))
            .filter((element) => {
              const rect = element.getBoundingClientRect();
              const text = (element.textContent || "").trim();
              const style = window.getComputedStyle(element);
              return text
                && rect.width > 0
                && rect.height > 0
                && style.visibility !== "hidden"
                && style.display !== "none";
            })
            .map((element) => {
              const style = window.getComputedStyle(element);
              const foreground = parseRgb(style.color);
              const background = findBackground(element);
              if (!foreground || !background) return null;
              return {
                text: (element.textContent || "").trim().replace(/\s+/g, " ").slice(0, 80),
                selector: element.className || element.tagName.toLowerCase(),
                ratio: Number(contrastRatio(foreground, background).toFixed(2)),
              };
            })
            .filter(Boolean)
            .filter((item) => item.ratio < 3);

          return {
            overflow,
            smallControls,
            contrastFailures,
            title: document.title,
          };
        });

        expect(audit.title.length).toBeGreaterThan(0);
        expect(audit.overflow, JSON.stringify(audit, null, 2)).toBeLessThanOrEqual(2);
        expect(audit.smallControls, JSON.stringify(audit, null, 2)).toEqual([]);
        expect(audit.contrastFailures, JSON.stringify(audit, null, 2)).toEqual([]);

        await context.close();
      });
    }
  }
});
