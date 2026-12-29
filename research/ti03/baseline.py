from pathlib import Path
import json,sys,subprocess,itertools,hashlib
root=Path.cwd()  # Run this script from a clean 8edb6de checkout.
sys.path.insert(0,str(root))
from tools.rules import decide
from commons_engine import Engine,encode,digest,DataError
def get(p):return json.loads((root/p).read_bytes())
doc=get('knowledge/knowledge.json')
e=Engine(doc)
assert subprocess.check_output(['git','-C',root,'rev-parse','HEAD']).decode().strip()=='8edb6de6d9c8bc3f2a021f5497431ecbac64eca9'
for c in get('knowledge/cases.json'):
 r=e.run(c['operation'],**c['inputs']);w=c['expect']
 assert r['status']==w['status'] and (r['value']==w['value'] if 'value' in w else digest(encode(r['value']))==w['sha256'])
print('1058 cases passed',e.identity['sha256'])
pairs=0
for r in doc['records']:
 f={k:v['value'] for k,v in r['facts'].items()}
 if f['kind']=='task' and not f['parts']:print('empty',r['label'])
 for a,b in itertools.combinations(f['methods'],2):
  assert not e.run('compare',left=a,right=b)['value']['criteria']['equal']
  pairs+=1
print('distinct',pairs)
for privilege in ['unknown','denied','contradictory','supplied']:
 t=['force approval privilege held']
 args=dict(id='Privileged manual approval',proved=['workflow in use','force approval enabled','manually approved status','force approval applied']+(t if privilege in ('contradictory','supplied') else []),failed=t if privilege in ('denied','contradictory') else [])
 print(privilege,e.run('eligible',**args)['value'],e.run('complete',**args)['value'])
for name in ['eligible','complete','assess']:
 req,choice=('preconditions','options') if name=='eligible' else ('criteria','anyProof')
 print(name,sum(len({w for r in doc['records'] for w in r['facts'][k]['value']}) for k in (req,choice)))
 for n in [255,256,257,1024]:
  records=[{'facts':{req:{'value':[str(i) for i in range(n-2)]},choice:{'value':['x','y']}}}]
  op=doc['rules']['operations'][name]
  op['expression']=decide(records,name=='eligible',name=='assess')
  try:Engine(doc);print(n,'loaded')
  except DataError as err:print(n,str(err)[:120])
  doc=get('knowledge/knowledge.json')
