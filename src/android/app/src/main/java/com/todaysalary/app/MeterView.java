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
    public int titleBgColor() { return THEME_CREAM.equals(theme) ? B_BG1 : THEME_GLOW.equals(theme) ? C_BG1 : A_BG1; }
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

    // 三位小数：每秒跳动也可见，制造"入账不断"的直观感受
    private String money(double v) { return String.format(java.util.Locale.getDefault(), "¥%,.3f", v); }
    private String money0(double v) { return String.format(java.util.Locale.getDefault(), "¥%,.0f", v); }

    /** 超大金额：基准 152sp，按可用宽度自适应缩放，保证不溢出屏幕 */
    private void bigAmount(Canvas c, String s, float x, float baseline, float maxW,
                           Paint.Align align, int color) {
        float sp = 152f;
        p.setFakeBoldText(true);
        p.setShader(null); p.setStyle(Paint.Style.FILL);
        p.setTextSize(dp(sp));
        float tw = p.measureText(s);
        if (tw > maxW && tw > 0) sp = sp * maxW / tw;
        p.setTextSize(dp(sp));
        p.setColor(color);
        p.setTextAlign(align);
        c.drawText(s, x, baseline, p);
        p.setFakeBoldText(false);
    }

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
        float ringR = Math.min(w * 0.40f, h * 0.22f);
        float cy = ringR + dp(50);
        // 环形进度退为背景装饰，金额压在中央成为绝对主体
        p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(dp(8));
        p.setColor(Color.parseColor("#2E3036"));
        c.drawCircle(cx, cy, ringR, p);
        p.setColor(A_GOLD); p.setStrokeCap(Paint.Cap.ROUND);
        c.drawArc(new RectF(cx - ringR, cy - ringR, cx + ringR, cy + ringR),
                -90, (float) Math.max(6, 360 * progress), false, p);
        p.setStrokeCap(Paint.Cap.BUTT);

        txt(c, "今日已到账", cx, cy - dp(112), 15, A_MUTED);
        bigAmount(c, money(amount), cx, cy + dp(42), w - dp(72), Paint.Align.CENTER, A_GOLD);
        txt(c, start + " → " + end, cx, cy + dp(84), 13, A_MUTED);

        float gap = dp(18);
        float cardTop = cy + ringR + dp(34);
        float cardH = dp(84);
        float cardW = (w - gap * 3) / 2f;
        roundRect(c, gap, cardTop, gap + cardW, cardTop + cardH, dp(14), A_CARD);
        roundRect(c, gap * 2 + cardW, cardTop, w - gap, cardTop + cardH, dp(14), A_CARD);
        txt(c, "每秒", gap + cardW / 2, cardTop + dp(30), 12, A_MUTED);
        txt(c, "¥" + String.format("%.4f", ratePerSec), gap + cardW / 2, cardTop + dp(64), 18, A_GOLD, Paint.Align.CENTER, true);
        txt(c, "每分钟", gap * 2 + cardW + cardW / 2, cardTop + dp(30), 12, A_MUTED);
        txt(c, "¥" + String.format("%.2f", ratePerMin), gap * 2 + cardW + cardW / 2, cardTop + dp(64), 18, A_GOLD, Paint.Align.CENTER, true);

        float y3 = cardTop + cardH + dp(56);
        txt(c, workedMin + " 分钟", w / 3f, y3, 17, A_TEXT, Paint.Align.CENTER, true);
        txt(c, remainMin / 60 + ":" + String.format("%02d", remainMin % 60), w / 2f, y3, 17, A_TEXT, Paint.Align.CENTER, true);
        txt(c, money0(dailySalary), w * 2f / 3, y3, 17, A_TEXT, Paint.Align.CENTER, true);
        txt(c, "已工作", w / 3f, y3 + dp(24), 12, A_MUTED);
        txt(c, "距下班", w / 2f, y3 + dp(24), 12, A_MUTED);
        txt(c, "日薪", w * 2f / 3, y3 + dp(24), 12, A_MUTED);
    }

    // ================= 方案 B · 奶油轻享 =================
    private void drawCream(Canvas c, int w, int h) {
        p.setShader(new LinearGradient(0, 0, 0, h, new int[]{B_BG1, B_BG2}, null, Shader.TileMode.CLAMP));
        p.setStyle(Paint.Style.FILL); c.drawRect(0, 0, w, h, p); p.setShader(null);

        float m = dp(18);
        float cardTop = dp(24), cardH = Math.min(h * 0.36f, dp(340));
        roundRect(c, m, cardTop, w - m, cardTop + cardH, dp(22), B_CARD);
        txtLeft(c, "今日已到账", m + dp(20), cardTop + dp(40), 15, B_MUTED, false);
        bigAmount(c, money(amount), m + dp(16), cardTop + dp(148), w - 2 * m - dp(32), Paint.Align.LEFT, B_ORANGE);
        txtLeft(c, start + " → " + end, m + dp(20), cardTop + dp(188), 12, B_MUTED, false);
        float barY = cardTop + cardH - dp(44);
        roundRect(c, m + dp(20), barY, w - m - dp(20), barY + dp(10), dp(5), Color.parseColor("#EFE6D6"));
        float pw = (w - 2 * m - dp(40)) * (float) Math.max(0.02, progress);
        roundRect(c, m + dp(20), barY, m + dp(20) + pw, barY + dp(10), dp(5), B_ORANGE);
        txtLeft(c, "已完成 " + Math.round(progress * 100) + "%", m + dp(20), barY + dp(34), 12, B_MUTED, false);
        txt(c, "目标 " + money0(dailySalary), w - m - dp(20), barY + dp(34), 12, B_MUTED, Paint.Align.RIGHT, false);

        float gTop = cardTop + cardH + dp(24), gH = dp(110), gGap = dp(12);
        float gW = (w - 2 * m - 2 * gGap) / 3;
        String[] labels = {"每分钟", "每秒", "时薪"};
        String[] vals = {"¥" + String.format("%.2f", ratePerMin), "¥" + String.format("%.4f", ratePerSec), "¥" + String.format("%.0f", ratePerMin * 60) + "/h"};
        for (int i = 0; i < 3; i++) {
            float l = m + i * (gW + gGap);
            roundRect(c, l, gTop, l + gW, gTop + gH, dp(16), B_CARD);
            txt(c, vals[i], l + gW / 2, gTop + dp(50), 17, B_TEXT, Paint.Align.CENTER, true);
            txt(c, labels[i], l + gW / 2, gTop + dp(82), 12, B_MUTED);
        }
    }

    // ================= 方案 C · 流光看板 =================
    private void drawGlow(Canvas c, int w, int h) {
        p.setShader(new LinearGradient(0, 0, w, h, new int[]{C_BG1, Color.parseColor("#342A6E"), C_BG2}, null, Shader.TileMode.CLAMP));
        p.setStyle(Paint.Style.FILL); c.drawRect(0, 0, w, h, p); p.setShader(null);

        float m = dp(18);
        txtLeft(c, "今日已到账", m, dp(40), 15, C_MUTED, false);
        // 超大金额占满整行，成为绝对主体；baseline 下移避免压住标签
        bigAmount(c, money(amount), m - dp(2), dp(148), w - 2 * m, Paint.Align.LEFT, C_CYAN);
        txtLeft(c, start + " → " + end, m, dp(184), 12, C_MUTED, false);

        // 双环移到金额下方一行，居中排布；半径 dp(32)、间距 dp(80) > 直径 dp(64)，不重叠
        float r = dp(32), cy = dp(264), mid = w / 2f;
        drawRing(c, mid - dp(40), cy, r, timeProgress, C_CYAN, "工时");
        drawRing(c, mid + dp(40), cy, r, progress, C_PURPLE, "收入");

        // 数据网格：加高卡片、拉开行距，填满下半屏
        float gTop = dp(330), gH = Math.max(dp(96), (h - gTop - dp(24)) / 2f - dp(8)), gGap = dp(16);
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
            txtLeft(c, data[i][0], l + dp(16), t + gH * 0.35f, 13, C_MUTED, false);
            txtLeft(c, data[i][1], l + dp(16), t + gH * 0.72f, 22, C_TEXT, true);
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
        txt(c, Math.round(prog * 100) + "%", cx, cy + dp(2), 13, Color.WHITE, Paint.Align.CENTER, true);
        txt(c, label, cx, cy + r + dp(20), 11, C_MUTED);
    }
}
