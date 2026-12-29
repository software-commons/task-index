from oracle import *
from collections import defaultdict
from zipfile import ZipFile
import io,csv
claims=defaultdict(dict);inventory={};supported=set()
for item in c:
 x=item['claim'];assert x==read(reg(x))
 supported.add(x['id']+'@1')
 for dep in item['dependencies']:assert dep==read(reg(dep))
 if x['id'].startswith('frame-'):
  for f in json.loads(x['value']):inventory[f['sourceKey']]=f
 else:claims[x['subject']][x['predicate']]=json.loads(x['value'])
assert len(inventory)==332 and len(claims)==29
for version in ['onet30','onet31']:
 z=ZipFile('../../refine/main/'+version+'.raw')
 def records(name):
  return list(csv.reader(io.TextIOWrapper(z.open(next(i for i in z.namelist() if i.endswith('/'+name+'.csv'))),encoding='utf8')))[1:]
 tasks={(s[0],s[2]):s[3] for s in records('task_statements')}
 keys={};examples=defaultdict(list);jobs=defaultdict(set)
 for g,act,k,label,dwa,ex in records('gwas_to_iwas_to_dwas'):
  keys[dwa]=k; examples[k].append(ex)
  assert inventory[k]['label']==label and inventory[k]['activity']==act
 for soc,_,tid,desc,dwa,*_ in records('tasks_to_dwas'):
  assert tasks[soc,tid]==desc
  jobs[keys[dwa]].add((soc,tid))
 print(version,len(jobs),sum(map(len,jobs.values())))
 for k,f in inventory.items():
  people={soc for soc,_ in jobs[k]}
  assert (len(people),len(jobs[k]),sorted({s[:2] for s in people}))==(f['occupationCount'],f['taskCount'],f['groups']),k
  assert set(f['examples'])<=set(examples[k])
slots={}
def add(path,v,b):
 slots[tuple(path)]=dict(path=path,basis=sorted(b),sha256=sha(enc(v)))
for op,v in d['rules']['operations'].items():
 pred={'eligible':'responsibility','complete':'success','assess':'success'}.get(op)
 assert set(v['evidence'])=={'policy'}|{x['claim']['id']+'@1' for x in c if x['claim']['predicate']==pred}
 add(['operations',op],v,v['evidence'])
parents=defaultdict(set)
for x in rows:
 for t in x['links']:parents[t['id']].add(x['id'])
for x in rows:
 k=x['id'];f=facts(x);p=['records',k]
 assert f['parents']==sorted(parents[k])
 for a in ('aliases','label'):add(p+[a],x[a],x['evidence'])
 for a,v in x['facts'].items():add(p+['facts',a],v['value'],v['evidence'])
 for t in x['links']:add(p+['links',t['relation'],t['id']],t,t['evidence'])
 assert f['unasserted']==sorted(a for a,v in f.items() if not v and a!='unasserted')
 assert f['state']=='active'
 if f['kind']=='intent':
  j=inventory[f['sourceKey']];assert all((x if a=='label' else f)[a]==b for a,b in j.items())
  assert f['description']==' '.join([x['label'],f['sourceKey'],f['activity'],*f['examples']])
 if f['kind']=='subgoal':assert f['parents'] and not x['links'] and not f['parts']
assert m['document_sha256']==sha(enc(d)) and set(m['evidence'])==supported|{'policy'} and m['evidence']==d['evidence']
assert len(slots)==len(m['slots'])
for s in m['slots']:assert s==slots[tuple(s['path'])],s
print('slots',len(slots))
for subject,group in claims.items():
 common={a:b for g in group.values() for a,b in g['shared'].items()}
 methods=common.pop('methods')
 assert methods==[r['label'] for r in group['intent']['routes']]
 for index,label in enumerate([common['label'],*methods]):
  x=lookup(label);f=facts(x);target=common.copy()
  if index:
   route={a:b for g in group.values() for a,b in g['routes'][index-1].items()}
   target.update(route)
   target['criteria']=common['criteria']+route['criteria']
   target['options']=target.pop('anyCondition')+target.pop('anyChange')
   target['parts']=target.pop('localParts',[])
   target['decomposition']=target.pop('localDecomposition','')
   target['output']=' + '.join(target['criteria'])
  else:target['output']=common['outcome']
  for rel,a,expected in [('requires','parts',target.pop('parts')),('alternative','methods',[] if index else methods)]:
   ids=[l['id'] for l in x['links'] if l['relation']==rel]
   assert sorted(ids)==f[a] and sorted(byid[t]['label'] for t in ids)==sorted(expected)
   if rel=='alternative' and not [byid[t]['label'] for t in ids]==expected:print('unordered',label)
  for a,b in target.items():assert (x if a in ('label','aliases') else f)[a]==b,(label,a,b,f.get(a))
print(now(),'all routes')
