package com.todaysalary.app;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Shader;
import android.view.MotionEvent;
import android.view.View;

/**
 * 主屏仪表盘 · 豆包三套改版设计
 * THEME_OBSIDIAN = 方案A 黑金曜石：近黑底 + 香槟金环形进度包裹金额
 * THEME_CREAM    = 方案B 奶油轻享：米白底 + 橙色金额 + 进度条
 * THEME_GLOW     = 方案C 流光看板：蓝紫渐变 + 双环 + 数据网格
 */
public class MeterView extends View {
    public static final String THEME_OBSIDIAN = "黑金曜石";
    public static final String THEME_CREAM = "奶油轻享";
    public static final String THEME_GLOW = "流光看板";
    // 兼容旧主题名（老用户配置升级时映射）
    public static final String THEME_COIN = THEME_OBSIDIAN;
    public static final String THEME_MINI = THEME_CREAM;
    public static final String THEME_GAUGE = THEME_GLOW;

    private String theme = THEME_OBSIDIAN;
    private double amount = 3.37, dailySalary = 200, ratePerMin = 0.33, ratePerSec = 0.0056;
    private double progress = 0.017;      // 收入进度
    private double timeProgress = 0.18;   // 工时进度
    private int workedMin = 10, remainMin = 590;
    private String start = "08:00", end = "18:00";
    private boolean paused = false;
    private Runnable onTap;

    private Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);

    private static final int A_BG1 = Color.parseColor("#1A1B20"), A_BG2 = Color.parseColor("#0B0C0E");
    private static final int A_GOLD = Color.parseColor("#E8C476"), A_TEXT = Color.parseColor("#F2EDE2");
    private static final int A_MUTED = Color.parseColor("#9A9385"), A_CARD = Color.parseColor("#22242A");
    private static final int B_BG1 = Color.parseColor("#FDF6EA"), B_BG2 = Color.parseColor("#F3ECDD");
    private static final int B_ORANGE = Color.parseColor("#FF7A1A"), B_TEXT = Color.parseColor("#2B2620");
    private static final int B_MUTED = Color.parseColor("#9A8F7D"), B_CARD = Color.WHITE;
    private static final int C_BG1 = Color.parseColor("#1C2552"), C_BG2 = Color.parseColor("#171A35");
    private static final int C_CYAN = Color.parseColor("#6EE7FF"), C_PURPLE = Color.parseColor("#A78BFA");
    private static final int C_TEXT = Color.WHITE, C_MUTED = Color.parseColor("#AAB3D8");

    public MeterView(Context c) { super(c); }

    public void setTheme(String t) { this.theme = t; invalidate(); }
    public String getTheme() { return theme; }
    public int accentColor() { return THEME_CREAM.equals(theme) ? B_ORANGE : THEME_GLOW.equals(theme) ? C_CYAN : A_GOLD; }
    public int titleColor() { return THEME_CREAM.equals(theme) ? B_TEXT : THEME_GLOW.equals(theme) ? C_TEXT : A_TEXT; }
    public int bgColor() { return THEME_CREAM.equals(theme) ? B_BG2 : THEME_GLOW.equals(theme) ? C_BG2 : A_BG2; }
    public int moodColor() { return THEME_CREAM.equals(theme) ? B_ORANGE : THEME_GLOW.equals(theme) ? C_PURPLE : A_GOLD; }

    public void setState(double amount, double incomeProgress, double timeProgress,
                         boolean paused, String start, String end,
                         double dailySalary, double ratePerMin, double ratePerSec,
                         int workedMin, int remainMin) {
        this.amount = amount;
        this.progress = incomeProgress;
        this.timeProgress = timeProgress;
        this.paused = paused;
        this.start = start; this.end = end;
        this.dailySalary = dailySalary;
        this.ratePerMin = ratePerMin; this.ratePerSec = ratePerSec;
        this.workedMin = workedMin; this.remainMin = remainMin;
        invalidate();
    }

    public void setOnTap(Runnable r) { this.onTap = r; }

    @Override
    public boolean onTouchEvent(MotionEvent e) {
        if (e.getAction() == MotionEvent.ACTION_UP && onTap != null) onTap.run();
        return true;
    }

    private String money(double v) { return String.format(java.util.Locale.getDefault(), "¥%,.2f", v); }
    private String money0(double v) { return String.format(java.util.Locale.getDefault(), "¥%,.0f", v); }

    @Override
    protected void onDraw(Canvas c) {
        super.onDraw(c);
        int w = getWidth(), h = getHeight();
        if (w == 0 || h == 0) return;
        try {
            if (THEME_CREAM.equals(theme)) drawCream(c, w, h);
            else if (THEME_GLOW.equals(theme)) drawGlow(c, w, h);
            else drawObsidian(c, w, h);
        } catch (Throwable t) {
            try {
                p.setShader(null); p.setStyle(Paint.Style.FILL);
                p.setTextAlign(Paint.Align.CENTER); p.setTextSize(dp(40));
                p.setColor(Color.parseColor("#FFD75E"));
                c.drawText(money(amount), w / 2f, h / 2f, p);
            } catch (Throwable ignored) {}
        }
    }

    private void txt(Canvas c, String s, float x, float y, float size, int color) {
        txt(c, s, x, y, size, color, Paint.Align.CENTER, false);
    }
    private void txtLeft(Canvas c, String s, float x, float y, float size, int color, boolean bold) {
        txt(c, s, x, y, size, color, Paint.Align.LEFT, bold);
    }
    private void txt(Canvas c, String s, float x, float y, float size, int color, Paint.Align align, boolean bold) {
        p.setShader(null); p.setStyle(Paint.Style.FILL);
        p.setFakeBoldText(bold);
        p.setTextAlign(align); p.setTextSize(dp(size)); p.setColor(color);
        c.drawText(s, x, y, p);
        p.setFakeBoldText(false);
    }

    private void roundRect(Canvas c, float l, float t, float r, float b, float radius, int color) {
        p.setShader(null); p.setStyle(Paint.Style.FILL); p.setColor(color);
        c.drawRoundRect(new RectF(l, t, r, b), radius, radius, p);
    }

    private float dp(float v) { return v * getResources().getDisplayMetrics().density; }

    // ================= 方案 A · 黑金曜石 =================
    private void drawObsidian(Canvas c, int w, int h) {
        p.setShader(new LinearGradient(0, 0, 0, h, new int[]{A_BG1, A_BG2}, null, Shader.TileMode.CLAMP));
        p.setStyle(Paint.Style.FILL);
        c.drawRect(0, 0, w, h, p);
        p.setShader(null);

        float cx = w / 2f;
        float ringR = Math.min(w * 0.34f, h * 0.20f);
        float cy = Math.max(h * 0.28f, ringR + dp(30));
        p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(dp(9));
        p.setColor(Color.parseColor("#2E3036"));
        c.drawCircle(cx, cy, ringR, p);
        p.setColor(A_GOLD); p.setStrokeCap(Paint.Cap.ROUND);
        c.drawArc(new RectF(cx - ringR, cy - ringR, cx + ringR, cy + ringR),
                -90, (float) Math.max(6, 360 * progress), false, p);
        p.setStrokeCap(Paint.Cap.BUTT);

        txt(c, "今日已到账", cx, cy - dp(18), 13, A_MUTED);
        txt(c, money(amount), cx, cy + dp(24), 42, A_GOLD, Paint.Align.CENTER, true);
        txt(c, start + " → " + end, cx, cy + dp(52), 12, A_MUTED);

        float cardTop = cy + ringR + dp(24), cardH = dp(70), gap = dp(18);
        float cardW = (w - gap * 3) / 2f;
        roundRect(c, gap, cardTop, gap + cardW, cardTop + cardH, dp(14), A_CARD);
        roundRect(c, gap * 2 + cardW, cardTop, w - gap, cardTop + cardH, dp(14), A_CARD);
        txt(c, "每秒", gap + cardW / 2, cardTop + dp(27), 11, A_MUTED);
        txt(c, "¥" + String.format("%.4f", ratePerSec), gap + cardW / 2, cardTop + dp(52), 16, A_GOLD, Paint.Align.CENTER, true);
        txt(c, "每分钟", gap * 2 + cardW + cardW / 2, cardTop + dp(27), 11, A_MUTED);
        txt(c, "¥" + String.format("%.2f", ratePerMin), gap * 2 + cardW + cardW / 2, cardTop + dp(52), 16, A_GOLD, Paint.Align.CENTER, true);

        float y3 = cardTop + cardH + dp(38);
        txt(c, workedMin + " 分钟", w / 3f, y3, 15, A_TEXT, Paint.Align.CENTER, true);
        txt(c, remainMin / 60 + ":" + String.format("%02d", remainMin % 60), w / 2f, y3, 15, A_TEXT, Paint.Align.CENTER, true);
        txt(c, money0(dailySalary), w * 2f / 3, y3, 15, A_TEXT, Paint.Align.CENTER, true);
        txt(c, "已工作", w / 3f, y3 + dp(19), 11, A_MUTED);
        txt(c, "距下班", w / 2f, y3 + dp(19), 11, A_MUTED);
        txt(c, "日薪", w * 2f / 3, y3 + dp(19), 11, A_MUTED);
    }

    // ================= 方案 B · 奶油轻享 =================
    private void drawCream(Canvas c, int w, int h) {
        p.setShader(new LinearGradient(0, 0, 0, h, new int[]{B_BG1, B_BG2}, null, Shader.TileMode.CLAMP));
        p.setStyle(Paint.Style.FILL); c.drawRect(0, 0, w, h, p); p.setShader(null);

        float m = dp(18);
        float cardTop = dp(20), cardH = Math.min(h * 0.33f, dp(280));
        roundRect(c, m, cardTop, w - m, cardTop + cardH, dp(22), B_CARD);
        txtLeft(c, "今日已到账", m + dp(20), cardTop + dp(34), 13, B_MUTED, false);
        txtLeft(c, money(amount), m + dp(18), cardTop + dp(92), 48, B_ORANGE, true);
        txtLeft(c, start + " → " + end, m + dp(20), cardTop + dp(122), 12, B_MUTED, false);
        float barY = cardTop + cardH - dp(38);
        roundRect(c, m + dp(20), barY, w - m - dp(20), barY + dp(8), dp(4), Color.parseColor("#EFE6D6"));
        float pw = (w - 2 * m - dp(40)) * (float) Math.max(0.02, progress);
        roundRect(c, m + dp(20), barY, m + dp(20) + pw, barY + dp(8), dp(4), B_ORANGE);
        txtLeft(c, "已完成 " + Math.round(progress * 100) + "%", m + dp(20), barY + dp(30), 11, B_MUTED, false);
        txt(c, "目标 " + money0(dailySalary), w - m - dp(20), barY + dp(30), 11, B_MUTED, Paint.Align.RIGHT, false);

        float gTop = cardTop + cardH + dp(18), gH = dp(84), gGap = dp(10);
        float gW = (w - 2 * m - 2 * gGap) / 3;
        String[] labels = {"每分钟", "每秒", "时薪"};
        String[] vals = {"¥" + String.format("%.2f", ratePerMin), "¥" + String.format("%.4f", ratePerSec), "¥" + String.format("%.0f", ratePerMin * 60) + "/h"};
        for (int i = 0; i < 3; i++) {
            float l = m + i * (gW + gGap);
            roundRect(c, l, gTop, l + gW, gTop + gH, dp(16), B_CARD);
            txt(c, vals[i], l + gW / 2, gTop + dp(38), 15, B_TEXT, Paint.Align.CENTER, true);
            txt(c, labels[i], l + gW / 2, gTop + dp(64), 11, B_MUTED);
        }
    }

    // ================= 方案 C · 流光看板 =================
    private void drawGlow(Canvas c, int w, int h) {
        p.setShader(new LinearGradient(0, 0, w, h, new int[]{C_BG1, Color.parseColor("#342A6E"), C_BG2}, null, Shader.TileMode.CLAMP));
        p.setStyle(Paint.Style.FILL); c.drawRect(0, 0, w, h, p); p.setShader(null);

        float m = dp(18);
        txtLeft(c, "今日已到账", m, dp(40), 13, C_MUTED, false);
        txtLeft(c, money(amount), m - dp(2), dp(100), 42, C_CYAN, true);
        txtLeft(c, start + " → " + end, m, dp(128), 12, C_MUTED, false);

        float r = dp(38), cy = dp(90);
        float cx1 = w - m - r - dp(44), cx2 = w - m - r;
        drawRing(c, cx1, cy, r, timeProgress, C_CYAN, "工时");
        drawRing(c, cx2, cy, r, progress, C_PURPLE, "收入");

        float gTop = dp(168), gH = dp(92), gGap = dp(10);
        float gW = (w - 2 * m - gGap) / 2;
        String[][] data = {
                {"已工作时长", workedMin + " 分钟"},
                {"剩余时间", remainMin / 60 + ":" + String.format("%02d", remainMin % 60)},
                {"时薪", "¥" + String.format("%.0f", ratePerMin * 60) + "/h"},
                {"日薪目标", money0(dailySalary)}
        };
        for (int i = 0; i < 4; i++) {
            int col = i % 2, row = i / 2;
            float l = m + col * (gW + gGap), t = gTop + row * (gH + gGap);
            roundRect(c, l, t, l + gW, t + gH, dp(16), Color.parseColor("#2A2C5A"));
            txtLeft(c, data[i][0], l + dp(16), t + dp(32), 12, C_MUTED, false);
            txtLeft(c, data[i][1], l + dp(16), t + dp(66), 19, C_TEXT, true);
        }
    }

    private void drawRing(Canvas c, float cx, float cy, float r, double prog, int color, String label) {
        p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(dp(7));
        p.setColor(Color.parseColor("#3A3D70"));
        c.drawCircle(cx, cy, r, p);
        p.setColor(color); p.setStrokeCap(Paint.Cap.ROUND);
        c.drawArc(new RectF(cx - r, cy - r, cx + r, cy + r), -90,
                (float) Math.max(5, 360 * prog), false, p);
        p.setStrokeCap(Paint.Cap.BUTT);
        txt(c, Math.round(prog * 100) + "%", cx, cy + dp(2), 15, Color.WHITE, Paint.Align.CENTER, true);
        txt(c, label, cx, cy + dp(22), 10, C_MUTED);
    }
}
