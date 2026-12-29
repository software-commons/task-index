from pathlib import Path as P
import json,hashlib,collections,csv,zipfile,io,itertools,re,datetime,os
r=P('refine');i=P('index');t=i/'research/ti02';reg=i/'sces/records'
def j(p):return json.loads(p.read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def h(p):return sha(p.read_bytes())
def lines(p):return list(map(json.loads,p.read_bytes().splitlines()))
q=j(r/'qualification.json');c=j(r/'claims.json');k=j(i/'knowledge/knowledge.json');a=j(i/'knowledge/mapping.json')
assert h(r/'claims.json')==q['artifacts'][0]['sha256']
assert h(i/'knowledge/knowledge.json')==a['document_sha256']=='b9e65b90efa956be0a36b808b4ab4226876d5283e466e00fd92003b0bb763916'
def file(x):return reg/x['kind']/(x['id']+'--'+str(x['revision'])+'.json')
raw={}
for p in r.glob('*/*.raw'):
 m=j(p.with_suffix('.json'))['event'];assert m['sha256']==h(p)
 raw[m['capture']]=(m,p)
checks=set()
for v in q['verifications']:
 f=file(v['record']);assert h(f)==v['record_sha256'];b=j(f); assert b['claim_sha256']==h(file(b['claim']))
 tr=i/b['run']['trace']['path'];assert h(tr)==b['run']['trace']['sha256']
 for e in b['acquisitions']:
  m,p=raw[e['capture']];assert m in lines(tr) and m['execution']==v['execution'] and all(e[l]==m[l] for l in ('sha256','source','retrieved_at','locator'));checks.add(str(p))
print('captures',len(checks),len(raw))
frames={};paths={}
for x in c:
 d=x['claim']; assert j(file(d))==d
 if d['id'].startswith('frame'):frames.update({y['sourceKey']:y for y in json.loads(d['value'])})
 else:paths.setdefault(d['id'].split('-')[1],{})[d['predicate']]=json.loads(d['value'])
def census(which):
 z=zipfile.ZipFile(r/f'main/onet{which}.raw')
 def table(name):return list(csv.reader(io.StringIO(z.read(next(x for x in z.namelist() if x.endswith('/'+name+'.csv'))).decode('utf-8-sig'))))[1:]
 tasks=table('task_statements');links=table('tasks_to_dwas');details=table('gwas_to_iwas_to_dwas')
 ts={(x[0],x[2]):x[3] for x in tasks};ds={x[4]:x for x in details};ls={(x[0],x[2],x[4]) for x in links}
 assert len(ts)==len(tasks)==18838 and len(ds)==len(details)==2087 and len(ls)==len(links)==24087
 assert {(o,n) for o,n,d in ls}==set(ts)
 assert all(ts[x[0],x[2]]==x[3] and ds[x[4]][5]==x[5] for x in links)
 groups=sorted({x[0][:2] for x in tasks}); assert len(groups)==22 and len({x[0] for x in tasks})==923
 seen=set();stats=[]
 for g in groups:
  part=[x for x in ls if x[0].startswith(g)];delta={d for _,_,d in part}-seen
  def inc(idx):return len({ds[d][idx] for d in delta}-{ds[d][idx] for d in seen})
  stats.append(dict(major=g,links=len(part),statements=sum(o.startswith(g) for o,n in ts),newGeneral=inc(0),newIntermediate=inc(2),newDetails=len(delta)))
  seen|=delta
 assert stats==j(t/'census.json')['byGroup'] and sorted(set(ds)-seen)==j(t/'census.json')['unlinked']
 assert set(frames)=={v[2] for v in ds.values()}
 for key,y in frames.items():
  det={d for d in seen if ds[d][2]==key};pairs={(o,n) for o,n,d in ls if d in det}
  assert len(pairs)==y['taskCount'] and len({o for o,n in pairs})==y['occupationCount'] and sorted({o[:2] for o,n in pairs})==y['groups']
  assert sorted(y['examples'])==sorted(ds[d][5] for d in det) and all(ds[d][1]==y['activity'] and ds[d][3]==y['label'] for d in det)
 return ts,ls
u,l=census(31);v,m=census(30);assert l==m and sorted('/'.join(k) for k in u if u[k]!=v[k])==j(t/'census.json')['changedText']
print('frame pass')
for d in ('transfer','holdouts'):
 for e in lines(t/d/'receipts.jsonl'):assert raw[e['capture']][0]==e
 for x in lines(t/d/'scores.jsonl'):
  b=(r/(d+'-private')/(x['source']+'.raw')).read_bytes()
  if d=='transfer':
   s,w=x['byteInterval'];assert sha(b[s:w])==x['sha256']
  else:
   assert sha(b)==x['sha256'] and all(sha(b[y['start']:y['end']])==y['sha256'] for y in x['ranges'])
   assert (x['analog'] or '').removeprefix('path-') in paths or x['score']=='unsupported'

sets=[set(),set(),set()];batches=[];form=collections.Counter();pairs=0
for batch in ('authorize build correct enter reconcile resubmit start test verify','audit bank comment contact draft filter grant invite post response sort submit','archive copy diff dispatch receive recover renew restore'):
 before=list(map(len,sets));n=0
 for key in batch.split():
  row=paths[key];sets[0].add(row['intent']['shared']['domain']);sets[2].update(row['success']['shared']['patterns'])
  routes=row['method']['routes'];n+=len(routes)
  for route in routes:form[route['form']]+=1;sets[1].add(route['form'])
  for x,y in itertools.combinations(range(len(routes)),2):
   pairs+=1;assert row['success']['routes'][x]!=row['success']['routes'][y]
 batches.append([len(batch.split()),n,*[len(x)-y for x,y in zip(sets,before)]])
print(batches,form,pairs)
base=j(t/'holdouts/baseline.json')
print([k+'-'+d for k,v in base['claims'].items() for d,dig in v.items() if h(reg/'claim'/f'path-{k}-{d}--1.json')!=dig])
for p in [r/'census-review/verdict.json',r/'revisit-review/final.json',r/'office-review/verdict.json',r/'services-final/verdict.json']:
 bb=j(p);print(p,len(bb['claims']),str(bb['claims'])[:130])
print(j(t/'baseline.json')['probes_sha256'],len(j(t/'baseline.json')['probes']))
print('flow',[(n,paths[n]['exception']) for n in ['renew','submit']])

reports=[r/'census-review/verdict.json',r/'revisit-review/final.json',r/'office-review/verdict.json',r/'services-final/verdict.json']
for p in reports:
 bb=j(p)
 for x in bb['claims']:
  assert x['conclusion']=='supported' and h(reg/'claim'/(x['id']+'--1.json'))==x['claim_sha256']
  vv=j(reg/'verification'/('review-'+x['id']+'--1.json'))
  assert vv['run']['execution']==bb['execution']
for fname,hh in j(t/'transfer/inputs.json')['claims'].items():assert h(reg/'claim'/fname)==hh
old=j(t/'baseline.json');assert len(old['probes'])==3454 and collections.Counter(z['op'] for z in old['probes'])==old['counts']
print('inspect',len({x['id'] for x in old['probes'] if x['op']=='inspect' and x.get('status')=='unresolved' and 'id' in x}))
for x in lines(t/'holdouts/scores.jsonl'):
 assert x['domain'] in sets[0] and x['form'] in sets[1] and set(x['proof'])<=sets[2]
print("PASS")

assert q['selection_sha256']==h(i/'sces/publication.json') and q['source_commit']==k['source']=='4a9aad35a229a6d4a9ca5ea5a9683d482f195108'
assert len(q['verifications'])==430
for p in reports:
 for z in j(p)['claims']:
  v=j(reg/'verification'/('review-'+z['id']+'--1.json'))
  assert v['reasoning']==z['reasoning']
pin=[i/'sces/publication.json',r/'qualification.json',r/'claims.json',i/'knowledge/knowledge.json',i/'knowledge/mapping.json',i/'NOTICE',i/'AGENTS.md',i/'sces/adoption.json',P('policy/docs/standards/EVIDENCE_STANDARD.md'),P('policy/docs/protocols/CODEX_RESEARCH_PROTOCOL.md'),P('standard/docs/standards/SCIRS_2_0.md'),*reports,*[x for x in t.rglob('*') if x.is_file()],r/'science-check.py']
print('pins',len(pin))

s=dict(thread=os.environ['CODEX_THREAD_ID'],execution=os.environ['CODEX_THREAD_ID'],role='/root/scope_decision',model='GPT-6',harness='Codex desktop Windows isolated scientific review',started='2026-12-29T06:54:13Z',expires='2027-03-28T00:00:00Z',source=q['source_commit'],source_commit=k['source'],release='ti-02',decision='accepted',publication=False,scope=q['scope'],policy_commit='ab26f278422772f2d9e5d4dd016407d14372a710',standard_commit='2db0a594e7dbc50c62659c9e306e9c2e3c48a0da',policy_sha256=q['policy_sha256'],sha256={f.as_posix():h(f) for f in pin},procedures=[
'Offline inspection of adopted policies, workflow pins, plans, reports, adverse cases, source archives, retained private acquisition events and verdicts. Recompute using science-check.py from work with Python 3.13. Script also writes the decision and must be replayed in a scratch copy.',
'Match both execution records to claim bytes and private raw response digests via capture ID, locator, time, execution, trace and exact source revision. Compare all independent verdict hashes and rationales to selected records.',
'Join raw CSV files independently by occupation and task then DWA key. Check text, key uniqueness, link coverage, groups in order, all examples and nonadditive distinct task and occupation counts. Recount cumulative novelty from grouped claims. Compare siblings excluding names and IDs.',
'Verify external receipts, raw score intervals and all frozen input deltas. Re-evaluate each scored duty and procedure against final endpoints. Withhold transfer unless role, edition, action, unit and proof all fit. Test apparent material novelty against attempt-scoped required observations and disjunctions.'
],findings=[
'All 215 selections bind the recorded earlier reviews across 41, 54, 72 and 48 claims. All 430 verification hashes and acquisition links reconcile across 42 selected private response files. Same model, distinct execution threads. Publisher repeats and edition comparisons provide no independent corroboration.',
'Both archived editions reproduce the census, all 22 marginal rows, 923 occupations, 18838 tasks, 24087 unique links, 2085 linked details of 2087, 332 intermediate and 41 general classes. Same keys and links, two changed statements, no changed projection. Frame exhaustion applies to the selected files only.',
'Baseline log recount gives 3454 probes and 36 unresolved raw IDs. Nine indistinguishable pairs concern the old profiles. All 37 final sibling pairs differ on route proof. These distinguish mechanisms even when the shared result is identical. Caller attestation is necessary. Invoking a driver cannot establish build success and a scheduled assignment must actually post.',
'The corrected renewal form and borrower responsibility are the only two changed holdout claim hashes out of 174. In-person availability establishes neither staff accountability nor an override. Five overdue, $100 or fourteen days blocks remote use under this FAQ. A new date must be confirmed. A privilege cannot establish approval, a late warning cannot decide permission, and attempted metadata preservation cannot certify full fidelity.',
'The three ordered batches reproduce all marginal counts. Each design class and form occurs. The two five-case challenge populations meet the declared stopping test at the stated resolution. Origin independence, one assessor. Exclude Mozilla and incomplete GNU. None of the ten analogies uses renewal. No new operator needed. A stricter chart analogy could move one partial to unsupported without changing that conclusion.',
'NOTICE identifies USDOL/ETA, database editions, CC BY 4.0, modifications and nonendorsement. Archive downloads fit the inspected license scope. Preserve third-party exclusions and controlled inspection for all other source pages. Do not distribute private captures.'
],batch_counts=batches,forms=dict(form),holdouts={
'B':'Four partial, excluded. File existence, delimiter, locale and chunk boundaries are explicit checks.',
'C':'Unsupported schema creation and commit, partial insert, update and selection. Existing table, update count and idle commit warning are insufficient. Require the defined relation, inserted identity, all changed rows, complete possibly empty result or actual transaction completion respectively.',
'D':'Partial range filter, sort and chart linkage. Unsupported subtotal and freeze. Hidden values can contribute to totals. Require the correct range, actual ordering, linked chart, observed totals and visible header on scroll respectively. No time prediction.'
},canada_final={
'method':'In original order, two duties per group. No exact proof. P indicates a conditional subcheck, U no sufficiently specific reusable check. Original intent 12/7/1 remains unchanged. Inventory labels do not grant method applicability.',
'00012':'UU mission and representation exceed authorization or guest contact.',
'14111':'PU recorded entry can test registration, not receipt. Copying cannot prove stewardship.',
'21232':'PU selected test success can support a testing component. Drafting assignments does not document software.',
'33103':'UU comparison misses completeness. Stock recorded does not establish shelf placement or pricing.',
'41220':'UU assignment draft misses teaching material alignment. Reviewing responses is not supervision.',
'52120':'UU opening contact misses consultation. Restoring files misses artistic adaptation.',
'64100':'UU opening contact misses needs assessment. No lighting setup proof.',
'75101':'UP no physical handling proof. Validated matching delivery quantity can check part of warehouse order fulfillment if that system is used. This additional analogy was outside TI-01.',
'85101':'UU no cultivation or completed reporting proof.',
'95109':'UU internal transfer validation alone cannot prove physical movement. Residual labor remains unspecified.'
},limitations=[
'Acceptance covers scientific adequacy for documented scoped profiles and discovery only. No publication, legal determination, release integrity approval, engine certification or independent reconstruction of every prior harness invocation. The policy trees are exported copies without Git ancestry.',
'External coding stays exploratory. Partial credit depends on unit and threshold. Counting only explicit named routes removes all Canadian proof matches. No population inference, general workflow saturation, current library policy or operational effectiveness.',
'41 human routes, single service and planning examples, clustered English manuals and missing physical, strategic, interpersonal and longitudinal endpoints limit generalization. Reopen on changed source, rights, applicability, new distinctions, mappings, policy or artifact bytes. Any changed candidate needs a fresh decision.'
])
s['completed']=datetime.datetime.now(datetime.timezone.utc).isoformat()
(r/'science-decision.json').write_text(json.dumps(s,indent=2)+'\n',encoding='utf8')
print(s['completed'],h(r/'science-decision.json'))

