"""Local artwork intake. Layer evidence is distinct from OCR hypotheses."""
import csv,hashlib,io,json,subprocess as sp,zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from PIL import Image,ImageDraw,ImageFont,ImageOps
import numpy as np
from engine import digest
FONT='/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'
def sizeok(w,h):
    if min(w,h)<1 or max(w,h)>12000 or w*h>24000000:raise ValueError('Use a design of up to 24 megapixels and 12000 px per side.')
def demo(d):
    # A deterministic flattened still derived from the existing travel fixture.
    from fixture import frame
    src=Image.fromarray(frame(1,32)).resize((1280,720))
    p=ImageDraw.Draw(src)
    p.rectangle((0,0,528,720),fill='#111d29')
    def label(x,y,msg,n,c):
        p.text((x,y),msg,font=ImageFont.truetype(FONT,n),fill=c,anchor='lt')
    label(52,54,'NORTH   /   07',27,'#aff4b5')
    label(48,160,'Summit',104,'#f8f6e9')
    label(52,285,'Three nights in the Alps',34,'#f8f6e9')
    p.rounded_rectangle((48,382,458,553),16,fill='#bffa76')
    label(104,413,'$999',126,'#101f27')
    label(52,624,'BOOK YOUR STAY',25,'#f8f6e9')
    path=d/'Summit-flat.png';src.save(path)
    return path
def raster(im):
    im=ImageOps.exif_transpose(im)
    if 'A' in im.getbands() or 'transparency' in im.info:
        a=im.convert('RGBA')
        return Image.alpha_composite(Image.new('RGBA',a.size,'white'),a).convert('RGB')
    return im.convert('RGB')
def ocr(im):
    w,h=im.size;im=im.copy();im.thumbnail((3000,3000))
    buf=io.BytesIO();im.save(buf,format='PNG')
    raw=sp.run(['tesseract','stdin','stdout','-l','eng','--psm','11','tsv'],input=buf.getvalue(),stdout=sp.PIPE,stderr=sp.PIPE,check=True,timeout=55).stdout
    rows=[]
    for e in csv.DictReader(io.StringIO(raw.decode()),delimiter='\t',quoting=csv.QUOTE_NONE):
        if e['level']!='5' or not e['text'].strip():continue
        x,y,b,t=[int(e[k]) for k in ('left','top','width','height')]
        box=[round(v*ratio) for v,ratio in zip([x,y,x+b,y+t],[w/im.width,h/im.height]*2)]
        rows.append(dict(text=e['text'][:150],origin='OCR estimate',box=box,confidence=round(float(e['conf']),1)))
    return rows
def inspect_box(im,r):
    l,t,x,y=r['box'];w,h=x-l,y-t
    margin=max(3,min(9,h//10))
    if h<12 or w<8 or min(l,t,im.width-x,im.height-y)<margin:return
    box=[l-margin,t-margin,x+margin,y+margin]
    if (box[2]-box[0])*(box[3]-box[1])>im.width*im.height*.32:return
    a=np.array(im.crop(tuple(box)),dtype=np.int16)
    edges=np.concatenate([a[:2].reshape(-1,3),a[-2:].reshape(-1,3),a[:,:2].reshape(-1,3),a[:,-2:].reshape(-1,3)])
    bg=np.median(edges,axis=0).astype(int);delta=np.max(abs(a-bg),axis=-1)
    fg=a[delta>=np.percentile(delta,92)]
    if not len(fg):return
    ink=np.median(fg,axis=0).astype(int)
    r['patch']=box
    r['background']=bg.tolist();r['ink']=ink.tolist()
    # Both the perimeter and interior must resemble a two-color print.
    separation=ink-bg
    alpha=np.clip(((a-bg)@separation)/max(1,separation@separation),0,1)
    err=np.abs(a-bg-alpha[:,:,None]*separation).max(axis=-1)
    r['simple']=bool(np.max(abs(edges-bg))<=12 and np.max(abs(separation))>=75 and np.mean(err>18)<.008)
def page(path,d):
    with path.open('rb') as f:
        if b'%PDF-' not in f.read(1024):raise ValueError('No PDF stream found. Save from Illustrator with Create PDF Compatible File, or export a PDF.')
    run=lambda args:sp.run(args,capture_output=True,check=True,timeout=60).stdout
    run(['pdftocairo','-f','1','-l','1','-singlefile','-scale-to','2000','-png',str(path),str(d/'page')])
    im=Image.open(d/'page.png').convert('RGB')
    run(['pdftocairo','-f','1','-l','1','-svg',str(path),str(d/'page.svg')])
    xml=ET.fromstring(run(['pdftotext','-f','1','-l','1','-bbox-layout',str(path),'-']))
    p=xml.find('.//{*}page')
    if p is None:return im,[]
    scale=[im.width/float(p.get('width')),im.height/float(p.get('height'))]*2
    rows=[]
    for line in p.iterfind('.//{*}line'):
        text=' '.join(w.text or '' for w in line.findall('{*}word'))
        if text.strip():rows.append(dict(text=text[:300],origin='PDF text',box=[round(float(line.get(k))*v) for k,v in zip(['xMin','yMin','xMax','yMax'],scale)]))
    return im,rows
def psd(path,d):
    from psd_tools import PSDImage
    p=PSDImage.open(path);sizeok(*p.size)
    layers=[];total=0
    for i,l in enumerate(p.descendants(),1):
        if i>200:raise ValueError('Use up to 200 layers.')
        a=dict(id=f'L{i:03}',name=l.name[:160],kind=l.kind,box=list(l.bbox),visible=l.is_visible(),opacity=l.opacity,blend=l.blend_mode.value.decode('ascii','replace'))
        if l.kind=='type':a['text']=l.text[:500]
        if l.has_pixels() and not l.is_group():
            total+=l.width*l.height
            if total>120000000:raise ValueError('Combined layer pixel limit exceeded.')
            tile=l.topil()
            if tile is not None:
                a['file']=a['id']+'.png';tile.convert('RGBA').save(d/a['file'])
        layers.append(a)
    composite=p.topil()
    if composite is None:raise ValueError('Save the PSD with Maximize Compatibility to include a composite.')
    return raster(composite),layers
def analyze(path,d,request,progress):
    if path is None:path=demo(d)
    path=Path(path).resolve(strict=True)
    if not path.is_file() or path.stat().st_size>300000000:raise ValueError('Use a local file under 300 MB.')
    sha=digest(path);ext=path.suffix.lower()
    rows=[];layers=[];notes=[]
    progress('Inspecting the design structure')
    if ext in ('.ai','.pdf'):
        im,rows=page(path,d)
        kind='AI · PDF stream' if ext=='.ai' else 'PDF'
        notes.append('First page only. SVG may contain outlined glyphs and raster images. No Illustrator layer history.')
    elif ext in ('.psd','.psb'):
        im,layers=psd(path,d);kind=ext.upper()[1:]
        notes.append('Stored composite and pixel layers. Masks, effects, hidden objects and blend modes may render differently. No smart object execution.')
    elif ext in ('.png','.jpg','.jpeg','.webp','.tif','.tiff'):
        with Image.open(path) as pic:
            sizeok(*pic.size);kind=pic.format;im=raster(pic)
        notes.append('Flat image. No original layers or fonts inferred. First frame only.')
    else:raise ValueError('Choose PNG, JPEG, WebP, TIFF, PSD, PSB, PDF or a PDF-compatible AI.')
    sizeok(*im.size)
    progress('Checking copy and background texture')
    if not rows:rows=ocr(im)
    if len(rows)>250:notes.append('Only the first 250 text candidates are listed.')
    rows=rows[:250]
    for i,r in enumerate(rows,1):
        r['id']=f'T{i:03}';inspect_box(im,r)
    for r in rows:
        if not r.get('simple'):continue
        a,b,c,e=r['patch']
        for other in rows:
            if other is r:continue
            l,t,x,y=other['box']
            if min(c,x)>max(a,l) and min(e,y)>max(b,t):r['simple']=False;break
    matches=[r for r in rows if request and r['text']==request['from']]
    target=matches[0] if len(matches)==1 else None
    eligible=target and target.get('simple') and target.get('confidence',100)>=70
    if request and not eligible:notes.append('Proof blocked. Check exact copy, ambiguous matches, detection confidence and background complexity.')
    notes.append('Preview is 8-bit RGB on white. An edit is a separate approximation with a substitute font. Always check the result.')
    im.save(d/'original.png')
    if digest(path)!=sha:raise ValueError('Source changed during analysis.')
    item=dict(path=str(path),name=path.name,kind=kind,sha=sha,width=im.width,height=im.height)
    s=dict(mode='art',items={'M':item},text=rows,layers=layers,warnings=notes,request=request,eligible=target['id'] if eligible else None,clearance=False,decision='needs_review')
    (d/'project.json').write_text(json.dumps(s))
    with zipfile.ZipFile(d/'project.zip','x',zipfile.ZIP_DEFLATED) as z:
        z.writestr('inventory.json',json.dumps(dict(s,items={'M':{k:v for k,v in item.items() if k!='path'}}),indent=2))
        for f in [d/'original.png',d/'page.svg',*sorted(d.glob('L*.png'))]:
            if f.exists():z.write(f,f.name)
    return s

def download(d):
    import io
    from psd_tools import PSDImage
    from psd_tools.api.layers import PixelLayer
    proof=json.loads((d/'proof.json').read_text())
    s=json.loads((d/'project.json').read_text())
    r=next(t for t in s['text'] if t['id']==proof['id'])
    image=Image.open(d/'proof.png').convert('RGB')
    doc=PSDImage.frompil(image)
    PixelLayer.frompil(Image.open(d/'base.png').convert('RGB'),doc,name='Background')
    PixelLayer.frompil(Image.open(d/'type.png'),doc,name='Replacement pixels',left=r['box'][0],top=r['box'][1])
    buf=io.BytesIO();doc.save(buf);buf.seek(0)
    test=PSDImage.open(buf)
    if len(test)!=2:raise ValueError('PSD layer check failed')
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for f in ['proof.json','editable.svg','proof.png','base.png','type.png']:z.write(d/f,f)
        z.writestr('layers.psd',buf.getvalue())
        z.writestr('README.txt','Edit live replacement text in editable.svg. The PSD contains two raster layers. This is an estimated RGB reconstruction. Check typography, background and color before delivery. Original document structures are not recreated.')
    return out.getvalue()
