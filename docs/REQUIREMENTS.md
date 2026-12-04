# PadDock: Windows feature requirements

The features agreed for the next round of PadDock, with the decisions made along the way.
**Scope: Windows only for now.** On a Mac these features stay hidden (the server tells the
dock which features the PC supports), and the Mac version keeps working as it does today.

Clickable mock-ups of these features (sample data, nothing connects to a PC):
[PadDock feature mockups](https://claude.ai/artifact/ScR31RQEYt6gtKLrqqbAqv). The window
switcher has since moved into the bottom bar (see 1).

| # | Feature | Status |
|---|---------|--------|
| 0 | Shared groundwork | Built, not committed |
| 1 | Window switcher in the bottom bar | Built, not committed; on test at port 9765 |
| 1a–c | Pinned apps, swipe on an icon, sound badges | Built, not committed |
| 2 | Pages that follow the active app | To do (next) |
| 3 | Top processes widget | To do |
| 4 | On/off shortcuts widget | To do |
| 5 | Touchpad gestures and keypad widget | To do |
| 6 | Screen peek | Deferred |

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

## 3. Top processes widget

- [ ] An addable widget listing the top 8 apps by CPU or by memory, with a CPU / Memory switch.
- [ ] Grouped by app like Task Manager (all of Chrome's processes are one row, with a count).
- [ ] Each row: icon, name, CPU %, memory, and a bar for the sorted value.
- [ ] Refreshes every 2 seconds while visible; stops entirely when not.
- [ ] Tap a row for **End task**, behind a confirmation: the app is asked to close first and
  ended only if it is still running a few seconds later.
- [ ] Protected, with no End task: Windows' core processes (System, csrss, wininit, winlogon,
  services, lsass, smss, dwm) and PadDock itself.
- [ ] Programs running as administrator show "needs admin" instead of failing silently.
- [ ] Styled for all themes.

## 4. On/off shortcuts widget

**Decision:** an addable widget, offered for the **Macros** page only.

- [ ] Tiles that know their state ("Mute · ON") and are lit while on, in every theme.
- [ ] Two kinds of state:
  - **Live from Windows:** microphone mute (Windows-wide, works in Teams, Discord, Zoom and
    everything else), speaker mute, Caps Lock, Num Lock. Always correct, even when changed on the PC.
  - **Remembered:** anything else (an app's own mute shortcut, a script). PadDock stores the
    last state on the PC and every device shows the same.
- [ ] Each toggle has an **on** action and an **off** action ("same as on" allowed), using any
  existing kind: keys, text, macro steps, program, link, command.
- [ ] Press and hold a remembered tile to correct its state without running anything (for when
  it drifted, e.g. Teams was unmuted with the mouse).
- [ ] Created in the console's shortcut editor ("Toggle" type). Devices may only create toggles
  made of keys and text, matching today's rules.

## 5. Touchpad gestures and keypad widget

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

Keypad widget
- [ ] An addable widget with three layouts: **Number pad** (real numpad keys, so it works in
  Excel and games), **F1–F24**, and **Navigation** (arrows, Home/End, Page Up/Down,
  Insert/Delete, Print Screen, Scroll Lock, Pause).
- [ ] Sticky Shift, Ctrl and Alt: tap once for the next key only, tap twice to lock.
- [ ] Styled for all themes.

## 6. Screen peek (deferred)

Not being built now. When it is: off by default and turned on in the console; a small live
view of the PC screen at 2–4 frames a second, paused when off screen; pick a monitor; tap for
full screen with pinch to zoom; an indicator on the PC while anyone is watching.

---

## For every feature

- Windows only; hidden on PCs that can't run it.
- Styled for all four themes: Classic, Night Shift, Phosphor, Windows 11.
- Unit tests for the decision logic; checks in the full server test (`tools/smoke_test.py`);
  CI runs the Windows-only tests on Windows and skips them on a Mac.
- Tried on a throwaway test server, never sending Close, End task or power actions to real windows.
- Rebuilt installer and portable exe; README updated.
- Committed only when asked.

## Also listed (not scheduled)

From the security audit, still open:
- **Pairing window (high):** only accept a pairing code for about 2 minutes after pressing
  "Pair" on the PC, with an overall lockout as well as the per-address one.
- **Certificate fingerprint:** shown on the setup page so you can check the iPad installed the right one.
- **Browser safety headers:** content security policy, frame protection, `nosniff`, referrer policy.
- **Cleanup on the PC:** delete the old `E:\CODE\ipad-dock\data` folder, and the leftover
  firewall rules for old exe paths and `python.exe`.

Other ideas from the list: mic mute with a camera-in-use light, OBS control, hardware sensors
(CPU temperature, fans), display brightness and Night light, Windows notifications on the dock,
focus timer with Do Not Disturb, next meeting from a calendar link, Home Assistant buttons,
several PCs from one dock, a theme editor in the console, and releasing (merge into `main`,
GitHub Release with the installer and Mac DMG, update check, README screenshots).
