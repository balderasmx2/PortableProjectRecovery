"""Single local separation job per staged master, shared by the desk and MCP."""
import asyncio
import time
import fcntl
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import recovery as r


def current(root):
    file=root/'.mcp-stage.json'
    if not file.exists():
        return dict(status='empty')
    stage=r.load(file)
    key=stage.get('audio')
    out=dict(status='staged',name=Path(stage['path']).name,clearance=False)
    out['pipeline']='TIGER only' if stage.get('audio_mode')=='tiger' else 'TIGER + Kim Vocal 2'
    if not key:
        return out
    if not re.fullmatch('rc-[0-9a-f]{10}',key) or (root/key).is_symlink():
        raise ValueError('Invalid audio case')
    d=root/key
    state=r.load(d/'progress.json')
    out.update(case_id=key,status='running',progress=state.get('message','Preparing'))
    if state.get('error'):
        out.update(status='failed',progress='Separation failed. Check the local case log and source.')
    elif state.get('ready'):
        s=r.read(d)
        if s['mode']!='audio' or not s.get('ai') or s['items']['M']['sha']!=stage['sha']:
            raise ValueError('Source mismatch')
        out.update(status='ready',pipeline=s.get('model',out['pipeline']),progress='Ready to audition',recorded=(d/'review.json').exists())
    return out


def worker(d):
    try:
        from engine import digest
        job=r.load(d/'job.json')
        path=Path(job['path'])
        if not path.is_file() or path.resolve()!=path or digest(path)!=job['sha']:
            raise ValueError('Reconnect the original source')
        mode=job.get('mode',r.load(r.RUN/'.mcp-stage.json').get('audio_mode','archive'))
        if mode not in ('archive','tiger'):
            raise ValueError('Invalid mode')
        r.process(d,design=(mode,path,0,60))
    except Exception as exc:
        r.put(d/'progress.json',dict(error=str(exc)))
        r.log(d,'worker_error',error=str(exc))
        raise


def run(action,case_id='',reason=''):
    with (r.RUN/'.mcp.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        file=r.RUN/'.mcp-stage.json'
        state=current(r.RUN)
        if state['status']=='empty':
            raise ValueError('Stage a movie or mix in Project Recovery first.')
        if action not in ('start','status','advise'):
            raise ValueError('Use start, status or advise.')
        if case_id and case_id!=state.get('case_id'):
            raise ValueError('Stale case. Check status.')
        if action=='start' and state['status']=='staged':
            stage=r.load(file)
            d=r.new()
            r.put(d/'job.json',dict(path=stage['path'],sha=stage['sha'],mode=stage.get('audio_mode','archive')))
            r.log(d,'mcp',action='start_stems',sha=stage['sha'],start=0,limit_seconds=60)
            with (d/'worker.log').open('ab') as log:
                subprocess.Popen([sys.executable,'-IB',str(Path(__file__).resolve()),d.name],
                    stdin=subprocess.DEVNULL,stdout=log,stderr=log,start_new_session=True)
            stage['audio']=d.name
            r.put(file,stage)
            state=current(r.RUN)
        if state['status']!='ready':
            if action=='advise':
                raise ValueError('No verified audio yet.')
            if state['status']=='running':
                state['next']=f"Continue now with ai_stems(action='status', case_id='{state['case_id']}'). The tool waits internally. Stay in this turn."
            return state
        d=r.RUN/state['case_id']
        if state['recorded']:
            return dict(state,decision='needs_review',already_recorded=True,saved_now=False)
        s=r.read(d)
        ids=[c['id'] for c in s['cues']]
        if action=='advise':
            if case_id!=d.name or not 20<=len(reason.strip())<=4000:
                raise ValueError('Include the exact audio case_id and a 20–4000 character reason.')
            if not set(re.findall(r'\bFX\d+\b',reason)).issubset(ids):
                raise ValueError('Unknown cue ID.')
            if re.search(r'\bE[0-9]+\b',reason) or any(k!=d.name for k in re.findall(r'rc-[0-9a-f]{10}',reason)):
                raise ValueError('Audio only. Use FX cue IDs and the audio case_id.')
            result=r.cli(d,['advise',reason])
            if result.get('error'):
                raise ValueError(result['error'])
            saved=r.load(d/'review.json')
            if saved.get('reason')!=reason or not saved.get('recorded'):
                raise ValueError('Could not verify the audio review.')
            r.log(d,'mcp',action='audio_review_verified',case_id=d.name)
            return dict(result,case_id=d.name,saved_now=True,scope='audio')
        evidence=r.cli(d,['inspect','M',*ids])
        ranked=sorted(s['cues'],key=lambda c:c.get('attack_peak_dbfs',-999),reverse=True)
        return dict(state,evidence=evidence,peak_order=[c['id'] for c in ranked],
                    next=f"Now call ai_stems(action='advise', case_id='{d.name}', reason=your English review). "
                    "One line per selected cue: FX01 | short label | listening check with seconds. "
                    "Use measured peak_order if ranking peaks. No listening claims. Exact sum requires Residual. "
                    "Do not call advise_edit or review_packet. Finish only after recorded=true on this audio case.")


async def supervise(action,case_id='',reason='',ctx=None,wait=22):
    """Bound each request. The background worker survives client reconnects."""
    result=run(action,case_id,reason)
    if result.get('status')!='running':
        return result
    key=result['case_id']
    d=r.RUN/key
    end=time.monotonic()+wait
    previous=None
    while True:
        state=current(r.RUN)
        if state.get('case_id')!=key:
            raise ValueError('Staged audio changed. Stop this review.')
        if state['status']!='running':
            return run('status',key)
        age=max(0,int(time.time()-(d/'job.json').stat().st_mtime))
        if age>=900:
            return dict(state,status='timeout',next='Stop. Check the local worker before resuming.')
        if ctx and previous!=state['progress']:
            await ctx.report_progress(age,None,state['progress'])
            previous=state['progress']
        left=end-time.monotonic()
        if left<=0:
            r.log(d,'mcp',action='wait_audio',elapsed=age,progress=state['progress'])
            return dict(result,progress=state['progress'],elapsed_s=age,continue_automatically=True)
        await asyncio.sleep(min(1,left))


if __name__=='__main__':
    if len(sys.argv)!=2 or not re.fullmatch('rc-[0-9a-f]{10}',sys.argv[1]):
        sys.exit(2)
    worker(r.RUN/sys.argv[1])
