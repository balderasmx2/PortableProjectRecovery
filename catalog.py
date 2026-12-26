"""Keep embedded raster assets separate from typography and uncertain associations."""
import csv,json,re,subprocess
from pathlib import Path

def sample_art(pack):
    from PIL import Image,ImageDraw
    from reportlab.lib.utils import ImageReader
    im=Image.new('RGB',(840,556),'#e3ece4')
    g=ImageDraw.Draw(im)
    g.ellipse((231,450,655,496),fill='#c2d0c7')
    if pack:
        g.rounded_rectangle((372,55,468,175),28,outline='#273e43',width=14)
        g.rounded_rectangle((240,160,600,429),36,fill='#273e43')
        g.rounded_rectangle((277,86,563,469),68,fill='#c65129')
        g.rounded_rectangle((288,101,552,296),52,fill='#f38147')
        g.rounded_rectangle((293,293,547,441),33,fill='#e26834')
        g.line((311,333,529,333),fill='#762e18',width=6)
        for x in [325,490]:g.rectangle((x,195,x+22,289),fill='#253942')
    else:
        g.rounded_rectangle((363,67,477,196),27,fill='#223941')
        g.rectangle((365,121,475,151),fill='#94aa9d')
        g.rounded_rectangle((311,145,529,475),49,fill='#205656')
        g.rounded_rectangle((321,154,517,459),42,fill='#32716a')
        g.rounded_rectangle((339,175,352,438),6,fill='#599189')
    g.polygon([(384,239),(409,207),(425,228),(439,213),(458,239)],fill='#fff8ce')
    return ImageReader(im)

def extract(d,path,k,pg,call,lines,pairs,flags,budget):
    assets=[]
    try:
        info=call('/usr/bin/pdfimages',*pg,'-list',path)
        records=[line.split() for line in info.splitlines()[2:] if line.strip()]
        size=sum(int(r[3])*int(r[4]) for r in records)
        if len(records)>100 or size>60000000 or size>budget[0]:
            flags.append('Image extraction limit')
        elif records:
            budget[0]-=size
            call('/usr/bin/pdfimages',*pg,'-png',path,d/k)
            for i,r in enumerate(records):
                f=d/f'{k}-{i:03}.png'
                if r[2]!='image':continue
                if not f.exists():
                    flags.append('Incomplete image extraction')
                    continue
                assets.append(f.name)
    except (subprocess.SubprocessError,OSError,ValueError,IndexError):
        flags.append('Image extraction failed')
    if pairs and not assets:flags.append('No separate image extracted')
    records=[]
    sku_lines=[i for i,t in enumerate(lines) if re.search(r'\bSKU\b',t,re.I)]
    for j,(sku,price) in enumerate(pairs,1):
        unique=len(pairs)==len(sku_lines)==1
        name=copy=''
        if unique:
            before=lines[:sku_lines[0]]
            explicit=next((x for x in before if re.match(r'^(name|product|nombre|producto)\s*:',x,re.I)),None)
            if explicit:name=explicit.split(':',1)[1].strip()
            elif before:name=before[-1]
            copy='\n'.join(lines[sku_lines[0]+1:])
            copy=re.sub(r'(?im)^RECOVERY SAMPLE\s*/\s*\d+$','',copy).strip()
        image=assets[0] if unique and len(assets)==1 else ''
        if not image:flags.append('Check product image manually')
        records.append(dict(page=k,sku=sku,price=price,name_estimate=name[:200],copy_estimate=copy[:2000],image_candidate=image,full_text=k+'.txt'))
    return assets,records

def export(d,rows):
    files=[]
    def safe(v):
        return "'"+v if v.lstrip().startswith(('=','+','-','@')) else v
    with (d/'products.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['Page','SKU','Price','Name estimate','Copy estimate','Image candidate','Page text','Check'])
        for row in rows:
            for i,p in enumerate(row['cards'],1):
                writer.writerow([safe(v) for v in p.values()]+[' | '.join(row['flags']) or 'Verify association'])
                file=d/f"{row['id']}-item-{i:03}.txt"
                file.write_text('\n'.join([p['name_estimate'],p['sku'],p['price'],'',p['copy_estimate']]))
                files.append(file)
    return files+[d/'products.csv']
