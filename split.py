"""Recover picture edit points from a flattened master. No original-shot claims."""
from fractions import Fraction
import csv,json,subprocess as sp,zipfile
from pathlib import Path
import numpy as np
import cv2 as cv
from engine import digest
from exports import xml
def boundaries(features):
    dif=np.abs(np.diff(features.astype('float32'),axis=0)).mean(axis=(1,2,3))
    cuts=[0]
    for j in np.flatnonzero(dif>12):
        i=int(j)+1
        w=np.r_[dif[max(0,i-6):i-1],dif[i:i+5]]
        if len(w) and dif[j]>2.8*max(1,np.median(w)):cuts.append(i)
    return cuts+[len(features)],dif
def tc(i,fps):
    fps=round(fps)
    return f'{i//(fps*3600):02}:{i//(fps*60)%60:02}:{i//fps%60:02}:{i%fps:02}'
def split(path,d,progress):
    path=Path(path).resolve(strict=True)
    progress('Checking picture rate and timestamps…')
    info=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,avg_frame_rate,field_order,sample_aspect_ratio:stream_side_data=rotation:packet=pts_time','-read_intervals','%+#15001','-of','json',str(path)],timeout=120))
    s=info['streams'][0];fps=Fraction(s['avg_frame_rate'])
    pts=np.sort([float(p['pts_time']) for p in info['packets']]);n=len(pts)
    if not 12<=n<=15000 or fps not in (24,25,30,Fraction(24000,1001),Fraction(30000,1001)) or np.max(abs((pts-pts[0])*float(fps)-np.arange(n)))>.03:raise ValueError('Use 12–15,000 constant-rate frames at 23.976, 24, 25, 29.97 or 30 fps.')
    if s['width']>3840 or s['height']>2160 or s.get('field_order','unknown') not in ('unknown','progressive') or s.get('sample_aspect_ratio','1:1') not in ('1:1','N/A') or any(v.get('rotation') for v in s.get('side_data_list',[])):raise ValueError('Use upright square-pixel progressive footage through UHD.')
    item=dict(path=str(path),sha=digest(path),width=s['width'],height=s['height'],rate=str(fps),count=n,name=path.name)
    cap=cv.VideoCapture(str(path),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,3])
    proxy=[];pending={}
    try:
        for i in range(n):
            if i%96==0:progress(f'Checking cuts · F{i} / {n}')
            ok,img=cap.read()
            if not ok:raise ValueError('Decode failed at F'+str(i))
            a=cv.resize(img,(64,36),interpolation=cv.INTER_AREA)
            if i and cv.absdiff(a,proxy[-1]).mean()>12:
                if len(pending)>1500:raise ValueError('Too many transitions. Try a shorter excerpt.')
                tile=cv.resize(np.hstack([prev,img]),(960,270),interpolation=cv.INTER_AREA)
                pending[i]=cv.imencode('.jpg',tile)[1]
            prev=img;proxy.append(a)
        if cap.read()[0]:raise ValueError('Frame count differs from timestamps')
    finally:cap.release()
    if digest(path)!=item['sha']:raise ValueError('Source changed during scan')
    edges,diff=boundaries(np.array(proxy))
    events=[]
    for j,(l,r) in enumerate(zip(edges,edges[1:]),1):
        if l: (d/f'f{l}.jpg').write_bytes(pending[l].tobytes())
        events.append(dict(id=f'E{j:03}',start=l,end=r,src_in=l,source='M',status='matched',transform=[1,0,0],tc=tc(l,fps),change=round(float(diff[l-1]),2) if l else None))
    out=dict(mode='split',items={'M':item},cuts=events,graphics=[],fps=float(fps),frames_checked=n,warnings=['Master segments only. Hard-cut estimates, no source relinking, no layer recovery.'],decision='needs_review',clearance=False)
    (d/'project.json').write_text(json.dumps(out))
    (d/'timeline.xml').write_bytes(xml(out))
    with (d/'shots.csv').open('w') as f:
        writer=csv.writer(f)
        writer.writerow(['event','in','out_exclusive','frames','timecode_ndf','rgb_change'])
        for c in events:writer.writerow([c['id'],c['start'],c['end'],c['end']-c['start'],c['tc'],c['change']])
    name=path.name.replace('\n',' ').replace('\r',' ')
    with (d/'cuts.edl').open('w') as f:
        print('TITLE: RECOVERED MASTER\nFCM: NON-DROP FRAME\n',file=f)
        for j,c in enumerate(events,1):
            a,b=c['tc'],tc(c['end'],fps)
            print(f'{j:03}  MASTER   V     C        {a} {b} {a} {b}\n* FROM CLIP NAME: {name}\n',file=f)
    (d/'READ-ME.txt').write_text('Picture only. XML points to the flattened master at its original local path. Relink if moved. EDL reel MASTER uses zero-based non-drop timecode, regardless of embedded timecode. Check source offsets and all proposed boundaries. Place the original audio once at frame 0 if the source streams start together. No separate rushes, original layers, audio or handles were recovered. Effects, fades and flashes may affect cut detection. Local paths are private. No approval.')
    from report import report
    report(out,d)
    with zipfile.ZipFile(d/'project.zip','x',zipfile.ZIP_DEFLATED) as z:
        for f in ('timeline.xml','cuts.edl','shots.csv','review.html','READ-ME.txt','project.json'):z.write(d/f,f)
    return out
