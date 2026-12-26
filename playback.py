"""Indexed review frames, optional audio and non-destructive editor decisions."""
import fcntl
import json
from pathlib import Path
import subprocess
import tempfile
import threading
import xml.etree.ElementTree as ET
import recovery as r

_guard = threading.Lock()
_jobs = {}


def build(d):
    from engine import digest
    s = r.load(d/'project.json')
    m = s['items']['M']
    src = Path(m['path'])
    if s['mode'] != 'split' or not src.is_file() or digest(src) != m['sha']:
        raise ValueError('Reconnect the original master.')
    with tempfile.TemporaryDirectory(dir=d) as tmp:
        out = Path(tmp)
        ff = ['ffmpeg','-nostdin','-v','error','-threads','3','-i',str(src)]
        subprocess.run(ff+['-map','0:v:0','-vf','scale=768:432:force_original_aspect_ratio=decrease',
                           '-fps_mode','passthrough','-q:v','3','-threads','3','-start_number','0',
                           str(out/'%d.jpg')],check=True,timeout=900)
        if len(list(out.glob('*.jpg'))) != s['frames_checked']:
            raise ValueError('Frame count mismatch.')
        streams = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries',
            'stream=codec_type,start_time','-of','json',str(src)],timeout=30))['streams']
        def start(kind):
            return next((float(a['start_time']) for a in streams if a['codec_type']==kind and 'start_time' in a),None)
        a,v = start('audio'),start('video')
        if a is not None and v is not None and abs(a-v)<0.001:
            subprocess.run(ff+['-map','0:a:0','-ac','2','-ar','48000','-t',str(s['frames_checked']/s['fps']),
                               str(out/'sound.wav')],check=True,timeout=300)
        if digest(src)!=m['sha']:
            raise ValueError('Master changed during preview.')
        (out/'manifest.json').write_text(json.dumps(dict(ready=True,audio=(out/'sound.wav').exists(),sha=m['sha'])))
        out.rename(d/'preview')


def prepare(d):
    path = d/'preview'/'manifest.json'
    if path.exists():
        return r.load(path)
    def work():
        try:
            with (d/'preview.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX)
                if not path.exists():
                    build(d)
                    r.log(d,'preview',ready=True)
        except Exception as exc:
            r.log(d,'preview_error',error=str(exc))
            _jobs[d] = dict(error='Preview unavailable. Check the source and reopen Live Review.')
    with _guard:
        if d not in _jobs:
            _jobs[d] = dict(ready=False)
            threading.Thread(target=work,daemon=True).start()
        return _jobs[d]


def save(root, req):
    from live_review import snapshot
    if not isinstance(req,dict):
        raise ValueError('Invalid decision')
    with (root/'.mcp.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        s = snapshot(root)
        if not s.get('key') or s['key']!=req.get('key'):
            raise ValueError('Case changed. Reload before editing.')
        d = root/s['key']
        c = next((c for c in s['cuts'] if c['id']==req.get('event')),None)
        action = req.get('action')
        if not c or action not in ('keep','trim','flag','reset'):
            raise ValueError('Invalid edit')
        head,tail = req.get('head',0),req.get('tail',0)
        size = c['end']-c['start']
        if any(type(x) is not int or x<0 for x in (head,tail)) or head+tail>size or (head+tail>0)!=(action=='trim'):
            raise ValueError('Check the trim length.')
        edits = s['edits']
        if req.get('revision')!=s['revision']:
            raise ValueError('Decisions changed. Refresh before editing.')
        if action=='reset':
            edits.pop(c['id'],None)
        else:
            edits[c['id']]=dict(action=action,head=head,tail=tail)
        total = s['count']-sum(e['head']+e['tail'] for e in edits.values())
        if not total:
            raise ValueError('Keep at least one frame.')
        result = dict(revision=s['revision']+1, edits=edits,frames=total,clearance=False)
        r.put(d/'editor.json',result)
        r.log(d,'editor',event_id=c['id'],action=action,head=head,tail=tail,revision=result['revision'])
        return result


def revised_xml(d):
    from exports import xml
    s = r.load(d/'project.json')
    if s['mode']!='split':
        raise ValueError('Picture split required')
    edits=r.load(d/'editor.json')['edits']
    kept=[]
    pos=0
    for c in s['cuts']:
        e=edits.get(c['id'],{})
        size=c['end']-c['start']-e.get('head',0)-e.get('tail',0)
        if size:
            kept.append(dict(c,start=pos,end=pos+size,src_in=c['src_in']+e.get('head',0)))
            pos+=size
    s['cuts']=kept
    tree=ET.fromstring(xml(s))
    tree.find('sequence/duration').text=str(pos)
    tree.find('sequence/name').text='Editor cut - picture only'
    return ET.tostring(tree,encoding='utf-8',xml_declaration=True)
