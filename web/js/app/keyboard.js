// The keyboard drawer: typing and the keys a tablet keyboard lacks, for the touchpad.
// Tabs: Type (send text as you type, plus editing keys) · Numpad (real number-pad keys) ·
// F-keys (F1–F24) · Navigation. Shift, Ctrl and Alt are sticky: tap once for the next key,
// twice to keep them held. It opens at the top of the screen, clear of the touchpad's buttons and
// of the tablet's own on-screen keyboard, without blocking the touchpad.
import { css, h, icon, onTap, storage } from '../core/dom.js';
import { toastError } from '../core/ui.js';

const TAB_KEY = 'paddock.kbTab';

css(`
dialog.kbd { position: fixed; inset: calc(12px + var(--safe-t)) 0 auto 0; margin: 0 auto; width: min(760px, calc(100vw - 24px));
  max-height: min(70dvh, 520px); padding: 12px; display: flex; flex-direction: column; gap: 10px; z-index: 65; }
dialog.kbd:not([open]) { display: none; }
.kbd .kb-top { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.kbd .kb-tabs { display: flex; gap: 4px; padding: 3px; border-radius: 14px; background: var(--surface); }
.kbd .kb-tabs button { min-height: 36px; padding: 0 12px; border: 0; border-radius: 11px; background: transparent; color: var(--text-2); font-weight: 600; font-size: 14px; }
.kbd .kb-tabs button[aria-selected="true"] { background: var(--surface-3); color: var(--text); }
.kbd .kb-mods { display: flex; gap: 6px; margin-left: auto; }
.kbd .kb-mods button { min-height: 36px; padding: 0 12px; border-radius: 11px; border: 1px solid var(--border); background: var(--surface); font-weight: 600; font-size: 14px; color: var(--text-2); }
.kbd .kb-mods button.arm { border-color: var(--accent); color: var(--accent-text); background: var(--accent-soft); }
.kbd .kb-mods button.lock { background: var(--accent); border-color: var(--accent); color: var(--accent-ink, white); }
.kbd .kb-close { min-height: 36px; min-width: 36px; }
.kbd .kb-pane { overflow-y: auto; }
.kbd .kb-pane[hidden] { display: none; }
.kbd .kb-type { display: flex; flex-direction: column; gap: 8px; }
.kbd .kb-row { display: flex; gap: 6px; flex-wrap: wrap; }
.kbd .kb-grid { display: grid; gap: 6px; }
.kbd .kb-grid.num { grid-template-columns: repeat(4, minmax(0, 1fr)); max-width: 360px; margin: 0 auto; }
.kbd .kb-grid.fk { grid-template-columns: repeat(6, minmax(0, 1fr)); }
.kbd .kb-grid.nv { grid-template-columns: repeat(3, minmax(0, 1fr)); max-width: 420px; margin: 0 auto; }
.kbd .key { min-height: 50px; padding: 0 10px; border-radius: 12px; font-weight: 600; font-size: 16px; }
.kbd .key.tall { grid-row: span 2; } .kbd .key.wide { grid-column: span 2; } .kbd .key.gap { visibility: hidden; }
.kbd .kb-row .key { flex: 1 1 64px; }
@media (max-width: 560px) { .kbd .kb-grid.fk { grid-template-columns: repeat(4, minmax(0, 1fr)); } .kbd .kb-mods { margin-left: 0; } }
`);

const LAYOUTS = {
  num: [['numlock', 'Num'], ['numdiv', '/'], ['nummul', '*'], ['numsub', '−'], ['num7', '7'], ['num8', '8'], ['num9', '9'], ['numadd', '+', 'tall'],
    ['num4', '4'], ['num5', '5'], ['num6', '6'], ['num1', '1'], ['num2', '2'], ['num3', '3'], ['enter', 'Enter', 'tall'], ['num0', '0', 'wide'], ['numdec', '.']],
  fk: Array.from({ length: 24 }, (_, i) => [`f${i + 1}`, `F${i + 1}`]),
  nv: [['insert', 'Insert'], ['home', 'Home'], ['pageup', 'Page Up'], ['delete', 'Delete'], ['end', 'End'], ['pagedown', 'Page Down'],
    [null, '', 'gap'], ['up', '↑'], [null, '', 'gap'], ['left', '←'], ['down', '↓'], ['right', '→'],
    ['printscreen', 'Print Screen'], ['scrolllock', 'Scroll Lock'], ['pause', 'Pause']],
};
const EDIT_KEYS = [['backspace', '⌫'], ['enter', '⏎'], ['tab', 'Tab'], ['esc', 'Esc'], ['left', '←'], ['right', '→'], ['up', '↑'], ['down', '↓']];
const MODS = [['shift', 'Shift'], ['ctrl', 'Ctrl'], ['alt', 'Alt']];

let drawer = null;

/** Open the drawer (or close it if it's open). Returns true when it's now open. */
export function toggleKeyboard(conn, onChange) {
  if (drawer) { drawer.close(); return false; }
  const mods = { shift: 0, ctrl: 0, alt: 0 }; // 0 off · 1 next key only · 2 held
  const modBtns = {};
  const held = () => Object.keys(mods).filter((m) => mods[m]);
  const paintMods = () => {
    for (const [m] of MODS) {
      modBtns[m].className = mods[m] === 1 ? 'arm' : mods[m] === 2 ? 'lock' : '';
      modBtns[m].setAttribute('aria-pressed', String(mods[m] > 0));
      modBtns[m].title = mods[m] === 2 ? 'Held: tap to release' : mods[m] === 1 ? 'For the next key: tap again to hold' : '';
    }
  };
  const release = () => { for (const m of Object.keys(mods)) if (mods[m] === 1) mods[m] = 0; paintMods(); };
  const press = (key) => { conn.call('macros', 'press', { key, mods: held() }).catch(toastError); release(); };

  const modRow = h('div', { class: 'kb-mods' }, MODS.map(([m, label]) => {
    const b = h('button', { 'aria-pressed': 'false' }, label);
    onTap(b, () => { mods[m] = (mods[m] + 1) % 3; paintMods(); });
    modBtns[m] = b;
    return b;
  }));

  const keyBtn = ([key, label, cls = '']) => {
    const b = h('button', { class: `btn key ${cls}`, disabled: !key }, label);
    if (key) onTap(b, () => press(key));
    return b;
  };

  // Type: send text as it's typed; with a modifier held, a letter or digit becomes a shortcut (Ctrl+C).
  const input = h('input', { class: 'field', placeholder: 'Type here to type on the PC', autocomplete: 'off', autocapitalize: 'off', autocorrect: 'off', spellcheck: false });
  input.addEventListener('beforeinput', (e) => {
    e.preventDefault();
    if (e.inputType === 'insertText' || e.inputType === 'insertReplacementText' || e.inputType === 'insertFromPaste') {
      const text = e.data ?? e.dataTransfer?.getData('text/plain');
      if (!text) return;
      if (held().length && text.length === 1 && /^[a-z0-9]$/i.test(text)) press(text.toLowerCase());
      else conn.call('macros', 'type', { text }).catch(toastError);
    }
  });
  input.addEventListener('keydown', (e) => {
    const map = { Enter: 'enter', Backspace: 'backspace', Tab: 'tab', Escape: 'esc', ArrowLeft: 'left', ArrowRight: 'right', ArrowUp: 'up', ArrowDown: 'down' };
    if (map[e.key] && !e.isComposing) { e.preventDefault(); press(map[e.key]); }
  });
  const panes = {
    type: h('div', { class: 'kb-pane kb-type' }, input, h('div', { class: 'kb-row' }, EDIT_KEYS.map(keyBtn))),
    num: h('div', { class: 'kb-pane' }, h('div', { class: 'kb-grid num' }, LAYOUTS.num.map(keyBtn))),
    fk: h('div', { class: 'kb-pane' }, h('div', { class: 'kb-grid fk' }, LAYOUTS.fk.map(keyBtn))),
    nv: h('div', { class: 'kb-pane' }, h('div', { class: 'kb-grid nv' }, LAYOUTS.nv.map(keyBtn))),
  };
  const names = { type: 'Type', num: 'Numpad', fk: 'F-keys', nv: 'Navigation' };
  const tabBtns = {};
  const show = (t) => {
    for (const k of Object.keys(panes)) { panes[k].hidden = k !== t; tabBtns[k].setAttribute('aria-selected', String(k === t)); }
    storage.set(TAB_KEY, t);
    if (t === 'type') input.focus({ preventScroll: true });
  };
  const tabs = h('div', { class: 'kb-tabs', role: 'tablist' }, Object.keys(panes).map((k) => {
    const b = h('button', { role: 'tab' }, names[k]);
    onTap(b, () => show(k));
    tabBtns[k] = b;
    return b;
  }));
  const closeBtn = h('button', { class: 'btn icon ghost kb-close', 'aria-label': 'Close keyboard' }, icon('close'));

  drawer = h('dialog', { class: 'kbd', 'aria-label': 'Keyboard' }, h('div', { class: 'kb-top' }, tabs, modRow, closeBtn), ...Object.values(panes));
  onTap(closeBtn, () => drawer.close());
  drawer.addEventListener('close', () => { drawer.remove(); drawer = null; onChange?.(false); });
  drawer.addEventListener('keydown', (e) => { if (e.key === 'Escape' && document.activeElement !== input) drawer.close(); });
  document.body.append(drawer);
  drawer.show(); // not modal: the touchpad stays usable above it
  paintMods();
  const last = storage.get(TAB_KEY, 'type');
  show(panes[last] ? last : 'type');
  onChange?.(true);
  return true;
}

export function closeKeyboard() { drawer?.close(); }
