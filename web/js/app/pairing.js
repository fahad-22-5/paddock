// First run on a device: add PadDock to the Home Screen (phones and tablets), pair with the
// 6-digit code the PC shows, then a short "you're all set" with the basics.
// Re-pairing (from the Disconnected banner or Settings) sends the old token along, so the
// PC replaces this device's old entry instead of adding a second one.
import { h, icon, storage } from '../core/dom.js';
import { confirmDialog } from '../core/ui.js';

export const TOKEN_KEY = 'paddock.token';
const REPLACE_KEY = 'paddock.replaceToken'; // old token kept while re-pairing
const NAME_KEY = 'paddock.deviceName';
const BROWSER_OK = 'paddock.useBrowser'; // chose to use PadDock in the browser tab, not the Home Screen
export const getToken = () => { try { return localStorage.getItem(TOKEN_KEY); } catch { return null; } };
export const setToken = (t) => { try { t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY); } catch {} };
export const rememberDeviceName = (name) => storage.set(NAME_KEY, name);

const UA = navigator.userAgent;
const IOS = /iPad|iPhone|iPod/.test(UA) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
const IPHONE = /iPhone|iPod/.test(UA);
const ANDROID = /Android/.test(UA);
const MOBILE = IOS || ANDROID;
const standalone = () => matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
const DEVICE_WORD = IOS ? (IPHONE ? 'iPhone' : 'iPad') : ANDROID ? (/Mobile/.test(UA) ? 'phone' : 'tablet') : 'device';
const DEFAULT_NAME = IOS ? (IPHONE ? 'iPhone' : 'iPad') : ANDROID ? (/Mobile/.test(UA) ? 'Android phone' : 'Android tablet') : 'Browser';

// Chrome on Android offers "Install app": keep the offer for our own button while unpaired.
let installPrompt = null;
addEventListener('beforeinstallprompt', (e) => {
  if (getToken()) return;
  e.preventDefault();
  installPrompt = e;
  document.dispatchEvent(new Event('paddock-installable'));
});

/** Ask, then forget this device's pairing and show the pairing screen. Works while disconnected. */
export async function startRepair() {
  const ok = await confirmDialog({
    title: 'Re-pair this device?',
    message: 'Use this when the PC was reinstalled or this device keeps saying “Disconnected”. You’ll need a code from the PC: press “Pair a device” in the PadDock console, or click its tray / menu bar icon and choose “Show pairing code”.',
    confirm: 'Re-pair',
  });
  if (!ok) return;
  const old = getToken();
  try { if (old) localStorage.setItem(REPLACE_KEY, old); } catch {}
  setToken(null);
  location.replace(`${location.pathname}#repair`);
  location.reload();
}

const logo = () => h('img', { class: 'pair-logo', src: '/icons/icon-192.png', alt: '' });
const b = (text) => h('b', null, text);
const step = (n, of) => h('p', { class: 'pair-step' }, `Step ${n} of ${of}`);

export function showPairing(root, { reason = '' } = {}) {
  return new Promise((resolve) => {
    let replaceToken = null;
    try { replaceToken = localStorage.getItem(REPLACE_KEY); } catch {}
    const repairing = !!replaceToken;
    const firstTime = !repairing && !reason;
    const screen = h('div', { class: 'pair' });
    root.replaceChildren(screen);
    const go = (card) => { screen.replaceChildren(card); screen.scrollTop = 0; };

    // The PC's name, for "Pair with DESKTOP-1234" (the setup page shows it too).
    let pcName = '';
    const named = fetch('/api/health', { cache: 'no-store' }).then((r) => r.json()).then((j) => { pcName = j.name || ''; }).catch(() => {});

    // ---- 1. Add to Home Screen (phones and tablets, in the browser) --------------------
    function installCard() {
      const later = h('button', { class: 'btn pair-link', type: 'button', onclick: () => { storage.set(BROWSER_OK, true); go(pairCard()); } },
        'Use it in the browser instead');
      const steps = IOS
        ? [
          [icon('share'), ['Tap ', b('Share'), IPHONE ? ' at the bottom of the screen.' : ' at the top right, next to the address bar.']],
          [icon('add-square'), ['Choose ', b('Add to Home Screen'), ', then ', b('Add'), '.']],
          [logo(), ['Open ', b('PadDock'), ' from your Home Screen and pair there.']],
        ]
        : [
          [icon('more'), ['Tap ', b('⋮'), ' at the top right of Chrome.']],
          [icon('add-square'), ['Choose ', b('Add to Home screen'), ' or ', b('Install app'), '.']],
          [logo(), ['Open ', b('PadDock'), ' from your Home screen and pair there.']],
        ];
      const install = h('button', { class: 'btn primary', type: 'button', hidden: !installPrompt }, icon('add-square'), 'Install PadDock');
      install.onclick = async () => {
        if (!installPrompt) return;
        installPrompt.prompt();
        const { outcome } = await installPrompt.userChoice.catch(() => ({}));
        installPrompt = null;
        install.hidden = true;
        if (outcome === 'accepted') note.hidden = false;
      };
      document.addEventListener('paddock-installable', () => { install.hidden = false; }, { once: true });
      const note = h('p', { class: 'pair-ok-text', hidden: true }, 'Installed. Open PadDock from your Home screen to pair.');
      return h('div', { class: 'pair-card' },
        logo(),
        step(2, 3),
        h('h1', null, 'Add PadDock to your Home Screen'),
        h('p', null, IOS
          ? `It runs full screen like an app and stays paired there. Pair from the Home Screen: your ${DEVICE_WORD} keeps Home Screen apps separate from Safari.`
          : 'It runs full screen like an app and stays paired there.'),
        install, note,
        h('ol', { class: 'pair-how' }, steps.map(([ic, text]) => h('li', null, h('span', { class: 'pair-how-ic' }, ic), h('span', null, text)))),
        later);
    }

    // ---- 2. Pair ----------------------------------------------------------------------
    function pairCard() {
      const fromHash = (location.hash.match(/pair=(\d{6})/) || [])[1] || '';
      const code = h('input', {
        class: 'code-real', inputmode: 'numeric', pattern: '[0-9]*', maxlength: 6, autocomplete: 'one-time-code',
        'aria-label': 'Pairing code', value: fromHash,
      });
      const cells = Array.from({ length: 6 }, () => h('span', { class: 'code-cell', 'aria-hidden': 'true' }));
      const boxes = h('div', { class: 'code-boxes' }, cells, code);
      const paint = () => {
        const v = code.value, focused = document.activeElement === code;
        cells.forEach((c, i) => {
          c.textContent = v[i] || '';
          c.classList.toggle('filled', !!v[i]);
          c.classList.toggle('cur', focused && i === Math.min(v.length, 5));
        });
      };
      const savedName = storage.get(NAME_KEY, null);
      const startName = savedName && savedName !== 'Dock' ? savedName : DEFAULT_NAME;
      const name = h('input', { class: 'field', value: startName, maxlength: 40, 'aria-label': 'Device name', placeholder: 'e.g. Desk iPad', enterkeyhint: 'go' });
      const error = h('div', { class: 'error', role: 'alert' }, reason);
      const setupUrl = `http://${location.hostname}:${(+location.port || 443) + 1}/`;
      const certHint = h('p', { class: 'hint', hidden: true },
        'If PadDock is running on the PC, its security certificate may have changed (for example after reinstalling). ',
        'Open the setup page and install the certificate again: ', h('a', { href: setupUrl, style: { color: 'var(--accent-text)' } }, setupUrl));
      const submit = h('button', { class: 'btn primary', type: 'submit' }, repairing ? 'Re-pair' : 'Pair');
      const back = repairing && h('button', {
        class: 'btn', type: 'button',
        onclick: () => {
          // Changed your mind: go back to the previous pairing.
          setToken(replaceToken);
          try { localStorage.removeItem(REPLACE_KEY); } catch {}
          history.replaceState(null, '', location.pathname);
          location.reload();
        },
      }, 'Cancel');
      const title = h('h1', null, repairing ? 'Re-pair with your PC' : 'Pair with your PC');
      named.then(() => { if (pcName) title.textContent = `${repairing ? 'Re-pair' : 'Pair'} with ${pcName}`; });

      let retried = false;
      const pair = async () => {
        const value = code.value.replace(/\D/g, '');
        if (value.length !== 6) { error.textContent = 'Enter all 6 digits.'; code.focus(); return; }
        const deviceName = name.value.trim() || DEFAULT_NAME;
        submit.disabled = true;
        error.textContent = '';
        try {
          const res = await fetch('/api/pair', {
            method: 'POST', headers: { 'content-type': 'application/json' },
            body: JSON.stringify({ code: value, name: deviceName, replace_token: replaceToken }),
          });
          const body = await res.json().catch(() => ({}));
          if (!res.ok) {
            if (body.suggest) {
              name.value = body.suggest;
              // The name was only our guess ("iPad"), so take the free one ("iPad 2") without asking.
              if (deviceName === startName && !savedName && !retried) { retried = true; submit.disabled = false; return pair(); }
            }
            throw Object.assign(new Error(body.detail || `Pairing failed (${res.status})`), { suggest: body.suggest });
          }
          setToken(body.token);
          rememberDeviceName(deviceName);
          try { localStorage.removeItem(REPLACE_KEY); } catch {}
          if (location.hash) history.replaceState(null, '', location.pathname);
          if (repairing) resolve(body.token);
          else go(doneCard(body.token, deviceName));
        } catch (err) {
          const offline = err.message === 'Load failed' || err.message === 'Failed to fetch';
          error.textContent = offline ? "Can't reach the PC. Is PadDock running, and is this device on the same Wi-Fi?" : err.message;
          certHint.hidden = !offline;
          submit.disabled = false;
          if (err.suggest) { name.focus(); name.select(); } else { code.focus(); code.select(); }
        }
      };

      code.addEventListener('input', () => {
        code.value = code.value.replace(/\D/g, '').slice(0, 6);
        paint();
        if (code.value.length === 6) pair();
      });
      code.addEventListener('focus', paint);
      code.addEventListener('blur', paint);
      code.addEventListener('keyup', paint); // the caret box follows arrow keys and deletes
      paint();

      const card = h('form', { class: 'pair-card', onsubmit: (e) => { e.preventDefault(); pair(); } },
        logo(),
        MOBILE && firstTime && step(3, 3),
        title,
        h('p', null, 'Type the 6-digit code shown on the PC.'),
        boxes, error, certHint,
        h('details', { class: 'pair-help' },
          h('summary', null, 'Where’s the code?'),
          h('p', null, 'On the PC, open the PadDock console and press ', b('Pair a device'), '. The first time PadDock starts, the console opens by itself with the code.'),
          h('p', null, 'Or click the PadDock icon in the taskbar’s notification area (on a Mac, in the menu bar) and choose ', b('Show pairing code'), '.'),
          h('p', null, 'For safety, a code only works for 2 minutes and for one device.')),
        h('label', { class: 'pair-label' }, 'Name this device', name),
        h('p', { class: 'hint pair-name-hint' }, 'Shown on the PC, where you can give this device its own theme. Each device needs its own name.'),
        h('div', { class: 'pair-actions' }, back, submit),
        MOBILE && !standalone() && !repairing && h('button', {
          class: 'btn pair-link', type: 'button', onclick: () => { storage.del(BROWSER_OK); go(installCard()); },
        }, 'Add to Home Screen instead'));
      requestAnimationFrame(() => { if (!fromHash) code.focus(); else pair(); });
      return card;
    }

    // ---- 3. Done -------------------------------------------------------------------------
    function doneCard(token, deviceName) {
      const tip = (ic, ...text) => h('li', null, h('span', { class: 'pair-how-ic' }, icon(ic)), h('span', null, ...text));
      const start = h('button', { class: 'btn primary', type: 'button', onclick: () => resolve(token) }, 'Start');
      requestAnimationFrame(() => start.focus());
      return h('div', { class: 'pair-card' },
        h('div', { class: 'pair-done' }, icon('check')),
        h('h1', null, 'You’re all set'),
        h('p', null, `This ${DEVICE_WORD} is paired${pcName ? ` with ${pcName}` : ''} as “${deviceName}”.`),
        h('ul', { class: 'pair-how' },
          tip('swipe', b('Swipe sideways'), ' to change pages, or tap a page’s name at the bottom.'),
          tip('hold', b('Press and hold'), ' a tile for its options: size, move, remove.'),
          tip('more', 'The ', b('⋯'), ' button at the bottom right has Edit layout, Settings and Full screen.'),
          tip('device', 'Add your own apps and shortcuts in the ', b('PadDock console'), ' on the PC.')),
        start);
    }

    const wantInstall = MOBILE && firstTime && !standalone() && !storage.get(BROWSER_OK, false);
    go(wantInstall ? installCard() : pairCard());
  });
}
