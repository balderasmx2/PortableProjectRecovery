from pathlib import Path
import base64,html
def report(s,d):
    name=html.escape(s['items']['M']['name'])
    pairs=[]
    for c in s['cuts'][1:]:
        f=c['start']
        img=base64.b64encode((d/('f%d.jpg'%f)).read_bytes()).decode()
        pairs.append(f"""<article><h3>{c['id']} &nbsp; · &nbsp; {c['tc']} NDF</h3><img src="data:image/jpeg;base64,{img}" alt="Cut at {f}"><footer><span>OUTGOING &nbsp; F{f-1}</span><span>INCOMING &nbsp; F{f}</span></footer></article>""")
    doc="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Project Recovery · Cut review</title>
    <style>*{box-sizing:border-box}body{background:#101217;color:#eef1fb;font:16px/1.45 system-ui;margin:auto;max-width:1340px;padding:30px}b{color:#c0fa79}h1{overflow-wrap:anywhere;margin:20px 0 4px}p,footer{color:#abb3c1}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,500px),1fr));gap:14px}article{background:#191c23;border:1px solid #323640;border-radius:12px;padding:15px;break-inside:avoid}img{width:100%}h3{margin:0 0 10px;font-size:16px}footer{display:flex;justify-content:space-between;font:13px monospace;margin-top:7px}</style>"""
    doc+=f"""<b>PORTABLE PROJECT RECOVERY &nbsp; / &nbsp; CUT REVIEW</b><h1>{name}</h1><b>{len(pairs)} proposed cuts · {len(s['cuts'])} segments · {s['frames_checked']} frames · {s['fps']:.3f} fps</b>
    <p>Master only. Compare the last frame on the left with the next shot on the right. Frame numbers start at zero. Confirm boundaries before conform. No source shots or separate layers recovered.</p><main>"""+''.join(pairs)+'</main></html>'
    (d/'review.html').write_text(doc)
