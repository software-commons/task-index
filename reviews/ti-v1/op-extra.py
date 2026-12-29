import runpy,sys
from copy import deepcopy
globals().update(runpy.run_path('op-independent.py'))
sys.path[:0]=['engine','deps','op-review']
from commons_engine import Engine
before=Engine(d)
for k,r in rows.items():
 if fact(r,'kind')!='task':continue
 x=dict(id=k,proved=fact(r,'criteria'),failed=[])
 mutated=deepcopy(d)
 next(t for t in mutated['records'] if t['id']==k)['facts']['state']['value']='retired'
 retired=Engine(mutated)
 assert retired.run('complete',**x)['value']==None
 assert retired.run('assess',cancelled=True,**x)['value']=='retired'
 ref=next(v for v in r['evidence'] if '-success@' in v)
 mutated=deepcopy(d)
 mutated['evidence'][ref]['status']='conflicting'
 disputed=Engine(mutated)
 for o,a in [('inspect',dict(id=k)),('compare',dict(left=k,right=k)),('find',dict(query=r['label'])),('components',dict(id=k)),('alternatives',dict(id=k)),('complete',x),('assess',dict(cancelled=False,**x))]:
  assert disputed.run(o,**a)['status']=='conflicting',o
 print(k,'retirement and conflict passed')
print(now())
