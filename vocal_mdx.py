"""Vocal pass on the music estimate. ONNX, 44.1 kHz stereo."""
from pathlib import Path
from engine import digest
import numpy as np
SHA='ce74ef3b6a6024ce44211a07be9cf8bc6d87728cc852a68ab34eb8e58cde9c8b'
def extract(music):
    from archive import resample
    import torch,onnxruntime as ort
    path=Path(__file__).resolve().parent/'models/kim-vocal-2.onnx'
    if digest(path)!=SHA:raise ValueError('Verify vocal model')
    torch.set_num_threads(4)
    opt=ort.SessionOptions()
    opt.intra_op_num_threads=6
    ort.disable_telemetry_events()
    sess=ort.InferenceSession(str(path),opt,providers=['CPUExecutionProvider'])
    inp=sess.get_inputs()[0]
    print(inp.shape,flush=True)
    x=torch.tensor(resample(music.astype('f')/8388608,48000,44100).T.copy())
    n=7680;hop=1024;length=255*hop;step=length//2
    padded=torch.nn.functional.pad(x,(step,length))
    output=torch.zeros_like(padded)
    win=torch.hann_window(n)
    fade=torch.hann_window(length)
    for start in range(0,x.shape[1]+step,step):
        z=torch.stft(padded[:,start:start+length],n,hop,window=win,return_complex=True)
        inputs=torch.view_as_real(z).permute(0,3,1,2).reshape(1,4,-1,256)[:,:,:3072].contiguous()
        inputs[:,:,:3]=0
        y=sess.run(None,{inp.name:inputs.numpy()})[0]
        spec=torch.view_as_complex(torch.from_numpy(y).reshape(2,2,3072,256).permute(0,2,3,1).contiguous())
        block=torch.istft(torch.nn.functional.pad(spec,(0,0,0,n//2+1-3072)),n,hop,window=win,length=length)
        output[:,start:start+length]+=block*fade
    y=output[:,step:step+x.shape[1]].T.numpy()*1.009
    return resample(y,44100,48000)[:len(music)],'CPU'
