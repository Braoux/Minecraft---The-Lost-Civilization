"""Generate an original 32-second quiet home/return musical ambience.

Three local author WAV files (one harmonic stem, one sparse instrument stem,
one audition mix). All tones and envelopes are original procedural synthesis;
no microphone, samples, song, third-party sound library, network, OS playback,
Minecraft, resource pack or automatic activation. NumPy only for arrays.
"""
from pathlib import Path
import math
import os
import wave
import argparse
import hashlib
import numpy as np

RATE = 32000
SECONDS = 32
N = RATE * SECONDS
# 8-bar original score. Soft open-voiced harmonies, no borrowed melody or
# external recording. MIDI numbering is used only as pitch notation.
HARMONIES = (
    (0.0, (50, 57, 64, 66, 71)),      # D3 A3 E4 F#4 B4
    (8.0, (47, 54, 61, 62, 69)),     # B2 F#3 C#4 D4 A4
    (16.0, (43, 50, 66, 69, 73)),   # G2 D3 F#4 A4 C#5
    (24.0, (52, 57, 59, 62, 64)),   # E3 A3 B3 D4 E4
)
PLUCKS = (
    (2.36,74,.064,-.18), (5.82,71,.038,.18),
    (8.91,69,.064,.03), (12.27,73,.046,-.25),
    (15.36,66,.037,.27), (18.64,76,.056,-.12),
    (21.71,73,.042,.22), (25.17,71,.061,-.19),
    (28.86,64,.041,.09), (30.48,69,.030,.20),
)


def hz(note):
    return 440.0 * 2.0 ** ((note - 69) / 12.0)


def place(dst, start, mono, amplitude, pan):
    ix = (round(start * RATE) + np.arange(len(mono))) % N
    left = math.sqrt((1.0 - pan) / 2.0)
    right = math.sqrt((1.0 + pan) / 2.0)
    # Notes shorter than the loop imply unique circular indices.
    dst[ix, 0] += mono * amplitude * left
    dst[ix, 1] += mono * amplitude * right


def pad(note, phase):
    t = np.arange(12 * RATE, dtype=np.float64) / RATE
    f = hz(note)
    envelope = np.sin(np.pi * np.arange(len(t)) / (len(t)-1)) ** 2
    # Soft resonant body, slight time-varying harmonic amplitude and slow
    # phase drift; avoid hard digital attack or a sawtooth wash.
    y = (np.sin(2*np.pi*f*t + phase)
         + .21*np.sin(2*np.pi*f*2*t + .43 + phase)
         + .085*np.sin(2*np.pi*f*3*t + .9 + phase))
    y += .065*np.sin(2*np.pi*f*.998*t + .7 + phase)
    y *= .92 + .08*np.sin(2*np.pi*.17*t+phase)
    return y * envelope


def pluck(note):
    t = np.arange(round(3.0 * RATE), dtype=np.float64) / RATE
    f = hz(note)
    attack = np.minimum(1, t / .026)
    tail = np.minimum(1, np.maximum(0,(3-t)/.22))
    # Modal decay of a soft, plucked wooden/keyed instrument, with a slight
    # inharmonic overtone; no samples and no external impulse response.
    y=(np.sin(2*np.pi*f*t)*np.exp(-2.2*t)
       + .32*np.sin(2*np.pi*f*2.002*t+.31)*np.exp(-4.3*t)
       + .13*np.sin(2*np.pi*f*3.012*t+.77)*np.exp(-6.3*t)
       + .052*np.sin(2*np.pi*f*4.021*t+1.1)*np.exp(-9.0*t))
    return y * attack * tail


def circular_room(dry):
    # Quiet stereo crossfeed and short, exponentially decaying delays. Circular
    # wrap preserves tail continuity across the author loop boundary.
    wet=dry.copy()
    for i, (delay, level) in enumerate(((.071,.11),(.113,.085),(.179,.065),(.233,.046),(.337,.031),(.493,.020),(.751,.012))):
        shifted=np.roll(dry[:,::-1] if i%2==0 else dry,round(delay*RATE),axis=0)
        wet += shifted*level
    return wet


def ceiling(x, db):
    peak=float(np.max(np.abs(x)))
    gain=min(1.,10**(db/20)/max(peak,1e-12))
    return x*gain


def build():
    bed=np.zeros((N,2),dtype=np.float64)
    accent=np.zeros_like(bed)
    for k,(start,notes) in enumerate(HARMONIES):
        for i,note in enumerate(notes):
            # Overlap chord envelopes by four seconds, circular at the seam.
            place(bed,start-2.0,pad(note,(i+2*k)*.83),.022 if i<2 else .014,
                  (-.24,.19,-.12,.25,.02)[i])
    for start,note,amp,pan in PLUCKS:
        place(accent,start,pluck(note),amp,pan)
    bed=ceiling(circular_room(bed),-17)
    accent=ceiling(circular_room(accent),-20)
    before=float(np.max(np.abs(bed+accent)))
    # One common audition gain keeps the stems balanced. Bring the quiet
    # synthesis to a modest master peak; never exceed 3x or -13 dBFS.
    gain=min(3.0,10**(-13/20)/max(before,1e-12))
    return {"home_bed":bed*gain,"home_accents":accent*gain,"home_audition":(bed+accent)*gain}


def save_wav(root,name,stereo):
    path=root/(name+".wav")
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|getattr(os,"O_NOFOLLOW",0),0o600)
    with os.fdopen(fd,"wb") as stream:
        with wave.open(stream,"wb") as audio:
            audio.setnchannels(2); audio.setsampwidth(2); audio.setframerate(RATE)
            audio.writeframes(np.rint(np.clip(stereo,-1.0,1.0)*32767).astype("<i2").tobytes())
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fresh_directory',type=Path)
    p=parser.parse_args().fresh_directory.absolute()
    if p.parent.resolve(strict=True)!=p.parent or p.exists() or p.is_symlink():
        raise ValueError('fresh private directory required')
    p.mkdir(mode=0o700)
    for name,value in build().items():
        print(name,save_wav(p,name,value))


if __name__=="__main__":
    main()
