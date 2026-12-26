"""An independently authored flattened travel spot. Nothing here is imported by the matcher."""
from pathlib import Path
import math
import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import subprocess as sp

W,H=960,540
colors=[
 ('172846','f28d76','ffd08d','774463','482f51','19253b'),
 ('0a506c','94d8cb','ffedbf','26787c','185964','0b313e'),
 ('342347','ed7266','ffdc87','b95050','68314a','241e39'),
 ('36355c','aa9ecf','e5cfeb','686498','38345c','222640')]
def rgb(h):return tuple(bytes.fromhex(h))
def frame(i,t):
    top,base,sun,*ridges=map(rgb,colors[i])
    rng=np.random.default_rng(i+41)
    y=np.minimum(1,np.arange(H)/360)[:,None]
    sky=np.repeat(((1-y)*top+y*base)[:,None,:],W,axis=1)
    pic=Image.fromarray(sky.astype('uint8'))
    p=ImageDraw.Draw(pic)
    sx=[712,342,593,185][i]+t
    p.ellipse((sx-86,92,sx+86,264),fill=sun)
    for _ in range(140):
        x,y=rng.integers([0,0],[W,160])
        p.point((x,y),fill=sun)
    for k,c in enumerate(ridges):
        dx=t*(k+1)
        outline=[(j*92-dx,193+90*k+int(rng.integers(-94,102))) for j in range(16)]
        p.polygon(outline+[(1400,H),(-dx,H)],fill=c)
        for (x,y),(z,b) in zip(outline,outline[1:]):
            p.polygon([(x,y),(z,b),(x+28,y+61)],fill=tuple(min(255,a+17) for a in c))
    for j in range(65):
        x=int(rng.integers(0,1300))-t*4
        y=int(rng.integers(480,590)); h=int(rng.integers(25,118))
        for l in (0,1,2):
            a=y-h+l*h//5; w=h*(l+2)//19
            p.polygon([(x,a),(x-w,a+h//2),(x+w,a+h//2)],fill=(12,24,36))
    x=75+11*t
    y=118+i*31+t
    p.line([(-20,y-t-9),(W,y-t+80)],fill=(22,32,43),width=4)
    p.line([(x,y),(x,y+29)],fill=(22,32,43),width=6)
    p.rounded_rectangle((x-48,y+22,x+48,y+83),radius=14,fill=(237,71,43),outline=(34,22,40),width=4)
    for j in (-38,-11,16):p.rectangle([x+j,y+31,x+j+21,y+59],fill=(24,39,51))
    return np.array(pic)
def write(path,stream):
    cmd=['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','960x540','-r','24','-i','-','-c:v','libx264','-threads','3','-crf','16','-pix_fmt','yuv420p',str(path)]
    proc=sp.Popen(cmd,stdin=sp.PIPE)
    try:
        for im in stream: proc.stdin.write(im.tobytes())
    finally:
        proc.stdin.close()
        if proc.wait():raise ValueError('Fixture encode failed')
def build(d):
    paths=[d/f'CAM_{n}.mp4' for n in ('019','137','046','103')]
    for i,path in enumerate(paths):write(path,(frame(i,t) for t in range(62)))
    def spot():
        for i,start,length in [(2,12,36),(0,7,24),(1,15,36)]:
            for j in range(length):
                m=frame(i,start+j)
                if i==0:m=cv.warpAffine(m,np.float32([[1.1,0,-59],[0,1.1,-19]]),(W,H))
                if i==1 and 3<=j<33:
                    im=Image.fromarray(m)
                    ImageDraw.Draw(im).text((100+4*(j-3),242),'$999',font=ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',100),fill='white',anchor='lt')
                    m=np.array(im)
                yield m
    master=d/'TRAVEL_04.mp4'
    write(master,spot())
    return [master,paths[3],paths[1],paths[0],paths[2]]
