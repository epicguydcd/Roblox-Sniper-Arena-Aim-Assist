import time
import ctypes
import threading
import tkinter as tk
from tkinter import ttk
import bettercam
import cv2
import keyboard
import numpy as np
import pygetwindow as gw
import win32api

MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP   = 0x0004

def left_click(delay=0.01):
    ctypes.windll.user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
    time.sleep(delay)
    ctypes.windll.user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)

SendInput = ctypes.windll.user32.SendInput
PUL = ctypes.POINTER(ctypes.c_ulong)

class MouseInput(ctypes.Structure):
    _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long), ("mouseData", ctypes.c_ulong),
                ("dwFlags", ctypes.c_ulong), ("time", ctypes.c_ulong), ("dwExtraInfo", PUL)]

class Input_I(ctypes.Union):
    _fields_ = [("mi", MouseInput)]

class Input(ctypes.Structure):
    _fields_ = [("type", ctypes.c_ulong), ("ii", Input_I)]

def move_mouse_relative(x, y):
    extra = ctypes.c_ulong(0)
    ii_ = Input_I()
    exact_pointer = ctypes.cast(ctypes.byref(extra), PUL)
    ii_.mi = MouseInput(x, y, 0, 0x0001, 0, exact_pointer)
    input_structure = Input(ctypes.c_ulong(0), ii_)
    SendInput(1, ctypes.byref(input_structure), ctypes.sizeof(input_structure))


# ── Shared settings ────────────────────────────────────────────────────────────

class Settings:
    def __init__(self):
        self.AIM_KEY            = 'v'
        self.TRACK_KEY          = 'x'
        self.SMOOTHING          = 0.2
        self.REGION_SIZE        = 480
        self.CROSSHAIR_X_OFFSET = 0
        self.CROSSHAIR_Y_OFFSET = 0
        self.TARGET_AREA_WEIGHT = 0.5
        self.AIM_THRESHOLD      = 10
        self.LOCK_MAX_DRIFT     = 80
        self.AIM_HEIGHT         = 0.35
        self.AIM_X_OFFSET       = -0.30
        self.PREDICTION         = 1.0
        self.CLICK_COOLDOWN     = 1.0
        self.RMB_LOCK           = True
        self.RMB_AUTO_SHOOT     = False
        self.AUTOSHOOT_NO_TRACK = False
        self.SHOW_PREVIEW       = True
        # Status updated by aimbot thread, read by GUI poll
        self.status             = "Starting..."
        self.status_color       = "orange"

cfg = Settings()


# ── GUI ────────────────────────────────────────────────────────────────────────

SLIDER_DEFS = [
    ("Smoothing",           "SMOOTHING",           0.1,  5.0,  0.1,
     "Mouse tracking speed. Lower = faster snap onto target. Higher = slower, smoother "
     "approach. Below 1.0 amplifies movement; above 1.0 dampens it. Default: 0.2"),

    ("Aim Height",          "AIM_HEIGHT",          0.0,  1.0,  0.05,
     "Vertical aim point inside the enemy bounding box. 0.0 = top (head), 0.5 = center, "
     "1.0 = bottom (feet). Default: 0.35 (upper chest / head area)"),

    ("Aim X Offset",        "AIM_X_OFFSET",       -1.0,  1.0,  0.05,
     "Horizontal aim point inside the enemy box, as a fraction of box width. "
     "-0.5 centers horizontally. Adjust if shots consistently land left or right. Default: -0.30"),

    ("Aim Threshold (px)",  "AIM_THRESHOLD",       1,    80,   1,
     "How close (in pixels) the crosshair must be to the target aim point before "
     "an auto-click fires. Smaller = must be more precisely on target. Default: 10"),

    ("Click Cooldown (s)",  "CLICK_COOLDOWN",      0.0,  5.0,  0.1,
     "Minimum time in seconds between consecutive clicks. Increase for slower "
     "semi-auto weapons, decrease for fast-fire. Default: 1.0"),

    ("Area Weight",         "TARGET_AREA_WEIGHT",  0.0,  3.0,  0.1,
     "How much larger enemies are preferred over closer ones when picking a target. "
     "0 = pure distance (closest wins). Higher = big nearby enemies beat small close ones. Default: 0.5"),

    ("Crosshair X Offset",  "CROSSHAIR_X_OFFSET", -100, 100,   1,
     "Calibration only. Shifts the purple dot (assumed reticle position) left or right. "
     "Adjust until the purple dot sits exactly on your in-game crosshair. Default: 0"),

    ("Crosshair Y Offset",  "CROSSHAIR_Y_OFFSET", -100, 100,   1,
     "Calibration only. Shifts the purple dot up or down. "
     "Adjust until the purple dot sits exactly on your in-game crosshair. Default: 0"),

    ("Lock Drift (px)",     "LOCK_MAX_DRIFT",      10,  200,   5,
     "Maximum pixels a locked target can move between frames before the lock breaks "
     "and a new target is acquired. Higher = stickier lock. Default: 80"),

    ("Prediction",          "PREDICTION",          0.0,  5.0,  0.1,
     "Velocity prediction — how many frames ahead to lead the aim point. "
     "0 = off. 1.0 compensates for roughly one frame of lag. Increase if the crosshair "
     "consistently trails behind a moving target. Default: 1.0"),
]

KEY_DEFS = [
    ("Aim Key  (track + click)", "AIM_KEY",
     "Hold this key to track the nearest/largest enemy and auto-click when the "
     "crosshair is within Aim Threshold of the target. Default: v"),

    ("Track Key  (no click)",    "TRACK_KEY",
     "Hold this key to track and move toward the target without ever clicking. "
     "Useful for soft-aim or testing. Default: x"),
]


def launch_gui():
    root = tk.Tk()
    root.title("Aimbot Settings")
    root.resizable(False, False)

    # ── Status bar ──
    status_frame = tk.Frame(root, bd=1, relief=tk.SUNKEN)
    status_frame.grid(row=0, column=0, columnspan=3, sticky='ew', padx=0, pady=0)
    status_label = tk.Label(status_frame, text="Starting...", anchor='w',
                            font=('TkDefaultFont', 9, 'bold'), padx=8, pady=4)
    status_label.pack(fill=tk.X)

    ttk.Separator(root, orient='horizontal').grid(
        row=1, column=0, columnspan=3, sticky='ew', pady=2)

    # ── Hint bar (updated on hover) ──
    hint_var = tk.StringVar(value="Hover over a setting to see its description.")
    hint_label = tk.Label(root, textvariable=hint_var, anchor='w', justify='left',
                          wraplength=420, fg='#555555', font=('TkDefaultFont', 8),
                          padx=8, pady=4, height=3)

    def show_hint(desc):
        hint_var.set(desc)

    def clear_hint():
        hint_var.set("Hover over a setting to see its description.")

    # ── Slider rows ──
    def add_slider(label, attr, from_, to, res, gui_row, desc):
        lbl = tk.Label(root, text=label, width=22, anchor='w')
        lbl.grid(row=gui_row, column=0, padx=8, pady=3)
        var = tk.DoubleVar(value=getattr(cfg, attr))
        def on_change(val):
            setattr(cfg, attr, round(float(val) / res) * res)
        scale = tk.Scale(root, variable=var, from_=from_, to=to, resolution=res,
                         orient=tk.HORIZONTAL, length=230, command=on_change, showvalue=True)
        scale.grid(row=gui_row, column=1, padx=8, pady=3)
        for widget in (lbl, scale):
            widget.bind('<Enter>', lambda _, d=desc: show_hint(d))
            widget.bind('<Leave>', lambda _: clear_hint())

    # ── Key entry rows ──
    def add_key(label, attr, gui_row, desc):
        lbl = tk.Label(root, text=label, width=22, anchor='w')
        lbl.grid(row=gui_row, column=0, padx=8, pady=3)
        var = tk.StringVar(value=getattr(cfg, attr))
        entry = tk.Entry(root, textvariable=var, width=4)
        entry.grid(row=gui_row, column=1, sticky='w', padx=8, pady=3)
        def on_change(*_):
            v = var.get()
            if v:
                setattr(cfg, attr, v[-1].lower())
        var.trace_add('write', on_change)
        for widget in (lbl, entry):
            widget.bind('<Enter>', lambda _, d=desc: show_hint(d))
            widget.bind('<Leave>', lambda _: clear_hint())

    r = 2
    for (label, attr, from_, to, res, desc) in SLIDER_DEFS:
        add_slider(label, attr, from_, to, res, r, desc)
        r += 1

    ttk.Separator(root, orient='horizontal').grid(
        row=r, column=0, columnspan=3, sticky='ew', pady=4)
    r += 1

    for (label, attr, desc) in KEY_DEFS:
        add_key(label, attr, r, desc)
        r += 1

    preview_var = tk.BooleanVar(value=cfg.SHOW_PREVIEW)
    chk = tk.Checkbutton(root, text="Show preview window",
                         variable=preview_var,
                         command=lambda: setattr(cfg, 'SHOW_PREVIEW', preview_var.get()))
    chk.grid(row=r, column=0, columnspan=2, sticky='w', padx=8, pady=4)
    chk.bind('<Enter>', lambda _: show_hint(
        "Show or hide the live capture preview window. "
        "Hiding it has no effect on tracking performance."))
    chk.bind('<Leave>', lambda _: clear_hint())
    r += 1

    rmb_lock_var = tk.BooleanVar(value=cfg.RMB_LOCK)
    chk_rmb = tk.Checkbutton(root, text="RMB — lock onto target",
                              variable=rmb_lock_var,
                              command=lambda: setattr(cfg, 'RMB_LOCK', rmb_lock_var.get()))
    chk_rmb.grid(row=r, column=0, columnspan=2, sticky='w', padx=8, pady=2)
    chk_rmb.bind('<Enter>', lambda _: show_hint(
        "Hold Right Mouse Button to automatically lock onto and track the nearest target. "
        "Works the same as the Track Key but bound to RMB."))
    chk_rmb.bind('<Leave>', lambda _: clear_hint())
    r += 1

    rmb_shoot_var = tk.BooleanVar(value=cfg.RMB_AUTO_SHOOT)
    chk_shoot = tk.Checkbutton(root, text="RMB — auto-shoot when on target",
                                variable=rmb_shoot_var,
                                command=lambda: setattr(cfg, 'RMB_AUTO_SHOOT', rmb_shoot_var.get()))
    chk_shoot.grid(row=r, column=0, columnspan=2, sticky='w', padx=8, pady=2)
    chk_shoot.bind('<Enter>', lambda _: show_hint(
        "When RMB lock is active, also automatically left-click when the crosshair is "
        "within Aim Threshold of the target. Requires 'RMB lock onto target' to be enabled."))
    chk_shoot.bind('<Leave>', lambda _: clear_hint())
    r += 1

    autoshoot_var = tk.BooleanVar(value=cfg.AUTOSHOOT_NO_TRACK)
    chk_autoshoot = tk.Checkbutton(root, text="Auto-shoot on target (no tracking)",
                                    variable=autoshoot_var,
                                    command=lambda: setattr(cfg, 'AUTOSHOOT_NO_TRACK', autoshoot_var.get()))
    chk_autoshoot.grid(row=r, column=0, columnspan=2, sticky='w', padx=8, pady=2)
    chk_autoshoot.bind('<Enter>', lambda _: show_hint(
        "Off by default. Never moves the mouse — if your own crosshair happens to land "
        "within Aim Threshold of any detected enemy, clicks instantly. No key needed."))
    chk_autoshoot.bind('<Leave>', lambda _: clear_hint())
    r += 1

    ttk.Separator(root, orient='horizontal').grid(
        row=r, column=0, columnspan=3, sticky='ew', pady=2)
    r += 1

    hint_label.grid(row=r, column=0, columnspan=3, sticky='ew')

    # ── Poll aimbot status every 400 ms ──
    STATUS_COLORS = {"green": "#1a7a1a", "red": "#a00000", "orange": "#b86000"}
    def poll_status():
        text  = cfg.status
        color = STATUS_COLORS.get(cfg.status_color, "#333333")
        status_label.config(text=f"  {text}", fg=color)
        root.after(400, poll_status)

    root.after(400, poll_status)
    root.mainloop()


# ── Aimbot loop ────────────────────────────────────────────────────────────────

def _create_camera(target_w, target_h, preferred_device_idx, preferred_output_idx):
    """Find a GPU adapter/output that can actually capture the target monitor.

    On hybrid-graphics systems (laptops with an integrated + discrete GPU),
    Windows/the GPU driver can assign this process to a GPU that doesn't
    physically drive the display, which makes DXGI desktop duplication fail
    with DXGI_ERROR_UNSUPPORTED even though device_idx=0 looks valid. Sweeping
    every adapter/output and keeping whichever one actually works avoids
    relying on a single hardcoded GPU index.
    """
    try:
        return bettercam.create(device_idx=preferred_device_idx,
                                 output_idx=preferred_output_idx, output_color="BGRA")
    except Exception:
        pass

    tried = {(preferred_device_idx, preferred_output_idx)}
    fallback = None
    for d in range(4):
        for o in range(4):
            if (d, o) in tried:
                continue
            tried.add((d, o))
            try:
                cam = bettercam.create(device_idx=d, output_idx=o, output_color="BGRA")
            except Exception:
                continue
            if cam.width == target_w and cam.height == target_h:
                if fallback is not None:
                    fallback.release()
                return cam
            if fallback is None:
                fallback = cam
            else:
                cam.release()

    if fallback is not None:
        return fallback
    raise RuntimeError("No working screen-capture device found (tried all GPU adapters/outputs)")


def _find_roblox_window():
    """Locate the actual Roblox game client window.

    getWindowsWithTitle does a substring match, so on this project it also
    matches the editor / File Explorer windows that contain "Roblox" in their
    title (the project folder is "Roblox-Sniper-Arena-Aim-Assist"). The real
    game client's title is exactly "Roblox", so prefer an exact match and
    explicitly skip known non-game windows.
    """
    EXCLUDE = ("visual studio code", "explorer", "- roblox-sniper",
               "main.py", ".py", "notepad", "chrome", "firefox", "edge",
               "discord", "settings")

    candidates = [w for w in gw.getAllWindows()
                  if w.title and "roblox" in w.title.lower()]

    # Drop obvious non-game windows (editors, browsers, file manager, etc.).
    candidates = [w for w in candidates
                  if not any(bad in w.title.lower() for bad in EXCLUDE)]

    # The game client titles its window exactly "Roblox".
    exact = [w for w in candidates if w.title.strip().lower() == "roblox"]
    if exact:
        candidates = exact

    # Prefer a visible, non-minimized, reasonably sized window.
    def viable(w):
        try:
            return (not w.isMinimized) and w.width > 200 and w.height > 200
        except Exception:
            return False

    visible = [w for w in candidates if viable(w)]
    if visible:
        # Largest area is almost certainly the game viewport.
        return max(visible, key=lambda w: w.width * w.height)
    return candidates[0] if candidates else None


def run_aimbot():
    cfg.status       = "Searching for Roblox..."
    cfg.status_color = "orange"

    try:
        game_window = _find_roblox_window()
        if game_window is None:
            raise RuntimeError("Roblox game window not found — make sure the Roblox client is open and in-game.")

        # Detect which monitor the window is currently on, so multi-monitor
        # setups capture from the right output instead of always the primary.
        try:
            monitor_rects = [m[2] for m in win32api.EnumDisplayMonitors()]
        except Exception:
            monitor_rects = [(0, 0, 1920, 1080)]

        win_cx_global = (game_window.left + game_window.right)  // 2
        win_cy_global = (game_window.top  + game_window.bottom) // 2

        output_idx = 0
        mon_left, mon_top, mon_right, mon_bottom = monitor_rects[0]
        for idx, (ml, mt, mr, mb) in enumerate(monitor_rects):
            if ml <= win_cx_global < mr and mt <= win_cy_global < mb:
                output_idx = idx
                mon_left, mon_top, mon_right, mon_bottom = ml, mt, mr, mb
                break

        game_window.resizeTo(1280, 720)
        game_window.moveTo(mon_left + 100, mon_top + 100)
        game_window.activate()
    except Exception as e:
        cfg.status       = f"Error: {e}"
        cfg.status_color = "red"
        return

    try:
        camera = _create_camera(mon_right - mon_left, mon_bottom - mon_top, 0, output_idx)
    except Exception as e:
        cfg.status       = f"Camera error: {e}"
        cfg.status_color = "red"
        return

    # Whichever adapter/output actually worked might not be the one we originally
    # matched to the window's monitor (see _create_camera) — re-derive the offset
    # from whichever monitor's resolution matches what we're actually capturing.
    for (ml, mt, mr, mb) in monitor_rects:
        if (mr - ml) == camera.width and (mb - mt) == camera.height:
            mon_left, mon_top = ml, mt
            break

    screen_max_width  = camera.width
    screen_max_height = camera.height

    lower_green   = np.array([45, 150, 150])
    upper_green   = np.array([75, 255, 255])
    dilate_kernel = np.ones((5, 5), np.uint8)

    PREDICTION_LOOKAHEAD_S = 0.016    # ~one frame at 60fps
    MIN_VEL_DT             = 0.008    # floor dt so noisy fast frames can't blow up velocity
    MAX_VEL_PX_S           = 2500.0   # clamp so a single bad frame can't spike the prediction
    SMOOTHING_TIME_BASE    = 0.016    # converts the Smoothing slider into a real time constant
    LOOP_TARGET_INTERVAL   = 1.0 / 120  # caps the loop at ~120Hz so it can't run unbounded-fast

    time.sleep(1.0)
    cfg.status       = "Running  |  Hold key to aim"
    cfg.status_color = "green"

    locked_center   = None
    last_click_time = 0.0
    prev_aim_x      = None
    prev_aim_y      = None
    prev_aim_t      = None
    vel_x           = 0.0
    vel_y           = 0.0
    move_rem_x      = 0.0
    move_rem_y      = 0.0

    try:
        while True:
            iter_start = time.time()

            if game_window.isMinimized:
                cfg.status       = "Paused — window minimized"
                cfg.status_color = "orange"
                time.sleep(0.5)
                continue

            cfg.status       = "Running  |  Hold key to aim"
            cfg.status_color = "green"

            smoothing     = cfg.SMOOTHING
            region_size   = int(cfg.REGION_SIZE)
            cx_off        = int(cfg.CROSSHAIR_X_OFFSET)
            cy_off        = int(cfg.CROSSHAIR_Y_OFFSET)
            area_weight   = cfg.TARGET_AREA_WEIGHT
            aim_threshold = int(cfg.AIM_THRESHOLD)
            lock_drift    = cfg.LOCK_MAX_DRIFT
            aim_height    = cfg.AIM_HEIGHT
            aim_x_off     = cfg.AIM_X_OFFSET
            click_cd      = cfg.CLICK_COOLDOWN
            aim_key       = cfg.AIM_KEY
            track_key     = cfg.TRACK_KEY

            win_left   = max(0, min(game_window.left   - mon_left,        screen_max_width  - 1))
            win_top    = max(0, min(game_window.top    - mon_top + 30,    screen_max_height - 1))
            win_right  = max(1, min(game_window.right  - mon_left,        screen_max_width))
            win_bottom = max(1, min(game_window.bottom  - mon_top,        screen_max_height))

            win_cx = (win_left + win_right)  // 2
            win_cy = (win_top  + win_bottom) // 2

            half   = region_size // 2
            left   = max(0, win_cx - half)
            top    = max(0, win_cy - half)
            right  = min(screen_max_width,  win_cx + half)
            bottom = min(screen_max_height, win_cy + half)

            if left >= right or top >= bottom:
                continue

            capture_w = right  - left
            capture_h = bottom - top
            gc_x = capture_w // 2 + cx_off
            gc_y = capture_h // 2 + cy_off
            health_bar_line = int(capture_h * 0.85)

            frame = camera.grab(region=(left, top, right, bottom))
            if frame is None:
                time.sleep(0.001)
                continue

            frame_bgr = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
            hsv       = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV)
            mask      = cv2.inRange(hsv, lower_green, upper_green)
            mask      = cv2.dilate(mask, dilate_kernel, iterations=1)

            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

            candidates = []
            for contour in contours:
                area = cv2.contourArea(contour)
                if area > 10:
                    x, y, w, h = cv2.boundingRect(contour)
                    if y + h > health_bar_line and x < (capture_w // 3):
                        continue
                    if y < capture_h * 0.15 and h > 0 and w / h > 4:
                        continue
                    tlx = x + (w // 2) + int(w * aim_x_off)
                    tly = y + int(h * aim_height)
                    cx  = x + w // 2
                    cy  = y + h // 2
                    dist  = np.sqrt((tlx - gc_x)**2 + (tly - gc_y)**2)
                    score = dist - area_weight * np.sqrt(area)
                    candidates.append((score, cx, cy, tlx, tly, x, y, w, h))

            if cfg.AUTOSHOOT_NO_TRACK and candidates:
                for c in candidates:
                    c_tlx, c_tly = c[3], c[4]
                    if abs(c_tlx - gc_x) <= aim_threshold and abs(c_tly - gc_y) <= aim_threshold:
                        now = time.time()
                        if now - last_click_time >= click_cd:
                            left_click()
                            last_click_time = now
                        break

            closest_target = None
            rmb_held     = bool(ctypes.windll.user32.GetAsyncKeyState(0x02) & 0x8000)
            rmb_active   = rmb_held and cfg.RMB_LOCK
            aim_active   = keyboard.is_pressed(aim_key) or (rmb_active and cfg.RMB_AUTO_SHOOT)
            track_active = keyboard.is_pressed(track_key) or rmb_active

            if (aim_active or track_active) and candidates:
                if locked_center is not None:
                    best  = min(candidates,
                                key=lambda c: (c[1] - locked_center[0])**2 + (c[2] - locked_center[1])**2)
                    drift = np.sqrt((best[1] - locked_center[0])**2 + (best[2] - locked_center[1])**2)
                    if drift < lock_drift:
                        locked_center  = (best[1], best[2])
                        closest_target = best[3:]
                    else:
                        locked_center = None

                if locked_center is None:
                    best           = min(candidates, key=lambda c: c[0])
                    locked_center  = (best[1], best[2])
                    closest_target = best[3:]
            else:
                locked_center = None
                if candidates:
                    closest_target = min(candidates, key=lambda c: c[0])[3:]

            if closest_target is not None:
                tlx, tly, x, y, w, h = closest_target

                now_t = time.time()
                if prev_aim_x is not None:
                    dt = max(now_t - prev_aim_t, MIN_VEL_DT)
                    raw_vx = np.clip((tlx - prev_aim_x) / dt, -MAX_VEL_PX_S, MAX_VEL_PX_S)
                    raw_vy = np.clip((tly - prev_aim_y) / dt, -MAX_VEL_PX_S, MAX_VEL_PX_S)
                    vel_x = 0.4 * raw_vx + 0.6 * vel_x
                    vel_y = 0.4 * raw_vy + 0.6 * vel_y
                else:
                    dt = SMOOTHING_TIME_BASE
                prev_aim_x, prev_aim_y, prev_aim_t = tlx, tly, now_t

                cv2.rectangle(frame_bgr, (x, y), (x + w, y + h), (0, 0, 255), 2)
                cv2.circle(frame_bgr, (tlx, tly), 4, (0, 0, 255), -1)

                if aim_active or track_active:
                    pred_tlx = tlx + vel_x * cfg.PREDICTION * PREDICTION_LOOKAHEAD_S
                    pred_tly = tly + vel_y * cfg.PREDICTION * PREDICTION_LOOKAHEAD_S
                    rel_x = pred_tlx - gc_x
                    rel_y = pred_tly - gc_y

                    if abs(rel_x) <= aim_threshold and abs(rel_y) <= aim_threshold:
                        if aim_active:
                            now = time.time()
                            if now - last_click_time >= click_cd:
                                left_click()
                                last_click_time = now
                    else:
                        move_alpha = 1.0 - np.exp(-dt / max(smoothing * SMOOTHING_TIME_BASE, 1e-6))
                        raw_mx = rel_x * move_alpha + move_rem_x
                        raw_my = rel_y * move_alpha + move_rem_y
                        mx = int(np.clip(round(raw_mx), -abs(rel_x), abs(rel_x)))
                        my = int(np.clip(round(raw_my), -abs(rel_y), abs(rel_y)))
                        move_rem_x = raw_mx - mx
                        move_rem_y = raw_my - my
                        move_mouse_relative(mx, my)
            else:
                prev_aim_x = None
                prev_aim_y = None
                prev_aim_t = None
                vel_x = 0.0
                vel_y = 0.0
                move_rem_x = 0.0
                move_rem_y = 0.0

            cv2.circle(frame_bgr, (gc_x, gc_y), 1, (255, 0, 255), -1)

            if cfg.SHOW_PREVIEW:
                cv2.imshow("BetterCam - Targeting",
                           cv2.resize(frame_bgr, (640, 480), interpolation=cv2.INTER_NEAREST))
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
            else:
                cv2.destroyAllWindows()

            elapsed = time.time() - iter_start
            if elapsed < LOOP_TARGET_INTERVAL:
                time.sleep(LOOP_TARGET_INTERVAL - elapsed)

    except Exception as e:
        cfg.status       = f"Error: {e}"
        cfg.status_color = "red"
    finally:
        camera.stop()
        cv2.destroyAllWindows()


# ── Entry point ────────────────────────────────────────────────────────────────

threading.Thread(target=run_aimbot, daemon=True).start()
launch_gui()
