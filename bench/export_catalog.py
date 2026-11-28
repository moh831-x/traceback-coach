"""Export only cards whose path, line, and quote match their supplied source target."""
import argparse,gzip,json,shutil
from pathlib import Path

def export(run,out):
 out.mkdir(parents=True,exist_ok=True);accepted=[];rejected=[]
 for path in sorted((run/'traces').glob('*.json.gz')):
  with gzip.open(path,'rt') as f:receipt=json.load(f)
  row=receipt['response']['choices'][0]
  if row.get('finish_reason')!='stop':continue
  try:cards=json.loads(row['message']['content'])['cards']
  except (KeyError,ValueError,TypeError):continue
  targets={t['id']:t for t in receipt['targets']};seen=set()
  for card in cards:
   target=targets.get(card.get('id'))
   matched=bool(target and card['id'] not in seen and card.get('path')==target['path'] and card.get('line')==target['line'] and card.get('quote','').strip()==target['quote'])
   seen.add(card.get('id'))
   record={'batch_id':receipt['id'],'repository':receipt['repository'],'commit':receipt['commit'],'source_url':f"https://github.com/{receipt['repository']}/blob/{receipt['commit']}/{card.get('path','')}#L{card.get('line',0)}",'citation_matched':matched,'semantic_accuracy':'not established','card':card}
   if not matched:record['expected_target']=target
   (accepted if matched else rejected).append(record)
 for name,records in [('catalog.jsonl',accepted),('rejected-citations.jsonl',rejected)]:
  with (out/name).open('w') as f:
   for record in records:f.write(json.dumps(record,ensure_ascii=False)+'\n')
 for name in ('sources.json','summary.json'):shutil.copy2(run/name,out/name)
 shutil.copytree(run/'licenses',out/'licenses',dirs_exist_ok=True)
 print(json.dumps({'accepted_citations':len(accepted),'rejected_citations':len(rejected),'out':str(out)}))

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();export(a.run,a.out)
