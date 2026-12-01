package com.todaysalary.app;

import android.app.Activity;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.media.MediaPlayer;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.speech.tts.TextToSpeech;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.widget.ArrayAdapter;
import android.widget.Button;
import android.widget.CheckBox;
import android.widget.EditText;
import android.widget.Spinner;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import java.util.Calendar;
import java.util.Locale;

/**
 * 今日薪资 - Android 版
 * 计薪模型：金额 = 速率 × 已工作秒数(按真实时钟) + 偏移
 * 打开即显示当前时刻应得的钱；暂停冻结；重置归零。
 */
public class MainActivity extends Activity {
    private static final String PREF = "salary_pref";
    private SharedPreferences sp;
    private Handler handler = new Handler(Looper.getMainLooper());
    private TextToSpeech tts;
    private boolean ttsReady = false;
    private NotificationManager notifyMgr;

    private TextView rateLabel;
    private EditText salaryInput, startInput, endInput, intervalInput;
    private Spinner sfxSpinner, themeSpinner;
    private Button toggleBtn;
    private CheckBox voiceCheck;
    private MeterView meterView;

    private double dailySalary = 200;
    private int startSec = 8 * 3600, endSec = 18 * 3600;
    private int interval = 10;
    private double offset = 0;
    private boolean paused = false;
    private double pausedValue = 0;
    private int announced = 0;
    private boolean voiceOn = true;
    private String sfx = "金币落地";
    private String theme = MeterView.THEME_COIN;
    private String savedDate = "";
    private double rate = 0;

    private static final int NOTIFY_ID = 1001;
    private static final String CHANNEL_ID = "salary_channel";

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        sp = getSharedPreferences(PREF, MODE_PRIVATE);
        try {
            loadState();
            rate = calcRate();
            // 对齐播报档位，避免打开就补播
            announced = (int) (currentEarned() / Math.max(1, interval));
            saveState();
            buildUi();
        } catch (Throwable t) {
            // 启动兜底：任何异常都不闪退，显示错误便于定位
            showFallback(t);
            return;
        }
        try {
            tts = new TextToSpeech(this, status -> {
                if (status == TextToSpeech.SUCCESS) {
                    int r = tts.setLanguage(Locale.CHINA);
                    ttsReady = r != TextToSpeech.LANG_MISSING_DATA
                            && r != TextToSpeech.LANG_NOT_SUPPORTED;
                }
            });
            createChannel();
            notifyMgr = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU &&
                    checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS)
                            != android.content.pm.PackageManager.PERMISSION_GRANTED) {
                requestPermissions(new String[]{android.Manifest.permission.POST_NOTIFICATIONS}, 7);
            }
        } catch (Throwable ignored) {}
        handler.postDelayed(tickRunnable, 200);
    }

    /** 启动失败时的降级界面：显示错误原因，绝不闪退 */
    private void showFallback(Throwable t) {
        TextView tv = new TextView(this);
        String msg = t == null ? "未知错误" : t.toString();
        tv.setText("今日薪资启动遇到问题（不会闪退了）\n\n" + msg
                + "\n\n请把这段文字截图发给开发者，谢谢！");
        tv.setTextColor(Color.WHITE);
        tv.setTextSize(15);
        tv.setPadding(48, 120, 48, 48);
        tv.setBackgroundColor(Color.parseColor("#16233A"));
        setContentView(tv);
    }

    private String todayStr() {
        return new java.text.SimpleDateFormat("yyyy-MM-dd", Locale.getDefault())
                .format(new java.util.Date());
    }

    private void loadState() {
        String today = todayStr();
        savedDate = sp.getString("date", today);
        if (!today.equals(savedDate)) {
            // 跨天：保留设置，重置计薪状态
            dailySalary = sp.getFloat("salary", 200);
            startSec = sp.getInt("start", 8 * 3600);
            endSec = sp.getInt("end", 18 * 3600);
            interval = sp.getInt("interval", 10);
            voiceOn = sp.getBoolean("voice", true);
            sfx = sp.getString("sfx", "金币落地");
            theme = sp.getString("theme", MeterView.THEME_COIN);
            offset = 0;
            paused = false;
            pausedValue = 0;
            announced = 0;
            savedDate = today;
        } else {
            dailySalary = sp.getFloat("salary", 200);
            startSec = sp.getInt("start", 8 * 3600);
            endSec = sp.getInt("end", 18 * 3600);
            interval = sp.getInt("interval", 10);
            voiceOn = sp.getBoolean("voice", true);
            sfx = sp.getString("sfx", "金币落地");
            theme = sp.getString("theme", MeterView.THEME_COIN);
            offset = sp.getFloat("offset", 0);
            paused = sp.getBoolean("paused", false);
            pausedValue = sp.getFloat("pausedValue", 0);
            announced = sp.getInt("announced", 0);
        }
        if (interval < 0) interval = 0;
    }

    private void saveState() {
        sp.edit()
                .putString("date", savedDate)
                .putFloat("salary", (float) dailySalary)
                .putInt("start", startSec)
                .putInt("end", endSec)
                .putInt("interval", interval)
                .putBoolean("voice", voiceOn)
                .putString("sfx", sfx)
                .putString("theme", theme)
                .putFloat("offset", (float) offset)
                .putBoolean("paused", paused)
                .putFloat("pausedValue", (float) pausedValue)
                .putInt("announced", announced)
                .apply();
    }

    /** 已工作秒数。返回 long[] {worked, total} */
    private long[] workSeconds() {
        boolean night = endSec <= startSec;
        int total = endSec - startSec;
        if (night) total += 24 * 3600;
        Calendar cal = Calendar.getInstance();
        int cur = cal.get(Calendar.HOUR_OF_DAY) * 3600
                + cal.get(Calendar.MINUTE) * 60 + cal.get(Calendar.SECOND);
        int elapsed = cur - startSec;
        if (night && elapsed < 0) elapsed += 24 * 3600;
        int worked = Math.max(0, Math.min(total, elapsed));
        return new long[]{worked, total};
    }

    private double calcRate() {
        long[] wt = workSeconds();
        return wt[1] > 0 ? dailySalary / wt[1] : 0;
    }

    private double currentEarned() {
        if (paused) return pausedValue;
        long[] wt = workSeconds();
        // 已到/超过下班时间：直接结算整日薪资
        if (wt[1] > 0 && wt[0] >= wt[1]) return dailySalary;
        double raw = rate * wt[0] + offset;
        return Math.max(0, Math.min(dailySalary, raw));
    }

    private String fmtTime(int sec) {
        return String.format(Locale.getDefault(), "%02d:%02d", sec / 3600, (sec % 3600) / 60);
    }

    private int parseTime(String s) {
        try {
            String[] p = s.trim().split(":");
            int h = Integer.parseInt(p[0]), m = Integer.parseInt(p[1]);
            if (h >= 0 && h <= 23 && m >= 0 && m <= 59) return h * 3600 + m * 60;
        } catch (Exception ignored) {}
        return -1;
    }

    private LinearLayout field(String label, EditText input) {
        LinearLayout row = new LinearLayout(this);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setGravity(Gravity.CENTER_VERTICAL);
        TextView tv = new TextView(this);
        tv.setText(label);
        tv.setTextColor(Color.parseColor("#C9D6E8"));
        tv.setTextSize(14);
        tv.setMinWidth(200);
        row.addView(tv);
        input.setTextColor(Color.WHITE);
        input.setBackgroundColor(Color.parseColor("#16233A"));
        input.setTextSize(15);
        input.setPadding(16, 10, 16, 10);
        row.addView(input, new LinearLayout.LayoutParams(0,
                LinearLayout.LayoutParams.WRAP_CONTENT, 1));
        return row;
    }

    private void buildUi() {
        int pad = 44;
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(Color.parseColor("#16233A"));
        root.setPadding(pad, 48, pad, 36);

        TextView title = new TextView(this);
        title.setText("今日薪资");
        title.setTextColor(Color.parseColor("#FFD75E"));
        title.setTextSize(26);
        title.setGravity(Gravity.CENTER);
        root.addView(title);

        TextView sub = new TextView(this);
        sub.setText("把上班时间，换成看得见的钱");
        sub.setTextColor(Color.parseColor("#8FA6C4"));
        sub.setTextSize(13);
        sub.setGravity(Gravity.CENTER);
        sub.setPadding(0, 6, 0, 28);
        root.addView(sub);

        // 三套可切换主题的主屏仪表盘
        meterView = new MeterView(this);
        meterView.setTheme(theme);
        meterView.setOnTap(() -> toggle());
        root.addView(meterView, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 560));

        rateLabel = new TextView(this);
        rateLabel.setTextColor(Color.parseColor("#8FA6C4"));
        rateLabel.setTextSize(13);
        rateLabel.setGravity(Gravity.CENTER);
        rateLabel.setPadding(0, 0, 0, 20);
        root.addView(rateLabel);

        salaryInput = new EditText(this);
        salaryInput.setInputType(InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_FLAG_DECIMAL);
        salaryInput.setText(String.valueOf((int) dailySalary));
        startInput = new EditText(this);
        startInput.setText(fmtTime(startSec));
        endInput = new EditText(this);
        endInput.setText(fmtTime(endSec));
        intervalInput = new EditText(this);
        intervalInput.setInputType(InputType.TYPE_CLASS_NUMBER);
        intervalInput.setText(String.valueOf(interval));

        root.addView(field("日薪 (¥)", salaryInput));
        root.addView(field("上班时间", startInput));
        root.addView(field("下班时间", endInput));
        root.addView(field("播报间隔(¥)", intervalInput));

        LinearLayout sfxRow = new LinearLayout(this);
        sfxRow.setOrientation(LinearLayout.HORIZONTAL);
        sfxRow.setGravity(Gravity.CENTER_VERTICAL);
        TextView sfxLabel = new TextView(this);
        sfxLabel.setText("到账音效");
        sfxLabel.setTextColor(Color.parseColor("#C9D6E8"));
        sfxLabel.setTextSize(14);
        sfxLabel.setMinWidth(200);
        sfxRow.addView(sfxLabel);
        sfxSpinner = new Spinner(this);
        ArrayAdapter<String> sfxAdapter = new ArrayAdapter<>(this,
                android.R.layout.simple_spinner_item, new String[]{"金币落地", "拼多多叮咚"});
        sfxAdapter.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        sfxSpinner.setAdapter(sfxAdapter);
        sfxRow.addView(sfxSpinner, new LinearLayout.LayoutParams(0,
                LinearLayout.LayoutParams.WRAP_CONTENT, 1));
        root.addView(sfxRow);

        LinearLayout themeRow = new LinearLayout(this);
        themeRow.setOrientation(LinearLayout.HORIZONTAL);
        themeRow.setGravity(Gravity.CENTER_VERTICAL);
        TextView themeLabel = new TextView(this);
        themeLabel.setText("界面主题");
        themeLabel.setTextColor(Color.parseColor("#C9D6E8"));
        themeLabel.setTextSize(14);
        themeLabel.setMinWidth(200);
        themeRow.addView(themeLabel);
        themeSpinner = new Spinner(this);
        ArrayAdapter<String> themeAdapter = new ArrayAdapter<>(this,
                android.R.layout.simple_spinner_item,
                new String[]{MeterView.THEME_COIN, MeterView.THEME_MINI, MeterView.THEME_GAUGE});
        themeAdapter.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        themeSpinner.setAdapter(themeAdapter);
        themeRow.addView(themeSpinner, new LinearLayout.LayoutParams(0,
                LinearLayout.LayoutParams.WRAP_CONTENT, 1));
        root.addView(themeRow);
        themeSpinner.setOnItemSelectedListener(new android.widget.AdapterView.OnItemSelectedListener() {
            public void onItemSelected(android.widget.AdapterView<?> parent, View view, int pos, long id) {
                String selected = (String) themeSpinner.getSelectedItem();
                if (!selected.equals(theme)) {
                    theme = selected;
                    if (meterView != null) meterView.setTheme(theme);
                    saveState();
                }
            }
            public void onNothingSelected(android.widget.AdapterView<?> parent) {}
        });

        TextView hint = new TextView(this);
        hint.setText("间隔示例 5/10/20/50，填 0 关闭播报");
        hint.setTextColor(Color.parseColor("#7A93B5"));
        hint.setTextSize(12);
        hint.setGravity(Gravity.CENTER);
        hint.setPadding(0, 10, 0, 20);
        root.addView(hint);

        Button applyBtn = new Button(this);
        applyBtn.setText("应用设置");
        applyBtn.setBackgroundColor(Color.parseColor("#2A3D5A"));
        applyBtn.setTextColor(Color.WHITE);
        applyBtn.setOnClickListener(v -> applySettings());
        root.addView(applyBtn, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT));

        toggleBtn = new Button(this);
        toggleBtn.setTextColor(Color.parseColor("#1A2B45"));
        toggleBtn.setTextSize(16);
        toggleBtn.setOnClickListener(v -> toggle());
        root.addView(toggleBtn, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 130));

        Button previewBtn = new Button(this);
        previewBtn.setText("试听音效");
        previewBtn.setBackgroundColor(Color.parseColor("#2A3D5A"));
        previewBtn.setTextColor(Color.WHITE);
        previewBtn.setOnClickListener(v -> {
            sfx = (String) sfxSpinner.getSelectedItem();
            playChime();
        });
        root.addView(previewBtn, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT));

        Button resetBtn = new Button(this);
        resetBtn.setText("重置今日");
        resetBtn.setBackgroundColor(Color.parseColor("#2A3D5A"));
        resetBtn.setTextColor(Color.WHITE);
        resetBtn.setOnClickListener(v -> reset());
        root.addView(resetBtn, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT));

        voiceCheck = new CheckBox(this);
        voiceCheck.setText("到达间隔时语音播报");
        voiceCheck.setTextColor(Color.parseColor("#8FA6C4"));
        voiceCheck.setChecked(voiceOn);
        root.addView(voiceCheck);

        // 恢复音效与主题选择
        if ("拼多多叮咚".equals(sfx)) sfxSpinner.setSelection(1);
        else sfxSpinner.setSelection(0);
        if (MeterView.THEME_MINI.equals(theme)) themeSpinner.setSelection(1);
        else if (MeterView.THEME_GAUGE.equals(theme)) themeSpinner.setSelection(2);
        else themeSpinner.setSelection(0);

        ScrollView scroll = new ScrollView(this);
        scroll.setBackgroundColor(Color.parseColor("#16233A"));
        scroll.addView(root);
        setContentView(scroll);
        refreshUi();
    }

    private void applySettings() {
        try {
            dailySalary = Double.parseDouble(salaryInput.getText().toString());
        } catch (Exception e) {
            dailySalary = 200;
        }
        int s = parseTime(startInput.getText().toString());
        int e = parseTime(endInput.getText().toString());
        if (s < 0 || e < 0) {
            Toast.makeText(this, "时间格式应为 08:00", Toast.LENGTH_SHORT).show();
            return;
        }
        try {
            interval = Integer.parseInt(intervalInput.getText().toString().trim());
            if (interval < 0) interval = 0;
        } catch (Exception ex) {
            interval = 10;
        }
        startSec = s;
        endSec = e;
        salaryInput.setText(String.valueOf((int) dailySalary));
        startInput.setText(fmtTime(s));
        endInput.setText(fmtTime(e));
        intervalInput.setText(String.valueOf(interval));
        voiceOn = voiceCheck.isChecked();
        sfx = (String) sfxSpinner.getSelectedItem();
        offset = 0;
        rate = calcRate();
        announced = (int) (currentEarned() / Math.max(1, interval));
        if (paused) pausedValue = currentEarned();
        saveState();
        refreshUi();
        Toast.makeText(this, "设置已保存", Toast.LENGTH_SHORT).show();
    }

    private void toggle() {
        if (paused) {
            offset = pausedValue - rate * workSeconds()[0];
            paused = false;
            if (notifyMgr != null) notifyMgr.cancel(NOTIFY_ID);
        } else {
            pausedValue = currentEarned();
            paused = true;
            if (notifyMgr != null) notifyMgr.notify(NOTIFY_ID, buildNotify());
        }
        saveState();
        refreshUi();
    }

    private void reset() {
        offset = -rate * workSeconds()[0];
        paused = false;
        pausedValue = 0;
        announced = 0;
        saveState();
        refreshUi();
    }

    private final Runnable tickRunnable = new Runnable() {
        @Override
        public void run() {
            try {
                tickBody();
            } catch (Throwable ignored) {
                // 单次刷新异常不能让 App 闪退，下一轮继续
            }
            handler.postDelayed(this, 200);
        }

        private void tickBody() {
            if (!savedDate.equals(todayStr())) {
                dailySalary = sp.getFloat("salary", 200);
                startSec = sp.getInt("start", 8 * 3600);
                endSec = sp.getInt("end", 18 * 3600);
                interval = sp.getInt("interval", 10);
                voiceOn = sp.getBoolean("voice", true);
                sfx = sp.getString("sfx", "金币落地");
                theme = sp.getString("theme", MeterView.THEME_COIN);
                offset = 0; paused = false; pausedValue = 0; announced = 0;
                savedDate = todayStr();
                rate = calcRate();
                if (meterView != null) meterView.setTheme(theme);
                salaryInput.setText(String.valueOf((int) dailySalary));
                startInput.setText(fmtTime(startSec));
                endInput.setText(fmtTime(endSec));
                intervalInput.setText(String.valueOf(interval));
                sfxSpinner.setSelection("拼多多叮咚".equals(sfx) ? 1 : 0);
                themeSpinner.setSelection(MeterView.THEME_MINI.equals(theme) ? 1 :
                        MeterView.THEME_GAUGE.equals(theme) ? 2 : 0);
            }
            if (!paused && interval > 0) {
                int level = (int) (currentEarned() / interval);
                if (level > announced) {
                    announced = level;
                    saveState();
                    announce(level * interval);
                }
            }
            refreshUi();
            saveState();
        }
    };

    private void playChime() {
        try {
            int res = "拼多多叮咚".equals(sfx) ? R.raw.chime : R.raw.coin;
            MediaPlayer mp = MediaPlayer.create(this, res);
            if (mp != null) {
                mp.setVolume(0.9f, 0.9f);
                mp.setOnCompletionListener(MediaPlayer::release);
                mp.start();
            }
        } catch (Exception ignored) {}
    }

    private void announce(int amount) {
        playChime();
        if (voiceOn && ttsReady && tts != null) {
            tts.speak("已到账 " + amount + " 元", TextToSpeech.QUEUE_FLUSH, null, "salary");
        }
    }

    private void refreshUi() {
        long[] wt = workSeconds();
        double prog = wt[1] > 0 ? (double) wt[0] / wt[1] : 0;
        if (meterView != null) {
            meterView.setState(currentEarned(), prog, paused,
                    fmtTime(startSec), fmtTime(endSec));
        }
        rateLabel.setText(String.format(Locale.getDefault(),
                "每秒 ¥%.4f   ·   每分钟 ¥%.2f", rate, rate * 60));
        toggleBtn.setText(paused ? "继续计时" : "暂停计时");
        toggleBtn.setBackgroundColor(Color.parseColor(paused ? "#5DCAA5" : "#FFD75E"));
    }

    private void createChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            NotificationChannel ch = new NotificationChannel(CHANNEL_ID, "今日薪资",
                    NotificationManager.IMPORTANCE_LOW);
            ch.setDescription("后台计薪状态");
            getSystemService(NotificationManager.class).createNotificationChannel(ch);
        }
    }

    private Notification buildNotify() {
        Intent intent = new Intent(this, MainActivity.class);
        PendingIntent pi = PendingIntent.getActivity(this, 0, intent,
                PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        Notification.Builder b;
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            b = new Notification.Builder(this, CHANNEL_ID);
        } else {
            b = new Notification.Builder(this);
        }
        b.setSmallIcon(android.R.drawable.ic_menu_edit)
                .setContentTitle("今日薪资")
                .setContentText(String.format(Locale.getDefault(),
                        "已到账 ¥%,.0f  ·  %s", currentEarned(), paused ? "已暂停" : "计时中"))
                .setContentIntent(pi)
                .setOngoing(true);
        return b.build();
    }

    @Override
    protected void onDestroy() {
        saveState();
        if (tts != null) tts.shutdown();
        super.onDestroy();
    }
}
