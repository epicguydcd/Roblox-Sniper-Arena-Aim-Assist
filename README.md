# Roblox Sniper Arena Aim Assist

A colour-based aim assist for the Roblox game **Sniper Arena**, built around that game's neon-green enemy outline feature. It detects enemies via screen capture and moves the mouse toward the closest target. All settings are adjustable in real time through a GUI — no code editing required. It should also work on other Roblox games that can highlight enemies in the same neon-green color (see [Roblox / In-Game Setup](#roblox-in-game-setup-required-before-running)), but Sniper Arena is what it's built and tested against.

# 🚀 100% Undetectable External Aim Assist

## Why It Is Undetectable: The Technical Proof

*   **Zero In-Memory Footprint**
    Traditional cheats inject `.dll` files or manipulate game memory addresses, which instantly triggers client-side signature bans. This tool operates 100% externally in user-space, reading only the pixels rendered to your monitor.
*   **Legitimate Process Camouflage**
    The program runs through standard, commercial-grade Python and OpenCV environments. Because these exact libraries are used globally by software engineers for legitimate work, anti-cheat engines cannot flag or ban the processes without risking false positives on business and development software.
*   **No Windows Hooking**
    The software reads the screen using standard DirectX desktop duplication APIs (`bettercam`), rather than hooking into the game’s rendering pipeline, leaving no digital trail for anti-tamper scans to follow.
*   **Relative Vector Nudging**
    Instead of forcing raw, geometric coordinates or teleporting your mouse to a target, the engine uses relative Windows API `SendInput` commands. It calculates the directional offset (vector) between your crosshair and the target, adding a minor adjustment to your physical mouse stream. This blends your hand movement with the script to generate organic, human-looking telemetry curves.
*   **The 10px Humanized Buffer**
    The script strictly cuts off all automation the exact moment your crosshair enters a 10-pixel bubble around the target. This ensures the final micro-adjustments and the actual shot placement are executed entirely by your own hand, preventing the pixel-perfect locking patterns flagged by machine-learning analytics.


> **For educational and private use only. Use at your own risk. Violates Roblox Terms of Service.**

---

## What it does

In plain terms: it can **track enemies** (move your mouse onto them automatically), **auto-shoot** when your crosshair is on target, or both at once — a full **aimbot** mode that tracks and fires by itself while you hold a key. You can also run it passively as a **trigger-bot** (only fires when you're already on target, no tracking) or aim-assist-only (tracks but never fires, so you stay in control of the trigger). Every mode is bound to your choice of keyboard key or mouse button, and all of it is tunable live — see [Features](#features) below for the full list.

---

## Features

- Detects neon-green targets via HSV colour masking
- Target locking — sticks to one enemy until it disappears
- Target scoring — prefers enemies that are both close to your crosshair and large
- Velocity-based prediction — leads moving targets instead of trailing behind them
- Two aim keys: one that tracks + auto-clicks, one that tracks only
- RMB lock-on — hold right-click to track the nearest target, with an optional RMB auto-shoot toggle
- Auto-shoot on target (no tracking) — never moves the mouse, just clicks instantly if your own crosshair is already on an enemy
- Multi-monitor support — automatically detects which monitor Roblox is on and captures from the correct display
- Click cooldown to match any weapon fire rate
- Live settings GUI with descriptions — change everything without restarting
- Optional live preview window showing detections and crosshair position
- Captures only a 480×480 region around the game window center for better performance

---

## Requirements

- Windows 10 or 11
- Python 3.9 or newer
- Roblox can be in any mode when you launch the script — it automatically forces the window to windowed mode and resizes it to 1280×720. **After that, you can switch Roblox to fullscreen and it keeps working exactly the same** — windowed mode is only needed for that initial repositioning step.
- Works with multiple monitors — the script detects which one Roblox is on and captures from that display
- Run from source (`python main.py`) — there is no standalone exe. A compiled exe was tested and works, but Windows security software can silently block its screen-capture access in a way that's invisible (no error, just total capture failure) and impossible to fix in code, so running from source is the only reliable path.

---

## Roblox / In-Game Setup (required before running)

This tool does **not** recognize Roblox player models, weapons, or anything game-specific. It only looks for one thing in the captured screen image: a **bright neon-green color**. If nothing on screen matches that color, it detects nothing — and if anything *else* on screen happens to match it, that gets treated as a target too. Set the game up correctly first:

1. **Enemies must be highlighted in neon-green.** In Sniper Arena, this is the **Enemy Outline** setting (Enable it, then set **Enemy Outline Color**). In another game it might be an ESP feature or a different highlight/outline setting — whatever it's called, **set its color to RGB `(0, 255, 0)`** — pure green. That's the one value to use if you can pick an exact RGB.

   Dark, muted, pastel, or low-saturation greens will **not** be detected. If your highlight color is fixed and you can't change it to `(0, 255, 0)`, you can instead widen/shift `lower_green` / `upper_green` near the top of `run_aimbot()` in `main.py` to match whatever color it actually is.

2. **Hide or shrink your in-game reticle/crosshair, and make sure it is not neon-green.** The script has no concept of "this is my own crosshair" — it just looks for green blobs in the frame. If your reticle is rendered in the same bright green, it will sit at the exact center of the capture region every single frame and get picked up as a constant false target, which will break targeting (the bot may lock onto your own crosshair instead of enemies, or never settle because it's already "on target"). Turn your reticle off if the game allows it, or shrink it to the smallest available size and pick any color that **isn't** green.

3. **Hide or avoid any other bright-green HUD elements** if you can — markers, icons, team indicators, status text, anything neon-green elsewhere on screen will also register as a false target. The script already filters out a couple of common UI patterns automatically (a horizontal strip across the lower-left, meant for health-bar-style UI, and very wide/flat shapes near the top of the screen, meant for banners/headers) — but anything else green-and-bright is fair game for detection, since the script can't tell HUD apart from an enemy.

4. **Turn off Camera Shake**, if the game has the option. Anything that shifts the rendered view shifts where the "purple dot" assumption (a fixed point at the center of the capture region) actually lines up with your real reticle, throwing off calibration and aim accuracy frame to frame.

### ⭐ Recommended settings (tested, known to work)

If your game has an ESP/visual-customization settings menu (a common menu style across several Roblox FPS games — separate Enemy Outline, Crosshair, and Stroke sections), **these exact values are confirmed to work well:**

| Setting | Value |
|---|---|
| **Enemy Outline** | **On** |
| **Enemy Outline Color** | **RGB `(0, 255, 0)`** — pure green, dead center of the detected range |
| **Enable Crosshair** | **On** |
| **Crosshair Style** | Dot |
| **Dot Color** | **RGB `(255, 0, 0)`** — red, nowhere near the detected green range |
| **Dot Shape** | Round |
| **Dot Size** | 3 |
| **Dot Transparency** | 0% |
| **Enable Stroke** (crosshair outline) | Off |
| **Camera Shake** | **Off** |

> **Only two of these are hard requirements: Enemy Outline Color and Dot Color (must not be green).** Everything else in that menu — Disable Shadow, Disable Wear Modifier, Display Corpse, Dynamic Skin, Damage Numbers, Muzzle Flash, Damage Screen Effect, Heavy Hit Feedback, Melee Trail, Drop Coins, ADS Scope Overlay — is general performance/visual preference and doesn't affect the bot either way. Dot size, dot shape, and any non-green dot color are also fine to change freely.

**This table is a starting point, not a fixed configuration.** Every setting in the app's own GUI — keybinds (Aim Key, Track Key), Smoothing, Lock Drift, Aim Threshold, Prediction, Click Cooldown, all of it — is yours to tune to taste. The only two rules that genuinely can't be broken are: *enemy outline = bright saturated green*, and *your own crosshair ≠ that same green*. See [Settings Reference](#settings-reference) below for what every GUI setting does.

---

## Installation (from source)

**1. Clone the repository**

```bash
git clone https://github.com/epicguydcd/Roblox-Sniper-Arena-Aim-Assist.git
cd Roblox-Sniper-Arena-Aim-Assist
```

**2. (Not necessary) Create a virtual environment**

```bash
python -m venv venv
venv\Scripts\activate
```

**3. Install dependencies**

```bash
pip install -r requirements.txt
```

---

## Usage

1. Set up the game per [Roblox / In-Game Setup](#roblox-in-game-setup-required-before-running) above — enemies highlighted in neon-green, your own reticle hidden/shrunk and not green.
2. Open Roblox and join a game.
3. Run the script:

```bash
python main.py
```

4. The script will automatically find and reposition the Roblox window.
5. A **Settings** GUI will open. The status bar at the top shows whether the aimbot is running.
6. Hold the **Aim Key** (default: `V`) to track and auto-click, or the **Track Key** (default: `X`) to track without clicking.
7. Close the Settings window to exit.

---

## Settings Reference

**Every value below is freely adjustable in the GUI at any time, including while it's running** — defaults are just a sensible starting point, not requirements. Hover over any slider to see a description. Below is a full reference.

| Setting | Default | Description |
|---|---|---|
| **Smoothing** | 0.2 | Mouse tracking speed. Lower = faster snap. Higher = slower, smoother approach. Values below 1.0 amplify movement; above 1.0 dampen it. |
| **Aim Height** | 0.35 | Vertical aim point on the enemy box. `0.0` = top (head), `0.5` = center, `1.0` = bottom (feet). |
| **Aim X Offset** | -0.30 | Horizontal aim point inside the box as a fraction of box width. `-0.5` centers horizontally. |
| **Aim Threshold (px)** | 10 | How close the crosshair must be to the target before an auto-click fires. Smaller = more precise. |
| **Click Cooldown (s)** | 1.0 | Minimum seconds between clicks. Match to your weapon's fire rate. |
| **Area Weight** | 0.5 | How much larger enemies are preferred over closer ones. `0` = closest only. Higher values prioritize bigger targets. |
| **Crosshair X Offset** | 0 | Calibration only. Shifts the purple dot left/right to align with your actual in-game reticle. |
| **Crosshair Y Offset** | 0 | Calibration only. Shifts the purple dot up/down to align with your actual in-game reticle. |
| **Lock Drift (px)** | 80 | Max pixels a locked target can move between frames before the lock breaks and re-acquires. |
| **Prediction** | 1.0 | Velocity-based lead — how far ahead of a moving target to aim. `0` = off. Increase if the crosshair trails behind moving targets. |
| **Aim Key** | `v` | Hold to track and auto-click when the crosshair is within Aim Threshold of the target. |
| **Track Key** | `x` | Hold to track and move toward the target without clicking. |
| **Show Preview** | On | Toggles the live capture preview window. Hiding it does not affect tracking performance. |
| **RMB — lock onto target** | On | Hold right-click to automatically lock onto and track the nearest target, same as the Track Key but bound to RMB. |
| **RMB — auto-shoot when on target** | Off | When RMB lock is active, also auto-clicks once the crosshair is within Aim Threshold. Requires RMB lock to be enabled. |
| **Auto-shoot on target (no tracking)** | Off | Never moves the mouse — clicks instantly if your own crosshair happens to already be within Aim Threshold of a detected enemy. No key needed. |

---

## How It Works

```
Screen captured (480×480 around game window center)
        ↓
HSV colour mask isolates neon-green pixels
        ↓
Contours found → filtered by area and position
        ↓
Each candidate scored: score = distance_to_crosshair − (area_weight × √area)
        ↓
Lowest score = best target → locked until it drifts away or key released
        ↓
Mouse moves by (target_aim_point − purple_crosshair_dot) / smoothing
        ↓
When gap ≤ Aim Threshold and Aim Key held → left click (respects cooldown)
```

The **purple dot** in the preview marks the assumed crosshair position (center of capture region). The **red box** is the detected enemy. The **small red dot** inside the box is the calculated aim point.

---

## Calibration

If shots are consistently landing in the wrong place:

1. Enable the preview window.
2. Check that the **purple dot** sits on your actual in-game reticle. If not, adjust **Crosshair X/Y Offset** until they align.
3. Adjust **Aim Height** and **Aim X Offset** to move the red dot to where you want shots to land on the enemy.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| Status shows "Window not found" | Make sure Roblox is open before running the script |
| No targets detected | The game's neon-green outlines may not be enabled, or the highlight color doesn't fall in the detected range — see [Roblox / In-Game Setup](#roblox-in-game-setup-required-before-running). As a last resort, adjust `lower_green` / `upper_green` in `main.py` to match your actual highlight color. |
| Bot aims at/clicks on your own crosshair, or won't settle | Your reticle is likely neon-green and getting detected as a target — hide it, shrink it, or change its color. See [Roblox / In-Game Setup](#roblox-in-game-setup-required-before-running). |
| Bot randomly targets HUD/UI instead of enemies | Some other green UI element is in view — hide it if possible, or it falls outside the two automatic UI filters in `main.py` (health-bar strip, top banner shapes) and needs its own filter. |
| Status shows "Camera error: No working screen-capture device found" | On laptops with both an integrated and a discrete GPU, Windows can route `python.exe` to a GPU that doesn't actually drive the display, which breaks screen capture entirely. Fix it manually: <br>1. Open **Settings → System → Display → Graphics**.<br>2. If **Python** isn't already listed, click **Browse** and add it (path from `where python`, e.g. `C:\Users\<you>\AppData\Local\Programs\Python\Python313\python.exe`).<br>3. Click the **Python** entry → **Options**.<br>4. Set it to **Power saving** (usually the integrated GPU). Save.<br>5. Restart `main.py` (the new setting only takes effect on next launch).<br>6. If the error persists, repeat with **High performance** instead — the mapping isn't identical on every system. |
| Purple dot is off-center | Adjust **Crosshair X/Y Offset** in the GUI |
| Aim overshoots | Increase **Smoothing** |
| Aim undershoots / misses far enemies | Decrease **Smoothing** or reduce **Aim Threshold** |
| Clicks too fast / too slow | Adjust **Click Cooldown** |

---

## Dependencies

| Package | Purpose |
|---|---|
| `bettercam` | Fast screen capture via DirectX |
| `opencv-python` | Image processing and colour masking |
| `keyboard` | Detecting held keys |
| `numpy` | Array maths for contour processing |
| `pygetwindow` | Finding and repositioning the Roblox window |
| `pywin32` | Multi-monitor detection (`win32api.EnumDisplayMonitors`) |

---

## License

MIT — see [LICENSE](LICENSE) for details.
