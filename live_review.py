"""Read only the editor-staged MCP case. Never send local paths to the view."""
import json
import re
from pathlib import Path


def snapshot(root):
    def load(path):
        return json.loads(path.read_text())
    manifest = root / '.mcp-stage.json'
    if not manifest.exists():
        return dict(waiting=True)
    state = load(manifest)
    key = state['case']
    if not key:
        return dict(waiting=True, name=Path(state['path']).name)
    if not re.fullmatch(r'rc-[0-9a-f]{10}', key):
        raise ValueError('Invalid selection')
    folder = root / key
    if folder.is_symlink():
        raise ValueError('Invalid selection')
    project = load(folder / 'project.json')
    if project.get('mode') != 'split' or project['items']['M']['sha'] != state['sha']:
        raise ValueError('Source changed')
    checks = {}
    for line in (folder / 'events.jsonl').read_text().splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get('action') == 'check_boundary':
            checks[event['event_id']] = event['frames']
    review = folder / 'review.json'
    editor=load(folder/'editor.json') if (folder/'editor.json').exists() else dict(edits={},revision=0)
    note=load(review)['reason'] if review.exists() else None
    return dict(edits=editor['edits'],revision=editor['revision'],key=key, name=project['items']['M']['name'], fps=project['fps'],
                count=project['frames_checked'], cuts=project['cuts'], checks=checks,
                note=note, findings=findings(note,project['cuts'],checks))


def findings(note, cuts, checks):
    """Prefer explicit agent rows. Older prose is indexed only for measured, cited IDs."""
    if not note:
        return {}
    events = {c['id']: c for c in cuts[1:]}
    result = {}
    for line in note.splitlines():
        match = re.fullmatch(r'\s*[-*]?\s*(E\d+)\s*\|\s*([^|]{1,48})\s*\|\s*([^|]{1,350})\s*', line)
        if match and match[1] in events:
            result.setdefault(match[1],dict(label=match[2].strip(), cue=match[3].strip(), direct=True))
    if result:
        ranked = [c for c in events.values() if c.get('change') is not None]
        for key, item in result.items():
            c = events[key]
            if c.get('change') is None:
                continue
            rank = 1 + sum(x['change'] > c['change'] for x in ranked)
            item['metric'] = f"RGB change {c['change']:.2f} · #{rank} of {len(ranked)} by change · {c['end']-c['start']}f"
            # Keep subjective priority separate from deterministic ranks.
            if re.search(r'\b(highest|lowest|shortest|longest|largest|smallest|strongest|weakest)\b',item['label']+' '+item['cue'],re.I):
                item['label'] = f"RGB #{rank} · {c['change']:.2f}"
                action = re.search(r'\b(?:inspect|check|verify|confirm)\b.*',item['cue'],re.I)
                item['cue'] = action[0] if action else f"Inspect F{c['start']-1} and F{c['start']}."
        return result
    for match in re.finditer(r'\bE\d+\b', note):
        key = match.group()
        if key not in events or key not in checks or key in result:
            continue
        excerpt = re.split(r'\s+\(\d+\)\s+|\n|\s+All other cuts', note[match.start():], maxsplit=1)[0]
        excerpt = re.split(r'\bE\d+\b', excerpt[len(key):], maxsplit=1)[0]
        c = events[key]
        dark = any(f['frame']==c['start'] and f['percent_at_or_below_10']>=99 for f in checks[key])
        if dark and c['end']==cuts[-1]['end']:
            label, cue = 'Black tail', 'Check the ending against the mix and delivery spec.'
        elif re.search(r'exposure',excerpt,re.I):
            label, cue = 'Exposure', 'Compare brightness on both sides of this cut.'
        elif re.search(r'in.point|grade|transition',excerpt,re.I):
            label, cue = 'Transition', 'Check the incoming picture and cut timing.'
        else:
            label, cue = 'Cut point', 'Step through the cut and check the intended frame.'
        result[key]=dict(label=label, cue=cue, direct=False)
    return result
