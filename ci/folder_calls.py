#!/usr/bin/env python3
"""Makes tools/release/folder_calls.2dx: the folder names that the SIRIUS arcade's narrator never says, by a stock
synthetic voice with that announcer's kind of sound (a shout, thin low end, two echoes, a short room).

  pip install kokoro-onnx pyworld librosa soundfile
  python3 ci/folder_calls.py kokoro-v1.0.onnx voices-v1.0.bin    (Apache-2.0, github.com/thewh1teagle/kokoro-onnx)

No recording goes in: TONE is a third-octave curve, and the rest are numbers measured on how such calls sound.
"""
import struct
import subprocess
import sys
from pathlib import Path

import librosa
import numpy as np
import pyworld
from kokoro_onnx import Kokoro
from scipy.signal import butter, fftconvolve, sosfilt

RELEASE = Path(__file__).resolve().parents[1] / 'tools' / 'release'
sys.path.insert(0, str(RELEASE))
from arcade_voices import OTHER_CALLS  # noqa: E402

VOICE, SPEED, PITCH, MELODY = 'am_adam', 1.05, 270, 1.2     # Hz; the voice's own melody, widened
RATE, OUT = 24000, 22050
TEXT = {'favorite': 'Favorite!', 'oldver': 'Old version!', 'custom': 'Custom!', 'exhard': 'E X, hard clear!',
        'event': 'Parallel rotation!', 'resort': 'Resort anthem!', 'lincle': 'Linkle!', 'tricoro': 'Tree co row!',
        'spada': 'Spada!', 'pendual': 'Pendual!', 'copula': 'Copula!', 'sinobuz': 'Shinobooz!',
        'cannon_ballers': 'Cannon ballers!', 'rootage': 'Rootage!', 'heroic_verse': 'Heroic verse!',
        'bistrover': 'Bist rover!', 'casthour': 'Cast hour!', 'resident': 'Resident!', 'epolis': 'Eh poe liss!',
        'pinky_crush': 'Pinky crush!', 'sparkle_shower': 'Sparkle shower!', 'zinrai': 'Jin rye!'}
TONE = {80: -32, 100: -29, 125: -27, 160: -21, 200: -18, 250: -14, 315: -9, 400: -6, 500: -2, 630: -1, 800: -1, 1000: -2,
        1250: 0, 1600: 0, 2000: -1, 2500: -1, 3150: -1, 4000: -5, 5000: -5, 6300: -7, 8000: -18, 10000: -36}      # Hz: dB
FREQ = np.arange(1025) * RATE / 2048


def tone_of(y):
    power = np.abs(librosa.stft(y.astype(np.float32), n_fft=2048)) ** 2
    loud = power.sum(0)
    power = power[:, loud > loud.max() * .05].mean(1)
    db = np.array([10 * np.log10(power[(FREQ >= c / 1.19) & (FREQ <= c * 1.19)].mean() + 1e-12) for c in TONE])
    return db - db.max()


def spoken(voice, text):
    """The words at the shout's height, falling at the end."""
    y, _ = voice.create(text, voice=VOICE, speed=SPEED, lang='en-us')
    y = librosa.effects.trim(np.asarray(y, np.float64), top_db=35)[0].astype(np.float64)
    pitch, times = pyworld.harvest(y, RATE, f0_floor=60, f0_ceil=700)
    pitch = pyworld.stonemask(y, pitch, times, RATE)
    shape, noise = pyworld.cheaptrick(y, pitch, times, RATE), pyworld.d4c(y, pitch, times, RATE)
    voiced, along = pitch > 0, np.linspace(0, 1, len(pitch))
    raised = PITCH * (np.maximum(pitch, 1) / np.median(pitch[voiced])) ** MELODY * (1.06 - .16 * np.clip((along - .7) / .3, 0, 1))
    return pyworld.synthesize(np.clip(raised, 0, 680) * voiced, shape, noise, RATE)


def toned(y):
    gain = np.clip(np.array(list(TONE.values())) - tone_of(y), -24, 18)
    gain = np.interp(np.log(np.maximum(FREQ, 1)), np.log(list(TONE)), gain)
    gain -= gain[(FREQ > 600) & (FREQ < 3000)].mean()
    kernel = np.roll(np.fft.irfft(10 ** (gain / 20)), 1024) * np.hanning(2048)
    return fftconvolve(y, kernel)[1024:1024 + len(y)]


def pressed(y):
    loud = np.sqrt(fftconvolve(y ** 2, np.ones(480) / 480, 'same').clip(1e-10))
    y = y * (loud / loud.max()).clip(.02) ** -.45
    return y / np.abs(y).max()


def echoed(y, delay=.315, gain=.15, wet=.16, length=.5):
    tail = int(RATE * .95)
    out, band = np.r_[y, np.zeros(tail)], sosfilt(butter(2, (900, 5500), 'band', fs=RATE, output='sos'), y)
    for k in (1, 2):
        at = int(delay * k * RATE)
        n = min(len(band), len(out) - at)
        out[at:at + n] += 1.5 * gain ** k * band[:n]
    t = np.arange(int(RATE * length)) / RATE
    room = np.random.default_rng(3).normal(size=len(t)) * 10 ** (-3 * t / length) * (t > .012)
    room = fftconvolve(band, room / np.sqrt((room ** 2).sum()))[:len(out)]
    out[:len(room)] += wet * room
    return out


def wav(y):
    """MS ADPCM, as the arcades' own."""
    pcm = np.round(librosa.resample(y, orig_sr=RATE, target_sr=OUT) / np.abs(y).max() * 29000).clip(-32768, 32767).astype('<i2')
    run = subprocess.run(['ffmpeg', '-v', 'error', '-f', 's16le', '-ar', str(OUT), '-ac', '1', '-i', '-', '-c:a', 'adpcm_ms',
                          '-map_metadata', '-1', '-fflags', '+bitexact', '-f', 'wav', '-'], input=pcm.tobytes(), capture_output=True, check=True)
    data = bytearray(run.stdout)                              # a pipe's sizes are not known when its header goes out
    body = data.index(b'data')
    struct.pack_into('<I', data, 4, len(data) - 8)
    struct.pack_into('<I', data, body + 4, len(data) - body - 8)
    return bytes(data)


def main():
    voice = Kokoro(*sys.argv[1:3])
    sounds = [wav(echoed(pressed(toned(spoken(voice, TEXT[name]))))) for name in OTHER_CALLS]
    at, places, body = 0x48 + 4 * len(sounds), [], b''
    for s in sounds:
        places.append(at + len(body))
        body += struct.pack('<4s2I12x', b'2DX9', 24, len(s)) + s + bytes(-len(s) % 4)
    head = struct.pack('<16s2I48x', b'folder_calls', at, len(sounds))
    (RELEASE / 'folder_calls.2dx').write_bytes(head + struct.pack('<%dI' % len(places), *places) + body)


if __name__ == '__main__':
    main()
