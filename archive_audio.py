"""Optional archival derivatives. Never replace or normalize the isolated originals."""
import json, subprocess, wave
import numpy as np

def pcm(path):
    with wave.open(str(path),'rb') as f:
        if (f.getframerate(),f.getnchannels(),f.getsampwidth())!=(48000,2,3):
            raise ValueError('Expected 24-bit stereo PCM at 48 kHz')
        u=np.frombuffer(f.readframes(f.getnframes()),np.uint8).reshape(-1,2,3).astype(np.int32)
        return ((u[:,:,0]|u[:,:,1]<<8|u[:,:,2]<<16)^8388608)-8388608

def restore(path,dest):
    x=pcm(path)
    block=x[:48000*(len(x)//48000)].reshape(-1,48000,2)
    hz=[]
    if len(block):
        spectrum=np.abs(np.fft.rfft(block*np.hanning(48000)[None,:,None],axis=1)).mean(axis=2)
        for f in [50,60,100,120]:
            floor=np.median(spectrum[:,f-5:f+6],axis=1)
            if np.mean(spectrum[:,f]>12*np.maximum(floor,1))>.8:hz.append(f)
    filters=['apad=pad_len=48000']+['bandreject=f=%d:t=h:w=3'%f for f in hz]+['adeclick=t=4','afftdn=nr=6:nf=-48']
    data=subprocess.check_output(['ffmpeg','-v','error','-nostdin','-i',str(path),'-af',','.join(filters),'-f','s24le','-'],timeout=100)
    # Measure filter latency on the strongest channel before committing the preview.
    ch=np.argmax(np.sum(np.abs(x.astype(float)),axis=0))
    # Use full precision for quiet voices.
    u=np.frombuffer(data,np.uint8).reshape(-1,2,3)[:,ch].astype(np.int32)
    y=((u[:,0]|u[:,1]<<8|u[:,2]<<16)^8388608)-8388608
    n=min(len(x),480000)
    start=min(max(0,int(np.argmax(abs(x[:,ch])))-n//2),len(x)-n)
    a=x[start:start+n,ch].astype(float)
    b=y[start:start+n+24000].astype(float)
    if not a.any():raise ValueError('No dialogue energy')
    corr=np.fft.irfft(np.conj(np.fft.rfft(a,len(b)))*np.fft.rfft(b),len(b))
    lag=int(np.argmax(corr[:len(b)-n+1]))
    sim=float(corr[lag]/max(1,np.linalg.norm(a)*np.linalg.norm(b[lag:lag+n])))
    if sim<.65 or len(data)<(lag+len(x))*6:raise ValueError('Cannot verify cleanup timing')
    with wave.open(str(dest),'wb') as f:
        f.setparams((2,3,48000,0,'NONE','NONE'))
        f.writeframes(data[lag*6:(lag+len(x))*6])
    return dict(notches_hz=hz,delay_removed_samples=lag,correlation=round(sim,5),samples=len(x),filters=filters)

def draft(path):
    import documentary as doc
    engine=doc.Analyzer()
    rows,issues=engine.transcribe(doc.audio(path),'auto')
    return dict(rows=[dict(start=q['left']/16000,end=q['right']/16000,text=q['text'],voice=q['speaker']) for q in rows],
                issues=issues,device=engine.device)
