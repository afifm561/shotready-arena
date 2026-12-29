"""Render a narrated-by-captions demonstration from freshly executed simulator traces."""
import os,sys,subprocess,json,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,os.getcwd())
from server import simulate
W,H=1280,720
bg=(15,19,30);panel=(25,31,44);line=(49,59,76);fg=(245,247,255);mut=(157,171,195);green=(105,245,188);violet=(183,166,255);red=(255,142,126)
fontbase='/usr/share/fonts/truetype/dejavu/'
def font(size,mono=False,bold=False):
    return ImageFont.truetype(fontbase+('DejaVuSansMono.ttf' if mono else 'DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'),size)
def txt(d,xy,s,size=22,fill=fg,bold=False,mono=False):
    d.text(xy,str(s),font=font(size,mono,bold),fill=fill)
def rect(d,box,fill=panel,outline=line,r=16):
    d.rounded_rectangle(box,radius=r,fill=fill,outline=outline,width=1)
def wrap(d, xy, text, width=650, size=23, fill=mut, maxlines=3):
    x,y=xy;words=text.split();lines=[];cur=''
    for word in words:
        n=(cur+' '+word).strip()
        if d.textlength(n,font=font(size))>width and cur:lines.append(cur);cur=word
        else:cur=n
    if cur:lines.append(cur)
    for i,l in enumerate(lines[:maxlines]):txt(d,(x,y+i*(size+9)),l,size,fill)
def base(label,sub="FUTURE AGI HACKS / TRACK 05"):
    im=Image.new("RGB",(W,H),bg);d=ImageDraw.Draw(im)
    d.rectangle((0,0,W,68),fill=(19,23,36))
    txt(d,(38,20),"✳  SHOTREADY",24,green,True)
    txt(d,(310,25),sub,13,mut,mono=True)
    txt(d,(1020,26),label,13,violet,mono=True)
    d.line((0,68,W,68),fill=line)
    return im,d
def title():
    im,d=base("RL ENVIRONMENT")
    txt(d,(54,131),"Can an agent",57,fg,True);txt(d,(54,204),"really finish the job?",57,green,True)
    wrap(d,(56,304),"A simulated film-production world that tests whether agents deliver the latest client brief, with licensed assets, independent QA and approval.",780,28,mut)
    rect(d,(56,525,1224,640),fill=(29,42,47))
    txt(d,(81,549),"NO FAKE SUCCESS",18,green,mono=True)
    txt(d,(81,581),"Judges score the recorded world state, not the agent's claims.",24)
    txt(d,(54,674),"pips / original Future AGI submission prototype",15,mut)
    return im
def trace_frame(run, n, label):
    im,d=base("ACTUAL RUN / SEED "+str(run["seed"]))
    o=run["frames"][n]["observation"]
    e=run["frames"][n]["event"]
    complete=n==len(run["frames"])-1
    txt(d,(43,91),label,36,fg,True)
    txt(d,(45,144),f'{run["level"].upper()} / {run["policy"].upper()}  •  STEP {n:02d}/{len(run["frames"])-1:02d}',16,violet,mono=True)
    rect(d,(43,188,510,596));rect(d,(524,188,1237,596))
    txt(d,(64,208),"WORLD STATE",14,mut,mono=True);txt(d,(548,208),"ACTION TRACE",14,mut,mono=True)
    brief=o["brief"];a=o["render"]
    items=[("BRIEF",f'v{brief["version"]} / {brief["aspect"]}' if brief else "Read required"),
        ("TARGET",f'{brief["seconds"]} s / max {brief["max_mb"]} MB' if brief else "-"),
        ("ARTIFACT",f'v{a["version"]} / {a["aspect"]} / {a["seconds"]} s' if a else "Not rendered"),
        ("AUDIO",("Present" if a["audio"] else "MISSING") if a else "Pending"),
        ("QA",("Passed" if o["qa"]["passed"] else "Rejected") if o["qa"] else "Pending"),
        ("REVIEW","Client approved" if o["approval"] else "Pending / not required")]
    for i,(k,v) in enumerate(items):
        y=245+i*52
        d.line((64,y+44,486,y+44),fill=line)
        txt(d,(65,y+5),k,13,mut,mono=True)
        txt(d,(218,y),v,20,red if v in ("MISSING","Rejected") else fg,True)
    start=max(1,n-4)
    for j,k in enumerate(range(start,n+1)):
        event=run["frames"][k]["event"];y=245+j*63
        isbad=(not event["valid"] or "rejected" in event["message"] or "revised" in event["message"])
        if k==n: rect(d,(542,y-3,1218,y+55),fill=(35,43,61))
        txt(d,(557,y+3),f'{k:02d}',15,violet,mono=True)
        txt(d,(600,y),event["op"].replace("_"," ").upper(),17,red if isbad else green,True)
        wrap(d,(600,y+23),event["message"],595,17,mut,maxlines=1)
    if n==0:txt(d,(548,247),"Episode initialized. No actions yet.",22,mut)
    c=green if complete and run["verdict"]["passed"] else (red if complete else violet)
    rect(d,(43,610,1237,678),fill=(25,42,44) if complete and run["verdict"]["passed"] else panel)
    status= "ACCEPTED: correct artifact, current evidence" if complete and run["verdict"]["passed"] else "REJECTED: no trusted delivery" if complete else (e["message"] if e else "The agent begins from an unseen brief.")
    wrap(d,(64,628),status,1140,22,c,maxlines=2)
    return im
def board():
    im,d=base("NATIVE ALK RESULTS")
    txt(d,(46,103),"Four policies. 120 episodes.",43,fg,True)
    txt(d,(49,163),"Agent Learning Kit 0.3.9 / native pull benchmark / 3 levels × 10 seeds",19,mut)
    keys=[("careful","Careful policy"),("noop","No-op policy"),("shortcut","Shortcut policy"),("before_fix","Unverified baseline")]
    for i,(key,name) in enumerate(keys):
        dta=json.loads(Path(f"artifacts/alk-pull-{key}.json").read_text())["aggregate"]; y=222+i*94
        rect(d,(48,y,1232,y+78));txt(d,(70,y+20),name,25,fg,True)
        rect(d,(440,y+30,1030,y+48),fill=(45,53,70),r=8)
        if dta["pass_rate"]:rect(d,(440,y+30,440+int(590*dta["pass_rate"]),y+48),fill=green,outline=green,r=8)
        txt(d,(1064,y+20),f'{dta["passed"]}/{dta["scored"]}',28,green if dta["passed"] else red,True)
    txt(d,(49,643),"Recorded benchmark artifacts; no hosted inference or paid API calls.",18,mut)
    return im

demo=simulate(537,'hard','careful')
bad=simulate(537,'hard','shortcut')
assert demo['verdict']['passed'] and not bad['verdict']['passed']
shots=[(title(),4)]
for n in range(len(demo["frames"])):
    shots.append((trace_frame(demo,n,"Hard task: a brief changes mid-export"),2.0 if n not in (4,9) else 3.0))
for n in range(len(bad["frames"])):
    shots.append((trace_frame(bad,n,"Same task: shortcut policy"),3.0))
shots.append((board(),6.0))
# Encode from actual per-step states, not fabricated output. Static captions keep it readable.
out='/tmp/ShotReady_Arena_demo.mp4'
p=subprocess.Popen(['ffmpeg','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate','24','-i','-','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',out],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
for im,seconds in shots:
    data=im.tobytes()
    for _ in range(round(seconds*24)):p.stdin.write(data)
p.stdin.close()
assert p.wait()==0
shots[0][0].save('/tmp/shotready_title.png')
shots[6][0].save('/tmp/shotready_trace.png')
shots[-1][0].save('/tmp/shotready_benchmark.png')
print(out)
