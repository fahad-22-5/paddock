# PadDock

**Turn an iPad (or any tablet or phone) into a touch dock for your PC.**

PadDock is a small app that runs on your Windows PC or Mac. Your tablet opens it over your
home Wi-Fi and adds it to the Home Screen, where it runs full screen like a native app. You
get a second, touch-first screen for the things you reach for all day: system stats, music,
volume, app shortcuts, keyboard macros and a touchpad.

You don't need an App Store app, an account or the cloud. Everything stays on your network.

![Windows 10/11](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D4)
![macOS 13+](https://img.shields.io/badge/macOS-13%2B-555555)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB)
![Works in Safari and Chrome](https://img.shields.io/badge/device-Safari%20%7C%20Chrome-1f8f5f)

---

## Contents

- [What it does](#what-it-does)
- [Quick start](#quick-start)
- [Install on Windows](#install-on-windows)
  - [Option A: Installer (recommended)](#option-a-installer-recommended)
  - [Option B: Portable](#option-b-portable-no-install)
  - [Option C: From source](#option-c-from-source)
- [Install on a Mac](#install-on-a-mac)
- [Set up your tablet](#set-up-your-tablet)
- [Pair more devices](#pair-more-devices)
- [Using the dock](#using-the-dock)
- [The PC console](#the-pc-console)
- [Customise with `config.json`](#customise-with-configjson)
- [Security](#security)
- [Troubleshooting](#troubleshooting)
- [Uninstall and reset](#uninstall-and-reset)
- [For developers](#for-developers)

---

## What it does

| | |
| --- | --- |
| **System monitor** | Live CPU, memory, NVIDIA GPU load and temperature, disks and network. Tap CPU or Memory to see the busiest apps (and end one). |
| **Now playing** | Play, pause, skip and album art for any app that reports to Windows' media controls: Spotify, browsers, Media Player… |
| **Volume** | Master volume and mute, plus a mixer with a slider per app. |
| **Launcher** | Tiles for programs, Store apps, folders, files, links and commands, with their real icons. |
| **Macros** | Keyboard shortcuts, text snippets and multi-step macros, recorded from the PC console. |
| **On/off tiles** | Microphone mute, speaker mute, Caps Lock, Num Lock, or any pair of actions. |
| **Touchpad** | Pointer, clicks, two-finger scroll and drag, plus a keyboard drawer with F-keys, a number pad and sticky modifiers. |
| **Taskbar** (Windows) | The bottom bar shows the PC's open windows: switch, pin and swipe them. |
| **And more** | Clipboard bridge, clock with weather, quick notes, power actions (lock, sleep, restart, shut down). |

You can swipe between pages, rearrange tiles in edit mode, and pick a theme (Classic,
Night Shift, Phosphor or Windows 11, with light and amber variants) and accent colour for
each device. A management
console on the PC lets you set up shortcuts, pages and devices with a mouse.

---

## Quick start

1. **Install PadDock on the PC.** Use the installer or the portable zip from the
   [**Releases** page](https://github.com/fahad-22-5/paddock/releases).
2. **Scan the QR code** that the PadDock console shows, using the tablet's camera.
3. **Follow the setup page on the tablet.** It walks you through three steps: trust the
   PC, add PadDock to the Home Screen, and type the 6-digit code.

That's it. The rest of this page explains each step in detail.

**What you need:**
- A **Windows 10/11** PC or a **Mac with macOS 13+**
- An **iPad, iPhone or Android** tablet or phone (Safari or Chrome)
- Both on the **same Wi-Fi** (not a guest network)
- About 10 minutes for the first setup

---

## Install on Windows

There are three ways to run PadDock on Windows. All of them look and work the same once
they're running. You don't need Python for options A and B.

| | Installer | Portable | From source |
| --- | --- | --- | --- |
| Download | `PadDock-Setup-1.0.0.exe` | `PadDock-1.0.0-portable.zip` | this repository |
| Needs Python | No | No | Yes (3.10+) |
| Needs admin rights | No | No | No |
| Start menu and uninstaller | Yes | No | No |
| Best for | Most people | Trying it out, USB stick, locked-down PCs | Developers |

### Option A: Installer (recommended)

1. **Download** `PadDock-Setup-1.0.0.exe` from the
   [Releases page](https://github.com/fahad-22-5/paddock/releases).
2. **Run it.** The installer isn't code-signed, so Windows SmartScreen may say
   *"Windows protected your PC"*. Click **More info → Run anyway**.
3. **Choose your options.** PadDock installs for your Windows user only, into
   `%LOCALAPPDATA%\Programs\PadDock`, so it needs no admin rights. You can tick:
   - **Start PadDock when I log in.** It runs quietly in the tray.
   - **Create a desktop shortcut.**
   - **Import settings and paired devices** (only if you ran PadDock from source
     before). Your layout, shortcuts, notes, pairings and certificate are copied over,
     so your tablet keeps working without being set up again.
   - **Start PadDock when setup finishes.**
4. **Allow it through the firewall.** The first time PadDock starts, Windows Firewall
   asks about **PadDock**. Tick **Private networks** and click **Allow**. If your Wi-Fi
   is set to *Public*, see [Troubleshooting](#troubleshooting).
5. **The PadDock console opens in your browser** with a *Set up your first device* card.
   Continue with [Set up your tablet](#set-up-your-tablet).

**Living with it:**
- PadDock runs in the **system tray** (the ^ area next to the clock). Click the icon to
  open the console. Right-click it for **Show pairing code**, **Start at login** and
  **Quit PadDock**.
- Starting PadDock from the Start menu while it's already running just opens the console.
- Your settings, pairings, certificates, notes and logs are kept in **`%APPDATA%\PadDock`**.
- **Update:** download and run the newer installer. It replaces the old version in place
  and keeps your settings.
- **Uninstall:** *Settings → Apps → Installed apps → PadDock → Uninstall*. It asks
  whether to keep your settings.

<details>
<summary>Silent install (for scripts)</summary>

```powershell
PadDock-Setup-1.0.0.exe --silent [--dir PATH] [--no-autostart] [--no-desktop] [--no-launch]
```
</details>

### Option B: Portable (no install)

1. **Download** `PadDock-1.0.0-portable.zip` from the
   [Releases page](https://github.com/fahad-22-5/paddock/releases).
2. **Unzip it** to a folder you'll keep, for example `C:\Tools\PadDock` or a USB stick.
   Right-click the zip → **Extract All…**. Don't run it from inside the zip.
3. **Double-click `PadDock.exe`** in the `PadDock` folder. If SmartScreen warns you,
   click **More info → Run anyway**.
4. **Allow it through the firewall**: tick **Private networks** and click **Allow**.
5. **The console opens in your browser.** Continue with
   [Set up your tablet](#set-up-your-tablet).

**Good to know:**
- The portable version is the same app as the installed one, without a Start menu
  entry or uninstaller. It also lives in the tray.
- Settings are still kept in `%APPDATA%\PadDock`, so you can swap between the portable
  and installed versions and keep your setup. To keep settings next to the app instead
  (for a USB stick), set the `PADDOCK_HOME` environment variable to a folder of your
  choice.
- To start it at login, right-click the tray icon → **Start at login**. If you move
  the folder later, turn this off and on again.
- To remove it, quit it from the tray and delete the folder (and `%APPDATA%\PadDock` if
  you want your settings gone too).

### Option C: From source

You need **Python 3.10 or newer** from [python.org](https://www.python.org/downloads/).
While installing Python, tick **"Add python.exe to PATH"**.

1. Clone or download this repository to a permanent folder, for example `C:\PadDock`:

   ```powershell
   git clone https://github.com/fahad-22-5/paddock.git C:\PadDock
   ```

2. Double-click **`setup.bat`**. It creates a virtual environment (`.venv`), installs
   the dependencies and creates `config.json`. At the end it offers to start PadDock at
   login and to start it now.
3. Start PadDock with one of these:
   - **`start.bat`**: runs in a console window that shows the address, the setup page
     and a QR code
   - **`start-tray.bat`**: runs in the background with a tray icon
   - **`console.bat`**: opens the PC console
4. When Windows Firewall asks about **Python**, tick **Private networks** and click
   **Allow**.

When running from source, settings and data live in the project folder (`config.json`
and `data/`), which git ignores.

Useful flags: `start.bat --http` (plain HTTP, for quick tests) and
`start.bat --reset-pairing` (forget every paired device).

To build the installer and portable zip yourself, run **`build.bat`** after
`setup.bat`. They appear in `dist\`.

---

## Install on a Mac

PadDock runs on macOS 13 (Ventura) or newer, Apple Silicon or Intel, with the same dock,
console and pairing as on Windows.

**New to PadDock on a Mac? Follow the step-by-step [Mac guide](README-macOS.md).** In short:

- **App:** open `PadDock-1.0.0-macos.dmg` and drag **PadDock** to Applications. The first
  time, right-click PadDock → **Open** → **Open** (the app isn't signed with an Apple
  developer ID). It lives in the **menu bar**.
- **From source:** `./setup.sh`, then `./start.sh` (Terminal) or `./start-tray.sh`
  (menu bar).
- Grant **Accessibility** when asked (for shortcuts, snippets and the touchpad).

<details>
<summary>What's different on a Mac</summary>

| Feature | On macOS |
| --- | --- |
| Now playing | Spotify and Apple Music work out of the box. For every app, including browsers, run `brew install media-control`. |
| Volume | Master volume and mute. macOS has no per-app volume without a third-party audio driver. |
| System monitor | CPU, memory, disks, network and GPU load. GPU temperature isn't available without admin rights. |
| Launcher | Apps by bundle id (`com.apple.Safari`) or `.app` path, files, folders, links and zsh commands. |
| Keyboard shortcuts | Use `cmd` (or `win`, which means the same). `option` = `alt`. |
| Taskbar, top processes | Windows only. |
| Settings folder | `~/Library/Application Support/PadDock` |

| Permission prompt | Why |
| --- | --- |
| Accept incoming network connections | The tablet connects to the Mac |
| **Accessibility** | Keyboard shortcuts, text snippets, the touchpad and Lock |
| Control Spotify / Music / System Events | Now playing, restart and shut down |
</details>

---

## Set up your tablet

Browsers only allow keep-screen-on, offline start and clipboard access on secure
(HTTPS) pages. So PadDock creates a private certificate for your PC, and your tablet
needs to trust it once. The setup page guides you through it, one step at a time.

**1. Open the setup page.** On the PC, the PadDock console shows a QR code in the
*Set up your first device* card. Scan it with the tablet's **Camera** app. Or type the
setup address it shows (`http://<pc-ip>:8766/`) into Safari (Chrome on Android).

**2. Trust this PC.** Tap **Download certificate**, then:

- **iPad / iPhone:** tap **Allow**, then **Close**. Open **Settings**, tap **Profile
  Downloaded** near the top, then **Install**. Then go to **Settings → General → About →
  Certificate Trust Settings** and switch on **PadDock Local CA**.
- **Android:** open **Settings**, search for **CA certificate** (usually *Security → More
  security settings → Encryption & credentials → Install a certificate*), choose
  **CA certificate** and pick the downloaded `PadDock-CA.crt`.

Go back to the setup page. It notices by itself and moves on.

**3. Add PadDock to your Home Screen.** Tap **Open PadDock**, then in Safari tap
**Share → Add to Home Screen**. In Chrome on Android, tap **Install** or
**⋮ → Add to Home screen**.

**4. Pair.** Open PadDock **from the Home Screen icon** and type the 6-digit code shown
in the PC console. The console ticks off each step as your tablet gets there.

> **Pair from the Home Screen app, not the Safari tab.** iPad and iPhone keep a Home
> Screen app's storage separate from Safari, so a pairing done in Safari doesn't carry
> over.

The certificate only works for PadDock on your PC. It's created on your PC and never
leaves your network. If your PC's IP address changes, PadDock issues a new certificate
from the same authority, so you don't need to set anything up again.

---

## Pair more devices

For safety, a pairing code only works while pairing is open on the PC:

- For your **first device**, pairing is open for 10 minutes after PadDock starts, and
  for as long as the console's welcome card is on screen.
- For **every device after that**, press **Pair a device** in the console (Overview or
  Devices), or right-click the tray icon → **Show pairing code**. A fresh code appears
  and works for **2 minutes, for one device**. Need longer? Press **2 more minutes**.

Each device gets its own name (like "iPad"), which you can change on the device or in
the console under *Devices*.

---

## Using the dock

- **Swipe** left and right to change pages, or tap the page names at the bottom.
- **Press and hold** a tile (or right-click it) for its options: size, move to another
  page, remove.
- The **⋯** button (bottom right) has **Full screen**, **Edit layout** and **Settings**.
- **Edit layout:** drag **⠿** to reorder, tap **✕** to remove, tap **•••** to resize or
  move, tap **+ Add** for widgets and shortcuts, and **+ Page** for a new page. Tap
  **Done** when finished. Changes are saved on the PC.
- **Full screen** hides the tab bar. Tap the handle with the page dots at the bottom to
  bring it back for a few seconds.
- **Settings:** this device's theme and accent colour, keep screen on, the taskbar and
  pinned apps, and paired devices.
- **Volume:** the speaker row in *Now playing & volume*. The mixer button opens a slider
  per app.
- **Keyboard drawer:** the keyboard button on the Touchpad opens typing, a number pad,
  F1–F24 and navigation keys, with sticky Ctrl, Shift and Alt.
- **Connection:** the dot next to the buttons shows it. If the PC sleeps or the Wi-Fi
  drops, a *Disconnected from PC* banner appears and PadDock reconnects by itself.
- **Re-pair:** if a device can't connect any more (for example after reinstalling
  PadDock), tap **Re-pair** in the banner or under *Settings → About*, and enter a new
  code. The device keeps its name.

### Touchpad gestures

| Gesture | Action |
| --- | --- |
| One finger | Move the pointer |
| Tap | Left click |
| Two-finger tap | Right click |
| Two-finger drag | Scroll (with momentum) |
| Double-tap and drag | Drag (select text, move windows) |
| **Left** / **Right** buttons | Hold to press and hold a mouse button |

---

## The PC console

The console is a management page that runs in your browser on the PC. Open it by
clicking the tray icon (or **Open PadDock console** in its menu), or with `console.bat`
when running from source.

| Section | What you can do |
| --- | --- |
| **Overview** | Status, connected devices, **Pair a device** with a QR code for the setup page, and buttons to open the settings file, data folder or log, or restart. |
| **Shortcuts** | Add installed apps (with icons), folders, files and programs from a picker, or create links, commands, keyboard shortcuts (with a **Record** button), text snippets, multi-step macros and on/off tiles. Test each one on the PC, give it an emoji or icon and a colour, and put it straight onto a page. |
| **Pages** | Add, rename, reorder and delete pages. A scaled-down preview of the dock lets you drag tiles around, resize them and add widgets. |
| **Devices** | Paired devices, which are online, each one's theme and accent colour, renaming, removing access, and **Pair a device**. |
| **Settings** | Default accent colour, weather city and units, album art lookup, start at login, and the server ports, listen address and HTTPS. |

Changes appear on your devices immediately.

The console only answers on the PC itself (`127.0.0.1`) and needs a secret key that the
tray icon and `console.bat` pass along for you. Other devices on your network, and
websites open in your browser, can't use it.

---

## Customise with `config.json`

Everything the console does is stored in `config.json` (in `%APPDATA%\PadDock` for the
app, or the project folder from source). You can edit it by hand while PadDock runs;
it's re-read when you save. `config.example.json` has a complete example.

<details>
<summary>Shortcut (<code>actions</code>) examples</summary>

```jsonc
"actions": {
  // Programs: "args" can be a string or a list. "admin": true asks for elevation.
  "chrome":   {"type": "exe", "label": "Chrome", "path": "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe", "args": "--new-window"},
  // Links: any URL or protocol your PC can open (https://, spotify:, ms-settings:, …)
  "spotify":  {"type": "url", "label": "Spotify", "url": "spotify:", "icon": "🎵", "color": "#1db954"},
  "dl":       {"type": "folder", "label": "Downloads", "path": "%USERPROFILE%\\Downloads"},
  // Start-menu apps (desktop or Store), as added by the console's "Add installed app"
  "calc":     {"type": "app", "label": "Calculator", "appid": "Microsoft.WindowsCalculator_8wekyb3d8bbwe!App"},
  // Shell commands: hidden unless "window": true
  "flushdns": {"type": "shell", "label": "Flush DNS", "command": "ipconfig /flushdns", "window": true},
  // Keyboard shortcuts: modifiers ctrl/shift/alt/win; several combos in a row: "ctrl+k ctrl+c"
  "teams":    {"type": "keys", "label": "Mute Teams", "keys": "ctrl+shift+m"},
  "sig":      {"type": "text", "label": "Signature", "text": "Best regards,\nMe"},
  "macro":    {"type": "steps", "label": "Run Notepad", "steps": [{"keys": "win+r"}, {"delay": 0.5}, {"text": "notepad"}, {"keys": "enter"}]}
}
```

- `icon` is optional: an emoji, or a path to an `.ico`, `.png` or `.exe`. Programs and
  folders use their own icon automatically.
- `color` sets the tile's background colour (for example `#1db954`).
- Environment variables such as `%USERPROFILE%` work in paths.
</details>

<details>
<summary>Server settings</summary>

```json
"server": {"port": 8765, "setup_port": 8766, "bind": "auto", "https": true, "hostname": "paddock"}
```

- `hostname`: PadDock announces `<hostname>.local` on your Wi-Fi (mDNS/Bonjour), so the
  tablet can use `https://paddock.local:8765/`, which keeps working when the PC's IP
  changes.
- `bind: "auto"` listens on your PC's LAN address and `127.0.0.1` only, and follows the
  LAN address if it changes.
- `https: false` serves plain HTTP. It's easier to try out, but keep-screen-on, offline
  start and the clipboard won't work.
</details>

---

## Security

PadDock can press keys and start programs on your PC, so it's locked down by default:

- **Local network only.** Connections from outside private address ranges are refused.
- **Pairing window.** A code only works for 2 minutes after you press **Pair a device**
  on the PC, for one device. Wrong codes are limited per address (5 a minute); the code
  changes after 10 wrong guesses, and 15 wrong codes in total lock pairing until you
  reopen it on the PC.
- **Device tokens.** A paired device gets a random 256-bit token. The PC only stores a
  hash of it. Every request and WebSocket message needs the token.
- **No arbitrary commands.** A device only sends the *id* of an action. Programs, folders
  and shell commands run only if you set them up on the PC.
- **A private certificate authority**, limited to local names and addresses, gives the
  dock HTTPS without any cloud service.
- **Console:** loopback only, with a secret key, and protected against DNS rebinding and
  cross-site requests.
- **Outside services:** weather uses Open-Meteo (your city's coordinates), and album art
  lookup sends the song title and artist to Apple's iTunes Search API. Both can be
  turned off in the console.

---

## Troubleshooting

| Problem | Fix |
| --- | --- |
| The tablet can't load the page | Both must be on the **same Wi-Fi**, not a guest network (some routers isolate devices). Check the firewall (below). Try the setup page `http://<pc-ip>:8766/` first: it doesn't need the certificate. |
| Firewall: missed the prompt, or Wi-Fi is *Public* | Set your Wi-Fi to private: *Settings → Network & internet → Wi-Fi → (your network) → Private network*. Or allow PadDock's ports in an **administrator** PowerShell: `New-NetFirewallRule -DisplayName "PadDock" -Direction Inbound -Action Allow -Protocol TCP -LocalPort 8765,8766 -Profile Private` |
| "This connection is not private" | The certificate isn't trusted yet. Do both steps: install the profile, then switch on full trust in *Certificate Trust Settings*. |
| "Pairing isn't open on the PC" | Press **Pair a device** in the console (or tray → **Show pairing code**) and type the new code within 2 minutes. |
| Keeps asking for the pairing code | You paired in Safari but opened the Home Screen app (or the other way round). Pair inside the app you use. |
| `paddock.local` doesn't open | The setup page detects this and offers the IP address instead. Some routers block the name lookup; use the IP address there. |
| PC's IP address changed | Nothing to do if you use `paddock.local`. Otherwise re-add the Home Screen icon, or give the PC a fixed IP in your router. |
| *Disconnected* right after installing the app | The app started with fresh settings, so the tablet's pairing is unknown. Run the installer again and tick **Import settings and paired devices**, or tap **Re-pair** on the tablet. |
| Old version after an update | Close PadDock from the app switcher on the tablet and reopen it. |
| Screen still turns off | Keep-screen-on needs HTTPS. iPad and iPhone only allow it while PadDock is in front. |
| Shortcuts don't reach some windows | Windows blocks keys and clicks sent to apps running **as administrator**, unless PadDock runs as administrator too. |
| No GPU stats | GPU stats need an NVIDIA GPU and driver (`nvidia-smi`). Other GPUs are skipped. |
| Media shows nothing | Only apps that report to Windows' media controls show up. If several play, tap the app name in the widget to pick one. |
| "Port in use" on start | PadDock is probably already running (check the tray), or change the ports in the console's *Settings*. |

---

## Uninstall and reset

**On the PC**
- **Installer version:** *Settings → Apps → Installed apps → PadDock → Uninstall*.
- **Portable or from source:** quit PadDock from the tray and delete the folder.
- To also remove your settings and pairings, delete `%APPDATA%\PadDock` (installer and
  portable) or `config.json` and `data\` (from source).
- To forget every paired device but keep your layout: **Devices** in the console, or
  `start.bat --reset-pairing` from source.

**On an iPad or iPhone**
1. In PadDock, *⋯ → Settings → Paired devices → Unpair* (or remove the device in the
   console's *Devices*).
2. Delete the PadDock icon from the Home Screen.
3. *Settings → Apps → Safari → Advanced → Website Data*: delete the entries for your
   PC's address and `paddock.local`.
4. *Settings → General → VPN & Device Management*: tap **PadDock Local CA** →
   **Remove Profile**.

---

## For developers

**Built with:** Python, [FastAPI](https://fastapi.tiangolo.com/) and Uvicorn
(HTTP + WebSockets), psutil, pycaw and WinRT (Windows audio and media), pynput,
cryptography (the local certificate authority), zeroconf (mDNS), pystray. The dock and
console are plain JavaScript ES modules and CSS, with no build step and no framework.
Packaged with PyInstaller.

<details>
<summary>Project layout</summary>

```
server/                 Python (FastAPI + Uvicorn)
  main.py               start-up, LAN binding, banner and QR code, restart on IP change
  app.py                HTTP + WebSocket endpoints, LAN-only filter, auth
  hub.py                WebSocket clients, topics, message protocol
  security.py           pairing window, codes, lockouts and device tokens
  certs.py              local HTTPS certificate authority
  setup_site.py         plain-HTTP setup page and certificate download (port 8766)
  setup_page.py         the setup and pairing page templates
  console.py            the PC console API (loopback only, needs the console key)
  tray.py, autostart.py tray icon and start at login
  modules/              one file per feature: system, media, volume, launcher, macros,
                        toggles, windows (taskbar), processes, weather, notes, clipboard,
                        power, touchpad; mac/ holds the macOS versions
web/                    the device app (no build step)
  js/core/              connection and reconnect, wake lock, dialogs, helpers
  js/app/               shell, edit mode, settings, pairing, taskbar, mixer, keyboard
  js/widgets/           one file per widget, plus the registry (index.js)
  console/              the PC console
installer/setup.py      the Windows installer
tools/build.py          builds the Windows installer and portable zip, or the Mac .app/.dmg
tools/smoke_test.py     end-to-end test: starts PadDock, pairs, checks the API and console
tests/                  logic tests (run on any system)
.github/workflows/      tests and builds on Windows and macOS for every push
```
</details>

**Run the tests:**

```powershell
.venv\Scripts\python tests\test_security.py
```

```powershell
.venv\Scripts\python tools\smoke_test.py
```

Every file in `tests/` runs on its own the same way. GitHub Actions runs them all, builds
the Windows and Mac apps, and smoke-tests the built apps on every push.

**Build the app:** `build.bat` (Windows) or `./build.sh` (Mac). The output is in `dist/`.

<details>
<summary>Adding a widget</summary>

1. **Server (only if it needs data from the PC).** Create `server/modules/mything.py`:

   ```python
   from .base import Module, action

   class MyThingModule(Module):
       name = "mything"

       async def start(self):
           # Publish every 2 s, but only while a widget is subscribed.
           self.spawn(self.poll("mything", 2.0, self.sample))

       async def sample(self):
           return {"value": 42}

       @action
       async def do_something(self, args, client):
           return True
   ```

   Then add it to `MODULES` in `server/modules/__init__.py`.

2. **Front end.** Create `web/js/widgets/mything.js`:

   ```js
   import { h, css } from '../core/dom.js';
   css(`.w-mything { display: grid; place-items: center; font-size: 40px; }`);
   export default {
     type: 'mything', title: 'My thing', description: 'Does a thing', icon: 'bolt',
     sizes: [[2, 2], [4, 2]],                     // [columns, rows]; the first is the default
     mount(card, ctx) {
       const el = h('div', null, '…');
       card.append(el);
       ctx.subscribe('mything', (d) => { el.textContent = d.value; });
       // ctx.call('mything', 'do_something', {...}) returns a Promise
       return { destroy() {} };
     },
   };
   ```

   Then add it to `ALL` in `web/js/widgets/index.js`. It now appears under **+ Add** in
   edit mode.
</details>

---

Designed for an iPad Air in landscape (a 1180 × 820-point layout with touch targets of at
least 56 points). It also adapts to portrait, Split View, Stage Manager, phones and
Android tablets.
