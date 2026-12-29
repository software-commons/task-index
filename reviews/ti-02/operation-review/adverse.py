from commons_engine import Engine,DataError,discover,digest,encode
from pathlib import Path as P
import json,copy
d=json.loads(P('../../index/knowledge/knowledge.json').read_bytes());e=Engine(d)
a={}
def reject(key,f):
 try:f()
 except (DataError,ValueError) as z:a[key]=str(z);return
 raise AssertionError(key)
reject('rank',lambda:e.run('rank'))
reject('compose',lambda:e.run('compose'))
reject('review',lambda:e.run('inspect',id='review'))
reject('invalid_cancel',lambda:e.run('assess',id='Correct the entry',proved=[],failed=[],cancelled=1))
reject('missing_negative',lambda:e.run('complete',id='Correct the entry',proved=[]))
reject('bad_pin',lambda:Engine.open('../product.zip',sha256='0'*64))
assert discover(['../product.zip'],dataset=d['dataset'],approvals={})=={}
for mutation in ['cycle','wrong_edition','withdrawn','ambiguous','retired','reordered','conflicting','unknown','refuted','insufficient','inapplicable']:
 x=copy.deepcopy(d);r=next(r for r in x['records'] if r['label']=='Correct the entry')
 if mutation=='cycle':
  r['links'].append(dict(relation='requires',id=r['id'],evidence=r['evidence']))
  reject(mutation,lambda:Engine(x))
 elif mutation=='wrong_edition':
  x['edition']='1.0.0';reject(mutation,lambda:Engine(x,sha256=digest(encode(d))))
 elif mutation=='ambiguous':
  x['records'][0]['aliases'].append('correct the entry')
  reject(mutation,lambda:Engine(x).run('inspect',id='Correct the entry'))
 else:
  if mutation=='retired':r['facts']['state']['value']='retired'
  elif mutation=='reordered':x['records'].reverse()
  else:x['evidence'][r['facts']['criteria']['evidence'][0]]['status']=mutation
  y=Engine(x).run('complete',id='Correct the entry',proved=['value corrected','error identified'],failed=[])
  assert y['value']=={'retired':'retired','reordered':'complete'}.get(mutation)
  assert y['status']==({'conflicting':'conflicting','retired':'unqualified','reordered':'unqualified'}.get(mutation,'unresolved'))
  a[mutation]=[y['value'],y['status']]
print(a)
P('adverse.json').write_bytes(encode(a))
