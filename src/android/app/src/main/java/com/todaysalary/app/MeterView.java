package com.todaysalary.app;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.RadialGradient;
import android.graphics.Shader;
import android.view.MotionEvent;
import android.view.View;

/**
 * 主屏仪表盘：三套可切换主题
 * THEME_COIN   = 金币主角：币面进度环 + 金额刻在币上
 * THEME_MINI   = 极简数字：巨大金额 + 一条细进度线
 * THEME_GAUGE  = 仪表盘：刻度环 + 指针 + 金额嵌中央
 */
public class MeterView extends View {
    public static final String THEME_COIN = "金币主角";
    public static final String THEME_MINI = "极简数字";
    public static final String THEME_GAUGE = "仪表盘";

    private String theme = THEME_COIN;
    private double amount = 180.70;
    private double progress = 0.88;
    private boolean paused = false;
    private String start = "08:00", end = "17:30";
    private Runnable onTap;

    private Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
    private Paint gold = new Paint(Paint.ANTI_ALIAS_FLAG);
    private Paint goldDim = new Paint(Paint.ANTI_ALIAS_FLAG);

    public MeterView(Context c) {
        super(c);
        gold.setColor(Color.parseColor("#FFD75E"));
        goldDim.setColor(Color.parseColor("#8A5E06"));
        p.setColor(Color.WHITE);
    }

    public void setTheme(String t) { this.theme = t; invalidate(); }
    public String getTheme() { return theme; }
    public void setState(double amount, double progress, boolean paused, String start, String end) {
        this.amount = amount; this.progress = progress; this.paused = paused;
        this.start = start; this.end = end; invalidate();
    }
    public void setOnTap(Runnable r) { this.onTap = r; }

    @Override
    public boolean onTouchEvent(MotionEvent e) {
        if (e.getAction() == MotionEvent.ACTION_UP && onTap != null) onTap.run();
        return true;
    }

    private String fmt(double a) { return String.format(java.util.Locale.getDefault(), "¥%,.2f", a); }

    @Override
    protected void onDraw(Canvas c) {
        super.onDraw(c);
        int w = getWidth(), h = getHeight();
        if (w == 0 || h == 0) return;
        // 保护性兜底：任何绘制异常都不能让 App 闪退，降级为纯文字
        try {
            if (THEME_MINI.equals(theme)) drawMini(c, w, h);
            else if (THEME_GAUGE.equals(theme)) drawGauge(c, w, h);
            else drawCoin(c, w, h);
        } catch (Throwable t) {
            try {
                p.setShader(null);
                p.setStyle(Paint.Style.FILL);
                centerText(c, "今日已到账 " + fmt(amount), w / 2f, h / 2f,
                        dp(32), Color.parseColor("#FFD75E"));
            } catch (Throwable ignored) {}
        }
    }

    private void centerText(Canvas c, String text, float x, float y, float size, int color) {
        p.setTextAlign(Paint.Align.CENTER);
        p.setTextSize(size);
        p.setColor(color);
        c.drawText(text, x, y, p);
    }

    // ---------- 主题一：金币主角 ----------
    private void drawCoin(Canvas c, int w, int h) {
        float cx = w / 2f, cy = h / 2f - 10;
        float r = Math.min(w, h) * 0.34f;
        // 币厚度
        p.setStyle(Paint.Style.FILL);
        p.setColor(Color.parseColor("#966508"));
        c.drawCircle(cx, cy + 10, r, p);
        // 币面渐变（标准 6 参数构造：中心 + 半径 + 颜色数组）
        p.setShader(new RadialGradient(cx, cy, r,
                new int[]{Color.parseColor("#FFF0B8"), Color.parseColor("#FFD75E"),
                Color.parseColor("#D99A12")}, new float[]{0, .55f, 1}, Shader.TileMode.CLAMP));
        c.drawCircle(cx, cy, r, p);
        p.setShader(null);
        // 内圈
        p.setStyle(Paint.Style.STROKE);
        p.setColor(Color.parseColor("#B8800E"));
        p.setStrokeWidth(2);
        c.drawCircle(cx, cy, r * .88f, p);
        // 进度环
        p.setColor(Color.parseColor("#3A2806"));
        p.setStrokeWidth(10);
        c.drawCircle(cx, cy, r * .80f, p);
        p.setColor(Color.parseColor("#7A5200"));
        RectF arc = new RectF(cx - r * .80f, cy - r * .80f, cx + r * .80f, cy + r * .80f);
        c.drawArc(arc, -90, (float) (360 * progress), false, p);
        // 文字
        p.setStyle(Paint.Style.FILL);
        centerText(c, "今日已到账", cx, cy - r * .28f, dp(13), Color.parseColor("#7A5200"));
        centerText(c, fmt(amount), cx, cy + r * .12f, dp(Math.min(42, (int)(r * .36f))), Color.parseColor("#5C3D00"));
        centerText(c, start + " → " + end, cx, cy + r * .42f, dp(12), Color.parseColor("#8A5E06"));
    }

    // ---------- 主题二：极简数字 ----------
    private void drawMini(Canvas c, int w, int h) {
        float cx = w / 2f, cy = h / 2f - 30;
        centerText(c, "今 日 已 到 账", cx, cy - 60, dp(12), Color.parseColor("#6B7F9E"));
        centerText(c, fmt(amount), cx, cy + 30, dp(Math.min(66, (int)(w * .15f))), Color.parseColor("#FFD75E"));
        // 细进度线
        float lineW = w * .78f, x0 = cx - lineW / 2, y = cy + 90;
        p.setStyle(Paint.Style.FILL);
        p.setColor(Color.parseColor("#2A3448"));
        c.drawRect(x0, y, x0 + lineW, y + 2, p);
        p.setColor(Color.parseColor("#FFD75E"));
        c.drawRect(x0, y, x0 + lineW * (float) progress, y + 2, p);
        c.drawCircle(x0 + lineW * (float) progress, y + 1, dp(4), p);
        centerText(c, start + "   已过 " + Math.round(progress * 100) + "%   " + end, cx, y + 34, dp(12), Color.parseColor("#6B7F9E"));
        centerText(c, paused ? "— 已暂停 —" : "· 跟随时钟 · 计时中 ·", cx, y + 74, dp(12), paused ? Color.parseColor("#5DCAA5") : Color.parseColor("#FFD75E"));
    }

    // ---------- 主题三：仪表盘 ----------
    private void drawGauge(Canvas c, int w, int h) {
        float cx = w / 2f, cy = h / 2f - 20;
        float r = Math.min(w, h) * 0.36f;
        p.setStyle(Paint.Style.FILL);
        p.setColor(Color.parseColor("#0A0F14"));
        c.drawCircle(cx, cy, r + 20, p);
        // 底环
        p.setStyle(Paint.Style.STROKE);
        p.setColor(Color.parseColor("#1E2832"));
        p.setStrokeWidth(dp(13));
        c.drawCircle(cx, cy, r * .78f, p);
        // 进度环
        p.setColor(Color.parseColor("#FFD75E"));
        c.drawArc(new RectF(cx - r * .78f, cy - r * .78f, cx + r * .78f, cy + r * .78f),
                -90, (float) (360 * progress), false, p);
        // 刻度
        for (int i = 0; i < 60; i++) {
            double a = (i / 60.0) * 2 * Math.PI - Math.PI / 2;
            boolean major = i % 5 == 0;
            float r1 = r * (major ? .86f : .90f), r2 = r * .97f;
            p.setColor(i / 60.0 <= progress ? Color.parseColor("#FFD75E") : Color.parseColor("#2A3441"));
            p.setStrokeWidth(major ? dp(2.5f) : dp(1.2f));
            c.drawLine((float)(cx + r1 * Math.cos(a)), (float)(cy + r1 * Math.sin(a)),
                    (float)(cx + r2 * Math.cos(a)), (float)(cy + r2 * Math.sin(a)), p);
        }
        // 指针
        double pa = progress * 2 * Math.PI - Math.PI / 2;
        p.setColor(Color.WHITE);
        p.setStrokeWidth(dp(2));
        c.drawLine(cx, cy, (float)(cx + r * .58 * Math.cos(pa)), (float)(cy + r * .58 * Math.sin(pa)), p);
        p.setStyle(Paint.Style.FILL);
        c.drawCircle(cx, cy, dp(5), gold);
        // 文字
        centerText(c, "今日已到账", cx, cy - r * .40f, dp(12), Color.parseColor("#6B7F9E"));
        centerText(c, fmt(amount), cx, cy + r * .38f, dp(Math.min(34, (int)(r * .30f))), Color.parseColor("#FFD75E"));
        centerText(c, Math.round(progress * 100) + "% · " + start + " → " + end, cx, cy + r * 1.12f, dp(12), Color.parseColor("#8FA6C4"));
    }

    private float dp(float v) { return v * getResources().getDisplayMetrics().density; }
}
