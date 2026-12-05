# PadDock: Windows feature requirements

The features agreed for the next round of PadDock, with the decisions made along the way.
**Scope: Windows only for now.** On a Mac these features stay hidden (the server tells the
dock which features the PC supports), and the Mac version keeps working as it does today.

Clickable mock-ups of these features (sample data, nothing connects to a PC):
[PadDock feature mockups](https://claude.ai/artifact/ScR31RQEYt6gtKLrqqbAqv). The window
switcher has since moved into the bottom bar (see 1).

| # | Feature | Status |
|---|---------|--------|
| 0 | Shared groundwork | Done |
| 1 | Window switcher in the bottom bar | Done |
| 1a–c | Pinned apps, swipe on an icon, sound badges | Done |
| 2 | Pages that follow the active app | To do (next) |
| 3 | Top processes (from the System monitor) | Built, not committed |
| 4 | On/off shortcut tiles | Built, not committed |
| 5 | Keyboard drawer (keypad) | Built, not committed; touchpad gestures to do |
| 6 | Screen peek | Deferred |
| 7 | UX pass: fewer, clearer widgets and settings | Built, not committed |
| 8 | First-time setup, redesigned | Built, not committed |
| 9 | Pairing window (security audit, high) | Built, not committed |

---

## 0. Shared groundwork

- [x] `server/win32.py`: list the open app windows using the same rules as Alt+Tab (visible,
  not cloaked, titled, not a shell surface, not an owned or tool window unless the app
  forces itself onto the taskbar).
- [x] Store (UWP) apps are matched by their real program, not `ApplicationFrameHost.exe`.
- [x] Each window's program name comes from the program itself (its file description), with
  friendlier names where Windows' own are dated (`explorer.exe` → File Explorer).
- [x] Windows that carry their own app ID (installed web apps, Store apps) are named and drawn
  from the Start menu's apps folder, exactly like the Windows taskbar.
- [x] PadDock runs DPI-aware (real pixels), so window positions are exact on scaled displays.
- [x] The server sends the dock its list of features (`modules`); widgets a PC can't run are
  hidden from the widget picker on the dock and in the console.
- [x] Program icons are served by window id, never by file path, so a device can't read files.
- [x] Pure decision logic is unit-tested on any OS (`tests/test_windows_logic.py`, in CI).

## 1. Window switcher in the bottom bar

**Decisions:** not a widget; icons only; lives in the dock's bottom bar between the page tabs
and the buttons on the right; full-size icons, with the strip's width capped.

Layout and look
- [x] One icon per open window, in a stable order (windows keep their place; new ones go at the end).
- [x] The window in front gets a wide accent line under its icon; other windows a short dash;
  minimised windows are dimmed.
- [x] Buttons 48 px with 28 px icons; the strip takes at most 32% of the bar (340 px), 34% on
  narrow screens, and scrolls sideways when there are more windows.
- [x] Hidden in edit mode (room for "+ Page"); works in full-screen mode, and touching an icon
  keeps the bar up like any other touch on the bar.
- [x] Styled for every theme: Classic, Night Shift, Phosphor (inverted green block for the front
  window) and Windows 11 (the real taskbar's pill and context menu).

Behaviour
- [x] Tap an icon: bring that window to the front (restoring it if minimised). Tap the front
  window again: minimise it, like the real taskbar.
- [x] Press and hold, or right-click: a menu above the icon with the window's title and app,
  Bring to front / Restore, Minimise, Maximise / Restore down, Snap left, Snap right, Close window.
- [x] Snap puts the window on the left or right half of the screen it is on, taskbar kept free,
  with Windows' invisible borders accounted for.
- [x] Close asks first, then asks the app to close normally, so its own "Save changes?" still appears.
- [x] The list updates live (about every 0.8 s while the dock is connected, and right after every action).

Installed web apps
- [x] A web app (Firefox or Edge PWA) shows its own name and icon ("YouTube",
  "YouTube Music"), not its browser's.
- [x] Icons are cached per app; the icon address includes the app, so a stale browser icon is never reused.

Settings and safety
- [x] Per-device switch in the dock's Settings → Display: **PC windows in the bottom bar**
  (on by default; only shown when the PC runs Windows).
- [x] Actions only work on windows from the current list (never the taskbar, the desktop or
  hidden windows); unknown ids and bad snap directions are refused.
- [x] Windows of programs running as administrator can't be controlled by PadDock; the dock says so.

Known limits
- One test window (Tk) snapped right stops 1 px short of the screen edge; snapping left is exact.

### 1a. Pinned apps
- [x] Apps can be pinned to the bar and stay there when closed; tap a closed pin to open the
  app, or switch to it when it's already running.
- [x] Pinned apps come first, in pin order, each showing its open windows in its place; then
  the windows of unpinned apps.
- [x] A pin matches its windows by app ID (so a browser and its installed web apps stay
  apart), or by program when a window has no app ID of its own (VS Code, File Explorer).
- [x] Pin or unpin from an icon's hold menu (**Pin to dock** / **Unpin from dock**). A device
  can only pin the app of an open window, never an arbitrary program.
- [x] **Import** in the dock's Settings copies the apps pinned to the Windows taskbar (skipping
  ones already pinned). Nothing is pinned until you pin or import.
- [x] Opening uses the Windows taskbar shortcut when the pin came from there, else the app's
  Start menu entry, else its program. Up to 30 pins, saved in `config.json` (`taskbar.pins`).

### 1b. Swipe on an icon
- [x] Swipe up: maximise (or restore down); swipe down: minimise.
- [x] Swipe left or right: snap to that half of the screen, when all icons fit in the strip;
  on a crowded strip a sideways drag scrolls instead.
- [x] The icon follows the finger a little and a hint above it names the action, lighting up
  once the swipe is far enough (28 px); a shorter swipe does nothing.
- [x] Tap and press-and-hold work as before; closed pins only tap and hold.

### 1c. Sound badges
- [x] A small speaker badge on the icons of apps playing sound; a muted-speaker badge on apps
  that are muted (so they can be unmuted).
- [x] "Playing" holds for 2.5 seconds through short silences, so badges don't flicker between tracks.
- [x] **Mute {app}** / **Unmute {app}** in the hold menu, for apps that have sound.
- Limit: Windows tracks sound per program, so muting a browser's web app mutes the whole
  browser, and every window of that browser shows the badge.

## 2. Pages that follow the active app (next)

When a linked app comes to the front on the PC, the dock opens that app's page; when you
leave the app, it goes back.

Linking
- [ ] A page can be linked to one or more programs by program name (`photoshop.exe`), so it
  works whatever the window title says. A page with no links never opens by itself.
- [ ] Installed web apps and Store apps can be linked by their app ID too (so "YouTube" and
  Firefox can have different pages).
- [ ] Three ways to link: the console under **Pages → Show when these apps are in front**
  (choose from running apps, or type a program name); on the dock in edit mode, the page's
  menu → **Link to apps…**; and from a window icon's hold menu → **Link to this page**.
- [ ] The console warns when an app is linked to more than one page.

Switching
- [ ] The PC tells the dock the moment the front window changes (a Windows event hook, no
  checking on a timer); the dock switches page within about half a second.
- [ ] The dock remembers the page you were on before it switched. When you move to an app
  with no page (a browser, the desktop), it returns there.
- [ ] Moving between two linked apps goes straight between their pages, and the return point
  stays the original page.
- [ ] If two pages are linked to the same app, the first page in your page order wins.

You stay in charge
- [ ] Changing page yourself pauses following for 15 seconds and forgets the return point,
  because you chose where to be. After the pause, the next app change is followed again.
- [ ] Edit mode never switches pages under your finger; nor does an open sheet or dialog (the
  switch waits until it closes).

Per device
- [ ] Each device has its own **Follow the active app** switch in Settings (on by default).
- [ ] When the dock opens or reconnects, it jumps to the page of the app in front right now.

Coverage and privacy
- [ ] Full-screen games count as the front window; Store apps are matched by their real program.
- [ ] Only the front app's program name, app ID and display name are sent, not window titles.

## 3. Top processes

**Decision (UX pass):** not a widget of its own. Tap **CPU** or **Memory** on the System monitor
to open it, sorted by what you tapped.

- [x] A sheet listing the top apps by CPU or by memory, with a CPU / Memory switch.
- [x] Grouped by app like Task Manager (all of a browser's processes are one row, with a count).
- [x] Each row: icon, name, CPU %, memory, and a bar for the sorted value.
- [x] Refreshes every 2 seconds while open; stops entirely when closed. Sampling uses Windows'
  own process list (about 10 ms), not one call per process.
- [x] Tap a row for **End task**, behind a confirmation: the app's windows are asked to close
  first and it is ended only if still running 4 seconds later.
- [x] Protected, with a lock and no End task: Windows' core processes (System, csrss, wininit,
  winlogon, services, lsass, smss, dwm, svchost, explorer and others) and PadDock itself.
- [x] Programs running as administrator say "needs admin" instead of failing silently.
- [x] Styled for all themes.

## 4. On/off shortcut tiles

**Decision (UX pass):** not a widget. **On/off** is a shortcut type, so a toggle is a tile like
any other shortcut and can go on any page. The default Macros page has a Microphone tile.

- [x] Tiles that know their state ("Microphone · Live", "Teams mute · Muted") and are lit while
  on, in every theme. Live states refresh every second while shown.
- [x] Two kinds of state:
  - **Live from Windows:** microphone mute (Windows-wide, works in Teams, Discord, Zoom and
    everything else), speaker mute, Caps Lock, Num Lock. Always correct, even when changed on the PC.
  - **Remembered:** anything else (an app's own mute shortcut, a script). PadDock stores the
    last state on the PC and every device shows the same.
- [x] Each remembered toggle has an **on** action and an **off** action ("same as on" allowed):
  keyboard shortcut, text, command, link or program. Optional words for each state ("Muted" / "Unmuted").
- [x] Press and hold a remembered tile to correct its state without running anything (for when
  it drifted, e.g. Teams was unmuted with the mouse).
- [x] Created in the console's shortcut editor (**On/off** type), with a Test button like the others.

## 5. Touchpad gestures and keyboard drawer

Gestures on the touchpad (matching Windows' own touchpad)

| Gesture | Does |
|---|---|
| 3 fingers up | Task View (Win+Tab) |
| 3 fingers down | Show desktop (Win+D) |
| 3 fingers left / right | Previous / next app (Alt+Tab) |
| 4 fingers left / right | Switch virtual desktop (Ctrl+Win+← / →) |
| Pinch | Zoom (Ctrl + scroll) |

- [ ] The device sends only the gesture's name; the PC decides which keys to press, so today's
  limits on key combinations are not loosened.

Keyboard drawer (was: keypad widget)
- [x] **Decision (UX pass):** not a widget. The keyboard button on the Touchpad opens a drawer
  at the top of the screen (so it never covers the mouse buttons or the iPad keyboard).
- [x] Tabs: **Type** (the device keyboard, as before), **Numpad** (real numpad keys, so it works
  in Excel and games), **F-keys** (F1–F24) and **Navigation** (arrows, Home/End, Page Up/Down,
  Insert/Delete, Print Screen, Esc, Tab). The last tab is remembered.
- [x] Sticky Ctrl, Shift and Alt: tap once for the next key only, tap twice to lock.
- [x] The PC only accepts known keys from the drawer; a letter or digit is only accepted with a
  modifier (typing goes through the normal text path).
- [x] Styled for all themes.

## 6. Screen peek (deferred)

Not being built now. When it is: off by default and turned on in the console; a small live
view of the PC screen at 2–4 frames a second, paused when off screen; pick a monitor; tap for
full screen with pinch to zoom; an indicator on the PC while anyone is watching.

## 7. UX pass

From the UX audit (all points except "launcher tiles vs pinned apps", left as it is).

Audio
- [x] **Now playing & volume** is one widget: media controls plus a master volume row (mute,
  slider, mixer button). On short cards the slider hides and the mixer button stays.
- [x] The mixer is a sheet: master volume and mute, then a slider per app. **Volume…** in a
  taskbar icon's hold menu opens it with that app highlighted.
- [x] The separate Volume widget is gone.

Widgets
- [x] **Notes & clipboard** is one widget with two tabs, and a button between them: **Copy to
  PC** (the note goes on the PC clipboard) or **Save as note** (the PC clipboard is added to
  your notes). The tab is remembered per widget.
- [x] The System monitor's CPU and Memory open the top processes (see 3).
- [x] The widget picker is grouped: Audio & media, This PC, Info, Input, then shortcuts (the
  console's page editor uses the same groups).

Layout and bar
- [x] Old layouts keep working: a Volume widget is dropped where Now playing is on the same page
  and becomes Now playing elsewhere; Notes and Clipboard become one Notes & clipboard widget
  per page (the bigger one, opening on its tab). `config.json` is updated once and the old file
  kept as `config.before-merge.json`.
- [x] New default pages: Home, Launcher, Macros (with the Microphone toggle; no Mac toggle),
  Desk (Notes & clipboard and Power), Touchpad. The Media page is gone (Now playing is on Home).
- [x] Bottom bar: Full screen, Edit layout and Settings are in one **⋯** menu. On narrow screens
  the page tabs shrink to initials, with the current page spelled out.
- [x] Edit mode shows a clear **Done** button in the bar.

Per device
- [x] Theme and accent colour are chosen per device, in the dock's Settings and in the console's
  Devices list. A device without its own accent uses the PC-wide one.
- [x] Settings shows only what this device controls; PC-wide things (weather city and units)
  are a read-only line pointing to the console.

Discoverability
- [x] Press and hold (or right-click) any tile for its options (size, move to page, remove),
  without entering edit mode.
- [x] A one-time hint on the taskbar: "Hold an icon for more, swipe to snap".

## 8. First-time setup

One guided path across the three places a new user sees: the PC console, the device's
setup page, and the dock's first screens.

On the PC
- [x] With no device paired, the console's Overview opens on **Set up your first device**: a
  big QR code, the pairing code, and three steps that tick off live as the device opens the
  setup page and trusts the certificate. After the first pairing it says the device is ready
  and links to Shortcuts, Pages and Devices (dismissable).
- [x] The tray's **Show pairing code** page matches, with the QR code for new devices.

On the device: setup page (plain HTTP, port 8766)
- [x] One step at a time with a progress row (Trust, Home Screen, Pair), and only the steps
  for this kind of device (iPad / iPhone, Android or computer, switchable).
- [x] The certificate step names each tap, including iOS's **Profile Downloaded** shortcut;
  it warns when an iPhone or iPad isn't using Safari. It checks every few seconds and moves
  on by itself once the certificate is trusted (or skips straight there if it already is).
- [x] "Stuck?" and "Replacing an older certificate?" help, folded away.
- [x] If the `.local` name doesn't work on the network, the Open button uses the IP address.
- [x] Opened on the PC itself, it says it's meant for the tablet, with the QR code, and
  previews the iPad steps.

On the device: the dock's first screens
- [x] In a phone or tablet browser (not yet on the Home Screen): **Add PadDock to your Home
  Screen**, with the exact steps for iPad, iPhone or Android (and Chrome's own **Install**
  button when it offers one). "Use it in the browser instead" is still possible.
- [x] **Pair with {PC name}**: six code boxes (typing, pasting and iOS code autofill all
  work), pairs as soon as the sixth digit is in, and help for finding the code.
- [x] The device is named after itself ("iPad", "Android phone"); if a second iPad pairs,
  it becomes "iPad 2" without asking.
- [x] **You're all set**: the basics (swipe, press and hold, the ⋯ menu, the PC console), then Start.
- [x] Re-pairing skips the Home Screen step and the welcome.

## 9. Pairing window (security audit: high)

Before, anyone on the Wi-Fi could try codes at any time (only slowed down per address).

- [x] A code only works while pairing is open. **Pair a device** (console Overview or Devices)
  and **Show pairing code** (tray / menu bar) open it for 2 minutes with a fresh code;
  **2 more minutes** keeps the same code; **Close** shuts it. A successful pairing closes it
  (one device per opening).
- [x] First run: with no device paired, pairing is open for 10 minutes after start-up, and the
  console's welcome card keeps it open while it's on screen (setting up a device takes a few
  minutes).
- [x] While closed, the code isn't shown in the console or on the tray page, and a device gets
  "Pairing isn't open on the PC. Press Pair a device…" (the code isn't even compared).
- [x] Overall lockout: 15 wrong codes from all addresses together within 10 minutes lock
  pairing for everyone for 5 minutes and close it; pressing **Pair a device** on the PC unlocks
  it with a new code (the welcome card can't). The per-address limit stays (5 a minute), and
  the code changes after 10 wrong guesses.
- [x] Another website can't open pairing through the tray page (cross-site requests are ignored).
- [x] The console counts down ("Works for 1:42 more") and updates when a device pairs or
  pairing closes.

---

## For every feature

- Windows only; hidden on PCs that can't run it.
- Styled for all four themes: Classic, Night Shift, Phosphor, Windows 11 (and their light variants).
- Unit tests for the decision logic; checks in the full server test (`tools/smoke_test.py`);
  CI runs the Windows-only tests on Windows and skips them on a Mac.
- Tried on a throwaway test server, never sending Close, End task or power actions to real windows.
- Rebuilt installer and portable exe; README updated.
- Committed only when asked.

## Also listed (not scheduled)

From the security audit, still open:
- **Certificate fingerprint:** shown on the setup page so you can check the iPad installed the right one.
- **Browser safety headers:** content security policy, frame protection, `nosniff`, referrer policy.
- **Cleanup on the PC:** delete the old `E:\CODE\ipad-dock\data` folder, and the leftover
  firewall rules for old exe paths and `python.exe`.

Other ideas from the list: mic mute with a camera-in-use light, OBS control, hardware sensors
(CPU temperature, fans), display brightness and Night light, Windows notifications on the dock,
focus timer with Do Not Disturb, next meeting from a calendar link, Home Assistant buttons,
several PCs from one dock, a theme editor in the console, and releasing (merge into `main`,
GitHub Release with the installer and Mac DMG, update check, README screenshots).
