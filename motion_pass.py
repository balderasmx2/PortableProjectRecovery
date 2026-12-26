"""Estimate a static backing and changing patches from a short master segment."""
import json,sys,zipfile
from pathlib import Path
import numpy as np
import cv2 as cv
from PIL import Image
from psd_tools import PSDImage
from psd_tools.api.layers import PixelLayer
from engine import digest

def separate(frame,base):
    delta=cv.absdiff(frame,base).max(axis=2)
    mask=cv.morphologyEx((delta>32).astype('uint8'),cv.MORPH_OPEN,np.ones((3,3),'uint8'))
    mask=cv.dilate(mask,np.ones((9,9),'uint8')).astype(bool)
    return np.dstack((frame*mask[:,:,None],mask.astype('uint8')*255))

def run(folder,event):
    s=json.loads((folder/'project.json').read_text())
    assert s['mode']=='split'
    c=next(row for row in s['cuts'] if row['id']==event)
    a,b=c['start'],c['end']
    item=s['items']['M']
    if not 5<=b-a<=150 or (b-a)*item['width']*item['height']>150000000:raise ValueError('Use 5–150 frames within 150 megapixels.')
    path=Path(item['path'])
    if digest(path)!=item['sha']:raise ValueError('Source changed')
    dst=folder/(event+'-passes')
    dst.mkdir()
    cap=cv.VideoCapture(str(path))
    frames=[]
    try:
        for i in range(b):
            if not cap.grab():raise ValueError('Failed decode')
            if i>=a:frames.append(cv.cvtColor(cap.retrieve()[1],cv.COLOR_BGR2RGB))
    finally:cap.release()
    if digest(path)!=item['sha']:raise ValueError('Source changed during decode')
    base=np.empty_like(frames[0])
    for y in range(0,len(base),32):
        base[y:y+32]=np.median([f[y:y+32] for f in frames],axis=0)
    Image.fromarray(base).save(dst/'Backing.png')
    stats=[]
    for i,f in enumerate(frames,a):
        layer=separate(f,base)
        p=dst/f'Changes_{i:04}.png'
        Image.fromarray(layer).save(p,compress_level=2)
        data=np.array(Image.open(p))
        mask=data[:,:,3]>0
        recombined=np.where(mask[:,:,None],data[:,:,:3],base)
        error=cv.absdiff(f,recombined)
        stats.append(dict(frame=i,pixels=int(mask.sum()),rgb_mae=round(float(error.mean()),4)))
    hero=max(stats,key=lambda row:row['pixels'])['frame']
    f=frames[hero-a]
    top=Image.open(dst/f'Changes_{hero:04}.png')
    doc=PSDImage.frompil(Image.fromarray(f))
    PixelLayer.frompil(Image.fromarray(base),doc,name='Estimated backing - temporal median')
    other=np.array(top)[:,:,3]==0
    PixelLayer.frompil(Image.fromarray(np.dstack((f,other.astype('uint8')*255))),doc,name='Residual - hide with changes to see backing')
    PixelLayer.frompil(top,doc,name='Estimated changes F'+str(hero))
    psd=dst/f'Estimated_F{hero}.psd'
    doc.save(psd)
    check=PSDImage.open(psd)
    if len(check)!=3 or not np.array_equal(np.array(check.composite(force=True).convert('RGB')),f):raise ValueError('PSD recomposition mismatch')
    report=dict(source='M',sha=item['sha'],event=event,start=a,end_exclusive=b,rate=s['fps'],hero=hero,psd_rgb_mismatch=0,clearance=False,
                limits='Derived from flattened video. Place Changes PNG sequence over Backing at source fps. Binary difference patches include background and compression. Static elements stay baked in. Moving elements may ghost. Sequence is approximate. PSD residual restores the single hero frame. No original layers, audio, fonts or inferred transparency.',measurements=stats)
    (dst/'report.json').write_text(json.dumps(report,indent=2))
    with zipfile.ZipFile(folder/(event+'-passes.zip'),'x',zipfile.ZIP_STORED) as z:
        for p in sorted(dst.iterdir()):z.write(p,p.name)
    with (folder/'events.jsonl').open('a') as out:print(json.dumps(dict(event='derived_passes',source='M',segment=event,start=a,end=b,hero=hero,clearance=False)),file=out)
    print(hero,len(stats),np.mean([r['rgb_mae'] for r in stats]))
if __name__=='__main__':run(Path(sys.argv[1]),sys.argv[2])
