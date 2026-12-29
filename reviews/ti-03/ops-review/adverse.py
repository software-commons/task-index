from oracle import *
from commons_engine import Engine,DataError,package_bytes
from copy import deepcopy
sys.path.append(str(R/'examples'))
from client import attempt
assert package_bytes(d)==Path('../product.zip').read_bytes()
e=Engine.open('../product.zip')
for old in ('../../product.zip','../../refine/product.zip'):
 from zipfile import ZipFile
 doc=json.loads(ZipFile(old).read('knowledge.json'))
 prior=Engine.open(old);n=0
 for row in doc['records']:
  for name in [row['id'],row['label'],*row['aliases']]:
   if sum(name.casefold() in [s.casefold() for s in [r['label'],*r['aliases']]] for r in doc['records'])>1:
    try:prior.run('inspect',id=name)
    except DataError:print('historical ambiguity',name);continue
    raise AssertionError
   assert prior.run('inspect',id=name)['value']==row
   if doc['edition']=='1.0.1':assert lookup(name)['id']==row['id']
   n+=1
 print(old,doc['edition'],n,sha(Path(old).read_bytes()))
a=lookup('Privileged manual approval');g=facts(a)
def event(en,x,p,n,c=False):
 return attempt(en,x['id'],'audit',proved=p,failed=n,cancelled=c)
with open('events.jsonl','wb') as log:
 for x in rows:
  f=facts(x)
  if f['kind']!='method':continue
  req=f['preconditions']+f['criteria'];alt=f['options']+f['anyProof'];full=list(dict.fromkeys(req+alt))
  for p,n,cancel in [([],[],False),(full,[],False),(full[::-1],[],True),(full,full,True),([],full,False)]+[(list(filter(lambda u:u!=t,full)),n,False) for t in full for n in [[],[t]]]+[(full,[t],False) for t in full]:
   y=event(e,x,p,n,cancel)
   for op in ['complete','eligible','assess']:assert y[op]==rule(op,f,p,n,cancel)
   assert y['eligibleCompleted']==(y['eligible']=='eligible' and y['assess']==y['complete']=='complete')
   assert set(y['statuses'].values())=={'unqualified'} and y['evidence']==x['evidence'] and y['cancelled']==cancel and y['observations']==dict(proved=p,failed=n)
   for name,aa,bb in [('eligibility_requirements','preconditions','options'),('outcome_requirements','criteria','anyProof')]:
    gap=y[name]
    assert gap['required']==sorted(f[aa])
    assert gap['conflicting']==sorted(t for t in set(f[aa]+f[bb]) if t in p and t in n)
    for obj,field in [(gap,aa),(gap['one_of'],bb)]:
     assert obj['missing']==sorted(t for t in f[field] if t not in p+n)
     assert obj['failed']==sorted(t for t in f[field] if t in n)
    assert gap['one_of']['satisfied']==sorted(t for t in f[bb] if t in p and t not in n)
   log.write(enc([x['label'],p,n,cancel,y['eligible'],y['complete'],y['assess'],y['eligibleCompleted'],sha(enc(y))]))
for label in ['Correct the entry','Report to supervisor']:
 x=lookup(label);y=event(e,x,['error identified','error reported to supervisor'],[])
 assert (y['complete']=='complete')==(label=='Report to supervisor')
x=lookup('Assisted receipt suggestion and confirmation')
assert event(e,x,['suggestion returned'],[])['assess']=='partial'
for field in ['criteria','preconditions']:
 doc=deepcopy(d);doc['evidence'][a['facts'][field]['evidence'][0]]['status']='withdrawn'
 y=event(Engine(doc),a,g['criteria']+g['preconditions'],[])
 print(field,y['statuses'],y['eligibleCompleted']);assert not y['eligibleCompleted']
def reject(f):
 try:f()
 except (ValueError,DataError) as ex:print(type(ex).__name__,str(ex)[:90]);return
 raise AssertionError
reject(lambda:attempt(e,a['label'],'audit',proved=[],failed=[],cancelled=False))
reject(lambda:attempt(e,a['id'],' ',proved=[],failed=[],cancelled=False))
reject(lambda:event(e,lookup('Correct the entry'),[],[],1))
reject(lambda:e.run('inspect',id='bad-id'))
reject(lambda:Engine(dict(d,contract='software-commons/2.0')))
doc=deepcopy(d);doc['records'][0]['aliases'].append(a['label'])
reject(lambda:Engine(doc).run('inspect',id=a['label']))
doc=deepcopy(d);doc['records'][0]['links'].append(dict(id=rows[0]['id'],relation='requires',evidence=['policy']))
reject(lambda:Engine(doc).run('components',id=rows[0]['id']))
print(now(),sum(1 for _ in open('events.jsonl')))
