# -*- coding: utf-8 -*-
"""Synthesize a coin-drop bouncing sound (metal disc hitting ground)."""
import numpy as np
import wave
import os

RATE = 44100
OUT = "C:/Users/Administrator/WorkBuddy/2026-11-30-16-18-31/src/assets/coin.wav"


def impact(start_sec, amplitude, base_freq, dur, decay):
    """One coin-ground impact: inharmonic metallic partials + noise transient."""
    n = int(RATE * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    # 金属圆盘的非谐波泛音比例（非整数倍 -> 金属质感）
    partials = [
        (1.00, 1.00),
        (1.72, 0.55),
        (2.51, 0.32),
        (3.43, 0.18),
        (4.31, 0.09),
    ]
    tone = np.zeros(n)
    for mult, amp in partials:
        tone += amp * np.sin(2 * np.pi * base_freq * mult * t + mult * 0.7)
    env = np.exp(-decay * t)
    attack = np.minimum(1.0, t / 0.0015)
    sig = tone * env * attack * amplitude
    # 撞击瞬态：极短的高频噪声（"咔"的质感）
    noise = np.random.default_rng(int(start_sec * 10000)).normal(0, 1, n)
    noise_env = np.exp(-decay * 3.5 * t)
    sig = sig + noise * noise_env * amplitude * 0.22
    # 放到时间轴
    buf = np.zeros(int(RATE * (start_sec + dur)) + 1)
    idx = int(RATE * start_sec)
    buf[idx:idx + n] += sig
    return buf


def build():
    rng = np.random.default_rng(7)
    total_dur = 1.3
    out = np.zeros(int(RATE * total_dur))

    # 弹跳序列：首次撞击最强，之后间隔递减、幅度递减、频率略升
    events = [
        # (起始秒, 幅度, 基频, 时长, 衰减)
        (0.000, 1.00, 2100, 0.30, 18),   # 第一次落地
        (0.130, 0.62, 2280, 0.22, 24),   # 弹跳1
        (0.235, 0.42, 2450, 0.18, 30),   # 弹跳2
        (0.315, 0.29, 2600, 0.14, 36),   # 弹跳3
        (0.378, 0.20, 2750, 0.11, 44),   # 弹跳4
        (0.428, 0.14, 2900, 0.09, 52),   # 弹跳5
        (0.468, 0.09, 3050, 0.07, 62),   # 弹跳6
        (0.500, 0.06, 3200, 0.05, 72),   # 弹跳7
    ]
    for start, amp, freq, dur, decay in events:
        seg = impact(start, amp, freq, dur, decay)
        out[:len(seg)] += seg

    # 轻微的地面反射回声
    delay = int(RATE * 0.045)
    echo = np.zeros_like(out)
    echo[delay:] = out[:-delay] * 0.12
    out = out + echo

    # 轻微随机音高扰动，避免机械感
    out = np.clip(out, -1.0, 1.0)
    pcm = (out * 32767).astype(np.int16)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with wave.open(OUT, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm.tobytes())
    print("coin written:", OUT, "duration=%.2fs" % (len(out) / RATE))


if __name__ == "__main__":
    build()
