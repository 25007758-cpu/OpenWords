"""Local read-only Markdown review queue. Python 3.10+. No network."""
from pathlib import Path
from html import escape
from collections import Counter
import re,json,hashlib,argparse,csv
from fetch_samples import BASE,SHA,ROOT,REPO
RX=re.compile(r'\bdata[ \t-]+scientists?\b',re.I)
def scan(text,path):
    """Conservative source scanner. Line references are one-based."""
    lines=text.splitlines()
    front=bool(lines and lines[0].lstrip('\ufeff').strip()=='---')
    fence='';comment=False
    for n,line in enumerate(lines,1):
        if front:
            if n>1 and line.strip() in ('---','...'):front=False
            continue
        s=line.lstrip()
        if fence:
            if re.fullmatch(re.escape(fence[0])+'{'+str(len(fence))+',}'+r'\s*',s):fence=''
            continue
        new=re.match(r'(\x60{3,}|~{3,})',s)
        if new and not comment:fence=new[1];continue
        i=0;clean=''
        while i<len(line):
            marker='-->' if comment else '<!--'
            pos=line.find(marker,i)
            if pos<0:clean+=(' '*(len(line)-i) if comment else line[i:]);break
            clean+=(' '*(pos-i) if comment else line[i:])[:pos-i]+' '*len(marker)
            i=pos+len(marker);comment=not comment
        if clean.lstrip().startswith('>'):continue
        clean=re.sub(r'(\x60+).*?\1|\]\([^)]*\)|https?://\S+|<[^>]+>',lambda m:' '*len(m[0]),clean)
        for m in RX.finditer(clean):
            yield dict(path=path,line=n,column=m.start()+1,phrase=m[0],context=line.strip())
def tests():
    samples=[
        ('Data scientist leads.',1),('DATA SCIENTISTS',1),('data-scientist',1),
        ('data science team',0),('metadata scientist',0),('data scientistsXYZ',0),
        ('~~~python\ndata scientist\n~~~\nA data scientist',1),
        ('\x60\x60\x60txt\ndata scientist\n\x60\x60\x60',0),('> Data scientist',0),
        ('<!-- data scientists\nand data scientist --> Data scientist',1),
        ('---\ntag: data scientist\n---\nOK',0),('\x60data scientist\x60',0),
        ('[data scientists](https://x.invalid/data-scientist)',1),
        ('[term](https://x.invalid/data-scientist)',0),
        ('Data scientist and data scientists',2),('<a title="data scientist">reader</a>',0)]
    for text,n in samples:
        if len(list(scan(text,'sample.md')))!=n:raise AssertionError(text)
    return len(samples)
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--folder',type=Path,help='Scan another local Markdown directory and print JSON only.')
    args=parser.parse_args()
    if args.folder:
        folder=args.folder.resolve(strict=True)
        if not folder.is_dir():raise ValueError('Expected a directory')
        hits=[]
        for p in sorted(folder.rglob('*.md')):
            if p.is_file() and p.resolve().is_relative_to(folder):
                hits.extend(scan(p.read_text('utf-8-sig'),p.relative_to(folder).as_posix()))
        print(json.dumps(hits,ensure_ascii=True,indent=2));return
    ntests=tests()
    manifest=json.loads((BASE/'manifest.json').read_text('utf-8'))
    if manifest['commit']!=SHA:raise ValueError('Wrong commit')
    review=json.loads((BASE/'review.json').read_text('utf-8'))
    items=[]; files=[];size=0;raw=0
    for item in manifest['sources']:
        path=item['path'];content=(BASE/'samples'/path).read_bytes()
        if hashlib.sha256(content).hexdigest()!=item['sha256']:raise ValueError('Checksum failed '+path)
        if not path.startswith(ROOT):continue
        name=path.removeprefix(ROOT);text=content.decode('utf-8-sig')
        files.append(name);size+=len(content);raw+=len(RX.findall(text))
        for hit in scan(text,name):
            key=name+':'+str(hit['line'])
            hit['decision'],hit['why'],hit['suggestion']=review.get(key,['unreviewed','尚未审阅','Review context first.'])
            hit['source']=f"https://github.com/{REPO}/blob/{SHA}/{path}#L{hit['line']}"
            items.append(hit)
    if len(files)!=31 or len(items)!=len(review) or any(x['decision']=='unreviewed' for x in items):
        raise ValueError('Pinned inputs no longer match the review file')
    counts=Counter(r['decision'] for r in items)
    info=dict(files=len(files),bytes=size,raw_matches=raw,candidates=len(items),hit_files=len({r['path'] for r in items}),decisions=counts,tests=ntests)
    with (BASE/'review.csv').open('w',encoding='utf-8-sig',newline='') as out:
        writer=csv.DictWriter(out,fieldnames=list(items[0]),lineterminator='\n');writer.writeheader();writer.writerows(items)
    (BASE/'result.json').write_text(json.dumps({'summary':info,'items':items},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    rows=''
    names={'broaden':'建议改写','discuss':'请作者判断','retain':'保留原词'}
    for r in items:
        origin=escape(r['context']);m=escape(r['phrase'])
        origin=origin.replace(m,'<mark>'+m+'</mark>',1)
        rows+=f"""<article data-kind="{r['decision']}"><div class="top"><strong>{names[r['decision']]}</strong><a href="{r['source']}">{r['path']} · L{r['line']} ↗</a></div><p>{escape(r['why'])}</p><p lang="en">{escape(r['suggestion'])}</p><details><summary>核对原句</summary><blockquote lang="en">{origin}</blockquote><a href="samples/{ROOT}{r['path']}">离线原文件</a></details></article>"""
    page=(BASE/'template.html').read_text('utf-8')
    vals={'items':rows,'commit':SHA,**{k:str(v) for k,v in info.items()},**{k:str(v) for k,v in counts.items()}}
    for k,v in vals.items():page=page.replace('{{'+k+'}}',v)
    (BASE/'index.html').write_text(page,encoding='utf-8')
    print(json.dumps(info,indent=2))
if __name__=='__main__':main()
