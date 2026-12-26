"""Constant-rate straight cuts and static reframes. All ranges are zero based, out exclusive."""
import cv2 as cv
import numpy as np
import json,hashlib,subprocess as sp
from fractions import Fraction
from pathlib import Path
from itertools import groupby
cv.setNumThreads(2)
def digest(path):
    with open(path,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def probe(path):
    info=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_streams','-show_frames','-show_entries','frame=best_effort_timestamp_time:stream=width,height,avg_frame_rate,sample_aspect_ratio,field_order:stream_tags=timecode:stream_side_data=rotation','-read_intervals','%+#620','-of','json',str(path)],timeout=60))
    s=info['streams'][0]; fps=Fraction(s['avg_frame_rate']); frames=info['frames']
    if fps not in (24,25,30,Fraction(24000,1001),Fraction(30000,1001)) or not 5<=len(frames)<=600:raise ValueError('Use 5–600 frames per file at 23.976, 24, 25, 29.97 or 30 fps.')
    if s['width']>3840 or s['height']>2160 or s.get('sample_aspect_ratio','1:1') not in ('1:1','N/A') or s.get('field_order','unknown') not in ('unknown','progressive') or any(x.get('rotation') for x in s.get('side_data_list',[])): raise ValueError('Use upright square-pixel progressive clips through UHD.')
    pts=np.array([float(f['best_effort_timestamp_time']) for f in frames])
    if np.max(abs((pts-pts[0])*float(fps)-np.arange(len(pts))))>.02:raise ValueError('Variable cadence requires manual conform.')
    return dict(path=str(path),name=path.name,width=s['width'],height=s['height'],rate=str(fps),count=len(frames),sha=digest(path),tc=s.get('tags',{}).get('timecode'))
class Clip:
    def __init__(self,item):
        self.item=item
        self.cap=cv.VideoCapture(item['path'],cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,2])
        self.pos=0
    def get(self,i):
        if i!=self.pos:self.cap.set(cv.CAP_PROP_POS_FRAMES,i)
        ok,bgr=self.cap.read();self.pos=i+1
        if not ok:raise ValueError('Decode failed at frame '+str(i))
        return cv.resize(bgr,(960,540),interpolation=cv.INTER_AREA)
    def __del__(self):self.cap.release()
def tiny(frame):return cv.resize(frame,(64,36),interpolation=cv.INTER_AREA)
def bbox(f):
    g=cv.cvtColor(f,cv.COLOR_BGR2GRAY)
    return g
def estimate(src,dst):
    # Fit only scale + translation. Reject rotation, scale extremes and sparse matches.
    orb=cv.ORB_create(1800,fastThreshold=10)
    a,x=orb.detectAndCompute(bbox(src),None);b,y=orb.detectAndCompute(bbox(dst),None)
    if x is None or y is None or len(y)<2:return None
    matches=[m for m,n in cv.BFMatcher(cv.NORM_HAMMING).knnMatch(x,y,k=2) if m.distance<.78*n.distance]
    if len(matches)<10:return None
    p=np.float32([a[m.queryIdx].pt for m in matches]);q=np.float32([b[m.trainIdx].pt for m in matches])
    mat,mask=cv.estimateAffinePartial2D(p,q,ransacReprojThreshold=2.8)
    if mat is None or mask.sum()<9 or abs(mat[1,0])>.012 or not .98<mat[0,0]<1.45:return None
    idx=mask.ravel().astype(bool);p=p[idx];q=q[idx]
    if max(np.ptp(p,axis=0))<110:return None
    scale=float(np.sum((p-p.mean(0))*(q-q.mean(0)))/np.sum((p-p.mean(0))**2))
    x,y=map(float,np.median(q-p*scale,axis=0))
    if abs(x)>380 or abs(y)>220:return None
    return [scale,x,y]
def warp(img,tr):
    z,x,y=tr;h,w=img.shape[:2]
    return cv.warpAffine(img,np.float32([[z,0,x*w/960],[0,z,y*h/540]]),(w,h))
def runs(seq):
    pos=0
    for key,g in groupby(seq):
        n=len(list(g));yield pos,pos+n,key;pos+=n
def match(clips,progress):
    db={}
    for k,c in clips.items():
        progress('Indexing '+k)
        db[k]=np.stack([tiny(c.get(i)) for i in range(c.item['count'])])
    master=db.pop('M');N=len(master)
    labels=[];cost=[]
    for k,thumbs in db.items():
        # Evaluate each legal playback offset on the record timeline.
        a=master.reshape(N,-1).astype(np.float32);b=thumbs.reshape(len(thumbs),-1).astype(np.float32)
        rms=np.sqrt(np.maximum(0,((a*a).sum(1)[:,None]+(b*b).sum(1)[None,:]-2*(a@b.T))/a.shape[1]))
        for offset in range(5-N,len(thumbs)-4):
            l=max(0,-offset);r=min(N,len(thumbs)-offset)
            row=np.full(N,500.,np.float32);row[l:r]=rms[np.arange(l,r),np.arange(l,r)+offset]
            labels.append((k,offset));cost.append(row)
    progress('Matching source ranges')
    cost=np.array(cost)
    # Use a small change penalty to preserve source runs without inventing transitions.
    def path(c):
        prev=c[:,0].copy();links=[];own=np.arange(len(c))
        for row in c.T[1:]:
            best=int(prev.argmin());switch=prev>prev[best]+22
            links.append(np.where(switch,best,own));prev=row+np.minimum(prev,prev[best]+22)
        out=[int(prev.argmin())]
        for link in links[::-1]:out.append(int(link[out[-1]]))
        return out[::-1]
    # A long exact match must not hide an unrelated shot in its averaged score.
    delta=np.sqrt(np.mean(np.diff(master.astype(np.float32),axis=0)**2,axis=(1,2,3)))
    edges=[0]+[i+1 for i,x in enumerate(delta) if x>max(24,4*np.median(delta[max(0,i-8):i+9]))]+[N]
    segments=[];out=[]
    for start,end in zip(edges,edges[1:]):
        segments.extend((start+l,start+r,k) for l,r,k in runs(path(cost[:,start:end])))
    for lo,hi,key in segments:
        src,offset=labels[key];length=hi-lo
        progress(f'Checking F{lo}–{hi-1}')
        event=dict(start=lo,end=hi,source=src,src_in=lo+offset,transform=[1.,0.,0.],status='review')
        out.append(event)
        if length<5:
            event.update(status='unresolved',reason='Short or unstable match');continue
        # Re-evaluate plausible offsets using a geometric estimate and full-clip evidence.
        ids=np.argsort(cost[:,lo:hi].mean(1))
        results=[]
        for clip in db:
            cand=[i for i in ids if labels[i][0]==clip and -lo<=labels[i][1]<=len(db[clip])-hi]
            if not cand:continue
            best=cand[0];guess=labels[best][1]
            models=[[1.,0.,0.]]
            if cost[best,lo:hi].mean()>4 and cost[best,lo:hi].mean()<55:
                fits=[]
                for f in (lo+length//4,lo+length//2,hi-1-length//4):
                    t=estimate(clips[clip].get(f+guess),clips['M'].get(f))
                    if t:fits.append(t)
                if fits:models.append(np.median(fits,axis=0).tolist())
            for tr in models:
                if tr[0]==1 and tr[1:]==[0.,0.]:
                    errors=cost[cand,lo:hi].mean(1)
                else:
                    # Compare on the same raster after reframing each source frame.
                    tx=np.stack([tiny(warp(clips[clip].get(f),tr)) for f in range(len(db[clip]))])
                    errors=[]
                    for j in cand:
                        o=labels[j][1]
                        diff=master[lo:hi].astype(np.float32)-tx[lo+o:hi+o]
                        errors.append(float(np.sqrt(np.mean(diff**2,axis=(1,2,3))).mean()))
                for j,err in zip(cand,errors):results.append((float(err),clip,labels[j][1],tr))
        results.sort()
        if not results:
            event.update(status='unresolved',reason='No full-length candidate');continue
        err,src,off,model=results[0]
        alt=next((x for x in results if x[1:3]!=(src,off)),None)
        event.update(source=src,src_in=lo+off,transform=[round(v,5) for v in model],error=round(err,3))
        if err>18:event.update(status='unresolved',reason='High visual residual')
        elif alt and alt[0]-err<.12:event.update(status='ambiguous',reason='Similar alternative',alternative=[alt[1],lo+alt[2]])
        else:event['status']='matched'
    return out

def graphic(a,b):
    delta=cv.absdiff(a,b)
    mask=((a.min(2)>190)&(delta.max(2)>32)&(a.max(2)-a.min(2)<35)).astype('uint8')*255
    block=cv.morphologyEx(mask,cv.MORPH_CLOSE,np.ones((9,28),np.uint8))
    boxes=[(w*h,x,y,w,h) for x,y,w,h,n in cv.connectedComponentsWithStats(block)[2][1:] if 35<w<800 and 16<h<210 and n>320 and x>0 and x+w<960]
    if not boxes:return None
    _,x,y,w,h=map(int,max(boxes))
    return [x,y,w,h],mask[y:y+h,x:x+w]
def ocr(mask):
    tile=cv.copyMakeBorder(255-mask,25,25,25,25,cv.BORDER_CONSTANT,value=255)
    data=cv.imencode('.png',tile)[1].tobytes()
    txt=sp.run(['tesseract','stdin','stdout','-l','eng','--psm','7'],input=data,stdout=sp.PIPE,stderr=sp.PIPE,check=True,timeout=10)
    return ' '.join(txt.stdout.decode().split())[:64]
def paint(img,label,box):
    from PIL import Image,ImageDraw,ImageFont
    font=ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',100)
    x,y,w,h=box
    if not label:return
    l,t,r,b=font.getbbox(label)
    if r<=l or b<=t:return
    tile=Image.new('L',(r-l,b-t));ImageDraw.Draw(tile).text((-l,-t),label,font=font,fill=255)
    if not tile.getbbox():return
    mask=cv.resize(np.asarray(tile.crop(tile.getbbox())),(w,h),interpolation=cv.INTER_LINEAR)
    target=img[y:y+h,x:x+w]
    target[:]=np.maximum(target,mask[:,:,None])
def cost_rms(a,b):return float(np.sqrt(np.mean((tiny(a).astype(np.float32)-tiny(b))**2)))
def analyze(paths,d,progress=print):
    if not 2<=len(paths)<=13:raise ValueError('Select one master and 1–12 sources.')
    if len(set(paths))!=len(paths):raise ValueError('Select different files.')
    items={('M' if not i else 'S%02d'%i):probe(Path(p)) for i,p in enumerate(paths)}
    if len({(x['width'],x['height'],x['rate']) for x in items.values()})>1:raise ValueError('Match raster and frame rate first.')
    clips={k:Clip(v) for k,v in items.items()}
    cuts=match(clips,progress)
    shots=[];warnings=[]
    for n,cut in enumerate(cuts,1):
        cut['id']='E%03d'%n
        if cut['status']!='matched':continue
        info=[];bad=[]
        for i in range(cut['start'],cut['end']):
            a=clips['M'].get(i)
            b=warp(clips[cut['source']].get(cut['src_in']+i-cut['start']),cut['transform'])
            g=graphic(a,b)
            info.append(g)
            if cv.absdiff(a,b).mean()>18 or cost_rms(a,b)>26:bad.append(i)
        if bad:
            cut.update(status='unresolved',reason='Large local mismatch',flags=bad);continue
        for lo,hi,ok in runs([v is not None for v in info]):
            if not ok or hi-lo<3:continue
            track=info[lo:hi]; boxes=[v[0] for v in track]
            if np.max(np.ptp(np.array(boxes)[:,2:],axis=0))>6:continue
            width,height=np.median(np.array(boxes)[:,2:],axis=0).astype(int).tolist()
            boxes=[[x,y,width,height] for x,y,_,_ in boxes]
            progress('Reading graphics '+cut['id'])
            from collections import Counter
            votes=Counter(ocr(track[f][1]) for f in [0,len(track)//2,len(track)-1])
            text,count=votes.most_common(1)[0]
            if count<2 or not text:
                warnings.append('Inconsistent OCR at '+cut['id']);continue
            shots.append(dict(id='G%02d'%(len(shots)+1),start=cut['start']+lo,end=cut['start']+hi,text=text,boxes=boxes,style='Estimated white Liberation Sans Bold'))
    return dict(items=items,cuts=cuts,graphics=shots,warnings=warnings,clearance=False,decision='needs_review')
def render(data,d,progress=print):
    clips={k:Clip(v) for k,v in data['items'].items()}
    for k,v in data['items'].items():
        if digest(v['path'])!=v['sha']:raise ValueError('Source changed: '+k)
    rate=data['items']['M']['rate']
    progress('Rendering and checking the reconstruction')
    proc=sp.Popen(['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s','960x540','-r',rate,'-i','-','-an','-c:v','libx264','-threads','3','-preset','veryfast','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(d/'rebuilt.mp4')],stdin=sp.PIPE)
    try:
        for cut in data['cuts']:
            for i in range(cut['start'],cut['end']):
                b=np.zeros((540,960,3),np.uint8)
                if cut['status']=='matched':
                    b=warp(clips[cut['source']].get(cut['src_in']+i-cut['start']),cut['transform'])
                    for g in data['graphics']:
                        if g['start']<=i<g['end']:paint(b,g.get('replacement',g['text']),g['boxes'][i-g['start']])
                proc.stdin.write(b.tobytes())
    finally:
        proc.stdin.close()
        if proc.wait():raise ValueError('Render failed')
    check=Clip({'path':str(d/'rebuilt.mp4')})
    total=data['items']['M']['count']
    if int(check.cap.get(cv.CAP_PROP_FRAME_COUNT))!=total:raise ValueError('Wrong render length')
    for cut in data['cuts']:
        errs=[]
        for i in range(cut['start'],cut['end']):
            a=clips['M'].get(i);b=check.get(i);diff=cv.absdiff(a,b)
            errs.append(float(diff.mean()))
            compare=np.hstack([cv.resize(x,(480,270)) for x in (a,b,cv.multiply(diff,(4,4,4,0)))])
            if not cv.imwrite(str(d/f'f{i}.jpg'),compare):raise ValueError('Cannot write preview')
        if cut['status']=='matched':cut.update(mae=round(float(np.mean(errs)),3),peak=cut['start']+int(np.argmax(errs)))
    data['frames_checked']=total
