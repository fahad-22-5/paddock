// Overview: is it running, how to reach it, who's connected, quick actions.
import { h, icon } from '/ui/js/core/dom.js';
import { confirmDialog, toast, toastError } from '/ui/js/core/ui.js';
import { api, apiImage, forgetImages, store } from '../api.js';
import { card, copyButton, head } from './common.js';

const ipPort = (url) => { try { const u = new URL(url); return `${u.hostname} : ${u.port}`; } catch { return url; } };

function uptime(started) {
  const s = Date.now() / 1000 - started;
  const d = Math.floor(s / 86400), hh = Math.floor((s % 86400) / 3600), m = Math.floor((s % 3600) / 60);
  return d ? `${d} d ${hh} h` : hh ? `${hh} h ${m} min` : `${m} min`;
}

const fmtLeft = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
const showCode = (c) => `${c.slice(0, 3)} ${c.slice(3)}`;

/** "Works for 1:42 more", counting down; reloads the console's data when it runs out. */
function countdown(left) {
  const el = h('span', { class: 'c-left' });
  const end = Date.now() + left * 1000;
  const tick = () => {
    if (!el.isConnected && el.dataset.started) { clearInterval(timer); return; }
    el.dataset.started = '1';
    const s = Math.max(0, Math.round((end - Date.now()) / 1000));
    el.textContent = `Works for ${fmtLeft(s)} more`;
    if (s <= 0) { clearInterval(timer); store.load().catch(() => {}); }
  };
  const timer = setInterval(tick, 1000);
  tick();
  return el;
}

async function openPairing() {
  try { await api('POST', '/pairing/open'); await store.load(); } catch (e) { toastError(e); }
}

// A code only works while pairing is open: 2 minutes after "Pair a device", one device per opening.
export function pairingCard(data) {
  const st = data.pairing || {};
  const qr = h('div', { class: 'c-qr' });
  apiImage(`/pairing/qr?u=${encodeURIComponent(data.setup_url)}`).then((u) => u && qr.append(h('img', { src: u, alt: 'QR code for the setup page' })));
  let body;
  if (st.open) {
    const more = h('button', { class: 'btn' }, icon('plus'), '2 more minutes');
    more.onclick = openPairing;
    const stop = h('button', { class: 'btn' }, icon('close'), 'Close');
    stop.onclick = async () => { try { await api('POST', '/pairing/close'); await store.load(); } catch (e) { toastError(e); } };
    const rotate = h('button', { class: 'btn' }, icon('refresh'), 'New code');
    rotate.onclick = async () => {
      try { await api('POST', '/pairing/rotate'); await store.load(); toast('The old code no longer works.'); } catch (e) { toastError(e); }
    };
    body = [
      h('div', { class: 'c-code' }, showCode(data.pairing_code)),
      countdown(st.left),
      h('p', { class: 'c-muted', style: { margin: 0 } }, 'Type this code into PadDock on the new device. One device can pair with it. New device? Scan the QR code with its camera first: it sets the device up.'),
      h('div', { class: 'c-row' }, more, stop, rotate),
    ];
  } else {
    const pair = h('button', { class: 'btn primary' }, icon('device'), 'Pair a device');
    pair.onclick = openPairing;
    body = [
      st.locked && h('p', { class: 'c-muted', style: { margin: 0, color: 'var(--warn)' } },
        'Pairing was locked after too many wrong codes from the network. Pair a device unlocks it with a new code.'),
      h('p', { class: 'c-muted', style: { margin: 0 } },
        'For safety, a code only works for 2 minutes after you press Pair a device. New device? Scan the QR code with its camera first: it sets the device up, then asks for the code.'),
      h('div', null, pair),
    ];
  }
  return card('Pair a new device', 'device',
    h('div', { class: 'c-row', style: { alignItems: 'flex-start', gap: '20px' } },
      // The text keeps room for the code; on a narrow card the QR code goes underneath.
      h('div', { class: 'c-grow', style: { display: 'flex', flexDirection: 'column', gap: '10px', minWidth: '240px' } }, body),
      qr));
}

// While the first-run card is on screen, keep pairing open (setting up a device takes a few
// minutes). It doesn't lift a lockout: that takes pressing Pair a device.
let keepTimer = 0;
function keepOpenWhileShown() {
  if (keepTimer) return;
  const keep = () => {
    if (!document.querySelector('.c-welcome[data-first]')) { clearInterval(keepTimer); keepTimer = 0; return; }
    if (!document.hidden) api('POST', '/pairing/open', { keep: true }).catch(() => {});
  };
  keepTimer = setInterval(keep, 30000);
  setTimeout(keep, 0);
}

// First run (no device paired yet): one big card that walks through setting up a device and
// ticks off each step as the device gets there (the setup page reports it to the PC).
const RECENT = 30 * 60;
const recent = (t) => !!t && Date.now() / 1000 - t < RECENT;

function unlockButton() {
  const b = h('button', { class: 'btn primary', style: { marginTop: '8px' } }, 'Unlock with a new code');
  b.onclick = openPairing;
  return h('div', null, b);
}

function welcomeCard(data) {
  const p = data.setup || {};
  const qr = h('div', { class: 'c-qr c-welcome-qr' });
  apiImage(`/pairing/qr?u=${encodeURIComponent(data.setup_url)}`).then((u) => u && qr.append(h('img', { src: u, alt: 'QR code for the setup page' })));
  const steps = [
    { title: 'Scan the QR code with your tablet’s or phone’s camera',
      text: ['It opens the setup page. No camera? Type ', h('code', null, data.setup_url), ' into its browser.'],
      done: recent(p.seen) || recent(p.trusted), doneText: 'Setup page opened' },
    data.https && { title: 'Follow the steps on the device',
      text: 'Trust PadDock’s certificate, then add PadDock to the Home Screen. The page moves on by itself.',
      done: recent(p.trusted), doneText: 'Certificate trusted' },
    { title: 'Type this code into PadDock on the device', code: data.pairing?.open ? data.pairing_code : null,
      text: data.pairing?.locked
        ? ['Pairing was locked after too many wrong codes from the network. ', unlockButton()]
        : data.pairing?.open ? null : 'Opening pairing…',
      done: false },
  ].filter(Boolean);
  const current = steps.findIndex((st) => !st.done);
  keepOpenWhileShown();
  return h('section', { class: 'c-card wide c-welcome', 'data-first': '' },
    h('div', { class: 'c-welcome-main' },
      h('p', { class: 'c-welcome-eyebrow' }, 'Welcome to PadDock'),
      h('h2', { class: 'c-welcome-title' }, 'Set up your first device'),
      h('p', { class: 'c-muted', style: { margin: 0 } }, 'Turn an iPad, Android tablet or phone into a touch dock for this PC. About two minutes.'),
      h('ol', { class: 'c-welcome-steps' }, steps.map((st, i) => h('li', { class: st.done ? 'done' : i === current ? 'now' : '' },
        h('span', { class: 'n' }, st.done ? icon('check') : String(i + 1)),
        h('div', { class: 'c-grow' },
          h('div', { class: 't' }, st.title),
          st.code && h('div', { class: 'c-code c-welcome-code' }, `${st.code.slice(0, 3)} ${st.code.slice(3)}`),
          st.text && h('div', { class: 'c-muted' }, st.text),
          st.done && h('span', { class: 'c-badge ok' }, st.doneText),
          !st.done && i === current && i > 0 && h('span', { class: 'c-badge wait' }, 'Waiting for the device…'))))),
      h('p', { class: 'c-muted', style: { margin: 0, fontSize: '13px' } }, 'The code works while this page is open (and 2 minutes after), for one device. The tray icon’s “Show pairing code” shows it too.')),
    h('div', { class: 'c-welcome-side' }, qr, h('div', { class: 'c-muted' }, 'Scan with the device’s camera')));
}

// Right after the first device paired: say so, and what to do next. Dismissed for good with ✕.
function pairedCard(data, rerender) {
  const p = data.setup || {};
  const seen = Number(localStorage.getItem('paddock.console.pairedSeen') || 0);
  if (!recent(p.paired) || p.paired <= seen || data.devices.length !== 1) return null;
  const close = h('button', { class: 'btn icon', 'aria-label': 'Dismiss', title: 'Dismiss' }, icon('close'));
  close.onclick = () => { localStorage.setItem('paddock.console.pairedSeen', String(p.paired)); rerender(); };
  const go = (hash, label, ic) => h('a', { class: 'btn', href: hash }, icon(ic), label);
  return h('section', { class: 'c-card wide c-welcome done' },
    h('div', { class: 'c-welcome-main' },
      h('div', { class: 'c-row', style: { justifyContent: 'space-between' } },
        h('p', { class: 'c-welcome-eyebrow' }, 'Paired'), close),
      h('h2', { class: 'c-welcome-title' }, `“${p.paired_name}” is ready`),
      h('p', { class: 'c-muted', style: { margin: 0 } }, 'Next, make the dock yours. Changes appear on the device straight away.'),
      h('div', { class: 'c-row' },
        go('#/shortcuts', 'Add apps and shortcuts', 'bolt'),
        go('#/pages', 'Arrange the pages', 'page'),
        go('#/devices', 'Pick its theme', 'device'))));
}

export default {
  id: 'overview',
  title: 'Overview',
  icon: 'home',
  render(main, data, { reload } = {}) {
    const c = data.config;
    const conn = data.connected || [];
    const open = (what) => api('POST', '/open', { what }).catch(toastError);
    const restart = h('button', { class: 'btn' }, icon('restart'), 'Restart server');
    restart.onclick = async () => {
      if (!await confirmDialog({ title: 'Restart the PadDock server?', message: 'Connected devices reconnect by themselves in a few seconds.', confirm: 'Restart' })) return;
      try { await api('POST', '/restart'); toast('Restarting…'); setTimeout(() => location.reload(), 3500); } catch (e) { toastError(e); }
    };

    const replaceCert = h('button', { class: 'btn primary' }, icon('refresh'), 'Replace certificate');
    replaceCert.onclick = async () => {
      if (!await confirmDialog({
        title: 'Replace the PadDock certificate?',
        message: 'Your devices will show “disconnected” until you install the new certificate on each of them from the setup page, and remove the old PadDock Local CA profile. Pairings are kept.',
        confirm: 'Replace', danger: true,
      })) return;
      try { await api('POST', '/certs/replace'); toast('New certificate made. Restarting…'); setTimeout(() => location.reload(), 3500); } catch (e) { toastError(e); }
    };

    const firstRun = data.devices.length === 0;
    const rerender = () => reload?.();
    main.append(
      head('Overview', null),
      h('div', { class: 'c-cards' },
        firstRun && welcomeCard(data),
        !firstRun && pairedCard(data, rerender),
        data.cert_legacy && card('Certificate needs replacing', 'settings',
          h('p', { class: 'c-muted', style: { margin: 0, color: 'var(--warn)' } },
            'This certificate was made by an older PadDock. Your devices trust it for every website, so anyone who copied its key from this PC could impersonate sites like your bank on them. The new certificate only works for local names and addresses.'),
          h('p', { class: 'c-muted', style: { margin: 0 } },
            'After replacing: on each device open the setup page, install the new certificate, turn it on in Certificate Trust Settings, and remove the old PadDock Local CA profile.'),
          h('div', null, replaceCert)),
        card('Status', 'power',
          h('div', { class: 'c-big' }, h('span', { style: { color: 'var(--ok)' } }, '● '), 'Running'),
          h('div', { class: 'c-muted' }, `PadDock ${data.version} on ${data.host} · up ${uptime(data.started)}`),
          h('div', { class: 'c-muted' }, `${Object.keys(c.actions || {}).length} shortcuts · ${(c.pages || []).length} pages · ${data.devices.length} paired device(s)`)),
        card('Open on your device', 'globe',
          data.local_name && h('div', { class: 'c-muted' }, 'By name (recommended, keeps working if the IP changes):'),
          data.local_name && h('div', { class: 'c-urlbox' }, h('code', null, data.app_url), copyButton(data.app_url)),
          h('div', { class: 'c-muted' }, `By IP address and port (${ipPort(data.app_url_ip)}):`),
          h('div', { class: 'c-urlbox' }, h('code', null, data.app_url_ip), copyButton(data.app_url_ip)),
          !data.local_name && h('div', { class: 'c-muted', style: { color: 'var(--warn)' } }, 'The .local name isn’t being announced. Check Settings → Server → Network name.'),
          h('div', { class: 'c-muted' }, 'Setup page (certificate, first-time steps):'),
          h('div', { class: 'c-urlbox' }, h('code', null, data.setup_url), copyButton(data.setup_url)),
          !data.https && h('div', { class: 'c-muted', style: { color: 'var(--warn)' } }, 'HTTPS is off: keep-screen-on and the device clipboard won’t work.')),
        card('Connected now', 'device',
          conn.length
            ? h('div', { class: 'list' }, conn.map((d) => h('div', { class: 'list-row' }, icon('device'), h('div', { class: 'grow' }, d.name), h('span', { class: 'c-badge ok' }, 'online'))))
            : h('div', { class: 'c-muted' }, 'No device is connected right now.')),
        !firstRun && pairingCard(data),
        card('Files & server', 'settings',
          h('div', { class: 'c-row' },
            h('button', { class: 'btn', onclick: () => open('config') }, icon('notes'), 'Open config.json'),
            h('button', { class: 'btn', onclick: () => open('data') }, icon('folder'), 'Open data folder'),
            h('button', { class: 'btn', onclick: () => open('log') }, icon('text'), 'Open log'),
            restart),
          h('div', { class: 'c-muted' }, 'Hand edits to config.json are picked up automatically.'))));
    forgetImages('/pairing/qr');
  },
};
