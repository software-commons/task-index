from base import *
from collections import Counter
byid={x['id']:x for x in rows}
def lookup(t):
 if t in byid:return byid[t]
 item,=[x for x in rows if t.casefold() in [s.casefold() for s in [x['label'],*x['aliases']]]]
 return item
def facts(x):return {k:v['value'] for k,v in x['facts'].items()}
def rule(op,f,p,n,cancel=False):
 eligibility=op=='eligible'
 if f['state']!='active':return 'retired'
 if f['kind']!='method' and (eligibility or f['kind']!='task'):return 'inapplicable'
 a,b=('preconditions','options') if eligibility else ('criteria','anyProof')
 mandatory,choice=set(f[a]),set(f[b])
 p,n=set(p),set(n)
 if (mandatory|choice)&p&n:return 'conflicting'
 if cancel and op=='assess':return 'cancelled'
 if mandatory&n or choice and choice<=n:return 'ineligible' if eligibility else 'failed'
 if mandatory<=p and (not choice or p&choice):return 'eligible' if eligibility else 'complete'
 if op=='assess' and (mandatory|choice)&p:return 'partial'
 return 'unknown'
def expect(op,i):
 if op=='find':
  return [x['id'] for x in sorted(rows,key=lambda x:(x['label'].casefold(),x['id'])) if any(i['query'].casefold() in v.casefold() for v in [x['label'],x['id'],*x['aliases']])]
 if op in ('select','discover'):
  a=dict(matched=[],unresolved=[],excluded=[])
  for k in sorted(byid):
   f=facts(byid[k])
   ok=(f['kind']=='intent' and i['query'].lower() in f['description'].lower()) if op=='discover' else (f['kind']=='task' and i['object']==f['object'] and i['result']==f['outcome'])
   a['matched' if ok and f['state']=='active' else 'excluded'].append(k)
  return a
 if op=='compare':
  l,r=[facts(lookup(i[t])) for t in ('left','right')]
  return {k:dict(left=l[k],right=r[k],equal=l[k]==r[k]) for k in l}
 x=lookup(i['id']);f=facts(x)
 if op=='inspect':return x
 if op=='components':return sorted(f['parts']) # verified all children terminal
 if op=='alternatives':return [dict(label=byid[t]['label'],resolved=True,link=dict(relation='alternative',id=t,evidence=x['facts']['methods']['evidence'])) for t in [link['id'] for link in x['links'] if link['relation']=='alternative']]
 return rule(op,f,i['proved'],i['failed'],i.get('cancelled',False))
def probes():
 for j,x in enumerate(rows):
  k=x['id'];f=facts(x)
  for name in [k,x['label'].upper(),*x['aliases']]:
   yield 'inspect',dict(id=name)
  for name in x['aliases']:yield 'find',dict(query=name.swapcase())
  yield 'compare',dict(left=k,right=rows[j-1]['id'])
  yield 'components',dict(id=k)
  yield 'alternatives',dict(id=k)
  if f['kind']=='intent':yield 'discover',dict(query=f['sourceKey'])
  if f['kind']=='task':
   for obj in (f['object'],f['object']+' '):yield 'select',dict(object=obj,result=f['outcome'])
  for op in ('eligible','complete','assess'):
   a,b=('preconditions','options') if op=='eligible' else ('criteria','anyProof')
   req,alt=f[a],f[b];full=list(dict.fromkeys(req+alt))
   cases=[([],[],False)]
   if full:
    cases+=[(full,[],False),(full[::-1],[],True),([],full,True),([],full,False),(full,full,True),(['bogus'],['bogus'],False)]
    for t in full:
     rest=[s for s in full if s!=t]
     cases.extend([(rest,[],False),(rest,[t],False),(full,[t],True)])
    for t in alt:cases.append((req+[t],[s for s in alt if s!=t and s not in req],False))
   for p,n,b in cases:
    i=dict(id=k,proved=p,failed=n)
    if op=='assess':i.update(cancelled=b)
    yield op,i
if __name__=='__main__':
 with open('oracle.jsonl','wb') as out:
  for test in read(R/'knowledge/cases.json'):
   op,i=test['operation'],test['inputs']
   out.write(enc([op,i,sha(enc(expect(op,i))),test['expect']]))
  for op,i in probes():out.write(enc([op,i,sha(enc(expect(op,i))),None]))
 print(now(),sha(Path('oracle.jsonl').read_bytes()))
