import adapters
import json,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
from fractions import Fraction

def xml(s):
    def add(el,k,v=None,**kw):
        out=ET.SubElement(el,k,**kw)
        if v is not None:out.text=str(v)
        return out
    m=s['items']['M'];rate=Fraction(m['rate'])
    def fps(n):
        r=add(n,'rate');add(r,'timebase',round(rate));add(r,'ntsc','TRUE' if rate.denominator==1001 else 'FALSE')
    def fmt(n):
        v=add(n,'samplecharacteristics');fps(v);add(v,'width',m['width']);add(v,'height',m['height']);add(v,'pixelaspectratio','square');add(v,'fielddominance','none')
    root=ET.Element('xmeml',version='5')
    seq=add(root,'sequence',id='Recovery');add(seq,'name','Recovered picture');add(seq,'duration',m['count']);fps(seq)
    video=add(add(seq,'media'),'video');fmt(add(video,'format'));track=add(video,'track')
    for c in s['cuts']:
        if c['status']!='matched':continue
        a=s['items'][c['source']]
        n=add(track,'clipitem',id=c['id']);add(n,'name',a['name']);add(n,'duration',a['count']);fps(n)
        add(n,'start',c['start']);add(n,'end',c['end']);add(n,'in',c['src_in']);add(n,'out',c['src_in']+c['end']-c['start'])
        f=add(n,'file',id='file-'+c['id']);add(f,'name',a['name']);add(f,'pathurl',Path(a['path']).resolve().as_uri());fps(f);add(f,'duration',a['count']);fmt(add(add(f,'media'),'video'))
        z,x,y=c['transform']
        if (z,x,y)!=(1,0,0):
            fx=add(add(n,'filter'),'effect')
            for k,v in [('name','Basic Motion'),('effectid','basic'),('effectcategory','motion'),('effecttype','motion'),('mediatype','video')]:add(fx,k,v)
            for key in ('scale','center'):
                param=add(fx,'parameter');add(param,'parameterid',key);add(param,'name',key.capitalize())
                if key=='scale':add(param,'value',100*z)
                else:
                    v=add(param,'value');add(v,'horiz',x/960+(z-1)/2);add(v,'vert',y/540+(z-1)/2)
    ET.indent(root);return ET.tostring(root,encoding='utf-8',xml_declaration=True)
JSX=r'''// Run in After Effects via File > Scripts > Run Script File.
(function(){
var s=DATA_HERE,m=s.items.M, fps=s.fps, w=m.width,h=m.height;
app.beginUndoGroup("Recover picture");
try {
if(!app.project) app.newProject();
var comp=app.project.items.addComp("Recovered picture",w,h,1,m.count/fps,fps);
for(var i=0;i<s.cuts.length;i++){
 var c=s.cuts[i]; if(c.status!="matched")continue;
 var src=app.project.importFile(new ImportOptions(new File(s.items[c.source].path)));
 var l=comp.layers.add(src),a=c.transform;
 l.startTime=(c.start-c.src_in)/fps;l.inPoint=c.start/fps;l.outPoint=c.end/fps;
 l.transform.scale.setValue([100*a[0],100*a[0]]);
 l.transform.position.setValue([w*(a[0]/2+a[1]/960),h*(a[0]/2+a[2]/540)]);
}
for(var i=0;i<s.graphics.length;i++){
 var g=s.graphics[i],t=comp.layers.addText(g.value);
 t.inPoint=g.start/fps;t.outPoint=g.end/fps;
 var p=t.property("ADBE Text Properties").property("ADBE Text Document"),d=p.value;
 d.fontSize=Math.max(10,g.boxes[0][3]*h/430);d.applyFill=true;d.fillColor=[1,1,1];p.setValue(d);
 var r=t.sourceRectAtTime(t.inPoint,false);
 t.transform.anchorPoint.setValue([r.left,r.top]);
 for(var j=0;j<g.boxes.length;j++){
  var b=g.boxes[j];t.transform.position.setValueAtTime((j+g.start)/fps,[w*b[0]/960,h*b[1]/540]);
 }
}
comp.openInViewer();
}finally{app.endUndoGroup();}
})();
'''
NUKE='''# Run inside Nuke on an empty script. Creates a new branch, no writes.
import nuke,json
s=json.loads(DATA_HERE)
m=s['items']['M']
w,h=m['width'],m['height']
fmt=nuke.addFormat(str(w)+' '+str(h)+' 1 RecoveredFormat')
base=nuke.nodes.Constant(format=fmt)
for c in s['cuts']:
    if c['status']!='matched':continue
    path=s['items'][c['source']]['path']
    if any(ch in path for ch in '[]$%#'):raise ValueError('Relink paths with special expansion characters first')
    src=nuke.nodes.Read(file=path,label=c['id'])
    src['first'].setValue(1);src['last'].setValue(s['items'][c['source']]['count'])
    off=nuke.nodes.TimeOffset(inputs=[src],time_offset=c['start']-c['src_in'])
    z,x,y=c['transform']
    tr=nuke.nodes.Transform(inputs=[off],center=[0,0],scale=z,translate=[x*w/960,h*(1-z-y/540)])
    sw=nuke.nodes.Switch(inputs=[base,tr])
    sw['which'].setExpression('frame > %d && frame <= %d ? 1 : 0'%(c['start'],c['end']))
    base=sw
for g in s['graphics']:
    if any(ch in g['value'] for ch in '[]'):raise ValueError('Check title for expansion characters')
    txt=nuke.nodes.Text2(inputs=[base],message=g['value'],font_size=int(g['boxes'][0][3]*h/430))
    txt['disable'].setExpression('frame <= %d || frame > %d'%(g['start'],g['end']))
    for j,(x,y,bw,bh) in enumerate(g['boxes']):
        for k,v in enumerate([x*w/960,h-(y+bh)*h/540,(x+bw)*w/960,h-y*h/540]):
            txt['box'].setValueAt(v,1+j+g['start'],k)
    base=txt
nuke.nodes.Viewer(inputs=[base])
'''
def save(s,d):
    data=dict(s,fps=float(Fraction(s['items']['M']['rate'])))
    data['graphics']=[dict(g,value=g.get('replacement',g['text'])) for g in s['graphics']]
    raw=json.dumps(data,ensure_ascii=True)
    (d/'project.json').write_text(raw)
    (d/'fusion_text.py').write_text(adapters.FUSION)
    (d/'houdini_tracks.py').write_text(adapters.HOUDINI)
    (d/'timeline.xml').write_bytes(xml(s))
    (d/'rebuild.jsx').write_text(JSX.replace('DATA_HERE',raw))
    (d/'nuke_rebuild.py').write_text(NUKE.replace('DATA_HERE',repr(raw)))
    (d/'READ-ME.txt').write_text('Local reconstruction for review only. Contains local source paths. No media embedded.\nResolve / Premiere: import timeline.xml for picture cuts. Check transform translation and source offsets.\nAfter Effects: run rebuild.jsx to import matched sources and text layers.\nNuke: run nuke_rebuild.py in an empty script. Set root frame range 1–%s at %s fps.\nFusion: fusion_text.py creates separate Text+ nodes in a blank comp. Connect them manually. Houdini: houdini_tracks.py imports normalized 2D null tracks only. Run both from files alongside project.json with __file__ available. Set matching fps and frame range.\nExperimental handoffs. Verify all host imports. Source frame 0 is the first decoded frame. No source TC reconciliation. Text face, size and position are estimates. Unresolved intervals are gaps. No audio, approvals or effects recovery.\n'%(s['items']['M']['count'],data['fps']))
    with zipfile.ZipFile(d/'project.zip','x',zipfile.ZIP_DEFLATED) as z:
        for k in ('fusion_text.py','houdini_tracks.py','project.json','timeline.xml','rebuild.jsx','nuke_rebuild.py','READ-ME.txt'):z.write(d/k,k)
