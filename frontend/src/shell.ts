import { shell as t } from "./i18n/es";

export type Page = "editor" | "operator" | "voice";

const icons: Record<Page, string> = {
  editor: '<path d="M4 6h10M4 12h16M4 18h8"/>',
  operator: '<rect x="4" y="5" width="16" height="11" rx="2"/><path d="M9 20h6M12 16v4"/>',
  voice: '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/>',
};

const links: { page: Page; href: string; label: string }[] = [
  { page: "editor", href: "#/", label: t.editor },
  { page: "operator", href: "#/operator", label: t.operator },
  { page: "voice", href: "#/voice", label: t.voice },
];

/** Side menu shared by every screen. */
export function nav(active: Page): string {
  return `
    <aside class="nav surface">
      <div class="brand"><i aria-hidden="true"></i><div><b>${t.brand}</b><small>${t.tagline}</small></div></div>
      <nav>
        ${links
          .map(
            (l) => `<a href="${l.href}" class="${l.page === active ? "on" : ""}" ${l.page === active ? 'aria-current="page"' : ""}>
              <svg viewBox="0 0 24 24" aria-hidden="true">${icons[l.page]}</svg>${l.label}</a>`,
          )
          .join("")}
      </nav>
    </aside>`;
}
