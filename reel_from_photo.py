#!/usr/bin/env python3
"""SEIBELGRAM: make a 9-second vertical short with ORIGINAL synthesized music.

No samples, copyrighted tracks, TikTok audio-library access, paid APIs or posting.
Source JPG remains visually intact with a fully static camera and no pan/zoom.
"""
import argparse
import json
import math
import subprocess
import wave
from array import array
from pathlib import Path
from PIL import Image

DURATION=9
FPS=24
RATE=22050
WIDTH=720
HEIGHT=1280

# Distinct rhythmic arrangements, instrumentation and harmonic vocabulary.
# All audio is original procedural synthesis, with no external recordings.
import random

PROFILES = {
    # BPM, progression, lead timbre, beat pattern, bass pattern, lead density
    "melodic-techno": (126, [0,5,3,7], "pluck", "four", "off", 2),
    "liquid-breaks": (174, [0,3,8,5], "keys", "break", "rolling", 2),
    "deep-house": (120, [0,5,8,3], "keys", "four", "sync", 2),
    "synthwave": (108, [0,8,3,10], "saw", "back", "rolling", 2),
    "cinematic": (82, [0,8,5,7], "strings", "sparse", "long", 1),
    "ambient": (68, [0,5,9,7], "bell", "none", "long", 1),
    "industrial": (138, [0,1,6,3], "saw", "four", "sync", 4),
    "future-garage": (132, [0,3,10,5], "bell", "garage", "sync", 2),
    "electro-funk": (112, [0,7,5,10], "pluck", "back", "sync", 4),
    "downtempo": (88, [0,5,3,8], "keys", "half", "long", 2),
    "minimal-piano": (76, [0,7,9,5], "keys", "none", "long", 2),
    "percussive-club": (146, [0,2,7,5], "bell", "garage", "off", 4),
}
STYLES = {f"{family}-{v+1}": (family, v) for family in PROFILES for v in range(4)}
# Backward-compatible names for existing offline commands.
STYLES.update({"neon-pulse": ("melodic-techno",0),
               "deep-motion": ("deep-house",0),
               "glacier-drive": ("ambient",0)})
ROTATION = tuple(k for k in STYLES if k.rsplit("-",1)[-1].isdigit())

def original_soundtrack(path,style="neon-pulse",seconds=DURATION):
    """Render a distinct original arrangement with independent musical voices."""
    family, variant = STYLES[style] if style in STYLES else (None,None)
    if family is None:
        raise ValueError("Unknown soundtrack style")
    bpm, progression, timbre, rhythm, bass, density = PROFILES[family]
    rng = random.Random(f"{family}:{variant}")
    bpm += [-4,0,3,6][variant]
    beat = 60.0/bpm
    root = 55.0 * 2**(rng.choice([0,2,3,5,7,9])/12)
    mode = [0,2,3,5,7,8,10] if family not in ("deep-house","ambient","minimal-piano","electro-funk") else [0,2,4,5,7,9,11]
    progression = progression[variant%len(progression):]+progression[:variant%len(progression)]
    motif = [rng.choice([0,2,4,5,6,7,9]) for _ in range(8)]
    n = int(seconds*RATE)
    mix = [0.0]*n
    tau = 2*math.pi

    def tone(start, duration, freq, gain, voice):
        start_i = int(start*RATE)
        length = min(int(duration*RATE), n-start_i)
        if length <= 0:
            return
        phase = rng.random()*tau
        for i in range(length):
            t = i/RATE
            p = tau*freq*t+phase
            if voice == "strings":
                env = min(1,t/.24)*min(1,max(0,(duration-t)/.32))
                x = .65*math.sin(p)+.22*math.sin(2*p+.15*math.sin(t*5))+.13*math.sin(3*p)
            elif voice == "saw":
                env = min(1,t/.02)*math.exp(-t*2)*min(1,max(0,(duration-t)/.07))
                x = sum(math.sin(h*p)/h for h in range(1,6))*.55
            elif voice == "bell":
                env = min(1,t/.006)*math.exp(-t*5)*min(1,max(0,(duration-t)/.06))
                x = .72*math.sin(p)+.22*math.sin(2.01*p)+.09*math.sin(3.83*p)
            elif voice == "keys":
                env = min(1,t/.008)*math.exp(-t*3)*min(1,max(0,(duration-t)/.08))
                x = .75*math.sin(p)+.25*math.sin(2*p)+.11*math.sin(3*p)
            elif voice == "bass":
                env = min(1,t/.015)*min(1,max(0,(duration-t)/.07))
                x = .85*math.sin(p)+.15*math.sin(2*p)
            else:
                env = min(1,t/.006)*math.exp(-t*8)*min(1,max(0,(duration-t)/.04))
                x = .68*math.sin(p)+.22*math.sin(2*p)+.10*math.sin(4*p)
            mix[start_i+i] += gain*env*x

    def drum(start, kind, gain):
        start_i = int(start*RATE)
        length = min(int((.23 if kind=="kick" else .13)*RATE),n-start_i)
        previous = 0.0
        for i in range(max(0,length)):
            t = i/RATE
            if kind=="kick":
                x = math.sin(tau*(49*t+2.6*(1-math.exp(-t*42))))*math.exp(-t*19)
            else:
                white = rng.uniform(-1,1)
                high = white-previous
                previous = white
                x = (high*.48+(.22*math.sin(tau*175*t) if kind=="snare" else 0))*math.exp(-t*(28 if kind=="snare" else 90))
            mix[start_i+i] += gain*x

    patterns = {
        "four": ([0,1,2,3],[1,3],[.5,1.5,2.5,3.5]),
        "break": ([0,.75,2.5],[1,3],[0,.5,1.5,2,2.75,3.5]),
        "back": ([0,2,2.75],[1,3],[.5,1.5,2.5,3.5]),
        "garage": ([0,1.75,2.5],[1,3],[.5,1.25,2.75,3.5]),
        "half": ([0,2.5],[2],[.5,1.5,3.5]),
        "sparse": ([0],[],[]), "none": ([],[],[]),
    }
    bars = int(math.ceil(seconds/(4*beat)))
    for bar in range(bars):
        start = bar*4*beat
        chord = progression[bar%len(progression)]
        base = root*2**(chord/12)
        third = 3 if mode[2]==3 else 4
        if family in ("cinematic","ambient","minimal-piano","liquid-breaks","synthwave","downtempo"):
            for interval in [0,third,7,10 if mode[2]==3 else 11]:
                tone(start, min(4*beat+.15,seconds-start),base*2*2**(interval/12),.065,"strings")
        kicks,snares,hats = patterns[rhythm]
        for offset in kicks: drum(start+offset*beat,"kick",.30)
        for offset in snares: drum(start+offset*beat,"snare",.16)
        for offset in hats: drum(start+offset*beat,"hat",.09)
        offsets = {"off":[.5,1.5,2.5,3.5],"rolling":[0,.5,1,1.5,2,2.5,3,3.5],
                   "sync":[0,.75,1.5,2.5,3.25],"long":[0,2]}[bass]
        for index, offset in enumerate(offsets):
            tone(start+offset*beat,beat*(1.8 if bass=="long" else .36),
                 base*2**((7 if index%4==3 and bass!="long" else 0)/12),.19,"bass")
        for step in range(4*density):
            if (step+variant+bar)%5==4: continue
            degree=motif[(step+bar*3)%len(motif)]
            interval=mode[degree%7]+12*(degree//7)
            f=base*4*2**(interval/12)
            tone(start+step*beat/density,beat/density*(1.25 if timbre=="strings" else .85),f,.105,timbre)
    peak=max((abs(x) for x in mix),default=1) or 1
    gain=min(1.7,.85/peak)
    samples=array("h",(int(max(-.95,min(.95,x*gain*min(1,i/(RATE*.12),max(0,(n-i)/(RATE*.28)))))*32767)
                        for i,x in enumerate(mix)))
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    with wave.open(str(p),"wb") as f:
        f.setnchannels(1);f.setsampwidth(2);f.setframerate(RATE);f.writeframes(samples.tobytes())
    return p

def build(image,output,style="neon-pulse"):
    src=Path(image);dst=Path(output)
    if not src.is_file():raise FileNotFoundError(src)
    with Image.open(src) as im:
        if im.width<512 or im.height<512:raise RuntimeError("Image too small")
        if not 0.50<=im.width/im.height<=0.58:
            raise RuntimeError("Input must already be a vertical 9:16 photograph, not a collage")
    dst.parent.mkdir(parents=True,exist_ok=True)
    audio=dst.with_suffix(".original-audio.wav")
    original_soundtrack(audio,style)
    # Locked camera: no oscillating crop, sudden pan, or zoom.
    # Exact 9:16 scaling retains all source geometry.
    vf=("scale=720:1280:flags=lanczos,"
        "fps=24,format=yuv420p,fade=t=in:st=0:d=0.25,"
        "fade=t=out:st=8.65:d=0.35")
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-y",
         "-loop","1","-framerate",str(FPS),"-i",str(src),
         "-i",str(audio),
         "-vf",vf,"-t",str(DURATION),
         "-map","0:v:0","-map","1:a:0",
         "-c:v","libx264","-preset","veryfast","-crf","22",
         "-pix_fmt","yuv420p","-r",str(FPS),
         "-c:a","aac","-b:a","128k","-ar","44100",
         "-movflags","+faststart","-shortest",str(dst)]
    try:
        subprocess.run(cmd,check=True,timeout=150)
        if dst.stat().st_size<30_000:
            raise RuntimeError("Encoded video suspiciously small")
    finally:
        audio.unlink(missing_ok=True)
    return dst

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--image",required=True)
    ap.add_argument("--output",default="music_preview/seibelgram-original-sound.mp4")
    ap.add_argument("--style",choices=list(STYLES),default="neon-pulse")
    a=ap.parse_args()
    p=build(a.image,a.output,a.style)
    print(json.dumps({"result":"review_only","mp4":str(p),"duration_s":DURATION,
        "resolution":[WIDTH,HEIGHT],"original_audio":True,"copyrighted_samples":False,
        "published":False,"style":a.style},ensure_ascii=False))
if __name__=="__main__":main()
