"""Read-only print screening. Never follow URLs or QR payloads."""
import json,re,subprocess,unicodedata,difflib
from pathlib import Path
from xml.etree import ElementTree as ET
from urllib.parse import urlsplit
from PIL import Image,ImageChops
from publication import call
from engine import digest

def contacts(text):
    found=[]
    for kind,pat in [('Email',r'[^\s,;<>]*@[^\s,;<>]+'),('URL',r'(?i)(?:https?://|www\.)[^\s<>]+'),('Phone',r'(?i)(?:tel(?:éfono)?|phone|cel|whatsapp|fax)\s*[:.]?\s*(\+?[\d ()-]{4,}\d)')]:
        for m in re.finditer(pat,text):
            val=(m[1] if kind=='Phone' else m[0]).strip().rstrip('.,;')
            if kind=='Phone':
                n=len(re.sub(r'\D','',val));ok=(8<=n<=15 if val.startswith('+') else n==10)
            else:
                if kind=='Email':
                    head,_,host=val.partition('@')
                    ok=bool(re.fullmatch(r"[\w+%-]+(?:\.[\w+%-]+)*",head))
                else:
                    try:
                        parsed=urlsplit(val if '://' in val else 'https://'+val)
                        host=parsed.hostname or '';ok=parsed.port!=0
                    except ValueError:host='';ok=False
                ok=ok and bool(re.fullmatch(r'(?:[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?\.)+[a-zA-Z]{2,}',host))
            found.append([kind,val[:180],bool(ok)])
    return found

def check_text(text,terms,language):
    issues=[]
    for rule,why in [(r'(?i)\b\w+\s*,\s+(?:durante|for|during)\s+\w+','Consider removing the comma before the duration'),
                     (r'(?i)\b(?:hubieron|habían)\s+(?:much[oa]s|varios|varias|problemas|personas)\b','Check impersonal haber in the singular'),
                     (r'(?i)\b(?:he|she|it)\s+(?:are|have|do)\b','Check subject and verb agreement'),
                     (r'(?i)\b(?:a [aeiou]\w+|an [bcdfgjklmnpqrstvwxyz]\w+)\b','Check article by sound if the sentence is English'),
                     (r'(?m)^[^¿?\n]{2,90}\?\s*$','Check opening question mark in Spanish')]:
        for m in re.finditer(rule,text):
            if 'article' in why and language!='en_US':continue
            if 'opening question' in why and language!='es_MX':continue
            issues.append(why+' · '+m[0])
    for approved in re.findall(r'[^\W\d_]{3,}',terms):
        for word in set(re.findall(r'[^\W\d_]{3,}',text)):
            if word==approved:continue
            a,b=word.casefold(),approved.casefold()
            if a==b or (len(b)>=5 and abs(len(a)-len(b))<=1 and difflib.SequenceMatcher(None,a,b).ratio()>=.84):
                issues.append('Brand variant · '+word+' / '+approved)
    return sorted(set(issues))

def codes(img):
    import zxingcpp
    found=[]
    for code in zxingcpp.read_barcodes(img.convert('L'),return_errors=True):
        found.append(dict(format=str(code.format),decoded=code.valid,payload=code.text[:240] if code.valid else 'Unreadable'))
    return found

def boxes(path,i,page,bleed,safe):
    pg=['-f',str(i),'-l',str(i)]
    explicit='/TrimBox' in page and '/BleedBox' in page
    media,trim,box=page.mediabox,page.trimbox,page.bleedbox
    scale=float(page.get('/UserUnit',1))*25.4/72
    margins=[round(float(a-b)*scale,2) for a,b in ((trim.left,box.left),(trim.bottom,box.bottom),(box.right,trim.right),(box.top,trim.top))]
    problems=[]
    if not explicit:problems.append('Missing explicit TrimBox or BleedBox')
    if min(margins)<bleed:problems.append(f'Bleed below {bleed:g} mm')
    if box.left<media.left or box.bottom<media.bottom or box.right>media.right or box.top>media.top:problems.append('Bleed outside media box')
    markers=[]
    if page.rotation or float(page.get('/UserUnit',1))!=1:problems.append('Rotated or scaled page · inspect margins manually')
    else:
        root=ET.fromstring(call('/usr/bin/pdftotext',*pg,'-bbox',path,'-'))
        doc=root.find('.//{*}page')
        for w in root.iterfind('.//{*}word'):
            x,y,r,b=[float(w.get(k)) for k in ('xMin','yMin','xMax','yMax')]
            gap=min(x-float(trim.left-media.left),float(trim.right-media.left)-r,y-float(media.top-trim.top),float(media.top-trim.bottom)-b)*scale
            markers.append((w.text or '',[x/float(media.width),y/float(media.height),r/float(media.width),b/float(media.height)],gap<safe))
        near=[t for t,_,flag in markers if flag]
        if near:problems.append(f'Text within {safe:g} mm of trim · '+', '.join(near[:5]))
        if not markers:problems.append('No native text for safe area check')
    return margins,markers,problems

def pdf_checks(path,i,page,settings,d):
    pg=['-f',str(i),'-l',str(i)]
    bleed,markers,issues=boxes(path,i,page,settings['bleed'],settings['safe'])
    fonts=call('/usr/bin/pdffonts',*pg,path).splitlines()[2:]
    missing=[v.split()[0] for v in fonts if len(v.split())>=6 and v.split()[-5]=='no']
    if missing:issues.append('Unembedded fonts · '+', '.join(missing[:6]))
    entries=[r.split() for r in call('/usr/bin/pdfimages',*pg,'-list',path).splitlines()[2:]]
    images=[dict(color=e[5],ppi=min(int(e[12]),int(e[13]))) for e in entries if len(e)>13 and e[2]=='image' and e[12].isdigit() and e[13].isdigit()]
    if any(im['ppi']<settings['ppi'] for im in images):issues.append('Low image resolution · minimum '+str(min(x['ppi'] for x in images))+' ppi')
    spaces={im['color'].upper() for im in images}
    content=page.get_contents()
    if content:
        for _,op in content.operations:
            if op in (b'rg',b'RG'):spaces.add('RGB')
            elif op in (b'k',b'K'):spaces.add('CMYK')
    if 'RGB' in spaces:issues.append('RGB present · confirm printer profile')
    if not spaces:issues.append('No explicit RGB or CMYK found · verify color')
    raster=Path(d)/'scan-codes'
    call('/usr/bin/pdftoppm',*pg,'-scale-to','1900','-singlefile','-png',path,raster)
    with Image.open(raster.with_suffix('.png')) as pic:decoded=codes(pic)
    raster.with_suffix('.png').unlink()
    return dict(bleed_mm_LBRT=bleed,unembedded=missing,spaces=sorted(spaces),images=images[:25],codes=decoded),markers,issues

def annotate(canvas,img,p,markers):
    from reportlab.lib.utils import simpleSplit
    from reportlab.lib.colors import HexColor
    w,h=img.size;scale=min(426/w,540/h);w*=scale;h*=scale
    x=24;y=564-h
    canvas.setFillColor(HexColor('#132732'));canvas.rect(0,0,900,620,fill=1,stroke=0)
    canvas.setFillColorRGB(1,1,1);canvas.setFont('Proof',15)
    canvas.drawString(24,586,'PRINT QC     /     '+p['id']+'     /     '+p['origin'])
    canvas.drawImage(str(img.filename),x,y,w,h)
    canvas.setStrokeColor(HexColor('#ff684e'));canvas.setLineWidth(1.6)
    targets={v.casefold() for row in p['copy_findings'] for v in row['token'].split()}
    for text,(l,t,r,b),near in markers:
        if near or text.strip(',.!?').casefold() in targets:
            canvas.rect(x+l*w-2,y+(1-b)*h-2,(r-l)*w+4,(b-t)*h+4)
    rows=[]
    for a in p['copy_findings']:
        rows.append(a['kind']+' · '+a['context']+(' → '+a['suggestions'][0] if a['suggestions'] else ''))
    rows+=p['flags']
    for c in p['prepress']['codes']:
        if c['decoded']:rows.append(c['format']+' · '+c['payload']+' · Verify manually')
    if not rows:rows=['No leads returned. Verify coverage and source by eye.']
    top=560
    for row in rows:
        for line in simpleSplit(row,'Proof',10,400):
            if top<48:
                canvas.showPage();canvas.setFillColor(HexColor('#132732'));canvas.rect(0,0,900,620,fill=1,stroke=0)
                canvas.setFillColorRGB(1,1,1);canvas.setFont('Proof',15);canvas.drawString(24,586,p['id']+'  /  Continued review');top=560
            canvas.setFont('Proof',10);canvas.drawString(470,top,line);top-=15
        top-=7
    canvas.setFont('Proof',9);canvas.drawString(24,12,'REVIEW ONLY    /    Highlights are approximate. Check trim, type and printer requirements on the original.')
    canvas.showPage()

def review(path,d,pages,terms,settings,previous,progress,language):
    import pypdf
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    pdfmetrics.registerFont(TTFont('Proof','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
    canvas=Canvas(str(d/'annotated.pdf'),pagesize=(900,620))
    pdf=pypdf.PdfReader(path) if path.suffix.lower()=='.pdf' else None
    ref=None;summary={}
    if previous:
        previous=Path(previous).resolve(strict=True)
        if not pdf or previous.suffix.lower()!='.pdf' or previous.stat().st_size>300000000:raise ValueError('Compare two PDFs up to 300 MB each')
        ref=pypdf.PdfReader(previous)
        summary=dict(previous_sha=digest(previous),previous_pages=len(ref.pages),current_pages=len(pages),removed_tail=max(0,len(ref.pages)-len(pages)))
    for i,p in enumerate(pages,1):
        k=p['id'];progress('Print checks · '+k)
        text=(d/(k+'.txt')).read_text()
        flags=p['flags'];markers=[]
        flags.extend(check_text(text,terms,language))
        contact=contacts(text)
        flags.extend('Check '+name+' · '+v for name,v,ok in contact if not ok)
        with Image.open(d/(k+'.jpg')) as img:
            if pdf:
                data,markers,issues=pdf_checks(path,i,pdf.pages[i-1],settings,d)
                flags.extend(issues)
            else:
                data=dict(codes=codes(img))
                flags.append('PDF fonts, bleed, PPI and color operators unavailable')
            data['contacts']=contact
            if not data['codes']:data['code_status']='No codes decoded. Confirm expected symbols.'
            for code in data['codes']:
                if not code['decoded']:flags.append('Unreadable '+code['format'])
            if ref:
                if i>len(ref.pages):flags.append('New page beyond reference length')
                else:
                    pg=['-f',str(i),'-l',str(i)]
                    old=call('/usr/bin/pdftotext',*pg,'-layout',previous,'-').strip()
                    current=call('/usr/bin/pdftotext',*pg,'-layout',path,'-').strip()
                    data['text_delta']=list(difflib.unified_diff(old.splitlines(),current.splitlines(),n=0,lineterm=''))[:25]
                    call('/usr/bin/pdftoppm',*pg,'-scale-to','1000' if current else '1600','-singlefile','-jpeg',previous,d/'prior')
                    with Image.open(d/'prior.jpg') as before:
                        if before.size!=img.size:flags.append('Reference page size differs')
                        diff=ImageChops.difference(img,before.resize(img.size))
                        data['changed_pct']=round(100*sum(diff.convert('L').histogram()[12:])/(img.width*img.height),4)
                        if diff.getbbox() or old!=current:flags.append('Version change · '+str(data['changed_pct'])+'% preview pixels above threshold')
                    (d/'prior.jpg').unlink()
            p['prepress']=data
            annotate(canvas,img,p,markers)
    canvas.save()
    if previous and digest(previous)!=summary['previous_sha']:raise ValueError('Reference changed')
    return summary
