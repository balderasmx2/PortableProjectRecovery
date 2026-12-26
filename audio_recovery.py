"""Offline listening passes. No semantic source labels."""
import csv,json,subprocess,zipfile,wave,re
from pathlib import Path
RATE=48000

def separate(x):
    import numpy as np
    # Soft percussive mask from energy over time and neighboring frequencies.
    n=2048;hop=512
    w=np.hanning(n).astype('f')
    z=np.pad(x,((n,n),(0,0)))
    frames=np.lib.stride_tricks.sliding_window_view(z,n,axis=0)[::hop]
    out=np.zeros_like(z);center=np.zeros_like(z)
    score=[]
    for a in range(0,len(frames),256):
        l=max(0,a-8);r=min(len(frames),a+264)
        spec=np.fft.rfft(frames[l:r]*w)
        mag=np.abs(spec).mean(axis=1)
        def median(arr,axis):
            pad=[(0,0),(0,0)];pad[axis]=(8,8)
            return np.median(np.lib.stride_tricks.sliding_window_view(np.pad(arr,pad,mode='edge'),17,axis=axis),axis=-1)
        t=median(mag,0);f=median(mag,1)
        part=slice(a-l,a-l+256)
        mask=(f*f/(f*f+4*t*t+1e-14))[part]
        src=spec[part]
        score.extend(np.mean((mask*mag[part])**2,axis=1).tolist())
        attack=src*mask[:,None,:]
        other=src-attack
        mid=other.mean(axis=1)
        side=(other[:,0]-other[:,1])*.5
        energy=np.abs(mid)**2
        c=mid*(energy/(energy+4*np.abs(side)**2+1e-14))
        for dest,freq in ((out,attack),(center,c[:,None,:])):
            blocks=np.fft.irfft(freq)*w/1.5
            for j,block in enumerate(blocks):
                start=(a+j)*hop
                dest[start:start+n]+=block.T
    return center[n:-n],out[n:-n],score

def wav(file,values):
    import numpy as np
    y=values.astype('<i4')
    with wave.open(str(file),'wb') as dst:
        dst.setparams((2,3,RATE,0,'NONE','not compressed'))
        dst.writeframes(y.view(np.uint8).reshape(-1,4)[:,:3].tobytes())

def readwav(file):
    import numpy as np
    with wave.open(str(file),'rb') as src:
        assert src.getparams()[:3]==(2,3,RATE)
        a=np.frombuffer(src.readframes(src.getnframes()),np.uint8).reshape(-1,3).astype('i4')
    return ((a[:,0]+(a[:,1]<<8)+(a[:,2]<<16))<<8>>8).reshape(-1,2)

def build(d,path,progress,ai=False,offset=0,duration=60):
    from engine import digest
    import numpy as np
    path=path.resolve(strict=True)
    if path.suffix.lower() not in ('.mov','.mp4','.wav','.mp3','.m4a','.flac','.mkv','.aiff','.aac'):raise ValueError('Select a supported media file.')
    sha=digest(path)
    args=['-v','error','-protocol_whitelist','file']
    streams=json.loads(subprocess.check_output(['ffprobe',*args,'-select_streams','a','-show_entries','stream=index,channels,sample_rate,codec_name,start_time,duration','-of','json',str(path)],timeout=30))['streams']
    if not streams or streams[0]['channels'] not in (1,2):raise ValueError('Need a mono or stereo first audio track.')
    progress('Decoding the first audio stream')
    if not (0<=offset<864000 and .5<=duration<=60):raise ValueError('Check the start and length in seconds')
    seek=['-ss',str(offset)] if ai and offset else []
    raw=subprocess.check_output(['ffmpeg',*args,'-nostdin',*seek,'-i',str(path),'-map','0:a:0','-t',str(duration) if ai else '61','-ac','2','-ar',str(RATE),'-f','f32le','-'],timeout=120)
    x=np.frombuffer(raw,'<f4').reshape(-1,2)
    if not RATE//2<=len(x)<=RATE*60 or not np.isfinite(x).all():raise ValueError('Select 0.5 to 60 seconds of audio.')
    if digest(path)!=sha:raise ValueError('File changed during decode.')
    if ai:
        from archive import render
        return render(d,x,streams,path,sha,progress,offset=offset)
    progress('Separating center, stereo remainder and attacks')
    mid,att,score=separate(x)
    rest=x-mid-att
    gain=min(1,.96/max(1e-8,*[float(np.max(abs(v))) for v in (x,mid,att,rest)]))
    def pcm(v):return np.rint(v.astype('d')*gain*8388608).astype('i4')
    ref=pcm(x);m=pcm(mid);a=pcm(att)
    tracks={'Mix':ref,'Center':m,'Remainder':ref-m-a,'Attacks':a}
    def db(val):return round(float(20*np.log10(max(1.e-6,val))),2)
    levels={}
    for name,v in tracks.items():
        wav(d/(name+'.wav'),v)
        levels[name]=db(np.sqrt(np.mean((v/8388608)**2)))
    delta=readwav(d/'Mix.wav')-sum(readwav(d/(name+'.wav')) for name in list(tracks)[1:])
    error=int(np.max(abs(delta)))
    if error:raise ValueError('Recombined samples differ')
    peaks=[]
    for i in np.argsort(score)[::-1]:
        sample=int(i)*512-1024
        if score[i]<1e-7:break
        if 0<=sample<len(x) and all(abs(sample-p)>RATE*.6 for p in peaks):peaks.append(sample)
        if len(peaks)==8:break
    cues=[]
    for i,p in enumerate(sorted(peaks),1):
        l=max(0,p-9600);r=min(len(x),p+24000);k=f'FX{i:02}'
        wav(d/(k+'.wav'),a[l:r])
        cues.append(dict(id=k,start_sample=l,end_exclusive=r,peak_s=round(p/RATE,4),attack_peak_dbfs=db(np.max(abs(a[l:r]))/8388608)))
    with (d/'cues.csv').open('w') as file:
        writer=csv.writer(file);writer.writerow(['id','start_sample','end_exclusive','peak_s','attack_peak_dbfs'])
        writer.writerows(c.values() for c in cues)
    power=np.sqrt(np.mean(x.astype('d')**2))
    ratio=db(np.sqrt(np.mean(((x[:,0]-x[:,1])*.5)**2))/max(power,1e-12))
    notes=['First audio stream only. Stereo WAV at 48 kHz, time from decoded audio start. Common headroom gain on all outputs.',
           'Center includes centered music and voice. Remainder can include dialogue. Attacks may be drums, speech or effects. No clean DX, MX or FX isolation.',
           'Sample equality checks the three exported passes against Mix.wav only. Listen for leakage and timing before reuse.']
    if ratio<-20:notes.append('Little stereo separation. Center isolation may be weak.')
    s=dict(mode='audio',items={'M':dict(name=path.name,sha=sha,path=str(path))},streams=streams,samples=len(x),rate=RATE,seconds=len(x)/RATE,common_gain_db=db(gain),side_relative_db=ratio,levels_rms_dbfs=levels,maximum_sample_error=error,cues=cues,warnings=notes,clearance=False)
    (d/'project.json').write_text(json.dumps(s))
    (d/'audio.json').write_text(json.dumps({**s,'items':{'M':dict(name=path.name,sha=sha)}},indent=2))
    with zipfile.ZipFile(d/'project.zip','x') as z:
        for file in [*[d/(k+'.wav') for k in tracks],*d.glob('FX??.wav'),d/'audio.json',d/'cues.csv']:z.write(file,file.name)
    return s

def act(d,s,args,log,put):
    rows={c['id']:c for c in s['cues']}
    rows['M']={k:v for k,v in s.items() if k!='cues'}
    ids=[]
    if args==['brief']:
        result=dict(method=s.get('model','Stereo DSP'),seconds=s['seconds'],tracks=s['levels_rms_dbfs'],ids=list(rows),limits=s['warnings'],tools=['inspect M [FX IDs]','advise "English review"'])
    elif args[:1]==['inspect'] and 1<len(args)<=10 and all(i in rows for i in args[1:]):
        ids=args[1:];result={i:rows[i] for i in ids}
    elif len(args)==2 and args[0]=='advise' and 20<=len(args[1])<=4000:
        inspected=set()
        for line in (d/'events.jsonl').read_text().splitlines():
            event=json.loads(line)
            if event.get('action')=='inspect':inspected.update(event['ids'])
        if 'M' not in inspected or (s['cues'] and not inspected.intersection(re.findall(r'\bFX\d{2}\b',args[1]))):
            return dict(error='Inspect M and cite an inspected cue if available.',clearance=False)
        result=dict(reason=args[1],inspected=sorted(inspected),recorded=True,decision='needs_review',clearance=False)
        put(d/'review.json',result)
    else:return dict(error='Use brief, inspect M with listed IDs, or advise.',clearance=False)
    log(d,'agent',action=args[0],ids=ids)
    return result
