"""TIGER-DnR estimates on a mono guide, with stereo mixture masks."""
import time,json,subprocess as sp,zipfile,csv
from pathlib import Path
SHA='2189859ac7e89cf4d9d284c6f393e737aaa2b3233ed7ee424ad622012bce7bca'
def resample(x,src,dst):
    import numpy as np
    raw=sp.run(['ffmpeg','-v','error','-nostdin','-f','f32le','-ar',str(src),'-ac','2','-i','pipe:0','-ar',str(dst),'-f','f32le','pipe:1'],input=x.astype('<f4').tobytes(),stdout=sp.PIPE,check=True).stdout
    return np.frombuffer(raw,'<f4').reshape(-1,2)
def separate(x,progress):
    import numpy as np,onnxruntime as ort
    from engine import digest
    model=Path(__file__).resolve().parent/'models/tiger.int8.onnx'
    if not model.is_file() or digest(model)!=SHA:raise ValueError('Missing or unverified TIGER weights. See README.')
    ort.disable_telemetry_events()
    opts=ort.SessionOptions();opts.intra_op_num_threads=6;opts.log_severity_level=3
    sess=ort.InferenceSession(str(model),opts,providers=['CPUExecutionProvider'])
    v=resample(x,48000,44100)
    hop=44100*4;length=hop*3;n=2048
    guide=np.mean(v,axis=1)
    if np.mean(guide**2)<1e-4*np.mean(v**2) or not np.any(guide):raise ValueError('Silent or phase-cancelled mono guide. Inspect the source channels.')
    padded=np.pad(v,((2*hop,length),(0,0)))
    outputs=np.zeros((3,*padded.shape),dtype='f')
    window=np.hanning(n+1)[:-1].astype('f')
    starts=range(0,len(v)+2*hop,hop)
    weight=np.zeros(length+n,'f')
    for i in range(1034):weight[i*512:i*512+n]+=window**2
    for idx,start in enumerate(starts):
        progress(f'TIGER · segment {idx+1} / {len(starts)} · local CPU')
        block=np.pad(padded[start:start+length],((1024,1024),(0,0)),mode='reflect')
        frames=np.lib.stride_tricks.sliding_window_view(block,n,axis=0)[::512]
        spec=np.fft.rfft(frames*window).astype('complex64')
        mid=spec.mean(axis=1).T
        raw=sess.run(['stems_spec'],{'mix_spec':np.stack([mid.real,mid.imag])[None].copy()})[0]
        if not np.isfinite(raw).all():raise ValueError('Non-finite model output')
        power=(raw.reshape(3,2,1025,1034)**2).sum(axis=1).transpose(0,2,1)
        masks=(power+1e-12)/(power.sum(axis=0)+3e-12)
        for j in range(3):
            parts=np.fft.irfft(spec*masks[j,:,None,:])*window
            buf=np.zeros_like(block)
            for i,part in enumerate(parts):buf[i*512:i*512+n]+=part.T
            outputs[j,start:start+length]+=buf[1024:1024+length]/weight[1024:1024+length,None]/3
    return np.stack([resample(out[2*hop:2*hop+len(v)],44100,48000)[:len(x)] for out in outputs])

def render(d,x,streams,path,sha,progress,infer=separate,offset=0):
    import numpy as np
    from audio_recovery import wav,readwav
    from engine import digest
    start=time.monotonic()
    tracks=infer(x,progress)
    if tracks.shape!=(3,*x.shape) or not np.isfinite(tracks).all():raise ValueError('Invalid stem shape')
    if digest(path)!=sha:raise ValueError('Source changed during separation')
    def db(v):return round(float(20*np.log10(max(1e-8,v))),2)
    def rms(v):return np.mean(v.astype('d')**2)**.5
    residual=x-tracks.sum(axis=0)
    gain=min(1,.94/max(1e-8,*[float(np.max(abs(v))) for v in (x,*tracks,tracks[1]+tracks[2],tracks.sum(axis=0),residual)]))
    def pcm(v):return np.rint(v.astype('d')*gain*8388608).astype('i4')
    dx,mx,fx=[pcm(v) for v in tracks]
    ref=pcm(x)
    values=dict(Mix=ref,Dialogue=dx,Music=mx,Effects=fx,ME=mx+fx,Residual=ref-dx-mx-fx)
    levels={};files=[]
    for k,v in values.items():
        f=d/(k+'.wav');wav(f,v)
        if not np.array_equal(readwav(f),v):raise ValueError('WAV validation failed')
        files.append(f);levels[k]=db(rms(v)/8388608)
    error=int(np.abs(ref-dx-mx-fx-values['Residual']).max())
    score=np.max(abs(fx[:len(x)//480*480].reshape(-1,480,2)),axis=(1,2))
    cues=[]
    for i in np.argsort(score)[::-1]:
        sample=int(i)*480
        if score[i]<100:break
        if any(abs(c['peak_s']-sample/48000)<.75 for c in cues):continue
        l=max(0,sample-12000);r=min(len(x),sample+36000)
        k=f'FX{len(cues)+1:02}';f=d/(k+'.wav');wav(f,fx[l:r]);files.append(f)
        cues.append(dict(id=k,start_sample=l,end_exclusive=r,peak_s=sample/48000,attack_peak_dbfs=db(score[i]/8388608)))
        if len(cues)==8:break
    with (d/'cues.csv').open('w') as file:
        writer=csv.writer(file);writer.writerow(['id','start_sample','end_exclusive','peak_window_s','peak_dbfs'])
        writer.writerows(c.values() for c in cues)
    notes=['First stream · 48 kHz stereo · common gain. AI estimates, not original stems. Listen for cross-talk, lost ambience and timing.',
           'M&E = Music + Effects. May retain speech. FX times locate 10 ms peak windows. No semantic identification.',
           'Only the sum including Residual matches Mix.wav exactly. Keep the source master for preservation.']
    s=dict(mode='audio',ai=True,source_in_s=offset,cue_origin='Excerpt start, seconds from requested file position',model='TIGER-DnR INT8 / stereo ratio masks',engine='ONNX CPU',model_sha=SHA,elapsed_s=round(time.monotonic()-start,2),items={'M':dict(name=path.name,sha=sha,path=str(path))},streams=streams,samples=len(x),rate=48000,seconds=len(x)/48000,common_gain_db=db(gain),side_relative_db=db(rms((x[:,0]-x[:,1])/2)/max(rms(x),1e-10)),residual_relative_db=db(rms(residual)/max(rms(x),1e-10)),levels_rms_dbfs=levels,maximum_sample_error=error,cues=cues,warnings=notes,clearance=False)
    (d/'project.json').write_text(json.dumps(s))
    (d/'audio.json').write_text(json.dumps({**s,'items':{'M':dict(name=path.name,sha=sha)}},indent=2))
    with zipfile.ZipFile(d/'project.zip','x') as z:
        for file in files+[d/'audio.json',d/'cues.csv']:z.write(file,file.name)
    return s
