"""Second pass on the music estimate. Preserve the first pass and its gain."""
from pathlib import Path
import json,zipfile,time
from engine import digest
from audio_recovery import readwav,wav
import numpy as np

SHA='a004b2790d73ffeaa535db458a1a79b539dfdbafbccc31f275d07e632ebd7816'

def extract(music):
    import torch,torchaudio
    path=Path(__file__).resolve().parent/'models/hdemucs_high_trained.pt'
    if digest(path)!=SHA:raise ValueError('Verify HDemucs weights')
    torch.set_num_threads(4)
    device='cuda' if torch.cuda.is_available() else 'cpu'
    model=torchaudio.models.hdemucs_high(sources=['drums','bass','other','vocals'])
    model.load_state_dict(torch.load(path,map_location='cpu',weights_only=True))
    model.to(device).eval()
    x=torch.tensor(music.T.copy(),dtype=torch.float32,device=device)/8388608
    x=torchaudio.functional.resample(x,48000,44100)
    ref=x.mean(0);mu=ref.mean();std=ref.std().clamp_min(1e-6)
    x=(x-mu)/std
    hop=44100*4
    padded=torch.nn.functional.pad(x,(hop,2*hop))
    out=torch.zeros_like(padded[0:2])
    window=torch.hann_window(hop*2,device=device)
    with torch.inference_mode():
        for i in range(0,x.size(1)+hop,hop):
            print('window',i//hop,device,flush=True)
            block=padded[:,i:i+2*hop]
            y=model(block[None])[0,3]
            out[:,i:i+2*hop]+=y*window
        y=out[:,hop:hop+x.size(1)]*std
        return torchaudio.functional.resample(y,44100,48000)[:,:len(music)].T.cpu().numpy(),device

def render(src,d,extractor=extract):
    start=time.monotonic()
    s=json.loads((src/'project.json').read_text())
    if s['mode']!='audio' or not s.get('ai') or s.get('parent'):raise ValueError('Use a first-pass AI case')
    tracks={k:readwav(src/(k+'.wav')).astype('int64') for k in ['Dialogue','Music','Effects','Mix','Residual']}
    v,device=extractor(tracks['Music'])
    if v.shape!=tracks['Music'].shape or not np.isfinite(v).all():raise ValueError('Invalid vocal estimate')
    delta=np.rint(v*8388608).astype('int64')
    tracks['Dialogue']+=delta
    tracks['Music']-=delta
    tracks['ME']=tracks['Music']+tracks['Effects']
    if any(np.max(np.abs(x))>=8388608 for x in tracks.values()):raise ValueError('Insufficient headroom')
    for k,x in tracks.items():
        wav(d/(k+'.wav'),x)
        if not np.array_equal(readwav(d/(k+'.wav')),x):raise ValueError('PCM readback mismatch')
    if np.any(tracks['Mix']-tracks['ME']-tracks['Dialogue']-tracks['Residual']):raise ValueError('Rebuild mismatch')
    import shutil
    for f in ['cues.csv']+[cue['id']+'.wav' for cue in s['cues']]:shutil.copyfile(src/f,d/f)
    name='Kim Vocal 2' if extractor.__module__=='vocal_mdx' else 'HDemucs'
    s['first_pass_s']=s['elapsed_s']
    s['voice_pass_s']=round(time.monotonic()-start,2)
    s.update(parent=src.name,model='TIGER + '+name+' · voice rescue',engine=name+' '+device,
             voice_sha=__import__(extractor.__module__).SHA,elapsed_s=round(s["first_pass_s"]+s["voice_pass_s"],2),
             levels_rms_dbfs={k:round(float(20*np.log10(max(1e-8,np.mean(x.astype(float)**2)**.5/8388608))),2) for k,x in tracks.items()})
    s['warnings'].append('Voice rescue moves estimated vocals from Music to Dialogue. May include singing or instruments. Check both by ear.')
    (d/'project.json').write_text(json.dumps(s))
    (d/'audio.json').write_text(json.dumps({**s,'items':{'M':{k:v for k,v in s['items']['M'].items() if k!='path'}}},indent=2))
    with zipfile.ZipFile(d/'project.zip','x') as z:
        for f in sorted(d.glob('*.wav'))+[d/'audio.json',d/'cues.csv']:z.write(f,f.name)
    return s

if __name__=='__main__':
    import recovery as r,sys,re
    if not re.fullmatch('rc-[a-f0-9]{10}',sys.argv[1]):sys.exit(2)
    src=r.RUN/sys.argv[1];d=r.new();print(d.name,flush=True)
    try:
        import vocal_mdx
        s=render(src,d,vocal_mdx.extract if sys.argv[2:]==["mdx"] else extract)
        r.log(d,'voice_rescue',parent=src.name,sha=s['items']['M']['sha'],seconds=s['seconds'],device=s['engine'])
        r.put(d/'progress.json',dict(ready=True))
        print(s['levels_rms_dbfs'])
    except Exception as exc:
        r.put(d/'progress.json',dict(error=str(exc)))
        raise
