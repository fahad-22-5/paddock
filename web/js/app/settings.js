// Settings sheet: accent colour, keep-awake, weather location, paired devices.
import { h, icon, onTap, storage } from '../core/dom.js';
import { confirmDialog, sheet, toast, toastError } from '../core/ui.js';
import { setKeepAwake, wakeLockActive, wakeLockSupported, wakeLockWanted, onWakeLockChange } from '../core/wakelock.js';
import { setToken, startRepair } from './pairing.js';
import { THEME_NAMES, accentNote, currentTheme } from '../core/theme.js';
import { TASKBAR_PREF } from './taskbar.js';

const SWATCHES = ['#0a84ff', '#5e5ce6', '#bf5af2', '#ff375f', '#ff9f0a', '#ffd60a', '#30d158', '#64d2ff', '#ac8e68', '#8e8e93'];

export function openSettings(shell) {
  const { conn } = shell;
  const cleanups = [];
  sheet('Settings', (body, close) => {
    // --- accent
    const current = () => (shell.config.appearance?.accent || '#0a84ff').toLowerCase();
    const sw = h('div', { class: 'swatches' });
    const setAccent = async (c) => {
      document.documentElement.style.setProperty('--accent', c);
      shell.config.appearance = { ...shell.config.appearance, accent: c };
      shell.applyAppearance();
      drawSwatches();
      try { await conn.call('core', 'set_appearance', { accent: c }); } catch (e) { toastError(e); }
    };
    const custom = h('input', { type: 'color', value: current(), 'aria-label': 'Custom colour' });
    custom.addEventListener('change', () => setAccent(custom.value));
    const drawSwatches = () => {
      sw.replaceChildren(...SWATCHES.map((c) => {
        const b = h('button', { class: 'swatch', style: { '--c': c }, 'aria-label': c, 'aria-pressed': String(current() === c) });
        b.style.setProperty('--c', c);
        onTap(b, () => setAccent(c));
        return b;
      }), h('label', { class: 'swatch swatch-custom', 'aria-pressed': String(!SWATCHES.includes(current())), title: 'Custom' }, custom));
    };
    drawSwatches();
    body.append(h('div', { class: 'section-label' }, 'Accent colour'), sw);
    if (accentNote(currentTheme())) {
      body.append(h('small', { class: 'muted', style: { marginTop: '-8px' } }, accentNote(currentTheme())));
    }

    // --- display
    const awake = h('input', { type: 'checkbox', class: 'switch', checked: wakeLockWanted() });
    const awakeNote = h('small');
    const drawAwake = () => {
      awakeNote.textContent = !wakeLockSupported()
        ? 'Not available: open PadDock over https:// (see the setup page on the PC).'
        : wakeLockActive() ? 'Screen stays on while PadDock is open.' : wakeLockWanted() ? 'Waiting for the app to be in front…' : 'Off';
    };
    drawAwake();
    cleanups.push(onWakeLockChange(drawAwake));
    awake.addEventListener('change', () => setKeepAwake(awake.checked));
    body.append(h('div', { class: 'section-label' }, 'Display'),
      h('div', { class: 'list' },
        h('div', { class: 'list-row' }, icon('settings'),
          h('div', { class: 'grow' }, `Theme: ${THEME_NAMES[currentTheme()] || 'Classic'}`,
            h('small', null, 'Each device can have its own. Change it in the PC console under Devices.'))),
        h('label', { class: 'list-row' }, icon('sun'), h('div', { class: 'grow' }, 'Keep screen on', awakeNote), awake),
        (conn.server?.modules || []).includes('windows') && taskbarRow()));

    function taskbarRow() {
      const sw = h('input', { type: 'checkbox', class: 'switch', checked: storage.get(TASKBAR_PREF, true) !== false });
      sw.addEventListener('change', () => { storage.set(TASKBAR_PREF, sw.checked); window.dispatchEvent(new Event('paddock-taskbar')); });
      const importBtn = h('button', { class: 'btn' }, 'Import');
      onTap(importBtn, async () => {
        try {
          const r = await conn.call('windows', 'import_pins', {});
          toast(r.added ? `Pinned ${r.added} app${r.added === 1 ? '' : 's'} from the Windows taskbar.` : r.found ? 'Everything on the Windows taskbar is already pinned.' : 'Nothing is pinned to the Windows taskbar.');
        } catch (e) { toastError(e); }
      });
      return [
        h('label', { class: 'list-row' }, icon('taskbar'),
          h('div', { class: 'grow' }, 'PC windows in the bottom bar', h('small', null, 'Tap to switch, swipe to maximise, minimise or snap, hold for more')), sw),
        h('div', { class: 'list-row' }, icon('pin'),
          h('div', { class: 'grow' }, 'Pinned apps', h('small', null, 'Copy the apps pinned to the Windows taskbar. Pin or unpin one by holding its icon.')), importBtn),
      ];
    }

    // --- weather
    const w = shell.config.weather || {};
    const place = h('input', { class: 'field', placeholder: 'City, e.g. Berlin', value: w.name || '', enterkeyhint: 'search' });
    const placeBtn = h('button', { class: 'btn primary' }, 'Set');
    const units = h('div', { class: 'chips' });
    const drawUnits = (u) => units.replaceChildren(...[['celsius', '°C'], ['fahrenheit', '°F']].map(([k, l]) => {
      const c = h('button', { class: 'chip', 'aria-pressed': String(u === k) }, l);
      onTap(c, async () => { drawUnits(k); try { await conn.call('weather', 'set_units', { units: k }); } catch (e) { toastError(e); } });
      return c;
    }));
    drawUnits(w.units || 'celsius');
    const setPlace = async () => {
      if (!place.value.trim()) return;
      placeBtn.disabled = true;
      try {
        const r = await conn.call('weather', 'set_location', { query: place.value.trim() });
        place.value = r.name;
        toast(`Weather location: ${r.name}`);
      } catch (e) { toastError(e); }
      placeBtn.disabled = false;
    };
    onTap(placeBtn, setPlace);
    place.addEventListener('keydown', (e) => { if (e.key === 'Enter') setPlace(); });
    body.append(h('div', { class: 'section-label' }, 'Weather (Open-Meteo)'),
      h('div', { style: { display: 'flex', gap: '10px' } }, place, placeBtn), units);

    // --- devices
    const devList = h('div', { class: 'list' }, h('div', { class: 'list-row muted' }, 'Loading…'));
    const loadDevices = async () => {
      try {
        const { devices, you } = await conn.call('core', 'devices');
        devList.replaceChildren(...devices.map((d) => {
          const isMe = d.id === you;
          // A device may only unpair itself; other devices are removed in the PC console.
          let rm = null;
          if (isMe) {
            rm = h('button', { class: 'btn', style: { minHeight: '44px' } }, 'Unpair');
            onTap(rm, async () => {
              const ok = await confirmDialog({
                title: 'Unpair this device?',
                message: 'You’ll need a new pairing code from the PC to connect again.',
                confirm: 'Unpair', danger: true,
              });
              if (!ok) return;
              try {
                await conn.call('core', 'revoke_device', { id: d.id });
                setToken(null); location.reload();
              } catch (e) { toastError(e); }
            });
          }
          return h('div', { class: 'list-row' }, icon('device'),
            h('div', { class: 'grow' }, d.name + (isMe ? ' (this device)' : ''),
              h('small', null, `Paired ${new Date(d.created * 1000).toLocaleDateString()} · last seen ${new Date(d.last_seen * 1000).toLocaleString()}`)),
            rm);
        }));
      } catch (e) {
        devList.replaceChildren(h('div', { class: 'list-row muted' }, e.message));
      }
    };
    loadDevices();
    body.append(h('div', { class: 'section-label' }, 'Paired devices'), devList,
      h('p', { class: 'muted', style: { margin: '6px 4px 0', fontSize: '13px' } },
        'To remove another device, use Devices in the PadDock console on the PC.'));

    // --- about
    const reload = h('button', { class: 'btn' }, icon('refresh'), 'Reload app');
    onTap(reload, () => location.reload());
    const repair = h('button', { class: 'btn' }, icon('device'), 'Re-pair this device');
    onTap(repair, () => { close(); startRepair(); });
    body.append(h('div', { class: 'section-label' }, 'About'),
      h('div', { class: 'list' },
        h('div', { class: 'list-row' }, icon('device'), h('div', { class: 'grow' }, conn.server?.name || 'PC',
          h('small', null, `PadDock ${conn.server?.version || ''} · ${location.host} · ${conn.state}`)))),
      h('div', { style: { display: 'flex', gap: '10px', flexWrap: 'wrap' } }, reload, repair));
  }, { onClose: () => cleanups.forEach((f) => f()) });
}
