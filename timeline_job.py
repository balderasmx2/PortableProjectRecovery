"""Local, staged only. Keep timeline findings separate from picture and stem notes."""
from pathlib import Path
import asyncio,sys,time,subprocess,re
import recovery as r

def snapshot():
    stage=r.load(r.RUN/'.mcp-stage.json')
    for k in ['case','audio']:
        key=stage.get(k) or ''
        if not re.fullmatch(r'rc-[0-9a-f]{10}',key) or (r.RUN/key).is_symlink() or not (r.RUN/key/'project.json').is_file():
            raise ValueError('Complete the picture scan and AI stems for the same master first.')
    return {k:stage[k] for k in ['case','audio','sha','path']}

def get(stage):
    pointer=r.RUN/'.timeline.json'
    if pointer.exists():
        key=r.load(pointer)['id']
        if re.fullmatch(r'rc-[0-9a-f]{10}',key) and not (r.RUN/key).is_symlink() and r.load(r.RUN/key/'job.json')==stage and (r.RUN/key/'layout2').exists():
            return r.RUN/key

from fractions import Fraction

def timing(s):
    fps=Fraction(s['rate'])
    n=s['frames']
    a=s['samples']
    span=n/fps
    end=round(span*48000)
    if s['cuts'][-1]['end']!=n or a-end!=s['extra_samples']:
        raise ValueError('Inconsistent timeline endpoints')
    context=dict(segments=len(s['cuts']),boundaries=len(s['cuts'])-1,
        picture_end_s=round(float(span),9),wav_end_s=a/48000,
        sequence_audio_samples=end,wav_only_samples=a-end,
        wav_only_ms=round((a-end)/48,6),wav_only_frame_equivalent=round(float((a-end)*fps/48000),6),
        content_sync_verified=False)
    note=(f"{n} frames at {fps} fps end at {float(span):.6f} s. WAV ends at {a/48000:.6f} s. "
          f"{a-end} samples beyond picture are outside the XML edit. "
          "The original four-stem sum check excludes the cleanup preview. Verify sync and the tail by ear.")
    if fps*30==int(fps*30) and n>fps*30 and span<31:
        context['hypothetical_30s_end']=dict(frames=int(fps*30),samples=1440000,
            frames_excluded=n-int(fps*30),samples_excluded_from_full_wav=a-1440000)
        note+=f" Only if 30 s is required, exclude {n-int(fps*30)} frames from the edit ({a-1440000} samples from full WAV)."
    return dict(context,summary=note)

def status(d):
    if not d:return dict(status='not_built')
    result=dict(case_id=d.name,clearance=False)
    state=r.load(d/'progress.json')
    if state.get('error'):return dict(result,status='failed',error='Check the job log and matching source coverage.')
    if not state.get('ready'):
        if time.time()-(d/'job.json').stat().st_mtime>600:return dict(result,status='timeout')
        return dict(result,status='running',progress=state['message'],next='Continue editable_timeline action status in this turn.')
    s=r.load(d/'Edit/Manifest.json')
    return dict(result,status='ready',picture=s['picture'],audio=s['audio'],frames=s['frames'],rate=s['rate'],cuts=[(c['id'],c['start'],c['end']) for c in s['cuts']],
        tracks=s['tracks'],samples=s['samples'],timing=timing(s),original_stem_sum_error=s['max_error'],optional_cleanup=s['cleanup'],
        whisper_draft_segments=len(s['draft']['rows']),draft_issues=s['draft']['issues'],recorded=(d/'timeline_review.json').exists(),
        next=('Already recorded. Stop. Use timing.summary for duration facts.' if (d/'timeline_review.json').exists() else
              'Use timing.summary verbatim for timing. Do not assume a target, synchronization or silence. Save manual checks only via editable_timeline advise with this ID. No approval claims.'))

async def run(action,key,reason):
    from recovery_mcp import locked
    with locked():
        stage=snapshot();d=get(stage)
        if key and (not d or key!=d.name):raise ValueError('Stale timeline ID')
        if action=='build' and (not d or status(d)['status']=='failed'):
            d=r.new();(d/'layout2').touch();r.put(d/'job.json',stage)
            with (d/'worker.log').open('ab') as out:
                subprocess.Popen([sys.executable,'-B',str(Path(__file__).with_name('timeline.py')),d.name],stdin=subprocess.DEVNULL,stdout=out,stderr=out,start_new_session=True)
            r.put(r.RUN/'.timeline.json',dict(id=d.name))
        if action not in ['status','build','advise'] or not d:raise ValueError('Use build first')
        r.log(d,'timeline_mcp',action=action)
        if action=='advise':
            state=status(d)
            if key!=d.name or state['status']!='ready' or not 20<=len(reason.strip())<=4000:raise ValueError('Need ready timeline ID and English review')
            if not state['recorded']:
                r.put(d/'timeline_review.json',dict(case_id=key,reason=reason,recorded=True,decision='needs_review',clearance=False))
            return dict(r.load(d/'timeline_review.json'),timing=state.get('timing'),saved_now=not state['recorded'])
    end=time.monotonic()+20
    while True:
        result=status(d)
        if snapshot()!=stage:raise ValueError('Staged source changed')
        if result['status']!='running' or time.monotonic()>=end:return result
        await asyncio.sleep(.5)
