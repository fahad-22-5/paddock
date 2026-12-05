// The volume mixer: master volume and mute, then a slider and mute button per app.
// Opened from the Audio widget's mixer button, or from a taskbar icon's hold menu
// (which highlights that app). Updates live while open.
import { css, h, icon, onTap } from '../core/dom.js';
import { sheet, toastError } from '../core/ui.js';
import { Slider } from '../ui/slider.js';

css(`
.mixer { display: flex; flex-direction: column; gap: 12px; }
.mixer .dev { font-size: 13px; color: var(--text-3); margin: -6px 0 0; }
.mixer .row { display: flex; gap: 10px; align-items: center; border-radius: 18px; transition: background 400ms, box-shadow 400ms; }
.mixer .row .btn { flex: none; width: var(--tap); padding: 0; border-radius: 18px; }
.mixer .row .btn.on { background: color-mix(in oklab, var(--danger) 70%, black); color: white; }
.mixer .master .slider { height: 64px; font-size: 17px; }
.mixer .master .btn { height: 64px; width: 64px; }
.mixer .app-ico { width: 30px; height: 30px; flex: none; display: grid; place-items: center; }
.mixer .app-ico img { width: 30px; height: 30px; object-fit: contain; }
.mixer .app-ico svg.i { width: 22px; height: 22px; color: var(--text-2); }
.mixer .muted-row .slider .fill { background: var(--text-3); }
.mixer .row.hl { box-shadow: 0 0 0 2px var(--accent); }
`);

const iconCache = new Map();
function appIcon(token, key) {
  if (!iconCache.has(key)) {
    iconCache.set(key, fetch(`/api/volume/icon/${encodeURIComponent(key)}`, { headers: { authorization: `Bearer ${token}` } })
      .then((r) => (r.ok ? r.blob() : null)).then((b) => (b ? URL.createObjectURL(b) : null)).catch(() => null));
  }
  return iconCache.get(key);
}

/** Open the mixer. `highlight`: an app's program name (e.g. "firefox.exe") to scroll to and mark. */
export function openMixer(conn, { highlight = null } = {}) {
  let unsub = null;
  const call = (act, args) => conn.call('volume', act, args).catch(toastError);
  sheet('Volume', (body) => {
    const dev = h('p', { class: 'dev' });
    const master = new Slider({ label: 'Master', onInput: (v) => call('set_master', { level: v }) });
    const muteBtn = h('button', { class: 'btn', 'aria-label': 'Mute' }, icon('volume'));
    const apps = h('div', { class: 'mixer' });
    let muted = false;
    const paintMute = () => {
      muteBtn.classList.toggle('on', muted);
      muteBtn.replaceChildren(icon(muted ? 'mute' : master.value < 0.35 ? 'volume-low' : 'volume'));
      muteBtn.setAttribute('aria-label', muted ? 'Unmute' : 'Mute');
    };
    onTap(muteBtn, () => { muted = !muted; paintMute(); call('set_mute', { muted }); });

    const rows = new Map(); // key -> {el, slider, btn, muted}
    const makeRow = (a) => {
      const ico = h('span', { class: 'app-ico' }, icon(a.key === 'system' ? 'settings' : 'app'));
      if (a.icon) appIcon(conn.token, a.key).then((u) => u && ico.replaceChildren(h('img', { src: u, alt: '' })));
      const r = { muted: a.muted };
      r.slider = new Slider({ label: a.name, onInput: (v) => call('set_app', { key: a.key, level: v }) });
      r.btn = h('button', { class: 'btn', 'aria-label': `Mute ${a.name}` });
      onTap(r.btn, () => { r.muted = !r.muted; paintRow(r); call('set_app_mute', { key: a.key, muted: r.muted }); });
      r.el = h('div', { class: 'row' }, ico, r.slider.el, r.btn);
      return r;
    };
    const paintRow = (r) => {
      r.btn.classList.toggle('on', r.muted);
      r.btn.replaceChildren(icon(r.muted ? 'mute' : 'volume'));
      r.el.classList.toggle('muted-row', r.muted);
    };

    body.append(dev, h('div', { class: 'mixer' }, h('div', { class: 'row master' }, master.el, muteBtn)),
      h('div', { class: 'section-label' }, 'Apps'), apps);

    let highlighted = false;
    unsub = conn.subscribe('volume', (s) => {
      dev.textContent = s.device || '';
      master.set(s.level);
      if (!master.dragging) { muted = s.muted; paintMute(); }
      master.setDisabled(!!s.fixed); // e.g. a Mac output without volume control (HDMI)
      const seen = new Set();
      const nodes = (s.apps || []).map((a) => {
        seen.add(a.key);
        let r = rows.get(a.key);
        if (!r) { r = makeRow(a); rows.set(a.key, r); }
        r.slider.set(a.level);
        r.slider.setLabel(a.name);
        if (!r.slider.dragging) { r.muted = a.muted; paintRow(r); }
        return r.el;
      });
      for (const k of rows.keys()) if (!seen.has(k)) rows.delete(k);
      if (nodes.length !== apps.children.length || nodes.some((n, i) => apps.children[i] !== n)) apps.replaceChildren(...nodes);
      if (!nodes.length) {
        apps.replaceChildren(h('div', { class: 'empty-note' },
          s.per_app === false ? 'Per-app volume isn’t available on macOS.' : 'No apps are playing sound.'));
      }
      if (highlight && !highlighted && rows.has(highlight)) {
        highlighted = true;
        const el = rows.get(highlight).el;
        el.classList.add('hl');
        el.scrollIntoView({ block: 'center' });
        setTimeout(() => el.classList.remove('hl'), 1800);
      }
    });
  }, { onClose: () => unsub?.() });
}
