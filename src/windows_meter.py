# -*- coding: utf-8 -*-
"""今日薪资 · Windows 主屏仪表盘

移植自 Android MeterView 的豆包三套设计：
  黑金曜石 / 奶油轻享 / 流光看板
用 Tkinter Canvas 原生绘制，零第三方依赖，配色与 Android 端一致。
"""
import tkinter as tk

THEME_OBSIDIAN = "黑金曜石"
THEME_CREAM = "奶油轻享"
THEME_GLOW = "流光看板"
THEMES = [THEME_OBSIDIAN, THEME_CREAM, THEME_GLOW]
LEGACY = {"金币主角": THEME_OBSIDIAN, "极简数字": THEME_CREAM, "仪表盘": THEME_GLOW}

# 调色板（与 Android MeterView 完全一致）
A_BG1, A_BG2 = "#1A1B20", "#0B0C0E"
A_GOLD, A_TEXT, A_MUTED, A_CARD = "#E8C476", "#F2EDE2", "#9A9385", "#22242A"
B_BG1, B_BG2 = "#FDF6EA", "#F3ECDD"
B_ORANGE, B_TEXT, B_MUTED, B_CARD = "#FF7A1A", "#2B2620", "#9A8F7D", "#FFFFFF"
C_BG1, C_BG2, C_MID = "#1C2552", "#171A35", "#342A6E"
C_CYAN, C_PURPLE, C_TEXT, C_MUTED, C_CARD = "#6EE7FF", "#A78BFA", "#FFFFFF", "#AAB3D8", "#2A2C5A"

FONT = "Microsoft YaHei UI"


# ---------- 颜色工具 ----------
def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _mix(a, b, t):
    ca, cb = _rgb(a), _rgb(b)
    return "#%02x%02x%02x" % tuple(
        max(0, min(255, int(ca[i] + (cb[i] - ca[i]) * t))) for i in range(3))


def _gradient(w, h, stops):
    """生成垂直渐变 PhotoImage（含多色停靠点），作为 Canvas 背景缓存。"""
    img = tk.PhotoImage(width=w, height=h)
    for y in range(max(1, h)):
        t = y / max(1, h - 1)
        color = stops[-1][1]
        for i in range(len(stops) - 1):
            p0, c0 = stops[i]
            p1, c1 = stops[i + 1]
            if p0 <= t <= p1:
                color = _mix(c0, c1, (t - p0) / max(1e-6, p1 - p0))
                break
        # put 的第二参数是 (x, y) 起点；整行用 "{" + color*w + "}" 一次写入
        row = "{" + " ".join([color] * w) + "}"
        img.put(row, (0, y))
    return img


# ---------- Canvas 图元 ----------
def _round_rect(c, l, t, r, b, rad, fill):
    """圆角矩形：两个矩形 + 四个圆，仅填充无描边。"""
    rad = min(rad, (r - l) / 2, (b - t) / 2)
    c.create_rectangle(l + rad, t, r - rad, b, fill=fill, outline=fill)
    c.create_rectangle(l, t + rad, r, b - rad, fill=fill, outline=fill)
    c.create_oval(l, t, l + 2 * rad, t + 2 * rad, fill=fill, outline=fill)
    c.create_oval(r - 2 * rad, t, r, t + 2 * rad, fill=fill, outline=fill)
    c.create_oval(l, b - 2 * rad, l + 2 * rad, b, fill=fill, outline=fill)
    c.create_oval(r - 2 * rad, b - 2 * rad, r, b, fill=fill, outline=fill)


def _ring(c, cx, cy, rad, width, bg_color, fg_color, prog):
    c.create_oval(cx - rad, cy - rad, cx + rad, cy + rad,
                  outline=bg_color, width=width)
    if prog > 0:
        c.create_arc(cx - rad, cy - rad, cx + rad, cy + rad,
                     start=-90, extent=max(3, 360 * prog),
                     style="arc", outline=fg_color, width=width)


def _fmt_money(v):
    # 三位小数：每秒跳动也可见，制造"入账不断"的直观感受
    return "¥{:,.3f}".format(v)


def _fmt_money0(v):
    return "¥{:,.0f}".format(v)


class MeterCanvas(tk.Canvas):
    """主屏仪表盘：三套主题原生绘制，点击可回调（暂停/继续）。"""

    def __init__(self, master, theme=THEME_OBSIDIAN, on_tap=None, **kw):
        super().__init__(master, highlightthickness=0, bd=0, bg=A_BG2, **kw)
        self.theme = LEGACY.get(theme, theme)
        if self.theme not in THEMES:
            self.theme = THEME_OBSIDIAN
        self.on_tap = on_tap
        self.state = dict(
            amount=0.0, progress=0.0, time_progress=0.0, paused=False,
            start="08:00", end="18:00", daily_salary=200.0,
            rate_per_min=0.33, rate_per_sec=0.0056, worked_min=0, remain_min=600)
        self._bg_img = None
        self._bg_key = None
        self.bind("<Button-1>", self._tap)

    # ---- 对外接口 ----
    def set_theme(self, t):
        t = LEGACY.get(t, t)
        if t not in THEMES:
            t = THEME_OBSIDIAN
        if t != self.theme:
            self.theme = t
            self._bg_key = None
        self.redraw()

    def set_state(self, amount, progress, time_progress, paused, start, end,
                  daily_salary, rate_per_min, rate_per_sec, worked_min, remain_min):
        self.state.update(
            amount=amount, progress=progress, time_progress=time_progress,
            paused=paused, start=start, end=end, daily_salary=daily_salary,
            rate_per_min=rate_per_min, rate_per_sec=rate_per_sec,
            worked_min=worked_min, remain_min=remain_min)
        self.redraw()

    def accent_color(self):
        return B_ORANGE if self.theme == THEME_CREAM else C_CYAN if self.theme == THEME_GLOW else A_GOLD

    def title_color(self):
        return B_TEXT if self.theme == THEME_CREAM else C_TEXT if self.theme == THEME_GLOW else A_TEXT

    def bg_color(self):
        return B_BG2 if self.theme == THEME_CREAM else C_BG2 if self.theme == THEME_GLOW else A_BG2

    def title_bg_color(self):
        return B_BG1 if self.theme == THEME_CREAM else C_BG1 if self.theme == THEME_GLOW else A_BG1

    def mood_color(self):
        return B_ORANGE if self.theme == THEME_CREAM else C_PURPLE if self.theme == THEME_GLOW else A_GOLD

    def _tap(self, _e):
        if self.on_tap:
            self.on_tap()

    # ---- 绘制主流程 ----
    def redraw(self):
        w, h = self.winfo_width(), self.winfo_height()
        if w < 10 or h < 10:
            return
        self._ensure_bg(w, h)
        self.delete("all")
        self.create_image(0, 0, anchor="nw", image=self._bg_img)
        try:
            if self.theme == THEME_CREAM:
                self._draw_cream(w, h)
            elif self.theme == THEME_GLOW:
                self._draw_glow(w, h)
            else:
                self._draw_obsidian(w, h)
        except Exception:
            self._text(_fmt_money(self.state["amount"]), w / 2, h / 2, 42, A_GOLD, True)

    def _ensure_bg(self, w, h):
        key = (self.theme, w, h)
        if key == self._bg_key:
            return
        if self.theme == THEME_CREAM:
            stops = [(0, B_BG1), (1, B_BG2)]
        elif self.theme == THEME_GLOW:
            stops = [(0, C_BG1), (0.5, C_MID), (1, C_BG2)]
        else:
            stops = [(0, A_BG1), (1, A_BG2)]
        self._bg_img = _gradient(w, h, stops)
        self._bg_key = key

    def _text(self, s, x, y, size, color, bold=False, anchor="center"):
        self.create_text(x, y, text=s, font=(FONT, size, "bold" if bold else "normal"),
                         fill=color, anchor=anchor)

    def _text_left(self, s, x, y, size, color, bold=False):
        self._text(s, x, y, size, color, bold, "w")

    def _big_amount(self, s, x, y, max_w, color, anchor="center"):
        """超大金额：基准 62px，按可用宽度自适应缩放（Windows 窗口比手机窄）"""
        import tkinter.font as tkfont
        size = 62
        f = tkfont.Font(family=FONT, size=size, weight="bold")
        tw = f.measure(s)
        if tw > max_w and tw > 0:
            size = max(24, int(size * max_w / tw))
        f.config(size=size)
        self.create_text(x, y, text=s, font=f, fill=color, anchor=anchor)

    # ---- 方案 A · 黑金曜石 ----
    def _draw_obsidian(self, w, h):
        s = self.state
        cx = w / 2
        ring_r = min(w * 0.34, h * 0.20)
        cy = max(h * 0.28, ring_r + 30)
        _ring(self, cx, cy, ring_r, 9, "#2E3036", A_GOLD, s["progress"])
        self._text("今日已到账", cx, cy - 30, 15, A_MUTED)
        self._big_amount(_fmt_money(s["amount"]), cx, cy + 22, w - 36, A_GOLD, "center")
        tail = s["start"] + " → " + s["end"]
        if s["paused"]:
            tail += "   ·   已暂停"
        self._text(tail, cx, cy + 60, 12, A_MUTED)

        card_top = cy + ring_r + 24
        card_h, gap = 70, 18
        card_w = (w - gap * 3) / 2
        _round_rect(self, gap, card_top, gap + card_w, card_top + card_h, 14, A_CARD)
        _round_rect(self, gap * 2 + card_w, card_top, w - gap, card_top + card_h, 14, A_CARD)
        self._text("每秒", gap + card_w / 2, card_top + 27, 11, A_MUTED)
        self._text("¥{:.4f}".format(s["rate_per_sec"]), gap + card_w / 2, card_top + 52, 16, A_GOLD, True)
        self._text("每分钟", gap * 2 + card_w + card_w / 2, card_top + 27, 11, A_MUTED)
        self._text("¥{:.2f}".format(s["rate_per_min"]), gap * 2 + card_w + card_w / 2, card_top + 52, 16, A_GOLD, True)

        y3 = card_top + card_h + 38
        self._text("{} 分钟".format(s["worked_min"]), w / 3, y3, 15, A_TEXT, True)
        rem = s["remain_min"]
        self._text("{}:{:02d}".format(rem // 60, rem % 60), w / 2, y3, 15, A_TEXT, True)
        self._text(_fmt_money0(s["daily_salary"]), w * 2 / 3, y3, 15, A_TEXT, True)
        self._text("已工作", w / 3, y3 + 19, 11, A_MUTED)
        self._text("距下班", w / 2, y3 + 19, 11, A_MUTED)
        self._text("日薪", w * 2 / 3, y3 + 19, 11, A_MUTED)

    # ---- 方案 B · 奶油轻享 ----
    def _draw_cream(self, w, h):
        s = self.state
        m = 18
        card_top = 20
        card_h = min(h * 0.33, 280)
        _round_rect(self, m, card_top, w - m, card_top + card_h, 22, B_CARD)
        self._text_left("今日已到账", m + 20, card_top + 40, 15, B_MUTED)
        self._big_amount(_fmt_money(s["amount"]), m + 16, card_top + 100, w - 2 * m - 32, B_ORANGE, "w")
        tail = s["start"] + " → " + s["end"]
        if s["paused"]:
            tail += "   ·   已暂停"
        self._text_left(tail, m + 20, card_top + 122, 12, B_MUTED)

        bar_y = card_top + card_h - 38
        _round_rect(self, m + 20, bar_y, w - m - 20, bar_y + 8, 4, "#EFE6D6")
        pw = (w - 2 * m - 40) * max(0.02, s["progress"])
        _round_rect(self, m + 20, bar_y, m + 20 + pw, bar_y + 8, 4, B_ORANGE)
        self._text_left("已完成 {}%".format(round(s["progress"] * 100)), m + 20, bar_y + 30, 11, B_MUTED)
        self.create_text(w - m - 20, bar_y + 30, text="目标 " + _fmt_money0(s["daily_salary"]),
                         font=(FONT, 11, "normal"), fill=B_MUTED, anchor="e")

        g_top = card_top + card_h + 18
        g_h, g_gap = 84, 10
        g_w = (w - 2 * m - 2 * g_gap) / 3
        labels = ["每分钟", "每秒", "时薪"]
        vals = ["¥{:.2f}".format(s["rate_per_min"]),
                "¥{:.4f}".format(s["rate_per_sec"]),
                "¥{:.0f}/h".format(s["rate_per_min"] * 60)]
        for i in range(3):
            l = m + i * (g_w + g_gap)
            _round_rect(self, l, g_top, l + g_w, g_top + g_h, 16, B_CARD)
            self._text(vals[i], l + g_w / 2, g_top + 38, 15, B_TEXT, True)
            self._text(labels[i], l + g_w / 2, g_top + 64, 11, B_MUTED)

    # ---- 方案 C · 流光看板 ----
    def _draw_glow(self, w, h):
        s = self.state
        m = 18
        self._text_left("今日已到账", m, 36, 14, C_MUTED)
        self._big_amount(_fmt_money(s["amount"]), m - 2, 96, w - 2 * m, C_CYAN, "w")
        tail = s["start"] + " → " + s["end"]
        if s["paused"]:
            tail += "   ·   已暂停"
        self._text_left(tail, m, 132, 12, C_MUTED)

        r, cy = 30, 190
        cx1, cx2 = w / 2 - 42, w / 2 + 42
        self._draw_ring_label(cx1, cy, r, s["time_progress"], C_CYAN, "工时")
        self._draw_ring_label(cx2, cy, r, s["progress"], C_PURPLE, "收入")

        g_top, g_h, g_gap = 244, 92, 10
        g_w = (w - 2 * m - g_gap) / 2
        rem = s["remain_min"]
        data = [
            ("已工作时长", "{} 分钟".format(s["worked_min"])),
            ("剩余时间", "{}:{:02d}".format(rem // 60, rem % 60)),
            ("时薪", "¥{:.0f}/h".format(s["rate_per_min"] * 60)),
            ("日薪目标", _fmt_money0(s["daily_salary"])),
        ]
        for i, (label, val) in enumerate(data):
            col, row = i % 2, i // 2
            l = m + col * (g_w + g_gap)
            t = g_top + row * (g_h + g_gap)
            _round_rect(self, l, t, l + g_w, t + g_h, 16, C_CARD)
            self._text_left(label, l + 16, t + 32, 12, C_MUTED)
            self._text_left(val, l + 16, t + 66, 19, C_TEXT, True)

    def _draw_ring_label(self, cx, cy, r, prog, color, label):
        _ring(self, cx, cy, r, 7, "#3A3D70", color, prog)
        self._text("{}%".format(round(prog * 100)), cx, cy + 2, 15, C_TEXT, True)
        self._text(label, cx, cy + 22, 10, C_MUTED)
