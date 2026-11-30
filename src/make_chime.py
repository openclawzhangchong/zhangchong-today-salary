# -*- coding: utf-8 -*-
"""Synthesize a Pinduoduo-style 'ding-dong' cash arrival chime (high -> low)."""
import numpy as np
import wave
import os

RATE = 44100
OUT = "C:/Users/Administrator/WorkBuddy/2026-11-30-16-18-31/src/assets/chime.wav"


def bell(freq, dur, harmonics, decay, gain=1.0):
    """A bell-like tone: fundamental + inharmonic partials, exponential decay."""
    t = np.linspace(0, dur, int(RATE * dur), endpoint=False)
    tone = np.zeros_like(t)
    for mult, amp in harmonics:
        tone += amp * np.sin(2 * np.pi * freq * mult * t)
    env = np.exp(-decay * t)
    # soft attack to avoid click
    attack = np.minimum(1.0, t / 0.004)
    return (tone * env * attack * gain).astype(np.float64)


def build():
    harmonics = [
        (1.00, 1.00),   # fundamental
        (2.00, 0.45),   # octave
        (2.76, 0.28),   # inharmonic partial -> bell timbre
        (5.40, 0.12),
    ]

    # "叮" - high note (E6 ~ 1318Hz), short and bright
    ding = bell(1318.5, 0.32, harmonics, decay=9.0, gain=0.9)
    # "咚" - lower note (A5 ~ 880Hz), a bit longer and fuller
    dong = bell(880.0, 0.55, harmonics, decay=6.5, gain=1.0)

    gap = np.zeros(int(RATE * 0.13))
    wave_data = np.concatenate([ding, gap, dong])

    # light echo to give it a "cash register / notification" space
    echo = np.zeros_like(wave_data)
    delay = int(RATE * 0.09)
    echo[delay:] = wave_data[:-delay] * 0.18
    wave_data = wave_data + echo

    wave_data = np.clip(wave_data, -1.0, 1.0)
    pcm = (wave_data * 32767).astype(np.int16)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with wave.open(OUT, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm.tobytes())
    print("chime written:", OUT, "duration=%.2fs" % (len(wave_data) / RATE))


if __name__ == "__main__":
    build()
