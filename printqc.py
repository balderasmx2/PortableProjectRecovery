"""Offline copy proofing. Every result is a lead for human review."""
import csv,ctypes as ct,json,re,unicodedata,zipfile
from pathlib import Path

class Dictionary:
    def __init__(self,language):
        if language not in ('es_MX','en_US'):raise ValueError('Select a supported dictionary')
        self.lib=ct.CDLL('libhunspell-1.7.so.0')
        ptr=ct.c_void_p
        char=ct.c_char_p
        strings=ct.POINTER(ct.POINTER(char))
        for name,ret,params in [('create',ptr,[char,char]),('spell',ct.c_int,[ptr,char]),('suggest',ct.c_int,[ptr,strings,char]),('free_list',None,[ptr,strings,ct.c_int]),('destroy',None,[ptr])]:
            fn=getattr(self.lib,'Hunspell_'+name)
            fn.restype=ret;fn.argtypes=params
        path=Path('/usr/share/hunspell')/language
        if not all(path.with_suffix(ext).is_file() for ext in ('.aff','.dic')):raise ValueError('Dictionary missing')
        self.h=self.lib.Hunspell_create(*(str(path).encode()+ext for ext in (b'.aff',b'.dic')))
        if not self.h:raise ValueError('Could not load dictionary')
        self.cache={}
    def close(self):
        if self.h:self.lib.Hunspell_destroy(self.h);self.h=None
    def check(self,word):
        if word in self.cache:return self.cache[word]
        raw=word.encode()
        if self.lib.Hunspell_spell(self.h,raw):return None
        if len(self.cache)>=400:return []
        result=ct.POINTER(ct.c_char_p)()
        n=self.lib.Hunspell_suggest(self.h,ct.byref(result),raw)
        try:choices=[result[i].decode('utf8','replace') for i in range(min(3,n))]
        finally:
            if n>0:self.lib.Hunspell_free_list(self.h,ct.byref(result),n)
        self.cache[word]=choices
        return choices

def proof(lines,dictionary,allow):
    findings=[]
    for num,line in enumerate(lines,1):
        line=unicodedata.normalize('NFC',line)
        def add(kind,start,end,options):
            findings.append(dict(line=num,index=min(35,start),kind=kind,token=line[start:end][:65],suggestions=options,context=line[max(0,start-35):end+35]))
        for match in re.finditer(r'(?i)\b([^\W\d_]+)\s+\1\b',line):
            add('Repeated word',*match.span(),[match[1]])
        for match in re.finditer(r'(?<=\w)[ \t]+(?=[,.;:!?])|[,;:]{2,}|(?<=\w)[!?]{2,}',line):
            add('Remove space before punctuation' if match[0].isspace() else 'Check punctuation',*match.span(),[])
        for part in re.finditer(r'\S+',line):
            if re.search(r'@|://|www\.|\d',part[0]):continue
            for word in re.finditer(r"[^\W\d_]+(?:['’][^\W\d_]+)*",part[0]):
                text=word[0]
                if not 3<=len(text)<=55 or text.casefold() in allow:continue
                options=dictionary.check(text.replace('’',"'"))
                if options is not None:add('Check spelling',part.start()+word.start(),part.start()+word.end(),options)
    return findings

def sample(d,lang):
    from reportlab.pdfgen.canvas import Canvas
    path=d/'Trail-Press.pdf'
    c=Canvas(str(path),pagesize=(500,530),invariant=1)
    es=lang=='es_MX'
    for i,price in enumerate((49,59),1):
        c.setFillColor('#12323a');c.rect(0,0,500,530,fill=1,stroke=0)
        c.setFillColor('#bff983');c.setFont('Helvetica-Bold',12);c.drawString(36,480,'SIERRA    /    0'+str(i))
        c.setFillColor('#ffffff');c.setFont('Helvetica-Bold',32);c.drawString(36,422,'Termo de viaje' if es else 'Travel flask')
        from catalog import sample_art
        c.drawImage(sample_art(False),36,164,428,235)
        c.setFillColor('#ffffff');c.setFont('Helvetica',17)
        c.drawString(36,122,'SKU NF-120    $'+str(price)+'.00')
        c.drawString(36,83,(['Acero inoxidabble para el el camino.','Mantén tu bebida fría , durante horas.'] if es else ['Stainles steel for the the trail.','Keep your drink cold , for hours.'])[i-1])
        from reportlab.graphics.barcode import createBarcodeDrawing
        c.setFillColor('#ffffff');c.rect(290,8,195,68,fill=1,stroke=0);c.setFillColor('#000000')
        if i==1:
            createBarcodeDrawing('QR',value='https://example.org/field',width=54,height=54).drawOn(c,418,15)
        else:
            createBarcodeDrawing('Code128',value='NF-120',barHeight=25,barWidth=1.3).drawOn(c,302,15)
        c.setFillColor('#ffffff');c.setFont('Helvetica',10)
        c.drawString(6,33,('Sierra    info@trail..example    Tel 1234' if i==1 else 'SIERRA    www.example.org'))
        c.showPage()
    c.save()
    return path

def run(d,path,language,terms,progress,settings=None,previous=None):
    settings=settings or dict(ppi=300,bleed=3,safe=5)
    if not (0<=settings['safe']<=50 and 0<=settings['bleed']<=50 and 1<=settings['ppi']<=2400):raise ValueError('Check printer settings')
    import publication,artwork
    from engine import digest
    dic=Dictionary(language)
    if path is None and not terms:terms='SIERRA'
    allow={w.casefold() for w in re.findall(r"[^\W\d_]+",terms)}|{'sku'}
    try:
        path=(path or sample(d,language)).resolve(strict=True)
        src=d/'intake';src.mkdir()
        pdf=path.suffix.lower()=='.pdf'
        if pdf:
            s=publication.build(src,'catalog',path,progress)
            pages=s['pages']
            for p in pages:
                p['flags']=[x for x in p['flags'] if x!='No separate image extracted']
        else:
            s=artwork.analyze(path,src,None,progress)
            from PIL import Image
            im=Image.open(src/'original.png');im.thumbnail((1600,1600));im.save(src/'P001.jpg')
            native=[l['text'] for l in s['layers'] if l.get('text') and l['visible']]
            lines=native or [r['text'] for r in s['text']]
            text='\n'.join(lines)
            (src/'P001.txt').write_text(text)
            origin='Visible PSD type estimates' if native else 'PDF text' if s['text'] and s['text'][0]['origin']=='PDF text' else 'English OCR'
            pages=[dict(id='P001',origin=origin,words=len(text.split()),excerpt=text[:280],flags=['Check extracted design coverage'],headings=[],products=[])]
        files=[];count=0
        with (d/'copy-review.csv').open('w',encoding='utf-8-sig',newline='') as out:
            w=csv.writer(out);w.writerow(['page','origin','line','check','text','suggestions','context'])
            for p in pages:
                k=p['id'];progress('Proofreading '+k)
                for ext in ('.jpg','.txt'):
                    f=d/(k+ext);(src/f.name).replace(f);files.append(f)
                for name in p.get('assets',[]):
                    f=d/name;(src/name).replace(f);files.append(f)
                lines=(d/(k+'.txt')).read_text().splitlines()
                findings=proof(lines,dic,allow)
                if not any(t.strip() for t in lines):p['flags'].append('No text checked')
                if findings:p['flags'].append(f'{len(findings)} copy leads')
                p['copy_findings']=findings[:30];p['total_leads']=len(findings)
                count+=len(findings)
                for row in findings:
                    values=[k,p['origin'],row['line'],row['kind'],row['token'],' / '.join(row['suggestions']),row['context']]
                    w.writerow(["'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v for v in values])
        if digest(path)!=s['items']['M']['sha']:raise ValueError('Input changed during review')
        import prepress
        prior=prepress.review(path,d,pages,terms,settings,previous,progress,language)
        if digest(path)!=s['items']['M']['sha']:raise ValueError('Source changed')
        files.append(d/'annotated.pdf')
        limits=['Screening only. Check contacts, codes, fonts, bleed and colors with printer. No links opened. Same-index version checks use previews. Verify proper names, grammar, OCR and reading order. No approval or automatic edits.',
                'First 30 leads per page shown. CSV lists all copy leads. Lines refer to extracted TXT. English OCR may misread Spanish and accents.']
        if not pdf:limits.append('Single design. Type records may be truncated. OCR word order and multiword checks are limited. PDF-compatible AI covers page one.')
        else:limits.append('Price checks require one SKU and one currency amount on the same line. OCR only runs when a page has no extracted text.')
        result=dict(mode='publication',kind='print',settings=settings,comparison=prior,language=language,terms=terms,items=s['items'],pages=pages,copy_count=count,warnings=limits,decision='needs_review',clearance=False)
        if previous:result['items']['R']=dict(path=str(previous),sha=prior['previous_sha'],name=Path(previous).name)
        (d/'project.json').write_text(json.dumps(result))
        with zipfile.ZipFile(d/'project.zip','x',zipfile.ZIP_DEFLATED) as z:
            for file in files+[d/'copy-review.csv']:z.write(file,file.name)
            for name in ['products.csv','pages.csv']:
                if (src/name).exists():z.write(src/name,name)
            z.writestr('report.json',json.dumps({**result,'items':{'M':dict(name=path.name,sha=s['items']['M']['sha'])}},indent=2))
        return result
    finally:dic.close()
