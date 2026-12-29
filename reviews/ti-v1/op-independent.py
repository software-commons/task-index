import json,hashlib,datetime
from pathlib import Path
def enc(x):return (json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False)+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
root=Path('op-review')
def read(p):return json.loads((root/p).read_bytes())
d,m,c=[read('knowledge/'+f+'.json') for f in ['knowledge','mapping','cases']]
rows={r['id']:r for r in d['records']}
ops=d['rules']['operations']
claims={p.stem.replace('--','@'):json.loads(p.read_bytes()) for p in (root/'sces/records/claim').glob('*.json')}
def fact(r,k):return r['facts'][k]['value']
def resolve(i):
 a,=[r for r in rows.values() if i in [r['id'],r['label'],*r['aliases']]]
 return a
def evaluate(op,x):
 if op=='find':return [r['id'] for r in sorted(rows.values(),key=lambda r:r['label'].lower()) if any(x['query'].lower() in n.lower() for n in [r['id'],r['label'],*r['aliases']])]
 if op=='select':
  hits=[k for k,r in rows.items() if [fact(r,f) for f in ('kind','state','object','outcome')]==['task','active',x['object'],x['result']]]
  return dict(matched=hits,excluded=sorted(rows.keys()-set(hits)),unresolved=[])
 if op=='compare':
  return {k:dict(left=a,right=b,equal=a==b) for k in ops[op]['fields'] for a,b in [(fact(resolve(x['left']),k),fact(resolve(x['right']),k))]}
 r=resolve(x['id'])
 if op=='inspect':return r
 if op=='components':return sorted(l['id'] for l in r['links'] if l['relation']=='requires')
 if op=='alternatives':return [dict(label=rows[l['id']]['label'],link=l,resolved=True) for l in r['links'] if l['relation']=='alternative']
 if fact(r,'kind')!='task':return None if op=='complete' else 'unknown'
 req=set(json.loads(claims[next(k for k in r['evidence'] if '-success@' in k)]['value'])['criteria'])
 fail=req.intersection(x['failed']); proof=req.intersection(x['proved'])
 if op=='complete':return False if fail else True if req==proof else None
 return 'cancelled' if x['cancelled'] else 'failed' if fail else 'complete' if req==proof else 'partial' if proof else 'unknown'
def oracle(z):
 v=evaluate(z['operation'],z['inputs'])
 return dict(status='unresolved' if v is None or z['operation']=='inspect' else 'unqualified',value=v)
if __name__=='__main__':
 results=list(map(oracle,c))
 path=Path('op-expected.json')
 with path.open('xb') as f:f.write(enc(dict(frozen=now(),results=results)))
 print(sha(path.read_bytes()))
 for i,(z,q) in enumerate(zip(c,results)):
  e=z['expect']
  if e['status']!=q['status'] or (e['sha256']!=sha(enc(q['value'])) if 'sha256' in e else e['value']!=q['value']):print(i,z['operation'],e)
