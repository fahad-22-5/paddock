"""The pages of the setup site (plain HTTP, port 8766), as HTML.

* setup_page(): opened on the new tablet or phone (from the QR code on the PC). It guides
  one step at a time: trust PadDock's certificate, add PadDock to the Home Screen, then pair
  in the app. Only the steps for this kind of device are shown, and it moves on by itself
  once the certificate is trusted.
* pairing_page(): the PC's own "Show pairing code" page (tray / menu bar icon).

Placeholders are {{name}}; every value is HTML-escaped (or JSON for the script).
"""
from __future__ import annotations

import html
import json

CSS = """
:root{color-scheme:dark;--accent:#0a84ff;--bg:#0b0d12;--card:#151922;--line:#262c38;--text:#eef0f5;--text2:#aeb4c2;
  --text3:#7d8496;--ok:#30d158;--warn:#ffb340}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;min-height:100vh;font:17px/1.5 -apple-system,BlinkMacSystemFont,system-ui,"Segoe UI",sans-serif;color:var(--text);
  background:radial-gradient(1100px 560px at 85% -12%,#0a84ff26,transparent 62%),var(--bg);background-attachment:fixed;
  padding:max(28px,env(safe-area-inset-top)) max(20px,env(safe-area-inset-right)) max(40px,env(safe-area-inset-bottom)) max(20px,env(safe-area-inset-left))}
main{max-width:640px;margin:0 auto}
b{color:var(--text);font-weight:600}
a{color:#64d2ff}
p{margin:8px 0;color:var(--text2)}
.top{display:flex;align-items:center;gap:16px;margin:0 0 22px}
.logo{flex:none;width:64px;height:64px;border-radius:15px;box-shadow:0 10px 30px #0a84ff4d}
h1{margin:0;font-size:30px;line-height:1.15;letter-spacing:-.02em}
.sub{margin:4px 0 0}
.steps{list-style:none;display:flex;gap:8px;margin:0 0 12px;padding:0}
.steps li{flex:1;min-width:0;display:flex;align-items:center;gap:8px;padding:10px 12px;border-radius:14px;border:1px solid var(--line);
  background:#ffffff06;color:var(--text3);font-size:14px;font-weight:600}
.steps li .t{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.steps .dot{flex:none;display:grid;place-items:center;width:24px;height:24px;border-radius:50%;border:1.5px solid currentColor;font-size:13px}
.steps li.now{color:var(--text);border-color:var(--accent);background:#0a84ff1a}
.steps li.now .dot{background:var(--accent);border-color:var(--accent);color:#fff}
.steps li.done{color:var(--ok)}
.steps li.done .dot{background:var(--ok);border-color:var(--ok);color:#04150a}
.plat{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:0 0 16px;color:var(--text3);font-size:14px}
.plat button{min-height:34px;padding:4px 12px;border:1px solid var(--line);border-radius:999px;background:none;color:var(--text2);
  font:inherit;font-weight:600;cursor:pointer}
.plat button[aria-pressed="true"]{border-color:var(--text3);background:#ffffff12;color:var(--text)}
.card{margin:0 0 16px;padding:22px;border:1px solid var(--line);border-radius:22px;background:var(--card)}
.card h2{display:flex;align-items:center;gap:12px;margin:0 0 8px;font-size:22px;line-height:1.2;letter-spacing:-.01em}
.n{flex:none;display:grid;place-items:center;width:32px;height:32px;border-radius:50%;background:var(--accent);color:#fff;font-size:16px;font-weight:700}
.btn{display:flex;align-items:center;justify-content:center;gap:10px;width:100%;min-height:56px;margin:18px 0 4px;padding:0 24px;
  border:0;border-radius:16px;background:var(--accent);color:#fff;font:600 18px/1.2 -apple-system,system-ui,"Segoe UI",sans-serif;
  text-decoration:none;cursor:pointer}
.btn:active{filter:brightness(.88)}
.btn svg{width:22px;height:22px;flex:none}
.btn.quiet{background:#ffffff12;color:var(--text)}
.how{margin:14px 0 2px;padding:0;list-style:none;counter-reset:s}
.how li{counter-increment:s;position:relative;padding:11px 0 11px 44px;border-top:1px solid var(--line);color:var(--text2)}
.how li:first-child{border-top:0}
.how li::before{content:counter(s);position:absolute;left:0;top:11px;display:grid;place-items:center;width:28px;height:28px;
  border-radius:9px;background:#ffffff12;color:var(--text);font-size:14px;font-weight:700}
.how .ic{display:inline-block;width:20px;height:20px;vertical-align:-4px;color:#64d2ff}
.status{display:flex;align-items:center;gap:12px;margin:16px 0 2px;padding:14px 16px;border-radius:14px;background:#ffffff08;
  color:var(--text2);font-weight:600}
.status.ok{background:#30d1581f;color:var(--ok)}
.spin{flex:none;width:18px;height:18px;border-radius:50%;border:2.5px solid #ffffff2e;border-top-color:var(--accent);animation:spin .9s linear infinite}
.tick{flex:none;display:grid;place-items:center;width:22px;height:22px;border-radius:50%;background:var(--ok);color:#04150a;font-size:14px}
@keyframes spin{to{transform:rotate(360deg)}}
.warn{margin:12px 0;padding:12px 14px;border-radius:12px;background:#ff9f0a1c;color:var(--warn)}
.warn b{color:inherit}
.good{margin:4px 0 12px;color:var(--ok);font-weight:600}
.next{margin:18px 0 0;padding:14px 16px;border:1px dashed #3a4252;border-radius:14px;color:var(--text2)}
details{margin-top:14px;padding-top:8px;border-top:1px solid var(--line)}
summary{padding:6px 0;color:var(--text2);font-weight:600;cursor:pointer;list-style:none}
summary::-webkit-details-marker{display:none}
summary::before{content:"›";display:inline-block;width:18px;color:var(--text3);transition:transform .2s}
details[open] summary::before{transform:rotate(90deg)}
details ul{margin:4px 0 4px;padding-left:20px;color:var(--text2)}
details li{margin:6px 0}
.link{padding:12px 0 0;border:0;background:none;color:var(--text3);font:inherit;font-size:15px;text-decoration:underline;cursor:pointer}
.local{display:flex;align-items:center;gap:22px;border-color:#0a84ff70;background:#0a84ff12}
.local h2{display:block}
.qr{flex:none;width:184px;height:184px;padding:12px;border-radius:16px;background:#fff}
.qr svg{display:block;width:100%;height:100%}
footer{margin-top:26px;color:var(--text3);font-size:13px;text-align:center}
[data-for]{display:none}
body[data-plat="ios"] [data-for~="ios"],body[data-plat="android"] [data-for~="android"],body[data-plat="desktop"] [data-for~="desktop"]{display:revert}
[hidden]{display:none!important}
@media (max-width:540px){
  h1{font-size:26px} .logo{width:54px;height:54px;border-radius:13px}
  .card{padding:18px;border-radius:20px}
  .steps li{justify-content:center;padding:9px 8px}
  .steps li .t{display:none} .steps li.now{flex:2.4} .steps li.now .t{display:inline}
  .local{flex-direction:column;text-align:center}
}
@media (prefers-reduced-motion:reduce){.spin{animation-duration:3s}}
"""

SHARE_ICON = ('<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
              'stroke-linejoin="round" aria-label="Share"><path d="M12 3v12M8 7l4-4 4 4"/><path d="M6 11H5a1 1 0 0 0-1 1v8a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-8a1 1 0 0 0-1-1h-1"/></svg>')
DOWNLOAD_ICON = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" '
                 'aria-hidden="true"><path d="M12 4v11M7 10l5 5 5-5M5 20h14"/></svg>')
OPEN_ICON = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" '
             'aria-hidden="true"><path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/></svg>')

SETUP = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="color-scheme" content="dark"><meta name="theme-color" content="#0b0d12">
<title>Set up PadDock</title><link rel="icon" href="/icon.png"><style>{{css}}</style></head>
<body data-plat="ios"><main>
<header class="top"><img class="logo" src="/icon.png" alt="">
<div><h1>Set up PadDock</h1><p class="sub">Turn this <span data-dev>device</span> into a dock for <b>{{host}}</b>. About two minutes, once.</p></div></header>
{{local}}
<ol class="steps" aria-label="Setup steps">
{{pills}}
</ol>
<div class="plat" role="group" aria-label="Device type">Steps for:
<button type="button" data-plat="ios">iPad / iPhone</button><button type="button" data-plat="android">Android</button><button type="button" data-plat="desktop">Computer</button></div>
{{trust}}
<section class="card" id="s-install"{{install_hidden}}>
<h2><span class="n">{{install_n}}</span><span data-for="ios android">Add PadDock to your Home Screen</span><span data-for="desktop">Open PadDock</span></h2>
<p class="good" id="already" hidden>✓ This <span data-dev>device</span> already trusts PadDock.</p>
<p data-for="ios android">PadDock runs full screen from your Home Screen, like an app, and stays paired there.</p>
<p data-for="desktop">PadDock opens in your browser. You can install it as an app from the browser's menu.</p>
{{http_note}}
<a class="btn" id="open" href="{{app_url}}">{{open_icon}}Open PadDock</a>
<p id="alt" hidden>The name <b>{{local_name}}</b> doesn't work on this network, so the button uses the PC's address instead: <b>{{app_url_ip}}</b></p>
<ol class="how" data-for="ios">
<li>In PadDock, tap the <b>Share</b> button {{share}} (top right on iPad, at the bottom on iPhone).</li>
<li>Tap <b>Add to Home Screen</b>, then <b>Add</b>.</li>
<li>Open <b>PadDock</b> from your Home Screen.</li>
</ol>
<ol class="how" data-for="android">
<li>In PadDock, tap <b>Install</b> when Chrome offers it, or <b>⋮ → Add to Home screen</b>.</li>
<li>Open <b>PadDock</b> from your Home screen.</li>
</ol>
<div class="next"><b>Then pair:</b> PadDock asks for a 6-digit code. On the PC, press <b>Pair a device</b> in the PadDock
console, or click the PadDock icon in the taskbar's notification area (on a Mac, the menu bar) and choose
<b>Show pairing code</b>. A code works for 2 minutes, so do this when PadDock asks for it.</div>
{{back}}
</section>
<footer>PadDock {{version}} on {{host}}</footer>
</main>
<script type="application/json" id="data">{{data}}</script>
<script>
(() => {
const D = JSON.parse(document.getElementById('data').textContent);
const ua = navigator.userAgent;
const ios = /iPad|iPhone|iPod/.test(ua) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
const android = /Android/.test(ua);
// On the PC itself the page is a preview of what a tablet will show, so start with the iPad steps.
const mine = D.onPc ? 'ios' : ios ? 'ios' : android ? 'android' : 'desktop';
const word = { ios: /iPhone/.test(ua) ? 'iPhone' : 'iPad', android: /Mobile/.test(ua) ? 'phone' : 'tablet', desktop: 'computer' };
const $ = (s) => document.querySelector(s), $$ = (s) => document.querySelectorAll(s);

function setPlat(p) {
  document.body.dataset.plat = p;
  $$('.plat button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.plat === p)));
  const w = p === mine ? word[p] : { ios: 'iPad', android: 'device', desktop: 'computer' }[p];
  $$('[data-dev]').forEach((e) => { e.textContent = w; });
  const notSafari = $('#not-safari');
  if (notSafari) notSafari.hidden = !(p === 'ios' && ios && !D.onPc && /CriOS|FxiOS|EdgiOS|OPiOS|GSA\\//.test(ua));
}
$$('.plat button').forEach((b) => b.addEventListener('click', () => setPlat(b.dataset.plat)));
setPlat(mine);

const order = D.https ? ['trust', 'install', 'pair'] : ['install', 'pair'];
let step = order[0], trusted = !D.https;
function show(s) {
  step = s;
  $$('section.card[id^="s-"]').forEach((e) => { e.hidden = e.id !== 's-' + s; });
  $$('.steps li').forEach((li) => {
    const i = order.indexOf(li.dataset.step), at = order.indexOf(s);
    li.className = i < at || (li.dataset.step === 'trust' && trusted) ? 'done' : i === at ? 'now' : '';
    li.querySelector('.dot').textContent = li.className === 'done' ? '✓' : String(i + 1);
    if (i === at) li.setAttribute('aria-current', 'step'); else li.removeAttribute('aria-current');
  });
}

const ping = (u) => fetch(u + 'api/health', { mode: 'no-cors', cache: 'no-store' }).then(() => true, () => false);
async function useReachableName() {
  // If the friendly .local name doesn't work on this network, open the IP address instead.
  if (D.nameUrl !== D.ipUrl && !(await ping(D.nameUrl))) { $('#alt').hidden = false; $('#open').href = D.ipUrl; }
}

let busy = false, timer = 0, first = true;
async function checkTrust() {
  if (trusted || busy) return;
  busy = true; clearTimeout(timer);
  const ok = await ping(D.ipUrl);
  busy = false;
  if (ok) {
    trusted = true;
    const st = $('#trust-st');
    st.className = 'status ok';
    st.innerHTML = '<span class="tick">✓</span><span>Trusted. Next: add PadDock to your Home Screen.</span>';
    $('#continue').hidden = false;
    useReachableName();
    if (first) { $('#already').hidden = false; show('install'); }
    else setTimeout(() => { if (step === 'trust') show('install'); }, 1400);
  } else {
    timer = setTimeout(checkTrust, 2500);
  }
  first = false;
}
const cont = $('#continue'); if (cont) cont.addEventListener('click', () => show('install'));
const back = $('#back'); if (back) back.addEventListener('click', () => { show('trust'); scrollTo(0, 0); });
document.addEventListener('visibilitychange', () => { if (!document.hidden) checkTrust(); });

show(step);
if (D.https) checkTrust(); else useReachableName();
})();
</script></body></html>"""

TRUST = """<section class="card" id="s-trust">
<h2><span class="n">1</span>Trust this PC</h2>
<p>Your <span data-dev>device</span> talks to PadDock over an encrypted connection. Install PadDock's certificate once so
it trusts that connection. It only covers this PC's local names and addresses, never other websites.</p>
<p class="warn" id="not-safari" hidden>Open this page in <b>Safari</b>: other browsers on iPhone and iPad can't install certificates.</p>
<a class="btn" href="/paddock-ca.crt">{{download_icon}}Download certificate</a>
<ol class="how" data-for="ios">
<li>Tap <b>Allow</b>, then <b>Close</b>.</li>
<li>Open the <b>Settings</b> app and tap <b>Profile Downloaded</b> near the top. Tap <b>Install</b>, enter your passcode, then <b>Install</b> again.</li>
<li>In Settings, go to <b>General → About → Certificate Trust Settings</b> and turn on <b>PadDock Local CA</b>.</li>
<li>Come back here. This page notices by itself.</li>
</ol>
<ol class="how" data-for="android">
<li>Open <b>Settings</b> and search for <b>CA certificate</b> (usually <b>Security → More security settings → Encryption &amp; credentials → Install a certificate</b>).</li>
<li>Choose <b>CA certificate</b>, tap <b>Install anyway</b>, and pick <b>PadDock-CA.crt</b> from your downloads.</li>
<li>Come back here. This page notices by itself.</li>
</ol>
<ol class="how" data-for="desktop">
<li><b>Windows:</b> open the downloaded file, choose <b>Install Certificate → Current User</b>, then <b>Place all certificates in
the following store → Trusted Root Certification Authorities</b>. <b>Mac:</b> open it, then in Keychain Access double-click
<b>PadDock Local CA</b> and set <b>Trust</b> to <b>Always Trust</b>.</li>
<li>Firefox keeps its own list: <b>Settings → Privacy &amp; Security → View Certificates → Authorities → Import</b>.</li>
<li>Restart the browser and come back here.</li>
</ol>
<div class="status" id="trust-st" role="status" aria-live="polite"><span class="spin"></span><span>Waiting for this <span data-dev>device</span> to trust PadDock…</span></div>
<button type="button" class="btn quiet" id="continue" hidden>Continue</button>
<details><summary>Stuck?</summary><ul>
<li><b>Nothing downloads:</b> on iPhone and iPad, use Safari.</li>
<li><b>No “Profile Downloaded” in Settings:</b> download it again (iOS only keeps it a few minutes), or look under
<b>General → VPN &amp; Device Management</b>.</li>
<li><b>PadDock Local CA isn't in Certificate Trust Settings:</b> the profile isn't installed yet (step 2).</li>
<li><b>Still waiting after turning it on:</b> check this device is on the same Wi-Fi as the PC, then reload this page.</li>
</ul></details>
<details><summary>Replacing an older PadDock certificate?</summary>
<p>In <b>Settings → General → VPN &amp; Device Management</b>, remove every <b>PadDock Local CA</b> profile except the newest,
then turn the new one on in Certificate Trust Settings.</p></details>
</section>"""

LOCAL = """<section class="card local"><div><h2>This page is for your tablet or phone</h2>
<p>Scan the QR code with its camera to open this page there, or type <b>{{setup_url}}</b> into its browser.
The steps below are what it will show.</p></div><div class="qr">{{qr}}</div></section>"""

PAIRING = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta http-equiv="refresh" content="5;url=/local/pairing">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="dark">
<title>PadDock pairing code</title><link rel="icon" href="/icon.png"><style>{{css}}
main{max-width:720px} .pairbox{display:flex;align-items:center;gap:28px}
.lbl{margin:0;color:var(--text3);font-size:14px;font-weight:600;text-transform:uppercase;letter-spacing:.06em}
.code{margin:6px 0 10px;font:700 64px/1 ui-monospace,SFMono-Regular,Consolas,monospace;letter-spacing:.08em;color:#fff;white-space:nowrap}
.small{font-size:14px;color:var(--text3)}
.left{color:var(--ok);font-weight:600}
.pairbox .btn{width:auto;display:inline-flex}
@media (max-width:640px){.pairbox{flex-direction:column;text-align:center}}
</style></head><body><main>
<header class="top"><img class="logo" src="/icon.png" alt=""><div><h1>Pair a device</h1>
<p class="sub">Connect a tablet or phone to <b>{{host}}</b>.</p></div></header>
<section class="card pairbox"><div style="flex:1">
{{body}}</div>
<div class="qr">{{qr}}</div></section>
<p class="small">Setup page: <b>{{setup_url}}</b> · PadDock: <b>{{app_url}}</b></p>
</main></body></html>"""


def _fill(template: str, **values: str) -> str:
    out = template
    for k, v in values.items():
        out = out.replace("{{" + k + "}}", v)
    return out


def setup_page(s: dict, *, version: str, on_pc: bool, qr: str) -> str:
    """s: the server state (app_url, app_url_ip, local_name, setup_url, https, host)."""
    e = html.escape
    https = bool(s["https"])
    labels = (["trust", "Trust"], ["install", "Home Screen"], ["pair", "Pair"]) if https else (["install", "Open PadDock"], ["pair", "Pair"])
    pills = "\n".join(f'<li data-step="{k}"><span class="dot">{i}</span><span class="t">{t}</span></li>'
                      for i, (k, t) in enumerate(labels, 1))
    data = {"https": https, "ipUrl": s["app_url_ip"], "nameUrl": s["app_url"], "onPc": on_pc}
    return _fill(
        SETUP,
        css=CSS,
        host=e(s.get("host") or "this PC"),
        local=_fill(LOCAL, setup_url=e(s["setup_url"]), qr=qr) if on_pc else "",
        pills=pills,
        trust=_fill(TRUST, download_icon=DOWNLOAD_ICON) if https else "",
        install_hidden=" hidden" if https else "",
        install_n="2" if https else "1",
        http_note="" if https else "<p class=\"warn\">HTTPS is turned off in config.json, so there is no certificate to install. "
                                   "Keep-screen-on and the clipboard won't work without it.</p>",
        back='<button type="button" class="link" id="back">Back to step 1</button>' if https else "",
        app_url=e(s["app_url"]),
        app_url_ip=e(s["app_url_ip"]),
        local_name=e(s.get("local_name") or ""),
        open_icon=OPEN_ICON,
        share=SHARE_ICON,
        version=e(version),
        # In a <script type="application/json">: keep "</" out so it can't end the script.
        data=json.dumps(data).replace("</", "<\\/"),
    )


PAIRING_OPEN = """<p class="lbl">Pairing code</p><div class="code">{{code}}</div>
<p class="left">Works for {{left}} more. One device can pair with it.</p>
<p>Type this into PadDock on the device. Need more time? Choose “Show pairing code” again.</p>
<p class="small">New device? Scan the QR code with its camera first: it walks you through the setup.</p>"""

PAIRING_CLOSED = """<p class="lbl">Pairing is closed</p>
<p>{{why}}</p>
<a class="btn" href="/local/pairing?open=1">Pair a device</a>
<p class="small">New device? Scan the QR code with its camera first: it sets the device up, then asks for the code.
Press Pair a device when it does.</p>"""


def pairing_page(s: dict, *, qr: str, pairing: dict) -> str:
    """pairing: Pairing.status() (open, left, locked, locked_left)."""
    e = html.escape
    code = s["code"]
    if pairing.get("open"):
        left = int(pairing.get("left", 0))
        body = _fill(PAIRING_OPEN, code=e(f"{code[:3]} {code[3:]}"), left=f"{left // 60}:{left % 60:02d}")
    else:
        why = ("It was locked after too many wrong codes from the network. Pressing Pair a device unlocks it "
               "with a new code." if pairing.get("locked")
               else "For safety, a code only works for 2 minutes after you press Pair a device.")
        body = _fill(PAIRING_CLOSED, why=why)
    return _fill(PAIRING, css=CSS, host=e(s.get("host") or "this PC"), body=body, qr=qr,
                 setup_url=e(s["setup_url"]), app_url=e(s["app_url"]))
