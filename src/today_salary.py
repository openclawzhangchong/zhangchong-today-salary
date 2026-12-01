# -*- coding: utf-8 -*-
"""今日薪资 - Windows desktop version.

计薪模型：金额 = 速率 × 已工作秒数(按真实时钟) + 偏移
- 正常：偏移=0，金额跟随真实时钟（几点开都显示当时应得的钱）
- 暂停：冻结当前金额；恢复时用偏移抵消暂停期间流逝的时钟
- 重置：用偏移把金额归零，从当前时刻重新涨
"""
import tkinter as tk
from tkinter import ttk, messagebox
import windows_meter
import json
import os
import sys
import threading
import subprocess
import datetime

APP_NAME = "今日薪资"
APP_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "TodaySalary")
CONFIG_PATH = os.path.join(APP_DIR, "config.json")
CHIME_PATH = os.path.join(APP_DIR, "chime.wav")
COIN_PATH = os.path.join(APP_DIR, "coin.wav")
SFX_MAP = {"金币落地": "coin", "拼多多叮咚": "chime", "叮咚": "chime"}


def resource_path(rel):
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, rel)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), rel)


def ensure_sfx():
    """Copy bundled wav files into APPDATA on first run."""
    os.makedirs(APP_DIR, exist_ok=True)
    for src_name, dst in (("chime.wav", CHIME_PATH), ("coin.wav", COIN_PATH)):
        if not os.path.exists(dst):
            src = resource_path(src_name)
            if os.path.exists(src):
                try:
                    with open(src, "rb") as f:
                        data = f.read()
                    with open(dst, "wb") as f:
                        f.write(data)
                except Exception:
                    pass


def parse_hhmm(s):
    try:
        h, m = str(s).strip().split(":")
        h, m = int(h), int(m)
        if 0 <= h <= 23 and 0 <= m <= 59:
            return h * 3600 + m * 60
    except Exception:
        pass
    return None


def fmt_hhmm(sec):
    return "%02d:%02d" % (sec // 3600, (sec % 3600) // 60)


def play_sfx(sfx_key):
    try:
        import winsound
        path = COIN_PATH if sfx_key == "coin" else CHIME_PATH
        if not os.path.exists(path):
            path = COIN_PATH if os.path.exists(COIN_PATH) else CHIME_PATH
        winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
    except Exception:
        pass


def speak(text):
    """Speak via Windows built-in SAPI, asynchronously, no console window."""
    safe = str(text).replace("'", "")
    ps = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        "$s.Rate = 1; $s.Speak('%s'); $s.Dispose()" % safe
    )
    try:
        subprocess.Popen(
            ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps],
            creationflags=0x08000000,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except Exception:
        pass


def default_config():
    return {
        "date": datetime.date.today().isoformat(),
        "daily_salary": 200.0,
        "start": "08:00",
        "end": "17:30",
        "interval": 10,
        "sfx": "金币落地",
        "theme": "黑金曜石",
        "offset": 0.0,
        "paused": False,
        "paused_value": 0.0,
        "announced": 0,
        "voice": True,
    }


def load_config():
    cfg = default_config()
    try:
        os.makedirs(APP_DIR, exist_ok=True)
        if os.path.exists(CONFIG_PATH):
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            cfg.update(data)
    except Exception:
        pass
    # 跨天：全新的一天，跟随时钟从零算起；但保留用户设置
    if cfg.get("date") != datetime.date.today().isoformat():
        fresh = default_config()
        for k in ("daily_salary", "start", "end", "interval", "voice", "sfx", "theme"):
            fresh[k] = cfg.get(k, fresh[k])
        cfg = fresh
    try:
        cfg["daily_salary"] = float(cfg["daily_salary"])
    except Exception:
        cfg["daily_salary"] = 200.0
    try:
        cfg["interval"] = max(0, int(cfg["interval"]))
    except Exception:
        cfg["interval"] = 10
    for k in ("offset", "paused_value"):
        try:
            cfg[k] = float(cfg.get(k, 0))
        except Exception:
            cfg[k] = 0.0
    cfg["paused"] = bool(cfg.get("paused", False))
    cfg["announced"] = int(cfg.get("announced", 0))
    return cfg


def save_config(cfg):
    try:
        os.makedirs(APP_DIR, exist_ok=True)
        tmp = CONFIG_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
        os.replace(tmp, CONFIG_PATH)
    except Exception:
        pass


class App:
    def __init__(self, root):
        self.root = root
        self.cfg = load_config()
        ensure_sfx()
        self.rate = self.calc_rate()
        # 启动时把已播报档位对齐到当前金额，避免一打开就补播十几次
        self.cfg["announced"] = int(self.current_earned() // max(1, self.cfg["interval"]))
        save_config(self.cfg)
        self.build_ui()
        self.apply_initial_values()
        self.root.after(200, self.tick)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def work_seconds(self, now=None):
        """已工作秒数（按真实时钟，夹在工作窗口内）。返回 (worked, total)。"""
        now = now or datetime.datetime.now()
        s = parse_hhmm(self.cfg.get("start"))
        e = parse_hhmm(self.cfg.get("end"))
        if s is None or e is None:
            return 0, 0
        night_shift = e <= s  # 夜班：如 22:00 -> 06:00
        total = e - s
        if night_shift:
            total += 24 * 3600
        cur = now.hour * 3600 + now.minute * 60 + now.second
        elapsed = cur - s
        if night_shift and elapsed < 0:
            elapsed += 24 * 3600
        worked = max(0, min(total, elapsed))
        return worked, total

    def calc_rate(self):
        _, total = self.work_seconds()
        return self.cfg["daily_salary"] / total if total > 0 else 0

    def current_earned(self):
        if self.cfg.get("paused"):
            return self.cfg.get("paused_value", 0)
        worked, total = self.work_seconds()
        # 已到/超过下班时间：直接结算整日薪资（暂停/重置产生的 offset 不影响封顶）
        if worked >= total and total > 0:
            return self.cfg["daily_salary"]
        raw = self.rate * worked + self.cfg.get("offset", 0)
        return max(0, min(self.cfg["daily_salary"], raw))

    # ---------- UI ----------
    def build_ui(self):
        self.root.title(APP_NAME)
        self.root.geometry("580x700")
        self.root.resizable(False, False)
        try:
            self.root.iconbitmap(resource_path("app.ico"))
        except Exception:
            pass

        f = lambda size, bold=False: (windows_meter.FONT, size, "bold" if bold else "normal")
        self.drawer_open = False

        # 主页铺满；抽屉用 place 覆盖，默认隐藏
        self.home = tk.Frame(self.root)
        self.home.pack(fill="both", expand=True)
        self.drawer = tk.Frame(self.root, bg="#16233A")

        # ---------- 主页：金额为主体 ----------
        self.top_bar = tk.Frame(self.home)
        self.top_bar.pack(fill="x")
        self.title_view = tk.Label(self.top_bar, text=APP_NAME, font=f(20, True))
        self.title_view.pack(side="left", padx=(24, 0), pady=16)
        self.gear_view = tk.Label(self.top_bar, text="⚙", font=(windows_meter.FONT, 22),
                                  cursor="hand2")
        self.gear_view.pack(side="right", padx=(0, 24), pady=12)
        self.gear_view.bind("<Button-1>", lambda e: self.toggle_drawer())

        # 主题快捷切换：三个图标点击即换
        self.chip_bar = tk.Frame(self.home)
        self.chip_bar.pack(fill="x")
        self.theme_chips = []
        chip_defs = [("● 黑金", windows_meter.THEME_OBSIDIAN, "#E8C476"),
                     ("● 奶油", windows_meter.THEME_CREAM, "#FF7A1A"),
                     ("● 流光", windows_meter.THEME_GLOW, "#6EE7FF")]
        for label, theme_name, color in chip_defs:
            chip = tk.Label(self.chip_bar, text=label, font=f(13), cursor="hand2")
            chip.pack(side="left", padx=(60, 0), pady=(2, 4))
            chip.bind("<Button-1>", lambda e, t=theme_name: self.on_theme_click(t))
            chip._chip_color = color
            self.theme_chips.append((chip, theme_name))

        self.meter = windows_meter.MeterCanvas(
            self.home, theme=self.cfg.get("theme", "黑金曜石"), on_tap=self.toggle)
        self.meter.pack(fill="both", expand=True)

        self.mood_bar = tk.Frame(self.home)
        self.mood_bar.pack(fill="x")
        self.mood1 = tk.Label(self.mood_bar, text="每一秒，都在悄悄累积", font=f(14))
        self.mood1.pack()
        self.mood2 = tk.Label(self.mood_bar, text="慢慢来，钱一直在涨", font=f(12))
        self.mood2.pack(pady=(4, 16))

        # ---------- 设置抽屉 ----------
        self._build_drawer(f)

        self.apply_theme_colors()

    def _build_drawer(self, f):
        head = tk.Frame(self.drawer, bg="#16233A")
        head.pack(fill="x", pady=(16, 8))
        tk.Label(head, text="设置", font=f(20, True), bg="#16233A",
                 fg="#FFD75E").pack(side="left", padx=24)
        back = tk.Label(head, text="完成 ✕", font=f(13), bg="#16233A",
                        fg="#8FA6C4", cursor="hand2")
        back.pack(side="right", padx=24)
        back.bind("<Button-1>", lambda e: self.toggle_drawer())

        box = tk.Frame(self.drawer, bg="#1E2F49", padx=18, pady=14)
        box.pack(padx=28, pady=(8, 0), fill="both")

        self.salary_var = tk.StringVar()
        self.start_var = tk.StringVar()
        self.end_var = tk.StringVar()
        self.interval_var = tk.StringVar()
        rows = [
            ("日薪 (¥)", self.salary_var),
            ("上班时间", self.start_var),
            ("下班时间", self.end_var),
            ("播报间隔 (¥)", self.interval_var),
        ]
        for i, (label, var) in enumerate(rows):
            tk.Label(box, text=label, font=f(11), bg="#1E2F49", fg="#C9D6E8",
                     anchor="w").grid(row=i, column=0, sticky="w", pady=6)
            ent = tk.Entry(box, textvariable=var, font=f(12), width=14,
                           bg="#16233A", fg="#FFFFFF", insertbackground="#FFFFFF",
                           relief="flat", bd=4)
            ent.grid(row=i, column=1, sticky="e", pady=6)
            ent.bind("<Return>", lambda e: self.on_apply())
            ent.bind("<FocusOut>", lambda e: self.on_apply())

        tk.Label(box, text="到账音效", font=f(11), bg="#1E2F49", fg="#C9D6E8",
                 anchor="w").grid(row=4, column=0, sticky="w", pady=6)
        self.sfx_var = tk.StringVar()
        self.sfx_combo = ttk.Combobox(box, textvariable=self.sfx_var, width=12,
                                      values=["金币落地", "拼多多叮咚"], state="readonly")
        self.sfx_combo.grid(row=4, column=1, sticky="e", pady=6)
        self.sfx_combo.bind("<<ComboboxSelected>>", lambda e: self.on_sfx_change())

        tk.Label(box, text="界面主题", font=f(11), bg="#1E2F49", fg="#C9D6E8",
                 anchor="w").grid(row=5, column=0, sticky="w", pady=6)
        self.theme_var = tk.StringVar()
        self.theme_combo = ttk.Combobox(box, textvariable=self.theme_var, width=12,
                                        values=windows_meter.THEMES, state="readonly")
        self.theme_combo.grid(row=5, column=1, sticky="e", pady=6)
        self.theme_combo.bind("<<ComboboxSelected>>", lambda e: self.on_theme_change())

        self.status_var = tk.StringVar()
        tk.Label(self.drawer, textvariable=self.status_var, font=f(11),
                 bg="#16233A", fg="#5DCAA5").pack(pady=(10, 0))

        btn_row = tk.Frame(self.drawer, bg="#16233A")
        btn_row.pack(pady=(8, 4))
        self.toggle_btn = tk.Button(btn_row, text="暂停计时", command=self.toggle,
                                    font=f(12, True), bg="#FFD75E", fg="#1A2B45",
                                    activebackground="#F5C518", relief="flat",
                                    width=10, height=2, cursor="hand2")
        self.toggle_btn.grid(row=0, column=0, padx=6)
        tk.Button(btn_row, text="重置今日", command=self.reset, font=f(12),
                  bg="#2A3D5A", fg="#D6E2F0", activebackground="#36507A",
                  relief="flat", width=10, height=2, cursor="hand2").grid(row=0, column=1, padx=6)
        tk.Button(btn_row, text="试听音效", command=self.preview, font=f(12),
                  bg="#2A3D5A", fg="#D6E2F0", activebackground="#36507A",
                  relief="flat", width=10, height=2, cursor="hand2").grid(row=0, column=2, padx=6)

        self.voice_var = tk.BooleanVar()
        tk.Checkbutton(self.drawer, text="到达间隔时语音播报", variable=self.voice_var,
                       command=self.on_voice_toggle, font=f(11), bg="#16233A",
                       fg="#8FA6C4", selectcolor="#1E2F49",
                       activebackground="#16233A").pack(pady=(2, 6))

        tk.Label(self.drawer, text="点主屏可暂停/继续 · 设置自动保存 · 跨天自动归零",
                 font=f(10), bg="#16233A", fg="#526A8A").pack(pady=(0, 8))

    def on_theme_click(self, theme_name):
        """主页三个主题图标点击切换"""
        if theme_name == self.cfg.get("theme"):
            return
        self.cfg["theme"] = theme_name
        self.theme_var.set(theme_name)
        self.meter.set_theme(theme_name)
        self.apply_theme_colors()
        save_config(self.cfg)

    def apply_theme_colors(self):
        """标题栏、齿轮、情绪文案、主题图标跟随主题配色"""
        c = self.meter
        top_bg = c.title_bg_color()
        bot_bg = c.bg_color()
        self.root.configure(bg=bot_bg)
        self.home.configure(bg=bot_bg)
        self.top_bar.configure(bg=top_bg)
        self.title_view.configure(bg=top_bg, fg=c.title_color())
        self.gear_view.configure(bg=top_bg, fg=c.accent_color())
        self.chip_bar.configure(bg=top_bg)
        for chip, theme_name in self.theme_chips:
            on = theme_name == self.cfg.get("theme")
            chip.configure(bg=top_bg, fg=chip._chip_color,
                           font=("Microsoft YaHei UI", 15 if on else 13,
                                 "bold" if on else "normal"))
        self.mood_bar.configure(bg=bot_bg)
        self.mood1.configure(bg=bot_bg, fg=c.mood_color())
        self.mood2.configure(bg=bot_bg, fg=c.accent_color())

    def toggle_drawer(self):
        if self.drawer_open:
            self.drawer.place_forget()
            self.drawer_open = False
        else:
            self.on_apply()
            self.drawer.place(x=0, y=0, relwidth=1, relheight=1)
            self.drawer.lift()
            self.drawer_open = True

    def on_theme_change(self):
        self.cfg["theme"] = self.theme_var.get()
        self.meter.set_theme(self.cfg["theme"])
        self.apply_theme_colors()
        save_config(self.cfg)

    def apply_initial_values(self):
        self.salary_var.set(str(int(self.cfg["daily_salary"])))
        self.start_var.set(self.cfg["start"])
        self.end_var.set(self.cfg["end"])
        self.interval_var.set(str(self.cfg["interval"]))
        self.sfx_var.set(self.cfg.get("sfx", "金币落地"))
        self.theme_var.set(self.cfg.get("theme", "黑金曜石"))
        self.voice_var.set(bool(self.cfg.get("voice", True)))
        self.update_toggle_btn()

    def update_toggle_btn(self):
        if self.cfg.get("paused"):
            self.toggle_btn.config(text="继续计时", bg="#5DCAA5")
            self.status_var.set("已暂停 · 金额冻结")
        else:
            self.toggle_btn.config(text="暂停计时", bg="#FFD75E")
            self.status_var.set("计时中 · 跟随时钟")

    # ---------- actions ----------
    def on_apply(self):
        dirty = False
        try:
            salary = float(self.salary_var.get())
            if salary != self.cfg["daily_salary"]:
                self.cfg["daily_salary"] = salary
                dirty = True
        except Exception:
            self.salary_var.set(str(int(self.cfg["daily_salary"])))
        s = parse_hhmm(self.start_var.get())
        e = parse_hhmm(self.end_var.get())
        if s is not None and fmt_hhmm(s) != self.cfg["start"]:
            self.cfg["start"] = fmt_hhmm(s); dirty = True
        if e is not None and fmt_hhmm(e) != self.cfg["end"]:
            self.cfg["end"] = fmt_hhmm(e); dirty = True
        self.start_var.set(self.cfg["start"])
        self.end_var.set(self.cfg["end"])
        try:
            interval = int(self.interval_var.get())
            interval = 0 if interval < 0 else interval
            if interval != self.cfg["interval"]:
                self.cfg["interval"] = interval
                dirty = True
        except Exception:
            self.interval_var.set(str(self.cfg["interval"]))

        if dirty:
            # 设置变化 → 重新按时钟计算，去掉旧偏移
            self.cfg["offset"] = 0.0
            self.rate = self.calc_rate()
            self.cfg["announced"] = int(self.current_earned() // max(1, self.cfg["interval"]))
            if self.cfg.get("paused"):
                self.cfg["paused_value"] = self.current_earned()
            save_config(self.cfg)

    def on_voice_toggle(self):
        self.cfg["voice"] = self.voice_var.get()
        save_config(self.cfg)

    def on_sfx_change(self):
        self.cfg["sfx"] = self.sfx_var.get()
        save_config(self.cfg)
        # 选完立即试听，让用户马上听到区别
        self.preview()

    def toggle(self):
        if self.cfg.get("paused"):
            # 恢复：用偏移抵消暂停期间流逝的时钟，从冻结值继续
            worked, _ = self.work_seconds()
            self.cfg["offset"] = self.cfg["paused_value"] - self.rate * worked
            self.cfg["paused"] = False
        else:
            self.cfg["paused_value"] = self.current_earned()
            self.cfg["paused"] = True
        save_config(self.cfg)
        self.update_toggle_btn()

    def reset(self):
        if not messagebox.askyesno(APP_NAME, "确定要把金额归零，从当前时刻重新计时吗？"):
            return
        worked, _ = self.work_seconds()
        self.cfg["offset"] = -self.rate * worked
        self.cfg["paused"] = False
        self.cfg["paused_value"] = 0.0
        self.cfg["announced"] = 0
        save_config(self.cfg)
        self.update_toggle_btn()
        self.refresh_labels()

    def preview(self):
        def worker():
            play_sfx(SFX_MAP.get(self.cfg.get("sfx"), "coin"))
            if self.cfg.get("voice", True):
                speak("已到账 %d 元" % max(1, self.cfg["interval"]))
        threading.Thread(target=worker, daemon=True).start()

    # ---------- engine ----------
    def tick(self):
        now = datetime.datetime.now()
        if self.cfg.get("date") != now.date().isoformat():
            fresh = default_config()
            for k in ("daily_salary", "start", "end", "interval", "voice", "sfx", "theme"):
                fresh[k] = self.cfg.get(k, fresh[k])
            self.cfg = fresh
            self.rate = self.calc_rate()
            self.meter.set_theme(self.cfg["theme"])
            self.cfg["announced"] = 0
            self.apply_initial_values()

        interval = self.cfg["interval"]
        if not self.cfg.get("paused") and interval > 0:
            level = int(self.current_earned() // interval)
            if level > self.cfg["announced"]:
                self.cfg["announced"] = level
                save_config(self.cfg)
                self.fire_announcement(level * interval)

        self.refresh_labels()
        self.root.after(200, self.tick)

    def fire_announcement(self, amount):
        def worker():
            play_sfx(SFX_MAP.get(self.cfg.get("sfx"), "coin"))
            if self.cfg.get("voice", True):
                speak("已到账 %d 元" % amount)
        threading.Thread(target=worker, daemon=True).start()

    def refresh_labels(self):
        earned = self.current_earned()
        worked, total = self.work_seconds()
        ratio = worked / total if total > 0 else 0
        remain = max(0, total - worked)
        self.meter.set_state(
            amount=earned,
            progress=ratio,
            time_progress=ratio,
            paused=bool(self.cfg.get("paused")),
            start=self.cfg["start"],
            end=self.cfg["end"],
            daily_salary=self.cfg["daily_salary"],
            rate_per_min=self.rate * 60,
            rate_per_sec=self.rate,
            worked_min=int(worked // 60),
            remain_min=int(remain // 60),
        )

    def on_close(self):
        save_config(self.cfg)
        self.root.destroy()


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
