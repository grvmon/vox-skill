#!/usr/bin/env python3
"""
Build broadcast-grade UHNI master audio track (35.80s) around the user's uploaded VO
with ultra-detailed physical architectural foley, subtle D-minor9 cello/piano underscore,
sidechain voice ducking, and -14.0 LUFS EBU R128 loudness normalization.
"""

import json
import math
import subprocess
import wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent
AUDIO_DIR = ROOT / "audio"
VO_RAW = AUDIO_DIR / "vo_raw.mp3"
VO_48K = AUDIO_DIR / "vo_48k.wav"
OUT_WAV = AUDIO_DIR / "master_hni_35s.wav"
CUES_JSON = ROOT / "cues.json"

SR = 48000
DURATION = 35.80
TOTAL_SAMPLES = int(round(DURATION * SR))

VERIFIED_PHRASES = [
    (0.00, 1.81, "We run a 69-point check"),
    (2.26, 4.42, "before you buy or invest in Bengaluru."),
    (5.10, 7.88, "Most real estate buyers and investors in Bengaluru"),
    (8.07, 10.34, "miss the red flags hiding in the fine print."),
    (10.94, 12.00, "The wrong location."),
    (12.55, 14.06, "A price that's too high."),
    (14.58, 15.88, "Hidden legal problems."),
    (16.35, 18.77, "That's why we built a due diligence approach,"),
    (18.96, 20.83, "from real on-ground research."),
    (21.30, 22.50, "For the next 30 days"),
    (22.77, 24.72, "we're decoding Bengaluru real estate,"),
    (24.90, 25.78, "one lesson a day,"),
    (26.10, 28.44, "so you make your property decision with clarity"),
    (28.84, 29.77, "not guesswork."),
    (30.25, 32.15, "Follow Acre & Key for Day 1."),
    (32.67, 34.81, "Bengaluru's Home Buyer Concierge."),
]


def load_audio_48k_stereo(path: Path) -> np.ndarray:
    tmp = AUDIO_DIR / f"_tmp_{path.stem}.wav"
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(path),
            "-ar", str(SR), "-ac", "2", "-sample_fmt", "s16", str(tmp),
        ],
        check=True,
    )
    with wave.open(str(tmp), "rb") as wf:
        frames = wf.readframes(wf.getnframes())
        arr = np.frombuffer(frames, dtype=np.int16).astype(np.float64) / 32768.0
    tmp.unlink(missing_ok=True)
    return arr.reshape(-1, 2)


def prep_vo():
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(VO_RAW),
            "-af", "highpass=f=75,equalizer=f=3100:t=q:w=1.4:g=1.6,acompressor=threshold=-18dB:ratio=2.0:attack=8:release=120",
            "-ar", str(SR), "-ac", "2", "-sample_fmt", "s16", str(VO_48K),
        ],
        check=True,
    )
    vo = load_audio_48k_stereo(VO_48K)
    buf = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float64)
    n = min(len(vo), TOTAL_SAMPLES)
    buf[:n] = vo[:n]
    return buf


def build_cues_from_energy():
    cues = []
    for p_idx, (t0, t1, text) in enumerate(VERIFIED_PHRASES):
        words = text.split()
        weights = []
        for w in words:
            clean = w.strip(".,'\"&")
            wt = max(2.2, len(clean) * 0.85 + (1.8 if "-" in clean or clean.isdigit() else 0.0))
            if w.endswith((",", ".")):
                wt += 1.4
            weights.append(wt)
        total_w = sum(weights)
        cur = t0
        span = max(0.25, t1 - t0)
        phrase_words = []
        for w, wt in zip(words, weights):
            dur = span * (wt / total_w)
            phrase_words.append({"w": w, "s": round(cur, 3), "e": round(cur + dur, 3)})
            cur += dur
        cues.append({"id": f"S{p_idx+1:02d}", "s": t0, "e": t1, "text": text, "words": phrase_words})
    CUES_JSON.write_text(json.dumps(cues, indent=2))


def place_mono(mix: np.ndarray, sig: np.ndarray, t_sec: float, gain: float, pan: float = 0.5):
    i0 = int(t_sec * SR)
    n = min(len(sig), TOTAL_SAMPLES - i0)
    if i0 < 0 or n <= 0:
        return
    g_l = gain * math.cos(pan * math.pi * 0.5) * 1.414
    g_r = gain * math.sin(pan * math.pi * 0.5) * 1.414
    mix[i0:i0 + n, 0] += sig[:n] * g_l
    mix[i0:i0 + n, 1] += sig[:n] * g_r


def synth_uhni_score() -> np.ndarray:
    t = np.arange(TOTAL_SAMPLES, dtype=np.float64) / SR
    bed = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float64)
    rng = np.random.default_rng(42)

    # Subtle physical studio room tone (-52 dB warm air) so transitions never sound synthetic
    room = rng.normal(0.0, 0.0022, TOTAL_SAMPLES)
    # 1-pole lowpass warmth (~700 Hz)
    lp = np.zeros(TOTAL_SAMPLES, dtype=np.float64)
    alpha_lp = 0.085
    c = 0.0
    for i in range(TOTAL_SAMPLES):
        c += alpha_lp * (room[i] - c)
        lp[i] = c
    bed[:, 0] += lp
    bed[:, 1] += np.roll(lp, 19)

    sections = [
        (0.0, 10.7, [73.42, 146.83, 220.00, 261.63, 329.63]),   # Dm9
        (10.7, 16.3, [58.27, 116.54, 174.61, 220.00, 293.66]),  # BbMaj7 risk shift
        (16.3, 28.6, [65.41, 130.81, 196.00, 246.94, 293.66]),  # C6/9 warm resolution build
        (28.6, 35.8, [73.42, 146.83, 220.00, 277.18, 329.63]),  # DMaj9 confident resolve
    ]
    for s0, s1, freqs in sections:
        i0 = int(s0 * SR)
        i1 = min(TOTAL_SAMPLES, int(s1 * SR))
        st = t[i0:i1] - s0
        seg_len = i1 - i0
        env = np.ones(seg_len, dtype=np.float64)
        fade_in = min(int(0.60 * SR), seg_len // 3)
        fade_out = min(int(0.75 * SR), seg_len // 3)
        env[:fade_in] = np.linspace(0.0, 1.0, fade_in)
        env[-fade_out:] = np.linspace(1.0, 0.0, fade_out)

        chord = np.zeros(seg_len, dtype=np.float64)
        for k, f in enumerate(freqs):
            amp = 0.22 / (1.0 + 0.5 * k)
            chord += amp * np.sin(2.0 * np.pi * f * st) * 0.78
            chord += amp * 0.22 * np.sin(2.0 * np.pi * (f * 2.0) * st)
        lfo = 0.86 + 0.14 * np.sin(2.0 * np.pi * 0.24 * st)
        bed[i0:i1, 0] += chord * env * lfo
        bed[i0:i1, 1] += chord * env * (1.0 / lfo) * 0.96

    pulse_times = np.arange(0.30, 34.0, 0.6667)
    arp_notes = [293.66, 329.63, 349.23, 440.00, 329.63, 392.00, 440.00, 523.25]
    for idx, pt in enumerate(pulse_times):
        f = arp_notes[idx % len(arp_notes)]
        if pt >= 28.8:
            f = [293.66, 369.99, 440.00, 587.33][idx % 4]
        i0 = int(pt * SR)
        plen = min(int(1.2 * SR), TOTAL_SAMPLES - i0)
        if plen <= 0:
            break
        lt = np.arange(plen, dtype=np.float64) / SR
        strike = np.sin(2.0 * np.pi * f * lt) * np.exp(-lt * 4.2) + 0.25 * np.sin(2.0 * np.pi * (f * 2.0) * lt) * np.exp(-lt * 8.0)
        strike *= 0.10 * (1.0 - np.exp(-lt * 120.0))
        pan_l = 0.45 + 0.15 * math.sin(idx * 0.9)
        bed[i0:i0 + plen, 0] += strike * pan_l
        bed[i0:i0 + plen, 1] += strike * (1.0 - pan_l)

    tail = int(1.3 * SR)
    bed[-tail:, :] *= np.linspace(1.0, 0.0, tail)[:, None]
    return bed


def add_detailed_sfx(mix: np.ndarray):
    rng = np.random.default_rng(108)

    # Recorded tactile Vox SFX samples
    sample_events = [
        ("sfx_sheet.mp3", 2.22, 0.24),
        ("sfx_slide.mp3", 4.66, 0.26),
        ("sfx_sheet.mp3", 5.12, 0.22),
        ("sfx_marker.mp3", 8.52, 0.22),
        ("sfx_marker.mp3", 9.35, 0.20),
        ("sfx_marker.mp3", 9.98, 0.22),
        ("sfx_slide.mp3", 10.50, 0.22),
        ("sfx_type.mp3", 10.90, 0.24),
        ("sfx_slide.mp3", 12.16, 0.22),
        ("sfx_type.mp3", 12.52, 0.24),
        ("sfx_slide.mp3", 14.20, 0.22),
        ("sfx_slap.mp3", 14.54, 0.26),
        ("sfx_slide.mp3", 16.02, 0.25),
        ("sfx_slide.mp3", 20.94, 0.25),
        ("sfx_sheet.mp3", 21.92, 0.22),
        ("sfx_sheet.mp3", 22.88, 0.20),
        ("sfx_sheet.mp3", 23.82, 0.20),
        ("sfx_sheet.mp3", 24.90, 0.22),
        ("sfx_slide.mp3", 25.82, 0.22),
        ("sfx_marker.mp3", 28.84, 0.28),
        ("sfx_slide.mp3", 29.92, 0.26),
        ("sfx_slap.mp3", 32.60, 0.20),
    ]
    cache = {}
    for fname, t_sec, gain in sample_events:
        fpath = AUDIO_DIR / fname
        if not fpath.exists():
            continue
        if fname not in cache:
            cache[fname] = load_audio_48k_stereo(fpath)
        clip = cache[fname]
        i0 = int(t_sec * SR)
        n = min(len(clip), TOTAL_SAMPLES - i0)
        if n > 0:
            mix[i0:i0 + n] += clip[:n] * gain

    # 1) Scene 1: Mechanical brass odometer ratchets scrolling 00 -> 69 (0.12s -> 0.84s)
    for k in range(10):
        tk = 0.14 + k * 0.068
        lt = np.arange(int(0.028 * SR), dtype=np.float64) / SR
        freq = 1400 + k * 90
        tick = (np.sin(2 * np.pi * freq * lt) * 0.5 + rng.normal(0, 0.35, len(lt))) * np.exp(-lt * 190.0)
        place_mono(mix, tick, tk, 0.08 + (0.04 if k == 9 else 0.0), pan=0.48)

    # Brass lock chime at 0.84s when "69" lands
    lt_lock = np.arange(int(0.32 * SR), dtype=np.float64) / SR
    lock_tone = (np.sin(2 * np.pi * 880 * lt_lock) + 0.5 * np.sin(2 * np.pi * 1320 * lt_lock)) * np.exp(-lt_lock * 14.0)
    place_mono(mix, lock_tone, 0.84, 0.10, pan=0.45)

    # 2) Subtle paper-whoosh air sweeps on major camera glides (4.65, 10.50, 16.00, 20.94, 29.90)
    for ts in [4.65, 10.50, 16.00, 20.94, 29.90]:
        sw_len = int(0.42 * SR)
        st = np.arange(sw_len, dtype=np.float64) / SR
        w_env = np.sin(np.pi * st / 0.42) ** 1.4
        noise = rng.normal(0.0, 1.0, sw_len)
        # Smooth resonant airflow sweep
        bp = np.zeros(sw_len)
        s1 = s2 = 0.0
        for i in range(sw_len):
            s1 += 0.11 * (noise[i] - s1)
            s2 += 0.025 * (s1 - s2)
            bp[i] = (s1 - s2) * w_env[i]
        place_mono(mix, bp, ts, 0.20, pan=0.52)

    # 3) Scene 2: Optical glass loupe focus ping & slide (7.90s, 8.95s, 9.70s)
    for t_loupe, pan_p in [(7.90, 0.56), (9.00, 0.62), (9.72, 0.58)]:
        lt = np.arange(int(0.14 * SR), dtype=np.float64) / SR
        clink = (np.sin(2 * np.pi * 2240 * lt) + 0.4 * np.sin(2 * np.pi * 3360 * lt)) * np.exp(-lt * 42.0)
        place_mono(mix, clink, t_loupe, 0.06, pan=pan_p)

    # 4) Scene 3A/3B/3C: Crisp wooden desk thuds / mechanical camera shutter taps
    for t_tap, pan_p, hz in [(10.92, 0.42, 92.0), (12.52, 0.50, 86.0), (14.54, 0.58, 78.0)]:
        lt = np.arange(int(0.14 * SR), dtype=np.float64) / SR
        thud = np.sin(2 * np.pi * (hz * np.exp(-lt * 10.0)) * lt) * np.exp(-lt * 32.0)
        shutter = rng.normal(0, 0.35, len(lt)) * np.exp(-lt * 210.0)
        place_mono(mix, thud + shutter, t_tap, 0.24, pan=pan_p)

    # 5) Scene 3C Heavy Rubber Stamp THUMP ("ENCUMBRANCE FLAGGED" @ 15.18s)
    lt_st = np.arange(int(0.28 * SR), dtype=np.float64) / SR
    stamp_body = np.sin(2 * np.pi * (68.0 * np.exp(-lt_st * 8.0)) * lt_st) * np.exp(-lt_st * 18.0)
    stamp_snap = rng.normal(0, 0.45, len(lt_st)) * np.exp(-lt_st * 140.0)
    place_mono(mix, stamp_body + stamp_snap, 15.18, 0.42, pan=0.48)

    # 6) Scene 4: 4 Fountain-pen verification ticks + clean brass bell harmonics
    chk_notes = [587.33, 659.25, 739.99, 880.00]
    for idx, t_chk in enumerate([17.30, 18.20, 19.10, 19.85]):
        lt = np.arange(int(0.18 * SR), dtype=np.float64) / SR
        pen = rng.normal(0, 0.4, len(lt)) * np.exp(-lt * 160.0)
        ping = np.sin(2 * np.pi * chk_notes[idx] * lt) * np.exp(-lt * 26.0) * 0.45
        place_mono(mix, pen + ping, t_chk, 0.14, pan=0.38 + idx * 0.08)

    # 7) Scene 5B: Clarity octave chime (27.80s) + Bold red-marker stroke (28.86s)
    lt_cl = np.arange(int(0.55 * SR), dtype=np.float64) / SR
    clar = (np.sin(2 * np.pi * 587.33 * lt_cl) + 0.55 * np.sin(2 * np.pi * 1174.66 * lt_cl)) * np.exp(-lt_cl * 6.5)
    place_mono(mix, clar, 27.80, 0.11, pan=0.50)

    lt_sl = np.arange(int(0.32 * SR), dtype=np.float64) / SR
    grit = rng.normal(0, 1.0, len(lt_sl)) * np.sin(np.pi * lt_sl / 0.32)
    scratch = np.diff(grit, prepend=0) * 0.55
    place_mono(mix, scratch, 28.86, 0.20, pan=0.50)

    # 8) Scene 6 Closer: Brass key metallic clink (30.80s) + Deep Obsidian Vault Resolve (32.62s)
    lt_key = np.arange(int(0.28 * SR), dtype=np.float64) / SR
    key_bell = (np.sin(2 * np.pi * 2460 * lt_key) + 0.6 * np.sin(2 * np.pi * 3890 * lt_key) + 0.3 * np.sin(2 * np.pi * 5120 * lt_key)) * np.exp(-lt_key * 22.0)
    place_mono(mix, key_bell, 30.82, 0.09, pan=0.52)

    lt_res = np.arange(int(2.6 * SR), dtype=np.float64) / SR
    res_chord = (
        0.55 * np.sin(2 * np.pi * 73.42 * lt_res)
        + 0.35 * np.sin(2 * np.pi * 146.83 * lt_res)
        + 0.25 * np.sin(2 * np.pi * 220.00 * lt_res)
        + 0.18 * np.sin(2 * np.pi * 369.99 * lt_res)
    ) * (1.0 - np.exp(-lt_res * 35.0)) * np.exp(-lt_res * 1.15)
    place_mono(mix, res_chord, 32.62, 0.28, pan=0.50)


def main():
    vo = prep_vo()
    build_cues_from_energy()
    bed = synth_uhni_score()

    vo_abs = np.abs(vo.mean(axis=1))
    env = np.zeros(TOTAL_SAMPLES, dtype=np.float64)
    cur = 0.0
    a_coef = math.exp(-1.0 / (0.045 * SR))
    r_coef = math.exp(-1.0 / (0.280 * SR))
    for i in range(TOTAL_SAMPLES):
        v = vo_abs[i]
        coef = a_coef if v > cur else r_coef
        cur = coef * cur + (1.0 - coef) * v
        env[i] = cur
    duck = 1.0 - 0.78 * np.clip(env / 0.045, 0.0, 1.0)

    mix = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float64)
    mix += vo * 1.12
    mix += bed * (0.28 * duck[:, None])
    add_detailed_sfx(mix)

    peak = np.abs(mix).max()
    if peak > 0.92:
        mix *= (0.90 / peak)

    raw_mix = AUDIO_DIR / "_raw_mix.wav"
    pcm = np.clip(mix * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(raw_mix), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(raw_mix),
            "-af", "loudnorm=I=-14.0:TP=-1.5:LRA=6.0",
            "-ar", str(SR), "-ac", "2", "-sample_fmt", "s16", str(OUT_WAV),
        ],
        check=True,
    )
    raw_mix.unlink(missing_ok=True)
    VO_48K.unlink(missing_ok=True)
    print("Master UHNI SFX audio built:", OUT_WAV)


if __name__ == "__main__":
    main()
