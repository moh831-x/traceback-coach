"""Search an exported diagnostic catalog locally, with no API calls or code execution."""
import argparse,json,re
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('query');p.add_argument('--catalog',type=Path,default=Path(__file__).resolve().parents[1]/'evidence/source-catalog/catalog.jsonl');p.add_argument('--limit',type=int,default=5);a=p.parse_args()
 terms=set(re.findall(r'[a-z0-9_]+',a.query.lower()));ranked=[]
 with a.catalog.open() as f:
  for line in f:
   row=json.loads(line);card=row['card'];text=' '.join(str(v) for v in card.values()).lower();score=sum(term in text for term in terms)
   if score:ranked.append((score,row))
 for _,row in sorted(ranked,key=lambda x:-x[0])[:max(1,min(a.limit,20))]:
  c=row['card'];print(f"\n{row['repository']} — {c['path']}:{c['line']}\n{row['source_url']}\nSource: {c['quote']}\nPossible cause: {c['explanation']}\nInspect: {c['next_test']}\nInterpret: {c['expected']}\nCitation matched; explanation and diagnostic still require review.")
 if not ranked:print('No matching reference cards. This lookup is not a diagnosis of your code.')
if __name__=='__main__':main()
