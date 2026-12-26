"""Local page recovery. Source files are data only."""
import json,os,re,subprocess,zipfile,csv
from pathlib import Path

def sample(d,kind):
    from reportlab.pdfgen.canvas import Canvas
    book=kind=='book'
    path=d/('Field-Notes.pdf' if book else 'North-Catalog.pdf')
    pdf=Canvas(str(path),pagesize=(480,620),invariant=1)
    for i in range(4):
        j=[0,1,1,2][i] if book else i
        title=(['The high trail','Chapter 1   First light','Chapter 2   A quiet ridge'][j] if book else ['Field collection','Summit flask','Range pack','Summit flask'][j])
        pdf.setFillColor('#112e36');pdf.rect(0,0,480,620,fill=1,stroke=0)
        pdf.setFillColor('#cbfc87');pdf.setFont('Helvetica-Bold',11)
        pdf.drawString(30,575,'NORTH    /    '+('FIELD NOTES' if book else 'GEAR     +     EQUIPMENT'))
        pdf.setFillColorRGB(1,1,1);pdf.setFont('Helvetica-Bold',32);pdf.drawString(30,501,title)
        pdf.setFillColor('#75c4bd');pdf.rect(30,174,420,278,fill=1,stroke=0)
        pdf.setFillColor('#ffcd80');pdf.circle(331-j*49,367,44,fill=1,stroke=0)
        for offset,color in [(67,'#40848c'),(0,'#23515b')]:
            pdf.setFillColor(color);p=pdf.beginPath();p.moveTo(30,174)
            for x,y in [(30,216),(120,260+j*11),(185,236),(270,296-j*9),(450,215)]:p.lineTo(x,y+offset)
            p.lineTo(450,174);p.close();pdf.drawPath(p,fill=1,stroke=0)
        if not book and j:
            from catalog import sample_art
            pdf.drawImage(sample_art(j==2),30,174,420,278)
            pdf.setFillColorRGB(1,1,1)
            pdf.setFont('Helvetica',13)
            pdf.drawString(30,86,'A 26 L day pack with a front pocket.' if j==2 else 'A double-wall stainless steel flask for the trail.')
        pdf.setFont('Helvetica',15);pdf.setFillColorRGB(1,1,1)
        pdf.drawString(30,120,(['A short walk through the mountains.','By dawn, the last stars had left the valley.','The wind stopped before we reached the summit.'][j] if book else ['Lightweight gear for the northern trail.','SKU NF-120    $49.00','SKU RP-260    $129.00','SKU NF-120    $59.00'][j]))
        pdf.setFont('Helvetica',10);pdf.drawString(30,36,'RECOVERY SAMPLE     /     '+str(j+1).zfill(2));pdf.showPage()
    pdf.save()
    return path

def call(*args):
    return subprocess.run(args,capture_output=True,timeout=75,check=True,env={**os.environ,'LC_ALL':'C'}).stdout.decode('utf8','replace')

def build(d,kind,path,progress):
    from engine import digest
    path=(path or sample(d,kind)).resolve(strict=True)
    if path.suffix.lower()!='.pdf' or not path.is_file() or path.stat().st_size>300_000_000:raise ValueError('Select a PDF up to 300 MB.')
    sha=digest(path)
    info=call('/usr/bin/pdfinfo',path)
    n=int(re.search(r'^Pages:\s+(\d+)',info,re.M)[1])
    if not 1<=n<=500:raise ValueError('Use 1 to 500 pages per PDF.')
    budget=[400000000];rows=[];seen={};prices={};files=[]
    for i in range(1,n+1):
        k=f'P{i:03}'
        progress(f'Recovering {kind} · page {i} / {n}')
        pg=['-f',str(i),'-l',str(i)]
        text=call('/usr/bin/pdftotext',*pg,'-layout',path,'-').strip()
        origin='PDF text' if text else 'English OCR'
        call('/usr/bin/pdftoppm',*pg,'-scale-to','1000' if text else '1600','-singlefile','-jpeg',path,d/k)
        img=d/(k+'.jpg')
        if not text:text=call('tesseract',img,'stdout','-l','eng','--psm','3').strip()
        lines=[x.strip() for x in text.splitlines() if x.strip()]
        flags=[]
        if origin=='English OCR':flags.append('OCR estimate' if lines else 'No readable text')
        norm=' '.join(text.split())
        if len(norm)>24 and norm in seen:flags.append('Repeated text with '+seen[norm])
        seen.setdefault(norm,k)
        heads=[x[:140] for x in lines if re.match(r'^(?:chapter|cap[ií]tulo|part|parte)\s+',x,re.I)]
        pairs=[]
        if kind=='catalog':
            for line in lines:
                hits=re.findall(r'\bSKU\s*[:#-]?\s*([A-Z0-9][\w.-]*)',line,re.I)
                amounts=re.findall(r'[$€£]\s*\d+(?:[.,]\d+)*',line)
                if len(hits)==len(amounts)==1:
                    sku=hits[0].upper();price=amounts[0].replace(' ','')
                    prices.setdefault(sku,set()).add(price);pairs.append([sku,price])
                elif hits or amounts:flags.append('Check price association')
        assets=[];cards=[]
        if kind=='catalog':
            from catalog import extract
            assets,cards=extract(d,path,k,pg,call,lines,pairs,flags,budget)
            files.extend(d/name for name in assets)
        file=d/(k+'.txt');file.write_text(text)
        files.extend([img,file])
        rows.append(dict(id=k,origin=origin,words=len(text.split()),headings=heads[:10],products=pairs,assets=assets,cards=cards,flags=list(dict.fromkeys(flags)),excerpt=norm[:280]))
    if digest(path)!=sha:raise ValueError('Source changed during analysis.')
    with (d/'pages.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['page','origin','words','products','flags'])
        for r in rows:
            for sku in sorted({sku for sku,p in r['products'] if len(prices[sku])>1}):
                r['flags'].append('Multiple prices for '+sku)
            w.writerow([r['id'],r['origin'],r['words'],json.dumps(r['products']),' | '.join(r['flags'])])
    limits=['PDF page order. Check reading order, OCR, pictures and pagination. No original layout project or automatic approval.','OCR only on pages without extracted text.']
    if kind=='catalog':limits.append('Only one explicit SKU and one currency symbol amount on the same line are paired. Price conflicts need an authoritative price list. Cause and effective date are unknown. same_image_as means identical extracted PNG bytes only.')
    if kind=='catalog':
        first_image={}
        for row in rows:
            row['same_image_as']={}
            for name in row['assets']:
                original=first_image.setdefault(digest(d/name),name)
                if original!=name:
                    row['same_image_as'][name]=original
        from catalog import export
        files.extend(export(d,rows))
        limits.append('Embedded images may include logos, scans and backgrounds. Product names, copy and image associations are estimates. Verify with the page.')
    state=dict(mode='publication',kind=kind,items={'M':dict(name=path.name,path=str(path),sha=sha)},pages=rows,warnings=limits,clearance=False)
    (d/'publication.json').write_text(json.dumps({**state,'items':{'M':dict(name=path.name,sha=sha)}},indent=2))
    (d/'project.json').write_text(json.dumps(state))
    with zipfile.ZipFile(d/'project.zip','x',zipfile.ZIP_DEFLATED) as z:
        for file in files+[d/'pages.csv',d/'publication.json']:z.write(file,file.name)
    return state

def act(d,s,args,log,put):
    pages={p['id']:p for p in s['pages']}
    ids=[]
    def reject(msg):
        log(d,'request_error',message=msg)
        return dict(error=msg,recorded=False,clearance=False)
    if args==['brief']:
        result=dict(embedded_images=sum(len(p.get('assets',[])) for p in pages.values()),kind=s['kind'],pages=len(pages),first='P001',last=list(pages)[-1],flags={k:p['flags'] for k,p in pages.items() if p['flags']},limits=s['warnings'],tools=['inspect P001 [up to 8 page IDs]','advise "English review"'])
        if s['kind']=='print':result.update(language=s['language'],copy_leads=s['copy_count'],comparison=s.get('comparison'),printer_settings=s.get('settings'))
    elif args[:1]==['inspect'] and 2<=len(args)<=9 and all(k in pages for k in args[1:]):
        ids=args[1:];result=[pages[k] for k in ids]
    elif len(args)==2 and args[0]=='advise' and 20<=len(args[1])<=4000:
        inspected=set()
        for line in (d/'events.jsonl').read_text().splitlines():
            e=json.loads(line)
            if e.get('action')=='inspect':inspected.update(e['ids'])
        if not inspected.intersection(re.findall(r'\bP\d{3}\b',args[1])):return reject('Inspect and cite a page ID.')
        result=dict(reason=args[1],inspected=sorted(inspected),recorded=True,decision='needs_review',clearance=False)
        put(d/'review.json',result)
    else:return reject('Use brief, inspect P001 [up to 8 IDs], or advise "English review".')
    log(d,'agent',action=args[0],ids=ids)
    return result
