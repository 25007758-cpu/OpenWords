"""Public, read-only download of pinned Markdown sources. No credentials."""
from pathlib import Path
import hashlib, json, time, urllib.request, concurrent.futures, re
BASE=Path(__file__).resolve().parent
SHA='c87d68e7b345958453d5752fa01740d7222a1fd4'
REPO='the-turing-way/the-turing-way'
ROOT='book/website/ethical-research/'
API='https://api.github.com/repos/'+REPO
def fetch(url):
    for trial in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'OfflineDocAudit/1.0'}),timeout=25) as response:
                return response.read()
        except OSError:
            if trial==2: raise
            time.sleep(1+trial)
def copy(item):
    path=item['path']
    if not re.fullmatch(r'[A-Za-z0-9_/-]+\.md',path):raise ValueError(path)
    p=BASE/'samples'/path
    url=f'https://raw.githubusercontent.com/{REPO}/{SHA}/{path}'
    b=p.read_bytes() if p.is_file() else fetch(url)
    if hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()!=item['sha']:
        raise ValueError('source checksum mismatch '+path)
    p.parent.mkdir(parents=True,exist_ok=True)
    if not p.exists():p.write_bytes(b)
    return dict(path=path,blob=item['sha'],sha256=hashlib.sha256(b).hexdigest(),size=len(b))
def main():
    meta=json.loads(fetch(API+'/git/trees/'+SHA+'?recursive=1'))
    if meta['truncated'] or meta['sha']!=SHA:raise ValueError('Unexpected tree')
    files=[f for f in meta['tree'] if (f['path'].startswith(ROOT) and f['path'].endswith('.md')) or f['path']=='LICENSE.md']
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool: manifest=list(pool.map(copy,files))
    data=dict(repository=REPO,commit=SHA,sources=manifest)
    (BASE/'manifest.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
    print('Source files checked:',len(files))
if __name__=='__main__':main()
