import runpy,sys,os,itertools
from copy import deepcopy
globals().update(runpy.run_path('op-independent.py'))
sys.path[:0]=['engine','deps','op-review']
from commons_engine import Engine,encode,package_bytes,DataError
from tools.production import compile_product
from tools.bindings import inventory
receipts=[json.loads(p.read_bytes())['event'] for p in sorted(Path('op-inspections').glob('*.json'))]
res={a['source']['id']:a for a in map(json.loads,(root/'sces/artifacts/ti01/research.jsonl').read_bytes().splitlines())}
print('byte change',[a['source']['id'] for a in receipts if res[a['source']['id']]['sha256']!=a['sha256']])
Path('op-receipts.jsonl').write_bytes(b''.join(map(enc,receipts)))
builds=[]
for i in range(2):
 p=compile_product()
 assert enc(p)==(root/'knowledge/knowledge.json').read_bytes() and enc(inventory(p))==(root/'knowledge/mapping.json').read_bytes()
 builds.append(sha(package_bytes(p)))
assert len(set(builds))==1
print(builds,len(m['slots']))
for r in rows.values():
 kind=fact(r,'kind')
 for key,f in r['facts'].items():
  if key in ['kind','state','scope','missingProof']:continue
  if kind=='subgoal':assert f['value']==None
  else:
   ref,=f['evidence']
   assert json.loads(claims[ref]['value'])[key]==f['value']
 if kind=='task':
  for rel,k in [('alternative','methods'),('requires','parts')]:
   assert sorted(rows[l['id']]['label'] for l in r['links'] if l['relation']==rel)==sorted(fact(r,k))
  intent=json.loads(claims[next(a for a in r['evidence'] if '-intent@' in a)]['value'])
  assert all(intent[k]==r[k] for k in ['aliases','label'])
eng=Engine.open(root/'knowledge')
actual=[]
for z,q in zip(c,json.loads(Path('op-expected.json').read_bytes())['results']):
 o=z['operation']
 a=eng.run(o,**z['inputs'])
 assert all(a[k]==q[k] for k in q) and a['explanation']==ops[o]['explanation'] and a['operation_sha256']==sha(enc(ops[o]))
 actual.append(a)
Path('op-results.jsonl').write_bytes(b''.join(map(enc,actual)))
print('matched',len(actual))
probes=[]
for r in rows.values():
 tokens=fact(r,'criteria') or []
 for flags in itertools.product(range(4),repeat=len(tokens)) if fact(r,'kind')=='task' else [[1]*len(tokens)]:
  for o,extra in [('assess',dict(cancelled=True)),('assess',dict(cancelled=False)),('complete',{})]:
   args=dict(id=r['id'],proved=[k for k,v in zip(tokens,flags) if v&1]+['irrelevant'],failed=[k for k,v in zip(tokens,flags) if v&2]+['irrelevant'],**extra)
   want=evaluate(o,args)
   a=eng.run(o,**args)
   assert a['value']==want,(args,want,a['value'])
   probes.append(dict(operation=o,inputs=args,expected=want,actual=a['value']))
Path('op-probes.jsonl').write_bytes(b''.join(map(enc,probes)))
print('probes',len(probes))
cycle=deepcopy(d)
cycle['records'][0]['links'][0]['id']=cycle['records'][0]['id']
try:Engine(cycle).run('components',id=cycle['records'][0]['id'])
except DataError as e:print('cycle',str(e))
else:raise ValueError('cycle')
for o in ['inspect','components','alternatives']:
 try:eng.run(o,id='review')
 except DataError as e:print(o,str(e))
 else:raise ValueError('ambiguity')
print(now())
