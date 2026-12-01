# 今日薪资

> 把上班时间，换成看得见的钱。

一个"看着钱往上涨"的实时计薪小工具：填入日薪和上下班时间，软件会按**真实时钟**自动算出此刻应得的工资，金额每秒跳动；每达到设定的金额间隔，就播放到账音效并语音播报。

支持 **Windows** 和 **Android** 两个平台，功能一致。

![logo](output/logo/logo_512.png)

---

## 界面预览

![Windows 界面](output/screenshots/app-windows.png)

> 图示：日薪 200 元，08:00–19:00，17:47 时显示 ¥177.89，进度条已过 88%，到账音效选的是"金币落地"。

### Android 三套界面主题（可随时切换）

Android 版提供三套风格完全不同的主屏，在设置里「界面主题」下拉框选择，选完立即生效并保存：

| 主题 | 主屏形态 | 气质 |
|---|---|---|
| **金币主角** | 一枚大金币，币面是进度环，金额刻在币上 | 最贴合产品、最有情绪（默认） |
| **极简数字** | 纯黑底 + 巨大金额 + 一条细进度线 | 最克制、最像高级工具 |
| **仪表盘** | 精细刻度环 + 指针，金额嵌中央 | 专业工具感最强 |

三套主题共用同一套计薪逻辑，切换不影响当前金额。真机实拍：

| 金币主角 | 极简数字 | 仪表盘 |
|---|---|---|
| ![金币主题](output/screenshots/android-theme-coin.png) | ![极简主题](output/screenshots/android-theme-mini.png) | ![仪表盘主题](output/screenshots/android-theme-gauge.png) |

完整设计稿见 `design-demos/`（`dir-1/2/3.html` 是可交互原型，`spec.md` / `directions.md` 记录设计过程）。

---

## 功能特性

- **真实时钟计薪**：打开软件即按当前时间自动折算应得薪资，不从零开始。例如日薪 200 元、08:00–17:30（9.5 小时），16:35 打开会直接显示约 ¥180.70。
- **秒级跳动**：金额按秒实时刷新，直观感受"钱在涨"。
- **到账播报**：每满设定金额（默认 ¥10）播放音效并语音播报"已到账 X 元"。间隔可自定义，填 0 可关闭播报。
- **两种到账音效**：金币落地（硬币弹跳的清脆金属声）/ 拼多多叮咚，可在设置中切换，选完立即试听。
- **三套界面主题**（Android）：金币主角 / 极简数字 / 仪表盘，风格完全不同，随时切换不影响金额。
- **暂停 / 继续**：摸鱼时暂停，金额冻结；恢复后从冻结值继续，暂停时段不计入。
- **重置今日**：一键归零，从当前时刻重新计时。
- **设置自动保存**：日薪、上下班时间、播报间隔、音效、语音开关全部持久化，下次打开自动带出。
- **跨天自动归零**：新的一天自动重新计算，无需手动清空。
- **下班封顶**：到达下班时间后金额结算为全天日薪，不再增长。

---

## 下载安装

| 平台 | 文件 | 说明 |
|---|---|---|
| Windows | `output/windows/今日薪资.exe` | 单文件，双击即用，无需安装 Python，支持 Windows 7 及以上 |
| Android | `output/android/今日薪资.apk` | 支持 Android 5.0（API 21）及以上，下载后直接安装 |

> Android 13+ 首次启动会请求通知权限，允许后才能在通知栏看到计薪状态。
> APK 使用调试证书签名，可正常安装使用；若要上架应用商店需换正式签名证书。

---

## 使用说明

1. 首次打开，在设置区填写：
   - **日薪**：一天的总工资（元）
   - **上班时间 / 下班时间**：如 `08:00` / `17:30`
   - **播报间隔**：每满多少元播报一次（默认 10，填 0 关闭）
   - **到账音效**：金币落地 / 拼多多叮咚
   - **语音播报**：勾选后播报时同时朗读金额
2. 金额会立即按当前时间自动计算（无需点"开始"）。
3. 需要暂停时点"暂停计时"，恢复点"继续计时"。
4. 点"试听音效"可听当前选中的到账音效。

### 计薪规则

```
每秒薪资 = 日薪 ÷ (下班时间 − 上班时间)
当前金额 = 每秒薪资 × 已工作秒数
```

- "已工作秒数"按真实时钟计算，夹在上班与下班时间之间。
- 上班前为 0；到达下班时间结算为满额日薪；夜班（如下班时间小于上班时间）自动按跨天处理。
- 暂停期间金额冻结，恢复时用偏移量抵消暂停时段流逝的时钟，保证金额连续。

---

## 目录结构

```
.
├── README.md                    本说明文件
├── .gitignore                   忽略构建中间产物
├── output/                      打包产物（可直接使用的安装包）
│   ├── windows/今日薪资.exe      Windows 单文件程序
│   ├── android/今日薪资.apk      Android 安装包
│   ├── logo/                    图标（ico + 各密度 png）
│   ├── screenshots/             软件界面截图
│   └── (另有 design-demos/ 三主题设计稿)
└── src/                         源码
    ├── today_salary.py           Windows 版主程序（Python + Tkinter）
    ├── make_logo.py             图标生成脚本（Pillow）
    ├── make_chime.py            拼多多叮咚音效合成脚本
    ├── make_coin.py             金币落地音效合成脚本
    ├── app.ico / chime.wav / coin.wav   打包用资源
    └── android/
        ├── build_apk.py         Android 命令行构建脚本
        └── app/src/main/        Android 工程源码（Java + 资源）
            └── Java 含 MainActivity + MeterView（三主题绘制）
```

---

## 从源码构建

### 环境要求

- Python 3.12+（`pip install pillow numpy pyinstaller`）
- Java JDK 17+
- Android SDK（需安装 platform 35、build-tools 35.0.0）

### Windows 版

```bash
cd src
python make_logo.py      # 生成图标（可选，仓库已包含）
python make_chime.py     # 生成叮咚音效（可选）
python make_coin.py      # 生成金币音效（可选）

python -m PyInstaller --noconfirm --onefile --windowed --clean \
  --icon="app.ico" --add-data "app.ico;." --add-data "chime.wav;." \
  --add-data "coin.wav;." --name "今日薪资" today_salary.py

# 产物在 src/dist/今日薪资.exe
```

> 注意：本环境 `pyinstaller` 命令不在 PATH，需用 `python -m PyInstaller` 调用。

### Android 版

```bash
cd src/android
python build_apk.py

# 产物输出到 ../../output/android/今日薪资.apk
```

`build_apk.py` 直接调用 Android SDK 命令行工具（aapt2 → javac → d8 → zipalign → apksigner），无需 Gradle。首次构建会自动生成 debug 签名密钥。

---

## 版本记录

- **v1.3**：Android 三套界面主题（金币主角/极简数字/仪表盘）可切换
- **v1.2**：新增金币落地音效、音效可切换、试听按钮
- **v1.1**：改为真实时钟自动计薪、播报间隔可设置、设置持久化、叮咚音效
- **v1.0**：初始版本，双端计薪与播报

---

## 说明

语音播报依赖系统中文语音包：
- Windows：使用系统自带 SAPI（一般中文系统均有）
- Android：使用系统 TextToSpeech，首次可能需要下载中文语音数据

本项目为个人学习娱乐用途，音效为程序合成，非拼多多官方素材。
