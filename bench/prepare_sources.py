"""Download public Python source snapshots as data, without importing or executing them."""
import argparse,concurrent.futures,hashlib,json,tarfile,urllib.request
from pathlib import Path
PROJECTS=[('python/cpython','Lib/'),('pandas-dev/pandas','pandas/'),('sympy/sympy','sympy/'),('django/django','django/'),('scikit-learn/scikit-learn','sklearn/'),('scipy/scipy','scipy/')]
def get(url):
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'TracebackCoach-Hackathon-Research'}),timeout=120) as r:return r.read(180_000_000)
def prepare(item,out):
 repo,prefix=item;name=repo.replace('/','--'); archive=out/'source-archives'/f'{name}.tar.gz'; meta=out/'source-archives'/f'{name}.json'
 if not archive.exists():
  info=json.loads(get(f'https://api.github.com/repos/{repo}/commits?per_page=1'))[0]
  sha=info['sha'];raw=get(f'https://codeload.github.com/{repo}/tar.gz/{sha}');archive.write_bytes(raw)
  meta.write_text(json.dumps({'repository':repo,'commit':sha,'archive_sha256':hashlib.sha256(raw).hexdigest(),'source_url':f'https://github.com/{repo}/tree/{sha}'},indent=2)+'\n')
 manifest=json.loads(meta.read_text()); records=[]
 with tarfile.open(archive) as tar:
  for member in sorted(tar.getmembers(),key=lambda x:x.name):
   if not member.isfile():continue
   relative=member.name.split('/',1)[-1]
   if relative.upper() in ('LICENSE','LICENSE.TXT','LICENSE.RST','COPYING','NOTICE','AUTHORS'):
    (out/'licenses'/f'{name}--{relative.replace("/","-")}').write_bytes(tar.extractfile(member).read())
   if not relative.startswith(prefix) or not relative.endswith('.py') or member.size>1_000_000:continue
   if any(x in relative.split('/') for x in ('vendor','vendored','external','_vendor')):continue
   text=tar.extractfile(member).read().decode('utf-8',errors='replace')
   records.append({'repository':repo,'commit':manifest['commit'],'path':relative,'text':text})
 target=out/'corpora'/f'{name}.jsonl'
 with target.open('w') as f:
  for record in records:f.write(json.dumps(record,ensure_ascii=False)+'\n')
 manifest.update(files=len(records),source_bytes=sum(len(r['text'].encode()) for r in records),prefix=prefix)
 (out/'corpora'/f'{name}.manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
 print(json.dumps(manifest),flush=True)
 return manifest
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 for name in ('source-archives','corpora','licenses'):(a.out/name).mkdir(parents=True,exist_ok=True)
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:manifests=list(pool.map(lambda item:prepare(item,a.out),PROJECTS))
 (a.out/'sources.json').write_text(json.dumps(manifests,indent=2)+'\n')
 print('TOTAL SOURCE BYTES',sum(x['source_bytes'] for x in manifests),flush=True)
if __name__=='__main__':main()
