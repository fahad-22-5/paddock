// The PC's open windows and pinned apps as icons in the dock's bottom bar, like the Windows taskbar.
//   tap: bring the window to the front (tap the front one again to minimise it); a closed pin opens the app
//   swipe an icon up: maximise (or restore) · down: minimise · left/right: snap to that half (when all icons fit)
//   press and hold, or right-click: the menu (minimise, maximise, snap, mute, pin, close)
// A speaker badge marks apps playing sound; a struck-out one, muted apps.
// Shown when the PC supports it (Windows) and this device hasn't turned it off in Settings.
import { css, h, icon, storage } from '../core/dom.js';
import { confirmDialog, toast, toastError } from '../core/ui.js';
import { openMixer } from './mixer.js';

export const TASKBAR_PREF = 'paddock.taskbar';
const HOLD_MS = 450;
const MOVE_START = 10; // px before a touch counts as a swipe (or a scroll)
const SWIPE = 28; // px a swipe must travel to act
const SWIPES = {
  up: { label: 'Maximise', act: 'maximize' },
  down: { label: 'Minimise', act: 'minimize' },
  left: { label: 'Snap left', act: 'snap', side: 'left' },
  right: { label: 'Snap right', act: 'snap', side: 'right' },
};

css(`
.tb-strip { flex: 0 1 auto; min-width: 0; max-width: min(32%, 340px); display: flex; align-items: center; gap: 2px;
  padding: 0 8px; margin: 0 2px; overflow-x: auto; overflow-y: hidden; scrollbar-width: none; overscroll-behavior-x: contain;
  border-left: 1px solid var(--border); border-right: 1px solid var(--border); }
.tb-strip::-webkit-scrollbar { display: none; }
.tb-strip[hidden], html[data-edit] .tb-strip { display: none; }
.tb-strip .tb-win { position: relative; flex: none; width: 48px; height: 48px; display: grid; place-items: center; padding: 0 0 4px;
  border: 0; border-radius: 12px; background: transparent; touch-action: pan-x; transition: background 150ms; }
.tb-strip.fits .tb-win { touch-action: none; } /* everything fits: sideways swipes snap instead of scrolling */
.tb-strip .tb-win.front { background: var(--surface-2); }
.tb-strip .tb-win.pressed, .tb-strip .tb-win.menu-open { background: var(--surface-3); }
.tb-ico { width: 28px; height: 28px; flex: none; display: grid; place-items: center; border-radius: 8px; overflow: hidden; transition: opacity 200ms, scale 100ms, translate 160ms var(--ease); }
.tb-ico img { width: 100%; height: 100%; object-fit: contain; }
.tb-ico.letter { background: hsl(var(--hue) 45% 28%); color: hsl(var(--hue) 85% 85%); font-weight: 700; font-size: 14px; }
.tb-strip .tb-win.min .tb-ico { opacity: .5; }
.tb-strip .tb-win.pressed .tb-ico { scale: .88; }
.tb-strip .tb-win.swiping .tb-ico { transition: opacity 200ms; }
.tb-strip .tb-ind { position: absolute; left: 50%; bottom: 4px; width: 5px; height: 3px; translate: -50% 0; border-radius: 2px;
  background: var(--text-3); transition: width 200ms var(--ease), background 200ms; }
.tb-strip .tb-win.front .tb-ind { width: 16px; background: var(--accent); }
.tb-strip .tb-win.closed .tb-ind { display: none; }
.tb-snd { position: absolute; top: 3px; right: 3px; width: 17px; height: 17px; border-radius: 50%; display: grid; place-items: center;
  background: var(--bg, #07090d); color: var(--text); box-shadow: 0 0 0 1.5px var(--border); }
.tb-snd svg.i { width: 11px; height: 11px; }
.tb-snd.muted { color: var(--danger); }
@container tabbar (width < 620px) { .tb-strip { max-width: 34%; padding: 0 4px; } .tb-strip .tb-win { width: 44px; } }

/* The hint above an icon while swiping, and the menu: above the bar, on top of everything. */
.tb-hint { position: fixed; z-index: 72; translate: -50% 0; padding: 6px 12px; border-radius: 10px; white-space: nowrap; pointer-events: none;
  background: rgb(30 33 41 / 0.97); border: 1px solid var(--border); color: var(--text-2); font-size: 13px; font-weight: 600;
  box-shadow: 0 8px 24px rgb(0 0 0 / 0.4); transition: color 120ms, border-color 120ms; }
.tb-hint.go { color: var(--text); border-color: var(--accent); }
.tb-scrim { position: fixed; inset: 0; z-index: 70; }
.tb-menu { position: fixed; z-index: 71; width: 270px; max-width: calc(100vw - 24px); padding: 6px; border-radius: 18px;
  background: rgb(30 33 41 / 0.97); border: 1px solid var(--border); -webkit-backdrop-filter: blur(30px); backdrop-filter: blur(30px);
  box-shadow: 0 20px 50px rgb(0 0 0 / 0.5); animation: tb-pop 160ms var(--ease); }
@keyframes tb-pop { from { opacity: 0; scale: .96; } }
.tb-menu .tb-mh { display: flex; align-items: center; gap: 12px; padding: 8px 10px 10px; margin-bottom: 4px; border-bottom: 1px solid var(--border); }
.tb-menu .tb-mh .tb-ico { width: 36px; height: 36px; }
.tb-menu .tb-mt { min-width: 0; }
.tb-menu .tb-mt b { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; font-size: 14px; font-weight: 600; line-height: 1.3; }
.tb-menu .tb-mt small { display: block; color: var(--text-3); font-size: 12px; margin-top: 2px; }
.tb-menu .tb-mi { display: flex; align-items: center; gap: 12px; width: 100%; min-height: 46px; padding: 0 12px; border: 0; border-radius: 12px;
  background: none; color: var(--text); font-weight: 500; text-align: left; touch-action: manipulation; }
.tb-menu .tb-mi svg.i { width: 20px; height: 20px; color: var(--text-2); }
.tb-menu .tb-mi.pressed { background: var(--surface-2); }
.tb-menu .tb-mi.danger, .tb-menu .tb-mi.danger svg.i { color: var(--danger); }
.tb-menu .tb-sep { height: 1px; margin: 4px 8px; background: var(--border); }
@media (hover: hover) { .tb-strip .tb-win:hover { background: var(--surface-2); } .tb-menu .tb-mi:hover { background: var(--surface-2); } }
`);

const itemKey = (it) => (it.closed ? `pin:${it.pin}` : `win:${it.id}`);

// One icon per app, shared by every window of it (an installed web app is its own app,
// not its browser: the server's `key` tells them apart).
const icons = new Map(); // key -> Promise<url|null>
function loadIcon(conn, it) {
  const key = it.key || it.exe;
  if (!icons.has(key)) {
    // The key is in the URL so a window that turns out to be a web app never shows a stale cached icon.
    const url = it.closed ? `/api/windows/pin-icon/${encodeURIComponent(it.pin)}` : `/api/windows/icon/${it.id}`;
    icons.set(key, fetch(`${url}?k=${encodeURIComponent(key)}`, { headers: { authorization: `Bearer ${conn.token}` } })
      .then((r) => (r.ok ? r.blob() : null))
      .then((b) => (b ? URL.createObjectURL(b) : null))
      .catch(() => { icons.delete(key); return null; }));
  }
  return icons.get(key);
}

function hue(text) {
  let n = 0;
  for (const c of text) n = (n * 31 + c.charCodeAt(0)) % 360;
  return n;
}

/** The app's icon, or its first letter on a coloured tile until (or if) there's none. */
function appIcon(conn, it) {
  const el = h('span', { class: 'tb-ico letter' }, (it.app || '?').trim().charAt(0).toUpperCase());
  el.style.setProperty('--hue', hue(it.key || it.exe || it.app || ''));
  loadIcon(conn, it).then((url) => {
    if (!url) return;
    el.classList.remove('letter');
    el.replaceChildren(h('img', { src: url, alt: '' }));
  });
  return el;
}

export class Taskbar {
  constructor(conn) {
    this.conn = conn;
    this.el = h('div', { class: 'tb-strip', role: 'toolbar', 'aria-label': 'Open windows and pinned apps on the PC', hidden: true });
    this.buttons = new Map(); // item key -> {el, it, ico, ind, snd}
    this.list = [];
    this.menu = null;
    this.unsub = null;
    conn.addEventListener('hello', () => this.sync());
    window.addEventListener('paddock-taskbar', () => this.sync());
    new ResizeObserver(() => this.updateFits()).observe(this.el);
    this.sync();
  }

  /** Shown when the PC has the feature (Windows) and this device hasn't switched it off. */
  get wanted() {
    return storage.get(TASKBAR_PREF, true) !== false && (this.conn.server?.modules || []).includes('windows');
  }

  sync() {
    if (this.wanted && !this.unsub) {
      this.unsub = this.conn.subscribe('windows', (d) => { this.list = d?.items || []; this.render(); });
    } else if (!this.wanted && this.unsub) {
      this.unsub();
      this.unsub = null;
      this.list = [];
      this.render();
    }
    this.el.hidden = !this.wanted || this.list.length === 0;
  }

  /** When every icon fits, sideways swipes can snap windows (otherwise they scroll the strip). */
  updateFits() {
    this.el.classList.toggle('fits', this.el.scrollWidth <= this.el.clientWidth + 1);
  }

  call(act, args) {
    return this.conn.call('windows', act, args).catch(toastError);
  }

  // ---- icons ----------------------------------------------------------------
  makeButton(it) {
    const el = h('button', { class: 'tb-win' });
    const b = { el, it, ico: appIcon(this.conn, it), ind: h('i', { class: 'tb-ind' }), snd: null };
    el.append(b.ico, b.ind);

    // Tap; swipe (up/down, and left/right when all icons fit); or press and hold (or
    // right-click) for the menu. A sideways drag on a crowded strip scrolls it instead.
    let timer = 0, held = false, start = null, dir = null, hint = null;
    const reset = () => {
      clearTimeout(timer);
      start = null;
      dir = null;
      el.classList.remove('pressed', 'swiping');
      b.ico.style.translate = '';
      hint?.remove();
      hint = null;
    };
    el.addEventListener('pointerdown', (e) => {
      if (e.button !== 0) return;
      held = false;
      start = { x: e.clientX, y: e.clientY, id: e.pointerId };
      el.classList.add('pressed');
      timer = setTimeout(() => { held = true; reset(); this.openMenu(b); }, HOLD_MS);
    });
    el.addEventListener('pointermove', (e) => {
      if (!start || e.pointerId !== start.id) return;
      const dx = e.clientX - start.x, dy = e.clientY - start.y;
      if (!dir) {
        if (Math.hypot(dx, dy) < MOVE_START) return;
        clearTimeout(timer);
        el.classList.remove('pressed');
        const vertical = Math.abs(dy) > Math.abs(dx);
        if (b.it.closed || (!vertical && !this.el.classList.contains('fits'))) { reset(); return; } // let it scroll
        dir = vertical ? 'v' : 'h';
        el.classList.add('swiping');
        try { el.setPointerCapture(e.pointerId); } catch {}
        hint = h('div', { class: 'tb-hint' });
        document.body.append(hint);
        const r = el.getBoundingClientRect();
        hint.style.left = `${r.left + r.width / 2}px`;
        hint.style.top = `${r.top - 44}px`;
      }
      const d = dir === 'v' ? dy : dx;
      const way = dir === 'v' ? (dy < 0 ? 'up' : 'down') : (dx < 0 ? 'left' : 'right');
      const clamp = Math.max(-16, Math.min(16, d));
      b.ico.style.translate = dir === 'v' ? `0 ${clamp}px` : `${clamp}px 0`;
      const sw = SWIPES[way];
      hint.textContent = way === 'up' && b.it.max ? 'Restore down' : sw.label;
      hint.classList.toggle('go', Math.abs(d) >= SWIPE);
    });
    el.addEventListener('pointerup', (e) => {
      if (!start || e.pointerId !== start.id) { reset(); return; }
      const dx = e.clientX - start.x, dy = e.clientY - start.y, was = dir;
      reset();
      if (held) return;
      if (was) {
        const d = was === 'v' ? dy : dx;
        if (Math.abs(d) < SWIPE) return;
        const sw = SWIPES[was === 'v' ? (dy < 0 ? 'up' : 'down') : (dx < 0 ? 'left' : 'right')];
        this.call(sw.act, { id: b.it.id, ...(sw.side ? { side: sw.side } : {}) });
        return;
      }
      this.tap(b.it);
    });
    el.addEventListener('pointercancel', reset);
    el.addEventListener('pointerleave', () => { if (!dir) reset(); });
    el.addEventListener('contextmenu', (e) => { e.preventDefault(); reset(); if (!held) this.openMenu(b); held = false; });
    // Keyboard: Enter or Space acts like a tap (pointer taps are handled above, so skip those clicks).
    el.addEventListener('click', (e) => { if (e.detail === 0) this.tap(b.it); });
    return b;
  }

  tap(it) {
    if (it.closed) this.call('launch', { pin: it.pin }).then((ok) => ok && toast(`Opening ${it.app}…`));
    else this.call('activate', { id: it.id });
  }

  update(b, it) {
    b.it = it;
    const front = !it.closed && it.front && !it.min;
    b.el.classList.toggle('front', front);
    b.el.classList.toggle('min', !!it.min);
    b.el.classList.toggle('closed', !!it.closed);
    const label = it.closed ? `${it.app}, pinned, not open` : `${it.title}, ${it.app}${it.min ? ', minimised' : ''}${front ? ', in front' : ''}`;
    b.el.title = it.closed ? `${it.app} (pinned)` : `${it.title} · ${it.app}`;
    b.el.setAttribute('aria-label', label + (it.audio === 'playing' ? ', playing sound' : it.audio === 'muted' ? ', muted' : ''));
    b.el.setAttribute('aria-pressed', String(front));
    // Sound badge
    if (it.audio && !b.snd) { b.snd = h('span', { class: 'tb-snd' }); b.el.append(b.snd); }
    if (b.snd) {
      if (!it.audio) { b.snd.remove(); b.snd = null; }
      else if (b.snd.dataset.s !== it.audio) {
        b.snd.dataset.s = it.audio;
        b.snd.classList.toggle('muted', it.audio === 'muted');
        b.snd.replaceChildren(icon(it.audio === 'muted' ? 'mute' : 'volume'));
      }
    }
  }

  render() {
    const seen = new Set();
    this.list.forEach((it, i) => {
      const k = itemKey(it);
      let b = this.buttons.get(k);
      if (!b) { b = this.makeButton(it); this.buttons.set(k, b); }
      this.update(b, it);
      if (this.el.children[i] !== b.el) this.el.insertBefore(b.el, this.el.children[i] || null);
      seen.add(k);
    });
    for (const [k, b] of this.buttons) if (!seen.has(k)) { b.el.remove(); this.buttons.delete(k); }
    this.el.hidden = !this.wanted || this.list.length === 0;
    if (this.menu && !seen.has(itemKey(this.menu.b.it))) this.closeMenu();
    // The gestures are invisible, so explain them once, the first time the icons show up.
    if (this.list.length && !storage.get('paddock.hint.taskbar', false)) {
      storage.set('paddock.hint.taskbar', true);
      toast('The icons are the PC’s windows: tap to switch · swipe up to maximise, down to minimise · hold for more', { duration: 8000 });
    }
    requestAnimationFrame(() => this.updateFits());
  }

  // ---- the menu -----------------------------------------------------------
  closeMenu() {
    const m = this.menu;
    if (!m) return;
    m.b.el.classList.remove('menu-open');
    m.scrim.remove();
    m.el.remove();
    document.removeEventListener('keydown', m.onKey);
    this.menu = null;
  }

  openMenu(b) {
    this.closeMenu();
    const it = b.it;
    const item = (ic, label, fn, cls = '') => {
      const mi = h('button', { class: `tb-mi ${cls}`, role: 'menuitem' }, icon(ic), label);
      mi.addEventListener('pointerdown', () => mi.classList.add('pressed'));
      mi.addEventListener('pointerup', () => mi.classList.remove('pressed'));
      mi.addEventListener('pointerleave', () => mi.classList.remove('pressed'));
      mi.addEventListener('click', () => { this.closeMenu(); fn(); });
      return mi;
    };
    const id = { id: it.id };
    const pinItem = it.pin
      ? item('pin', 'Unpin from dock', () => this.call('unpin', { pin: it.pin }))
      : item('pin', 'Pin to dock', () => this.call('pin', id).then((ok) => ok && toast(`${it.app} is pinned. It stays in the bar when closed.`)));
    const items = it.closed
      ? [item('up', 'Open', () => this.tap(it)), pinItem]
      : [
          !it.front || it.min ? item(it.min ? 'expand' : 'up', it.min ? 'Restore' : 'Bring to front', () => this.call('focus', id)) : null,
          !it.min ? item('minus', 'Minimise', () => this.call('minimize', id)) : null,
          item(it.max ? 'shrink' : 'expand', it.max ? 'Restore down' : 'Maximise', () => this.call('maximize', id)),
          item('snap-left', 'Snap left', () => this.call('snap', { ...id, side: 'left' })),
          item('snap-right', 'Snap right', () => this.call('snap', { ...id, side: 'right' })),
          it.audio ? item(it.audio === 'muted' ? 'volume' : 'mute', it.audio === 'muted' ? `Unmute ${it.app}` : `Mute ${it.app}`,
            () => this.call('mute', { ...id, muted: it.audio !== 'muted' })) : null,
          it.audio ? item('mixer', 'Volume…', () => openMixer(this.conn, { highlight: it.exe })) : null,
          pinItem,
          h('div', { class: 'tb-sep' }),
          item('close', 'Close window', async () => {
            const ok = await confirmDialog({ title: `Close “${it.title}”?`, message: `${it.app} is asked to close, as if you clicked its close button. If it has unsaved work, it asks you on the PC.`, confirm: 'Close', danger: true });
            if (ok) this.call('close', id);
          }, 'danger'),
        ];
    const head = h('div', { class: 'tb-mh' }, appIcon(this.conn, it),
      h('div', { class: 'tb-mt' }, h('b', null, it.closed ? it.app : it.title), h('small', null, it.closed ? 'Pinned · not open' : it.app)));
    const el = h('div', { class: 'tb-menu', role: 'menu', 'aria-label': `${it.app}` }, head, ...items.filter(Boolean));
    const scrim = h('div', { class: 'tb-scrim' });
    scrim.addEventListener('pointerdown', (e) => { e.preventDefault(); e.stopPropagation(); this.closeMenu(); });
    scrim.addEventListener('contextmenu', (e) => e.preventDefault());
    document.body.append(scrim, el);

    // Above the icon (the bar is at the bottom), kept on screen.
    const r = b.el.getBoundingClientRect(), m = el.getBoundingClientRect(), pad = 12;
    let top = r.top - m.height - 8;
    if (top < pad) top = Math.min(r.bottom + 8, innerHeight - m.height - pad);
    const left = Math.min(Math.max(pad, r.left + r.width / 2 - m.width / 2), innerWidth - m.width - pad);
    el.style.top = `${Math.max(pad, top)}px`;
    el.style.left = `${left}px`;
    el.style.transformOrigin = top < r.top ? 'bottom center' : 'top center';

    const onKey = (e) => { if (e.key === 'Escape') this.closeMenu(); };
    document.addEventListener('keydown', onKey);
    b.el.classList.add('menu-open');
    this.menu = { b, el, scrim, onKey };
    el.querySelector('.tb-mi')?.focus({ preventScroll: true });
  }
}
