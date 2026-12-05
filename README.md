# PadDock

**Turn an iPad (or any tablet or phone) into a touch dock for your PC.**

PadDock is a small app that runs on your Windows PC or Mac. Your tablet opens it over your
home Wi-Fi and adds it to the Home Screen, where it runs full screen like a native app. You
get a second, touch-first screen for the things you reach for all day: system stats, music,
volume, app shortcuts, keyboard macros and a touchpad.

You don't need an App Store app, an account or the cloud. Everything stays on your network.

![Windows 10/11](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D4)
![macOS 13+](https://img.shields.io/badge/macOS-13%2B-555555)
![Works in Safari and Chrome](https://img.shields.io/badge/tablet-Safari%20%7C%20Chrome-1f8f5f)

<p>
  <a href="https://github.com/fahad-22-5/paddock/releases/latest/download/PadDock-Setup.exe"><img alt="Download for Windows" src="https://img.shields.io/badge/Download-Windows%20installer-0a84ff?style=for-the-badge&logo=windows"></a>
  <a href="https://github.com/fahad-22-5/paddock/releases/latest/download/PadDock-Portable.zip"><img alt="Download portable" src="https://img.shields.io/badge/Download-Portable%20zip-444c5c?style=for-the-badge&logo=windows"></a>
  <a href="https://github.com/fahad-22-5/paddock/releases/latest/download/PadDock-macOS.dmg"><img alt="Download for Mac" src="https://img.shields.io/badge/Download-macOS-444c5c?style=for-the-badge&logo=apple"></a>
</p>

---

## Contents

- [What it does](#what-it-does)
- [Install](#install)
  - [Windows: installer (recommended)](#windows-installer-recommended)
  - [Windows: portable](#windows-portable)
  - [Mac](#mac)
- [Set up your tablet](#set-up-your-tablet)
- [Pair more devices](#pair-more-devices)
- [Using the dock](#using-the-dock)
- [The PC console](#the-pc-console)
- [Customise with `config.json`](#customise-with-configjson)
- [Security](#security)
- [Troubleshooting](#troubleshooting)
- [Uninstall and reset](#uninstall-and-reset)
- [How it's built](#how-its-built)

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
each device. A management console on the PC lets you set up shortcuts, pages and devices
with a mouse.

---

## Install

**You need:** a Windows 10/11 PC or a Mac (macOS 13+), and an iPad, iPhone or Android
tablet or phone on the **same Wi-Fi**. Setting it all up takes about 5 minutes.

| | Download | |
| --- | --- | --- |
| **Windows (recommended)** | [**PadDock-Setup.exe**](https://github.com/fahad-22-5/paddock/releases/latest/download/PadDock-Setup.exe) | One click. Adds a Start menu entry and an uninstaller. |
| Windows, no install | [PadDock-Portable.zip](https://github.com/fahad-22-5/paddock/releases/latest/download/PadDock-Portable.zip) | Unzip and run. Nothing is installed. |
| Mac | [PadDock-macOS.dmg](https://github.com/fahad-22-5/paddock/releases/latest/download/PadDock-macOS.dmg) | Drag to Applications. |

All downloads are also on the [Releases page](https://github.com/fahad-22-5/paddock/releases).
No admin rights, Python or other software needed.

### Windows: installer (recommended)

1. Download [**PadDock-Setup.exe**](https://github.com/fahad-22-5/paddock/releases/latest/download/PadDock-Setup.exe) and open it.
2. Click **Install PadDock**. That's it.

PadDock starts by itself, and its console opens in your browser to walk you through
connecting your tablet ([details below](#set-up-your-tablet)).

> **"Windows protected your PC"?** PadDock isn't code-signed yet, so SmartScreen warns
> about new downloads. Click **More info → Run anyway**.
>
> **Firewall prompt?** When Windows asks about PadDock, tick **Private networks** and
> click **Allow**, so your tablet can reach it.

Good to know:
- PadDock lives in the **system tray** (the ^ next to the clock) and starts when you log
  in. Click the icon to open the console.
- **Update:** download the new `PadDock-Setup.exe` and click **Update PadDock**. Your
  settings and paired devices are kept.
- Want a different folder, no desktop shortcut or no start at login? Click **Options**
  in the installer before installing.

### Windows: portable

1. Download [**PadDock-Portable.zip**](https://github.com/fahad-22-5/paddock/releases/latest/download/PadDock-Portable.zip).
2. Right-click it → **Extract All…**, and pick a folder you'll keep (for example
   `C:\Tools`).
3. Open the `PadDock` folder and double-click **PadDock.exe**.

Same app, same console, nothing installed. To start it at login, right-click the tray
icon → **Start at login**. To remove it, quit it from the tray and delete the folder.

### Mac

1. Download [**PadDock-macOS.dmg**](https://github.com/fahad-22-5/paddock/releases/latest/download/PadDock-macOS.dmg), open it and drag
   **PadDock** to **Applications**.
2. Open it. The first time, macOS blocks it because it isn't signed with an Apple
   developer ID yet: go to ** → System Settings → Privacy & Security**, click
   **Open Anyway** next to PadDock, and open it again.
3. Allow **Accessibility** when asked (for shortcuts, snippets and the touchpad).

PadDock lives in the **menu bar**. The step-by-step [Mac guide](README-macOS.md) covers
the permissions and what's different on a Mac.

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
clicking the tray icon (or **Open PadDock console** in its menu), or by starting PadDock
from the Start menu while it's running.

| Section | What you can do |
| --- | --- |
| **Overview** | Status, connected devices, **Pair a device** with a QR code for the setup page, and buttons to open the settings file, data folder or log, or restart. |
| **Shortcuts** | Add installed apps (with icons), folders, files and programs from a picker, or create links, commands, keyboard shortcuts (with a **Record** button), text snippets, multi-step macros and on/off tiles. Test each one on the PC, give it an emoji or icon and a colour, and put it straight onto a page. |
| **Pages** | Add, rename, reorder and delete pages. A scaled-down preview of the dock lets you drag tiles around, resize them and add widgets. |
| **Devices** | Paired devices, which are online, each one's theme and accent colour, renaming, removing access, and **Pair a device**. |
| **Settings** | Default accent colour, weather city and units, album art lookup, start at login, and the server ports, listen address and HTTPS. |

Changes appear on your devices immediately.

The console only answers on the PC itself (`127.0.0.1`) and needs a secret key that the
tray icon passes along for you. Other devices on your network, and
websites open in your browser, can't use it.

---

## Customise with `config.json`

Everything the console does is stored in `config.json`, in `%APPDATA%\PadDock` (on a
Mac, `~/Library/Application Support/PadDock`). You can edit it by hand while PadDock
runs; it's re-read when you save. The console's **Overview** has a button that opens it.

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
| *Disconnected* after reinstalling | The tablet's pairing is unknown to the new install. Tap **Re-pair** on the tablet and enter a new code. |
| Old version after an update | Close PadDock from the app switcher on the tablet and reopen it. |
| Screen still turns off | Keep-screen-on needs HTTPS. iPad and iPhone only allow it while PadDock is in front. |
| Shortcuts don't reach some windows | Windows blocks keys and clicks sent to apps running **as administrator**, unless PadDock runs as administrator too. |
| No GPU stats | GPU stats need an NVIDIA GPU and driver (`nvidia-smi`). Other GPUs are skipped. |
| Media shows nothing | Only apps that report to Windows' media controls show up. If several play, tap the app name in the widget to pick one. |
| "Port in use" on start | PadDock is probably already running (check the tray), or change the ports in the console's *Settings*. |

---

## Uninstall and reset

**On the PC**
- **Installed:** *Settings → Apps → Installed apps → PadDock → Uninstall*. It asks
  whether to keep your settings.
- **Portable:** quit PadDock from the tray and delete its folder.
- To also remove your settings and pairings, delete `%APPDATA%\PadDock`.
- To forget every paired device but keep your layout, remove them in the console's
  **Devices**.

**On an iPad or iPhone**
1. In PadDock, *⋯ → Settings → Paired devices → Unpair* (or remove the device in the
   console's *Devices*).
2. Delete the PadDock icon from the Home Screen.
3. *Settings → Apps → Safari → Advanced → Website Data*: delete the entries for your
   PC's address and `paddock.local`.
4. *Settings → General → VPN & Device Management*: tap **PadDock Local CA** →
   **Remove Profile**.

---

## How it's built

A Python server ([FastAPI](https://fastapi.tiangolo.com/) and Uvicorn, with WebSockets)
runs on the PC and talks to Windows (psutil, Core Audio through pycaw, WinRT media
controls, Win32) or macOS. It serves the dock and the console, which are plain JavaScript
modules and CSS: no framework and no build step. A local certificate authority
(cryptography) gives the dock HTTPS without any cloud service, and zeroconf announces
`paddock.local` on the network. PyInstaller packages it as the installer, the portable
app and the Mac app. GitHub Actions tests and builds it on Windows and macOS for every
push, and publishes the downloads for each release.

<details>
<summary>Project layout</summary>

```
server/        the PC side: HTTP + WebSocket API, pairing and security, setup page, console API
  modules/     one file per feature (system, media, volume, launcher, macros, taskbar, …)
  modules/mac/ the macOS versions
web/           the dock (js/app, js/widgets) and the PC console (console/)
installer/     the Windows installer
tools/         build and end-to-end smoke test
tests/         logic tests
```
</details>

---

Designed for an iPad Air in landscape (a 1180 × 820-point layout with touch targets of at
least 56 points). It also adapts to portrait, Split View, Stage Manager, phones and
Android tablets.
