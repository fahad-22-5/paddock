// The dock's theme, chosen per device in the PC console. Remembered locally so the right
// look shows at once on the next launch, before the connection is up.
import { storage } from './dom.js';
import { refreshSparklineColors } from '../ui/sparkline.js';

const KEY = 'paddock.theme';
const CLASSIC_ACCENT = '#0a84ff';
export const THEME_NAMES = {
  classic: 'Classic', nightshift: 'Night Shift', 'nightshift-paper': 'Night Shift Paper',
  phosphor: 'Phosphor', 'phosphor-amber': 'Phosphor Amber',
  windows11: 'Windows 11', 'windows11-light': 'Windows 11 Light',
};
const BG = {
  classic: '#07090d', nightshift: '#0d0d0a', 'nightshift-paper': '#f1eee6', phosphor: '#030703', 'phosphor-amber': '#070402',
  windows11: '#202020', 'windows11-light': '#f3f3f3',
};
const LIGHT = new Set(['nightshift-paper', 'windows11-light']);
// What each theme uses when you haven't picked an accent colour yourself.
const OWN_ACCENT = { nightshift: 'signal red', 'nightshift-paper': 'signal red', windows11: 'Windows blue', 'windows11-light': 'Windows blue' };
// Themes whose whole palette is one colour: the accent setting doesn't apply to them.
const OWN_COLOUR = new Set(['phosphor', 'phosphor-amber']);

export const currentTheme = () => document.documentElement.dataset.theme || 'classic';

/** The accent to set inline, or null to keep the theme's own. */
export function accentFor(theme, picked) {
  const custom = picked && picked.toLowerCase() !== CLASSIC_ACCENT;
  if (!theme || theme === 'classic') return picked || CLASSIC_ACCENT;
  if (OWN_COLOUR.has(theme)) return null;
  return custom ? picked : null; // Night Shift keeps its red unless you picked a colour
}

/** One line for the accent picker explaining how the current theme uses it, or ''. */
export function accentNote(theme) {
  if (OWN_COLOUR.has(theme)) return `${THEME_NAMES[theme]} uses its own colour, so the accent colour doesn't apply.`;
  if (OWN_ACCENT[theme]) return `${THEME_NAMES[theme]} uses ${OWN_ACCENT[theme]} until you pick another colour (the first blue is the Classic default).`;
  return '';
}

/** Black or white text, whichever reads better on a picked accent colour. */
export function inkFor(hex) {
  const m = /^#?([0-9a-f]{6})$/i.exec(hex || '');
  if (!m) return '#ffffff';
  const n = parseInt(m[1], 16);
  const lin = (c) => { c /= 255; return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; };
  const L = 0.2126 * lin(n >> 16) + 0.7152 * lin((n >> 8) & 255) + 0.0722 * lin(n & 255);
  return L > 0.35 ? '#000000' : '#ffffff';
}

/** Set (or clear) the inline accent and its text colour on an element. */
export function setAccent(root, accent) {
  if (accent) { root.style.setProperty('--accent', accent); root.style.setProperty('--accent-ink', inkFor(accent)); }
  else { root.style.removeProperty('--accent'); root.style.removeProperty('--accent-ink'); }
}

export function setThemeAttr(root, theme) {
  const t = BG[theme] ? theme : 'classic';
  if (t === 'classic') delete root.dataset.theme; else root.dataset.theme = t;
  root.style.colorScheme = LIGHT.has(t) ? 'light' : 'dark';
  return t;
}

export function applyTheme(theme) {
  const t = setThemeAttr(document.documentElement, theme);
  document.querySelector('meta[name="theme-color"]')?.setAttribute('content', BG[t]);
  storage.set(KEY, t);
  refreshSparklineColors();
  window.dispatchEvent(new CustomEvent('paddock-theme', { detail: t }));
}

export function restoreTheme() {
  applyTheme(storage.get(KEY, 'classic'));
}
