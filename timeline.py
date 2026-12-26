"""Portable master-only reconform. Frame indices are zero-based, ends exclusive."""
import json,os,sys,shutil,subprocess,zipfile,re,html,csv
from pathlib import Path
from fractions import Fraction
from xml.etree import ElementTree as ET
from urllib.parse import quote
import numpy as np
from archive_audio import pcm,restore,draft
from engine import digest
import recovery as r

ROLES=['Dialogue','Music','Effects','Residual']
def add(p,k,v=None,**attrs):
    e=ET.SubElement(p,k,attrs)
    if v is not None:e.text=str(v)
    return e

def xml(info,roles,title):
    n=info['frames']; fps=Fraction(info['rate'])
    def rate(p):
        node=add(p,'rate')
        add(node,'timebase',round(fps));add(node,'ntsc','TRUE' if fps.denominator==1001 else 'FALSE')
    def tc(p):
        t=add(p,'timecode');rate(t);add(t,'string','00:00:00:00');add(t,'frame',0);add(t,'displayformat','NDF')
    def fmt(p,audio):
        f=add(p,'samplecharacteristics')
        if audio:
            add(f,'depth',24);add(f,'samplerate',48000)
        else:
            rate(f);add(f,'width',info['width']);add(f,'height',info['height'])
            add(f,'anamorphic','FALSE');add(f,'pixelaspectratio','square');add(f,'fielddominance','none')
    def clip(track,id,name,a,b,channel=0):
        c=add(track,'clipitem',id=id)
        add(c,'name',name);add(c,'enabled','TRUE');add(c,'duration',n);rate(c)
        for tag,val in [('start',a),('end',b),('in',a),('out',b)]:add(c,tag,val)
        f=add(c,'file',id='file-'+name.split('.')[0])
        if name not in seen:
            seen.add(name)
            add(f,'name',name);add(f,'pathurl','file://localhost/Media/'+quote(name));rate(f);add(f,'duration',n);tc(f)
            stream=add(add(f,'media'),'audio' if channel else 'video');fmt(stream,channel)
            if channel:add(stream,'channelcount',2)
        st=add(c,'sourcetrack');add(st,'mediatype','audio' if channel else 'video');add(st,'trackindex',channel or 1)
        return c
    seen=set()
    root=ET.Element('xmeml',version='5');seq=add(root,'sequence',id='sequence-1')
    add(seq,'name',title);add(seq,'duration',n);rate(seq);tc(seq)
    media=add(seq,'media');v=add(media,'video');fmt(add(v,'format'),False);track=add(v,'track')
    for row in info['cuts']:clip(track,row['id'],info['file'],row['start'],row['end'])
    audio=add(media,'audio');add(audio,'numOutputChannels',2);fmt(add(audio,'format'),True)
    for i,name in enumerate(roles):
        for ch in (1,2):
            tr=add(audio,'track');add(tr,'name',name+(' L' if ch==1 else ' R'))
            c=clip(tr,name+str(ch),name+'.wav',0,n,ch)
            for j in (1,2):
                link=add(c,'link');add(link,'linkclipref',name+str(j));add(link,'mediatype','audio')
                add(link,'trackindex',2*i+j);add(link,'clipindex',1);add(link,'groupindex',1)
            add(tr,'enabled','TRUE');add(tr,'locked','FALSE');add(tr,'outputchannelindex',ch)
    ET.indent(root)
    return b'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n'+ET.tostring(root,encoding='utf-8')

def validate(s,a):
    m=s['items']['M'];n=m['count'];rate=Fraction(m['rate'])
    if s['mode']!='split' or a['mode']!='audio' or m['sha']!=a['items']['M']['sha'] or a['source_in_s']!=0 or a['rate']!=48000:
        raise ValueError('Require matching picture and audio master from zero')
    if rate not in map(Fraction,['24','25','30','50','60','24000/1001','30000/1001','60000/1001']):raise ValueError('Unsupported rate')
    end=0
    for c in s['cuts']:
        if c['start']!=end or c['end']<=end or c['src_in']!=end or c['source']!='M' or c['status']!='matched':raise ValueError('Noncontiguous master cuts')
        end=c['end']
    extra=a['samples']-round(n*48000/rate)
    if end!=n or not 0<=extra<48000/rate:raise ValueError('Insufficient or mismatched audio coverage')
    return extra

def probe(path,m):
    data=json.loads(subprocess.check_output(['ffprobe','-v','error','-protocol_whitelist','file','-show_streams','-show_packets','-show_entries','packet=stream_index,pts_time:stream=index,codec_type,time_base,avg_frame_rate,width,height,start_time,field_order,sample_aspect_ratio:stream_tags=timecode','-of','json',str(path)]))
    v=next(t for t in data['streams'] if t['codec_type']=='video')
    a=next(t for t in data['streams'] if t['codec_type']=='audio')
    if any(float(t['start_time'])!=0 for t in (a,v)) or v.get('field_order')!='progressive' or v.get('sample_aspect_ratio')!='1:1' or v.get('tags',{}).get('timecode','00:00:00:00')!='00:00:00:00':
        raise ValueError('Require zero starts, progressive square pixels and zero source TC')
    if (v['width'],v['height'],Fraction(v['avg_frame_rate']))!=(m['width'],m['height'],Fraction(m['rate'])):raise ValueError('Source format mismatch')
    times=sorted(float(t['pts_time']) for t in data['packets'] if t['stream_index']==v['index'])
    if len(times)!=m['count'] or any(abs(t-i/float(Fraction(m['rate'])))>.0001 for i,t in enumerate(times)):raise ValueError('Check variable frame timing')

def build(d,stage):
    p=r.RUN/stage['case'];aud=r.RUN/stage['audio']
    s=r.load(p/'project.json');a=r.load(aud/'project.json');m=s['items']['M']
    extra=validate(s,a)
    path=Path(stage['path'])
    if digest(path)!=m['sha'] or m['sha']!=stage['sha']:raise ValueError('Master changed')
    probe(path,m)
    root=d/'Edit';media=root/'Media';media.mkdir(parents=True)
    name=re.sub('[^A-Za-z0-9_-]','_',path.stem)[:48] or 'Master'
    file=name+path.suffix.lower()
    if file in [k+'.wav' for k in ROLES]:raise ValueError('Invalid source name')
    shutil.copyfile(path,media/file)
    if digest(media/file)!=m['sha']:raise ValueError('Master copy failed')
    info=dict(name=name,file=file,sha=m['sha'],picture=stage['case'],audio=stage['audio'],frames=m['count'],rate=m['rate'],width=m['width'],height=m['height'],
        samples=a['samples'],extra_samples=extra,cuts=s['cuts'],cues=a['cues'],tracks=ROLES,clearance=False,model=a['model'],gain_db=a['common_gain_db'])
    waves={}
    for k in ROLES+['Mix','ME']:
        dst=media/(k+'.wav');shutil.copyfile(aud/dst.name,dst)
        x=pcm(dst)
        if len(x)!=a['samples']:raise ValueError('Sample count mismatch')
        waves[k]=x
    if np.any(sum(waves[k] for k in ROLES)!=waves['Mix']) or np.any(waves['Music']+waves['Effects']!=waves['ME']):raise ValueError('Recombination failed')
    info['max_error']=0
    info['waveforms']={k:[round(float(np.max(abs(t)))/8388608,6) for t in np.array_split(x,420)] for k,x in waves.items()}
    for label,roles in [('01_Edit',ROLES),('02_Dubbing',['ME']),('03_Reference',['Mix'])]:
        (root/(label+'.xml')).write_bytes(xml(info,roles,name+' '+label))
    for k in ['shots.csv','cuts.edl']:shutil.copyfile(p/k,root/k)
    shutil.copyfile(aud/'cues.csv',root/'cues.csv')
    r.put(d/'progress.json',dict(message='Restoring a separate dialogue preview'))
    info['cleanup']=restore(media/'Dialogue.wav',media/'Dialogue_Clean.wav')
    r.put(d/'progress.json',dict(message='Local Whisper and voice grouping'))
    try: info['draft']=draft(media/'Dialogue.wav')
    except Exception as e:
        r.log(d,'transcription_failed',error=str(e))
        info['draft']=dict(rows=[],issues=['Transcription failed. Inspect local log.'])
    with (root/'Transcript_DRAFT.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['Source','In seconds','Out seconds','Voice estimate','Unverified draft'])
        for q in info['draft']['rows']:w.writerow(['Dialogue',q['start'],q['end'],q['voice'],"'"+q['text']])
    r.put(root/'Manifest.json',info)
    (root/'START_HERE.txt').write_text(f"""PROJECT RECOVERY   /   {name}   /   EDITOR REVIEW
Unzip everything to a local drive. Open Review.html for the cut map and draft search.
Premiere Pro: File > Import, choose 01_Edit.xml.
DaVinci Resolve: set the project rate to {m['rate']} before editing. Import the Media folder,
then File > Import > Timeline and choose 01_Edit.xml. Match the project resolution to {m['width']} x {m['height']}.
XML uses portable placeholder URLs. If offline, locate {file} and the WAVs in Media.
Review.html can also generate XML with your computer's local paths before import.

V1    {len(s['cuts'])} proposed segments of the same flattened master. No rushes or hidden layers.
A1-8  Dialogue, Music, Effects, Residual in stereo pairs, continuous from zero.
Check left/right mapping and unity gain. Host track grouping may differ.
02_Dubbing.xml uses only ME.wav (Music + Effects). 03_Reference.xml uses only Mix.wav.
Use one sequence at a time. Keep embedded master audio off. Compare to Mix at unity.
Only the four original stems sum to Mix, which has {info['gain_db']} dB gain relative to decoded source.
WAVs keep {extra} samples beyond the {m['count']} frame picture. No stretch or picture trim.
Optional Dialogue_Clean.wav replaces Dialogue for audition only. Never stack the two.
If XML fails, use cuts.edl with {file} as MASTER and place each WAV at sequence zero.
Check first and last frames, every cut and dialogue sync. Confirm the tail before trimming.
Voice clusters are tentative. Check words and bleed by ear. No clearance or host validation.
""")
    subprocess.run(['ffmpeg','-v','error','-nostdin','-i',str(media/file),'-map','0:v:0','-map','0:a:0','-vf','scale=768:-2','-c:v','libvpx','-threads','6','-deadline','realtime','-cpu-used','7','-b:v','2M','-c:a','libopus',str(root/'Preview.webm')],check=True,timeout=300)
    render_review(root,info)
    (root/'SHA256SUMS.txt').write_text(''.join(digest(f)+'  '+f.relative_to(root).as_posix()+'\n' for f in sorted(root.rglob('*')) if f.is_file()))
    with zipfile.ZipFile(d/'Edit.zip','x') as z:
        for f in sorted(root.rglob('*')):
            if f.is_file():z.write(f,'Edit/'+f.relative_to(root).as_posix())
    with zipfile.ZipFile(d/'Edit.zip') as z:
        if z.testzip():raise ValueError('Archive CRC failure')
    r.log(d,'timeline_verified',source=m['sha'],frames=m['count'],samples=a['samples'],extra=extra)
    r.put(d/'progress.json',dict(ready=True))

def render_review(root,info):
    data=json.dumps(info,ensure_ascii=True).replace('<',r'\u003c')
    templates=json.dumps({f.stem:f.read_text() for f in root.glob('*.xml')}).replace('<',r'\u003c')
    page=Path(__file__).with_name('timeline.html').read_text().replace('XML_DATA',templates).replace('EDIT_DATA',data)
    (root/'Review.html').write_text(page)

if __name__=='__main__':
    d=r.RUN/sys.argv[1]
    try:build(d,r.load(d/'job.json'))
    except Exception as e:
        r.put(d/'progress.json',dict(error=str(e)));raise
