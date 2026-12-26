"""Local cut checks. No model dependencies in the agent process."""
import re,math,wave,array,json
from pathlib import Path

def words(seg,tokenizer,base):
    groups=[]
    for token,ts in zip(seg['tokens'].tolist(),seg['token_timestamps'].tolist()):
        if token>=tokenizer.eos_token_id:continue
        if not groups or tokenizer.convert_ids_to_tokens(token).startswith('Ġ'):
            groups.append([[],round(24*(base+ts))])
        groups[-1][0].append(token)
    return [(tokenizer.decode(ids).strip(),t) for ids,t in groups if tokenizer.decode(ids).strip()]

def acoustics(x):
    import numpy as np
    windows=x[:len(x)//160*160].reshape(-1,160)
    db=10*np.log10((windows**2).mean(1)+1e-11)
    gate=max(-58,min(-32,float(np.percentile(db,90))-27))
    spans=[]
    for a,b in np.diff(np.r_[False,db<gate,False].astype(int)).nonzero()[0].reshape(-1,2):
        if b-a>=9:spans.append([round(a*.24),round(b*.24)])
    # Quiet, noisy intervals are breath candidates, also possible room or sibilant noise.
    zcr=(np.diff(np.signbit(windows),axis=1)).mean(1)
    noisy=(db>gate-8)&(db<gate+12)&(zcr>.11)
    breaths=[]
    for a,b in np.diff(np.r_[False,np.convolve(noisy.astype(float),np.ones(7)/7,'same')>.55,False].astype(int)).nonzero()[0].reshape(-1,2):
        if 9<=b-a<=95:breaths.append([round(a*.24),round(b*.24)])
    return dict(pauses=spans,possible_breaths=breaths,gate_db=round(gate,1))

def attach(q,starts,shift):
    starts=[(w,t+round(24*shift)) for w,t in starts]
    marks=[q['start']]+[max(q['start'],min(q['end'],t)) for w,t in starts[1:]]+[q['end']]
    q['words']=[dict(word=w,start=marks[i],end=marks[i+1]) for i,(w,t) in enumerate(starts)]

def trim(q,key):
    if ':' not in key:return q
    m=re.fullmatch(r'Q\d+:([1-9]\d*)-([1-9]\d*)',key)
    if not m:raise ValueError('Use Q0001:1-4 for an inclusive word range')
    a,b=map(int,m.groups());w=q.get('words',[])
    if not 1<=a<=b<=len(w) or w[a-1]['start']>=w[b-1]['end']:raise ValueError('Invalid word range')
    from documentary import stamp
    l,r=w[a-1]['start'],w[b-1]['end']
    return dict(q,id=key,start=l,end=r,tc=stamp(l),out=stamp(r),text=' '.join(x['word'] for x in w[a-1:b]),words=w[a-1:b],
        removed_head=' '.join(x['word'] for x in w[:a-1]),removed_tail=' '.join(x['word'] for x in w[b:]))

def terminal(t):
    return bool(re.search(r'[.!?…][”"\x27)]*$',t.strip()))
def context(s,q):
    k=q['id'].split(':')[0]
    allq=s['quotes'];i=next(i for i,v in enumerate(allq) if v['id']==k)
    prev=allq[i-1] if i and allq[i-1]['source']==q['source'] else None
    after=allq[i+1] if i+1<len(allq) and allq[i+1]['source']==q['source'] else None
    return dict(before=q.get('removed_head') or (prev['text'] if prev else ''),after=q.get('removed_tail') or (after['text'] if after else ''),previous=prev['id'] if prev else None,following=after['id'] if after else None)
def review(s,rows):
    from documentary import norm
    blocks=[];notes=[];boundaries=[]
    tokens=set()
    def joined(a,b):return a and b and a['source']==b['source'] and a['end']==b['start']
    for i,q in enumerate(rows):
        a=rows[i-1] if i else None;b=rows[i+1] if i+1<len(rows) else None
        c=context(s,q);k=q['id'];t=q['text'];src=q['source']
        incoming=not joined(a,q);outgoing=not joined(q,b)
        if incoming and c['before'] and not terminal(c['before']) and (t[:1].islower() or c['before'].endswith(',')):
            blocks.append(k+' · Starts inside a thought. Check preceding words: '+c['before'][-90:])
        if outgoing and not terminal(t) and (t.endswith((',',':',';')) or c['after'][:1].islower()):
            blocks.append(k+' · Ends inside a thought. Check following words: '+c['after'][:90])
        elif outgoing and not terminal(t):notes.append(k+' · Verify sentence ending')
        if incoming and re.match(r'(?i)^(and|but|therefore|because|then|so|that|pero|por eso|porque|entonces)\b',t):
            notes.append(k+' · Check missing premise or antecedent')
        for side in ('removed_head','removed_tail'):
            if re.search(r"(?i)\b(no|not|never|unless|only|except|if|without|nunca|sin|excepto|solo|si|jamás|tampoco|\w+n.t)\b",q.get(side,'')):
                blocks.append(k+' · Removed qualifier or negation. Restore context.')
        if any(p['source']==src and max(p['start'],q['start'])<min(p['end'],q['end']) for p in rows[:i]):
            blocks.append(k+' · Overlaps previously selected material')
        w=norm(t).split();phrases={tuple(w[j:j+5]) for j in range(len(w)-4)}
        if phrases&tokens:notes.append(k+' · Repeated phrase across selections')
        tokens.update(phrases)
        if a and incoming:
            if a['source']==src and q['start']<a['start']:notes.append(k+' · Source order reversed')
            if c['before'] and a['source']!=src:
                notes.append(k+' · Compare incoming context with omitted lead-in: '+c['before'][-110:])
            if a['source']!=src:notes.append(k+' · Take change. Verify attribution and ambience.')
            voice='unknown' if 'Unknown' in (a['speaker'],q['speaker']) else 'similar cluster' if a['speaker']==q['speaker'] else 'different clusters'
            if voice!='similar cluster':notes.append(k+' · Voice match '+voice)
            boundaries.append(dict(left=a['id'],right=k,voice=voice,gap_frames=q['start']-a['end'] if src==a['source'] else None))
        for edge in ('start','end'):
            if (edge=='start' and not incoming) or (edge=='end' and not outgoing):continue
            info=s['items'][src].get('acoustics',{})
            if any(l<=q[edge]<=r for l,r in info.get('possible_breaths',[])):notes.append(k+' · Possible breath at '+edge)
            if not any(l-1<=q[edge]<=r+1 for l,r in info.get('pauses',[])):notes.append(k+' · No measured pause at '+edge)
    return dict(blocks=blocks,review=notes,joins=boundaries,meaning='Agent must check narrative logic, attribution and omitted context. Acoustic and text cues are estimates.')

def render(d,rows,path):
    # Mix a short tail handle into the next clip, with unchanged record duration.
    def read(q,extra):
        with wave.open(str(d/(q['source']+'.wav')),'rb') as f:
            if (f.getframerate(),f.getnchannels(),f.getsampwidth())!=(48000,2,2):raise ValueError('Invalid monitoring PCM')
            f.setpos(q['start']*2000)
            length=(q['end']-q['start'])*2000
            v=array.array('h',f.readframes(length+extra))
            if len(v)<length*2:raise ValueError('Audio ends before select')
            return v[:length*2],v[length*2:]
    tail=[];edits=[];offset=0
    with wave.open(str(path),'wb') as out:
        out.setparams((2,2,48000,0,'NONE','NONE'))
        for i,q in enumerate(rows):
            v,next_tail=read(q,384)
            if i:
                prev=rows[i-1]
                if prev['source']!=q['source'] or prev['end']!=q['start']:
                    n=min(len(tail)//2,len(v)//2)
                    for j in range(n):
                        u=.5-.5*math.cos(math.pi*(j+1)/n)
                        for c in (0,1):
                            idx=j*2+c;v[idx]=round(tail[idx]*(1-u)+v[idx]*u)
                    edits.append(dict(record_sample=offset,tail_crossfade_samples=n))
            out.writeframes(v.tobytes());offset+=len(v)//2;tail=next_tail
    return edits

def snap(q,pauses):
    """At sentence boundaries, prefer a preceding pause to a late ASR token."""
    words=q['words']
    for left,right in zip(words,words[1:]):
        if not terminal(left['word']):continue
        t=right['start']
        choices=[(a+b)//2 for a,b in pauses if b-a>=3 and 0<=t-b<=10 and left['start']<a and b<=right['end']]
        if choices:
            right['asr_start']=t
            right['start']=left['end']=max(choices)
