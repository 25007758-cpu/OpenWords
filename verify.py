"""Check the pinned read-only audit and re-run its CLI on the same directory."""
from pathlib import Path
from collections import Counter
from html.parser import HTMLParser
import csv,json,sys,subprocess
from audit import BASE,ROOT,tests,SHA
def check(cond,label):
    if not cond:raise ValueError(label)
    print('通过  '+label)
with (BASE/'review.csv').open('r',encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
result=json.loads((BASE/'result.json').read_text('utf-8'))
s=result['summary']
group=Counter(x['decision'] for x in rows)
check(tests()==s['tests']==16,'16 个语法边界样例')
check(len(list((BASE/'samples'/ROOT).rglob('*.md')))==s['files']==31,'31 份固定版本 Markdown')
check(group=={'broaden':4,'retain':1,'discuss':3} and dict(group)==s['decisions'],'4 处可改、3 处待讨论、1 处保留')
def at_location(x):
    line,col=int(x['line']),int(x['column'])
    src=(BASE/'samples'/ROOT/x['path']).read_text('utf-8-sig').splitlines()[line-1]
    return src.strip()==x['context'] and src[col-1:].startswith(x['phrase']) and SHA in x['source'] and x['source'].endswith('#L'+str(line))
check(len(rows)==s['candidates']==8 and all(at_location(x) for x in rows),'8 处命中的原文件、行列、短语、上下文与永久链接')
actual=json.loads(subprocess.check_output([sys.executable,'-B',str(BASE/'audit.py'),'--folder',str(BASE/'samples'/ROOT)]))
check([(x['path'],x['line'],x['phrase']) for x in actual]==[(x['path'],int(x['line']),x['phrase']) for x in rows],'通用目录模式与固定样本审阅表结果一致')
class Page(HTMLParser):
    def __init__(self):super().__init__();self.items=[];self.links=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='article':self.items.append(a['data-kind'])
        if tag=='a':self.links.append(a['href'])
page=Page()
page.feed((BASE/'index.html').read_text('utf-8'))
check(Counter(page.items)==group,'页面卡片分组与原表相符')
check(all((BASE/h).is_file() for h in page.links if not h.startswith('https://') and h!='验证.txt'),'离线样本及源码链接可用')
print('没有更改原文。英文建议需作者复核，未作投稿、认领或社区确认。')
