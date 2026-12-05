// Action tiles: launcher shortcuts (programs, links, folders, commands) and macros
// (keyboard shortcuts, text snippets). Tapping one asks the PC to run the action by id;
// the PC only runs actions defined in its config.json.
import { h, icon, onTap, css } from '../core/dom.js';
import { sheet } from '../core/ui.js';

const TYPE_ICON = { exe: 'app', app: 'app', url: 'globe', folder: 'folder', shell: 'terminal', keys: 'keyboard', text: 'text', steps: 'bolt', toggle: 'power' };
const SOURCE_ICON = { mic: 'mic', speaker: 'volume', capslock: 'up', numlock: 'keyboard' };
const HOLD_MS = 500;

css(`
.tile.toggle .sub { font-family: inherit; font-weight: 700; letter-spacing: .04em; text-transform: uppercase; color: var(--text-3); }
.tile.toggle.on { background: color-mix(in oklab, var(--accent) 22%, var(--surface)); border-color: color-mix(in oklab, var(--accent) 55%, transparent); }
.tile.toggle.on .art { background: var(--accent); color: var(--accent-ink, white); }
.tile.toggle.on .sub { color: var(--accent-text); }
.tile.toggle.unavailable { opacity: .5; }
`);
const iconCache = new Map(); // `${id}:${sig}` -> Promise<objectURL|null>

function loadIcon(token, id, a) {
  const key = `${id}:${a.type}:${a.label}`;
  if (!iconCache.has(key)) {
    iconCache.set(key, fetch(`/api/actions/icon/${encodeURIComponent(id)}`, { headers: { authorization: `Bearer ${token}` } })
      .then((r) => (r.ok ? r.blob() : null))
      .then((b) => (b ? URL.createObjectURL(b) : null))
      .catch(() => { iconCache.delete(key); return null; }));
  }
  return iconCache.get(key);
}

/** The square artwork for an action: emoji, the program's own icon, or a type glyph. */
export function actionArt(shellOrCtx, id, a, small = false) {
  const art = h('span', { class: small ? '' : 'art' });
  if (a.color) art.style.setProperty('--tile-color', a.color);
  if (a.icon) {
    art.textContent = a.icon;
  } else {
    art.append(icon(TYPE_ICON[a.type] || 'app'));
    if (a.has_icon) {
      loadIcon(shellOrCtx.conn.token, id, a).then((url) => {
        if (!url) return;
        art.replaceChildren(h('img', { src: url, alt: '' }));
        art.classList.add('has-img');
      });
    }
  }
  return art;
}

export function mountActionTile(el, item, ctx) {
  const id = item.action;
  const a = ctx.config.actions?.[id];
  if (!a) {
    el.append(h('div', { class: 'tile' }, h('span', { class: 'label muted' }, 'Missing action'), h('span', { class: 'sub' }, id)));
    return null;
  }
  if (a.type === 'toggle') return mountToggleTile(el, id, a, ctx);
  const sub = a.type === 'keys' ? a.keys : a.type === 'url' ? (safeHost(a.url) || '') : '';
  const tile = h('button', { class: 'tile', 'aria-label': a.label },
    actionArt(ctx, id, a), h('span', { class: 'label' }, a.label), sub && h('span', { class: 'sub' }, sub));
  el.append(tile);

  // Press and hold (or right-click): this tile's options (size, move, edit, remove), as in edit mode.
  let busy = false, held = false, holdTimer = 0;
  const options = () => window.dispatchEvent(new CustomEvent('paddock-item-options', { detail: { id: ctx.item.id } }));
  tile.addEventListener('pointerdown', (e) => {
    if (e.button !== 0) return;
    held = false;
    clearTimeout(holdTimer);
    holdTimer = setTimeout(() => { held = true; tile.classList.remove('pressed'); options(); }, HOLD_MS);
  });
  for (const ev of ['pointerup', 'pointerleave', 'pointercancel']) tile.addEventListener(ev, () => clearTimeout(holdTimer));
  tile.addEventListener('contextmenu', (e) => { e.preventDefault(); clearTimeout(holdTimer); if (!held) options(); held = true; });
  onTap(tile, async () => {
    if (held) { held = false; return; }
    if (busy) return;
    busy = true;
    tile.classList.remove('ok', 'fail');
    try {
      await ctx.call('actions', 'run', { id });
      void tile.offsetWidth;
      tile.classList.add('ok');
    } catch (e) {
      void tile.offsetWidth;
      tile.classList.add('fail');
      ctx.toastError(e);
    } finally {
      busy = false;
    }
  });
  return null;
}

function safeHost(u) { try { return new URL(u).host; } catch { return ''; } }

/** An on/off tile: shows its state ("Muted"), lit while on. Tap switches it; press and hold a
 *  remembered toggle to correct its state without running anything. */
function mountToggleTile(el, id, a, ctx) {
  const art = actionArt(ctx, id, a);
  if (!a.icon && SOURCE_ICON[a.source]) art.replaceChildren(icon(SOURCE_ICON[a.source]));
  const state = h('span', { class: 'sub' }, '…');
  const tile = h('button', { class: 'tile toggle', 'aria-label': a.label, 'aria-pressed': 'false' }, art, h('span', { class: 'label' }, a.label), state);
  el.append(tile);

  let on = false, held = false, timer = 0, busy = false;
  const paint = (s) => {
    on = !!s?.on;
    tile.classList.toggle('on', on);
    tile.classList.toggle('unavailable', !!s?.unavailable);
    tile.setAttribute('aria-pressed', String(on));
    state.textContent = s?.unavailable ? 'Not available' : (on ? a.on_text : a.off_text) || (on ? 'On' : 'Off');
  };
  ctx.subscribe('toggles', (all) => paint(all?.[id]));

  tile.addEventListener('pointerdown', (e) => {
    if (e.button !== 0) return;
    held = false;
    clearTimeout(timer);
    timer = setTimeout(() => { held = true; tile.classList.remove('pressed'); fixState(); }, HOLD_MS);
  });
  for (const ev of ['pointerup', 'pointerleave', 'pointercancel']) tile.addEventListener(ev, () => clearTimeout(timer));
  tile.addEventListener('contextmenu', (e) => { e.preventDefault(); clearTimeout(timer); if (!held) fixState(); held = true; });

  onTap(tile, async () => {
    if (held || busy) { held = false; return; }
    busy = true;
    paint({ on: !on }); // feels instant; the PC's answer corrects it
    try { await ctx.call('actions', 'run', { id }); }
    catch (e) { paint({ on: !on }); ctx.toastError(e); }
    finally { busy = false; }
  });

  function fixState() {
    const options = () => window.dispatchEvent(new CustomEvent('paddock-item-options', { detail: { id: ctx.item.id } }));
    if (a.source && a.source !== 'remembered') { options(); return; } // a live state never needs fixing
    sheet(a.label, (body, close) => {
      const choose = (value) => async () => {
        try { await ctx.call('toggles', 'set_state', { id, on: value }); close(); }
        catch (e) { ctx.toastError(e); }
      };
      body.append(
        h('p', { class: 'muted', style: { margin: 0 } }, 'If the tile no longer matches the PC (say you changed it with the mouse), set it here. Nothing is run.'),
        h('div', { class: 'list' },
          h('button', { class: 'list-row', onclick: choose(true) }, icon('check'), h('div', { class: 'grow' }, `Mark as “${a.on_text || 'On'}”`)),
          h('button', { class: 'list-row', onclick: choose(false) }, icon('close'), h('div', { class: 'grow' }, `Mark as “${a.off_text || 'Off'}”`))),
        h('div', { class: 'list' },
          h('button', { class: 'list-row', onclick: () => { close(); options(); } }, icon('more'), h('div', { class: 'grow' }, 'More options (size, move, remove)'))));
    });
  }
  return null;
}
