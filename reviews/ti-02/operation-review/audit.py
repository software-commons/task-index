import pathlib,zipfile,hashlib,json,collections,csv,io,subprocess,itertools,copy,sys
from commons_engine import Engine,DataError,package_bytes,discover
P=pathlib.Path
idx=P('../../index')
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(P(p).read_bytes())
def enc(x):return (json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
def h(x):return sha(enc(x))
D=read(idx/'knowledge/knowledge.json')
Q=read('../qualification.json')
A=read(idx/'sces/publication.json')
assert Q.items()>=A.items() and Q['source_commit']==D['source']=='4a9aad35a229a6d4a9ca5ea5a9683d482f195108'
assert Q['selection_sha256']==sha((idx/'sces/publication.json').read_bytes()) and Q['artifacts'][0]['sha256']==sha(P('../claims.json').read_bytes())
assert all(x.endswith('pass') for x in Q['gates'].values())
C={};B={}
for x in read('../claims.json'):
 a=x['claim'];k=a['id']+'@'+str(a['revision'])
 for y in [a,*x['dependencies']]:
  p=idx/f"sces/records/{y['kind']}/{y['id']}--{y['revision']}.json"
  assert read(p)==y;B[str(p.relative_to(idx))]=sha(p.read_bytes())
 C[k]=a
assert set(C)=={x['id']+'@'+str(x['revision']) for x in Q['claims']}==set(D['evidence'])-{'policy'}
for k,c in C.items(): assert D['evidence'][k]==dict(status='supported',revision=str(c['revision']),locator='sces:claim/'+c['id'])
P('premises.json').write_bytes(enc(B))
rows={r['id']:r for r in D['records']}
ops=D['rules']['operations'];F={k:{n:f['value'] for n,f in r['facts'].items()} for k,r in rows.items()}
def by(kind):return [k for k in rows if F[k]['kind']==kind]
terms={}
for k,r in rows.items():
 for s in [k,r['label'],*r['aliases']]:
  assert s.casefold() not in terms;terms[s.casefold()]=k
old=json.loads(subprocess.check_output(['git','-C',str(idx),'show','04897e085869c53657c014a8156c9fa1264fcf34:knowledge/knowledge.json']))
for r in old['records']:
 for s in [r['label'],*r['aliases']]:print(s,rows[r['id']]['label']) if terms.get(s.casefold())!=r['id'] else None
def inventory(n):
 z=zipfile.ZipFile('../main/onet'+n+'.raw')
 def load(t):
  f,=[p for p in z.namelist() if p.endswith('/'+t+'.csv')]
  return list(csv.reader(io.StringIO(z.read(f).decode('utf-8-sig'))))[1:]
 tasks={(a,t):w for a,_,t,w,*_ in load('task_statements')}
 x={};details={};pairs=collections.defaultdict(set);linked=set()
 for g,a,k,label,u,ex in load('gwas_to_iwas_to_dwas'):
  x.setdefault(k,dict(activity=a,label=label,sourceKey=k,examples=[]))
  details[u]=(k,ex)
 for occ,_,t,w,u,ex,*_ in load('tasks_to_dwas'):
  assert tasks[occ,t]==w and details[u][1]==ex
  pairs[details[u][0]].add((occ,t));linked.add(u)
 for u,(k,ex) in sorted(details.items()):
  if u in linked:x[k]['examples'].append(ex)
 for k,p in pairs.items():
  x[k].update(taskCount=len(p),occupationCount=len(set(a for a,t in p)),groups=sorted(set(a[:2] for a,t in p)))
 return x
I=inventory('31')
assert I==inventory('30')
for v in C.values():
 if v['id'].startswith('frame'):
  for x in json.loads(v['value']):assert x==I[x['sourceKey']],(x,I[x['sourceKey']])
assert set(I)=={F[k]['sourceKey'] for k in by('intent')}
print('inventory ok',len(I))



slots={}
def slot(p,v,b):slots[tuple(p)]=(h(v),sorted(b))
for k,r in rows.items():
 f=F[k];kind=f['kind'];basis=r['evidence'];root=['records',k]
 reg=read(idx/f'registry/entities/{k[:2]}/{k}.json')
 assert reg['bindings']==basis and reg['kind']==kind and reg['state']==f['state']=='active'
 G={n:{'integer':0,'string':'','strings':[]}[t] for n,t in D['schema']['fields'].items()}
 ref=dict.fromkeys(G,basis)
 G.update(kind=kind,state='active',scope=' / '.join(sorted(set(C[b]['scope']['edition'] for b in basis))),parents=sorted(a for a in rows if any(t['id']==k for t in rows[a]['links'])))
 label=reg['part'];aliases=[];links=[]
 if kind=='intent':
  item=I[label];assert item in json.loads(C[basis[0]]['value'])
  G.update(item);label=G.pop('label');G['description']=' '.join([label,item['sourceKey'],item['activity'],*item['examples']])
 elif kind=='subgoal':
  assert G['parents'] and set(basis)==set().union(*(rows[a]['evidence'] for a in G['parents']))
  for b in basis:
   if C[b]['predicate']=='method':assert label in json.loads(C[b]['value'])['shared']['parts']
 else:
  assert len(set(h(C[b]['scope']) for b in basis))==1
  refs={C[b]['predicate']:b for b in basis};assert len(refs)==6
  v={p:json.loads(C[b]['value']) for p,b in refs.items()}
  names=v['method']['shared']['methods']
  assert [q['label'] for q in v['intent']['routes']]==names
  j=names.index(label) if kind=='method' else None
  for p,a in v.items():
   assert len(a['routes'])==len(names)
   x=a['shared'].copy()
   if j is not None:
    route=a['routes'][j];x.update(route)
    if p=='success':x['criteria']=a['shared']['criteria']+route['criteria']
    if p=='responsibility':
     aa=x.pop('anyChange');bb=x.pop('anyCondition');assert not (aa and bb);x['options']=aa+bb
   if p=='intent':label=x.pop('label');aliases=x.pop('aliases')
   if p=='method':
    for n,rel in [('parts','requires'),('methods','alternative')]:
     targets=[terms[s.casefold()] for s in x[n]] if j is None else []
     assert sorted(reg[rel])==sorted(targets)
     x[n]=sorted(targets)
     links.extend(dict(id=t,evidence=[refs[p]],relation=rel) for t in reg[rel])
   G.update(x);ref.update(dict.fromkeys(x,[refs[p]]))
  G['output']=G['outcome'] if j is None else ' + '.join(G['criteria'])
  ref['output']=[refs['intent' if j is None else 'success']]
 G['unasserted']=sorted(n for n,v in G.items() if n!='unasserted' and not v)
 assert (label,aliases,links)==(r['label'],r['aliases'],r['links'])
 assert G==f,(k,[(n,G[n],f.get(n)) for n in G if G[n]!=f.get(n)])
 for n in ('aliases','label'):slot(root+[n],r[n],basis)
 for n,v in G.items():
  assert r['facts'][n]['evidence']==ref[n]
  slot(root+['facts',n],v,ref[n])
 for t in links:slot(root+['links',t['relation'],t['id']],t,t['evidence'])
for n,op in ops.items():
 b=['policy']+[k for k,c in C.items() if c['predicate']==dict(eligible='responsibility',complete='success',assess='success').get(n)]
 assert sorted(op['evidence'])==sorted(b)
 slot(['operations',n],op,b)
M=read(idx/'knowledge/mapping.json')
assert len(M['slots'])==len(slots) and M['document_sha256']==h(D) and M['evidence']==D['evidence']
for x in M['slots']:assert slots.pop(tuple(x['path']))==(x['sha256'],x['basis'])
assert not slots and package_bytes(D)==P('../product.zip').read_bytes()
print('slots ok',len(M['slots']))
E=Engine.open('../product.zip',sha256=h(D))
assert E.identity['approval'] is None and E.identity['source']==D['source'] and E.identity['engine']=='1.1.1'
counter=collections.Counter();log=open('probes.jsonl','wb')
def oracle(n,a):
 if n=='find':
  hits={k for term,k in terms.items() if a['query'].casefold() in term}
  return sorted(hits,key=lambda k:(rows[k]['label'].casefold(),k))
 if n in ['discover','select']:
  matched=sorted(k for k,f in F.items() if ((f['kind']=='intent' and a['query'].lower() in f['description'].lower()) if n=='discover' else (f['kind']=='task' and (a['object'],a['result'])==(f['object'],f['outcome']))))
  return dict(matched=matched,excluded=sorted(set(rows)-set(matched)),unresolved=[])
 if n=='compare':
  x,y=[F[terms[a[q].casefold()]] for q in ['left','right']]
  return {t:dict(left=v,right=y[t],equal=v==y[t]) for t,v in x.items()}
 k=terms[a['id'].casefold()];r=rows[k];f=F[k]
 if n=='inspect':return r
 if n=='components':
  assert all(not F[t]['parts'] for t in f['parts'])
  return f['parts']
 if n=='alternatives':return [dict(link=t,label=rows[t['id']]['label'],resolved=True) for t in r['links'] if t['relation']=='alternative']
 el=n=='eligible'
 if f['kind']!='method' and (el or f['kind']!='task'):return 'inapplicable'
 must,one=[set(f[x]) for x in (['preconditions','options'] if el else ['criteria','anyProof'])]
 yes,no=set(a['proved']),set(a['failed'])
 if (must|one)&yes&no:return 'conflicting'
 if a.get('cancelled'):return 'cancelled'
 if must&no or (one and one<=no):return 'ineligible' if el else 'failed'
 if must<=yes and (not one or one&yes):return 'eligible' if el else 'complete'
 if n=='assess' and yes&(must|one):return 'partial'
 return 'unknown'
opdig={n:h(v) for n,v in ops.items()}
def probe(n,a,case=None):
 v=oracle(n,a)
 if case:
  ex=case['expect'];assert ex['status']=='unqualified'
  assert (h(v)==ex['sha256'] if 'sha256' in ex else v==ex['value']),(n,a,ex,v)
 r=E.run(n,**a)
 assert r['value']==v and r['status']=='unqualified' and not r['unknown'],(n,a,v,r['value'])
 assert r['input_sha256']==h(a) and r['operation_sha256']==opdig[n] and r['identity']==E.identity and r['explanation']==ops[n]['explanation']
 used=set(ops[n]['evidence'])
 ids=rows if n in ['discover','select'] else v if n=='find' else [terms[a[q].casefold()] for q in (['left','right'] if n=='compare' else ['id'])]
 if n=='alternatives':ids+= [t['link']['id'] for t in v]
 if n=='components':ids+=v
 for k in ids:used.update(rows[k]['evidence'])
 assert r['trace']==[dict(identity=E.identity,evidence={k:D['evidence'][k] for k in used})]
 counter[n]+=1
 log.write(enc(dict(operation=n,inputs=a,expected=h(v),result=h(r),fixture=bool(case))))
cases=read(idx/'knowledge/cases.json')
for c in cases:probe(c['operation'],c['inputs'],c)
print('fixtures',counter,flush=True)
for k,f in F.items():
 for n in ['inspect','alternatives','components']:probe(n,dict(id=k))
 probe('inspect',dict(id=rows[k]['label'].swapcase()))
 for s in rows[k]['aliases']:probe('inspect',dict(id=s.upper()))
 if f['kind']=='task':
  for obj in [f['object'],'']:probe('select',dict(object=obj,result=f['outcome']))
  for x,y in itertools.combinations(f['methods'],2):
   assert any(F[x][u]!=F[y][u] for u in ['criteria','preconditions','options','inputs'])
   probe('compare',dict(left=x,right=y))
 if f['kind']=='intent':continue
 for n in ['eligible','complete','assess']:
  req,opts=[f[t] for t in (['preconditions','options'] if n=='eligible' else ['criteria','anyProof'])]
  full=req+opts[:1]
  def tryit(y,z=[],cancel=False):
   a=dict(id=k,proved=y,failed=z)
   if n=='assess':a['cancelled']=cancel
   probe(n,a)
  tryit([]);tryit(full);tryit(full[::-1]+['unrelated'],['unrelated'])
  for s in set(req+opts):
   less=[w for w in full if w!=s]
   tryit(less);tryit(less,[s]);tryit(full+[s],[s],True)
  if n=='assess':tryit([],full,True)
  for s in opts:tryit(req+[s],[w for w in opts if w!=s and w not in req])
  if opts:tryit(req,opts)
  for par in f['parents']:
   for sibling in F[par]['methods']:
    if sibling!=k:tryit(F[sibling]['criteria']+F[sibling]['preconditions'])
for s in ['','correct value','review','DAtA','4.A.1','at fi','unknown---','ß','*']:
 for n in ['discover','find']:probe(n,dict(query=s))
log.close();print(counter,flush=True)
P('counts.json').write_bytes(enc(dict(probes=dict(counter),fixtures=dict(collections.Counter(c['operation'] for c in cases)))))
