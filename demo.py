"""Build a portable English review page and a silent captioned 132-second demonstration."""
from pathlib import Path
from html import escape
import json,shutil,io
P=Path(__file__).resolve().parent
S=P.parents[2]/'新增实作-1215'/'04-开放文档'
def prepare():
    pkg=P/'source';pkg.mkdir(exist_ok=True)
    for f in ['audit.py','fetch_samples.py','verify.py','review.json','review.csv','result.json','manifest.json','template.html','index.html','验证.txt','issue.json']:
        shutil.copyfile(S/f,pkg/f)
    shutil.copytree(S/'samples',pkg/'samples',dirs_exist_ok=True)
    items=json.loads((S/'result.json').read_text('utf-8'))['items']
    cards=''
    for i,r in enumerate(items):
        phrase=r['phrase']
        cards+=f"""<article data-kind="{r['decision']}" id="c{i}"><div class="line"><a href="{r['source']}">{r['path']} · L{r['line']} ↗</a><b>{r['decision'].upper()}</b></div><p>{r['suggestion']}</p><details><summary>Check original wording</summary><blockquote>{escape(r['context']).replace(phrase,'<mark>'+phrase+'</mark>')}</blockquote></details></article>"""
        print(i,r['path'],r['line'])
    (P/'index.html').write_text((P/'review.in').read_text('utf8').replace('<!--items-->',cards),encoding='utf8')
    shutil.copyfile(P/'index.html',pkg/'review.html')
    shutil.copyfile(P/'README.md',pkg/'README.md')
    shutil.copyfile(P/'review.in',pkg/'review.in')
    shutil.copyfile(P/'demo.py',pkg/'demo.py')
    shutil.make_archive(str(P/'OpenWords-source'),'zip',pkg)
def video():
    from playwright.sync_api import sync_playwright
    import av
    from PIL import Image
    scenes=[
    ('all',None,'Who belongs in a science guide?','A search-and-replace can erase the very distinction a writer is trying to explain.'),
    ('all',None,'Start with the evidence','OpenWords checks a fixed snapshot of 31 Markdown files from The Turing Way. The original text stays untouched.'),
    ('retain',None,'One title worth keeping','Filter the queue to Retain. A sentence about professional identity needs the occupation name.'),
    ('retain',None,'Read before editing','Open the source sentence. The question is whether researchers identify as data scientists. A broader label would change its meaning.'),
    ('broaden',None,'Where a wider invitation helps','Choose Broaden. Each note proposes an alternative and links to a specific line in the archived source.'),
    ('broaden','ethical-research.md · L17','Invite the reader directly','A guide for everyone who works with data can welcome readers without requiring them to hold one job title.'),
    ('discuss',None,'When scope is uncertain','Choose Discuss. We cannot assume everyone who works with data shares the same technical training.'),
    ('discuss','law-policy/law-policy-rights.md · L64','Leave the decision with the author','Here two roles are named together. Confirm the intended scope before changing a statement about responsibilities.'),
    ('all','self-reflection.md · L33','Make the wording testable','Compare the source with the suggested question about influence. An editor can reject the suggestion and keep the source.'),
    ('all','methods','How the check works','A local Python scanner returns line and column positions. Sixteen small cases check common exclusions, including code and quotation blocks.'),
    ('all','methods','Where the check stops','The scanner can miss phrases across lines. AI helped write the tools and propose edits. No upstream changes were sent or approved.'),
    ('all',None,'Eight decisions to review','Four possible rewrites, three questions for the authors and one term to keep. Each is a starting point for human review.')]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='msedge',headless=True)
        page=browser.new_page(viewport={'width':1280,'height':720},offline=True)
        page.goto((P/'index.html').as_uri())
        page.evaluate("""document.body.insertAdjacentHTML('beforeend','<div id="caption" style="position:fixed;z-index:10;inset:auto 0 0 0;height:151px;background:#153e38;color:white;padding:12px 72px;font:24px/1.32 Segoe UI"><b style="color:#fce9b4"></b><div></div></div><div style="height:670px"></div>')""")
        out=av.open(str(P/'OpenWords-demo.mp4'),'w');stream=out.add_stream('libx264',rate=2)
        stream.width,stream.height,stream.pix_fmt=1280,720,'yuv420p';stream.options={'crf':'17','preset':'veryfast'}
        for j,(kind,target,title,description) in enumerate(scenes):
            page.evaluate("""([kind,target,index,title,description])=>{document.querySelector('[data-filter="'+kind+'"]').click();document.querySelectorAll('details').forEach(x=>x.open=false);scrollTo(0,0);
            if(target==='methods')document.getElementById('methods').scrollIntoView();
            else if(target){const el=[...document.querySelectorAll('article')].find(x=>x.innerText.includes(target));el.querySelector('details').open=true;el.scrollIntoView();}
            else if(index===3)document.querySelector('article:not([hidden]) details').open=true;
            document.querySelector('#caption b').textContent=(index+1)+' / 12   ·   '+title;document.querySelector('#caption div').textContent=description;
            }""",[kind,target,j,title,description])
            assert page.locator('#caption').evaluate('(e)=>e.scrollHeight<=e.clientHeight')
            img=Image.open(io.BytesIO(page.screenshot())).convert('RGB')
            if j in [0,3,7]:img.save(P/f'frame-{j+1}.png')
            for i in range(22):
                for packet in stream.encode(av.VideoFrame.from_image(img)):out.mux(packet)
        for packet in stream.encode():out.mux(packet)
        out.close();browser.close()
        with av.open(str(P/'OpenWords-demo.mp4')) as video:
            n=sum(1 for _ in video.decode(video=0));assert n==264
            print('Verified',n,'frames, duration',video.duration/1e6)
if __name__=='__main__':
    import sys
    prepare()
    if '--video' in sys.argv:video()
