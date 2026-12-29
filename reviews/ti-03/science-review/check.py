from pathlib import Path as P
import hashlib,json,datetime,os,subprocess,zipfile,uuid,sys
now=lambda:datetime.datetime.now(datetime.UTC).strftime('%Y-%m-%dT%H:%M:%SZ')
root=P(__file__).resolve().parent
f=root.parent
r=P('D:/Projects/software-commons/task-index')
reg=r/'sces/records'
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rec=lambda a: reg/a['kind']/(a['id']+'--'+str(a['revision'])+'.json')
c=read(f/'claims.json')
q=read(f/'qualification.json')
k=read(r/'knowledge/knowledge.json')
prev=read(r/'sces/releases/ti-02/claims.json')
old=read(r/'sces/releases/ti-02/qualification.json')
source='51ded83f525de1e83fc8d4b61541fa9d27d2ca25'
assert q['source_commit']==k['source']==source
assert sha(f/'claims.json')==q['artifacts'][0]['sha256']
assert read(r/'sces/publication.json')['claims']==q['claims']
assert [dict(id=x['claim']['id'],kind='claim',revision=1) for x in c]==q['claims']
assert zipfile.ZipFile(f/'product.zip').read('knowledge.json')==(r/'knowledge/knowledge.json').read_bytes()
same=[x for x in c if x in prev]
new=[x for x in c if x not in prev]
assert len(same)==195 and len(new)==20
assert {x['claim']['id'] for x in prev if x not in c}=={'path-'+x['claim']['id'][10:]+'-method' for x in new}
sources={d['basis']['id']:rec(d['basis']) for x in c for d in x['dependencies']}
events={}
for name,s in sorted(sources.items()):
 a=read(s)
 assert a['revalidation']['due']>q['evaluated_at']
 p=next(f.parent/'refine'/folder/(name+'.raw') for folder in ['office','services','revisit','main'] if (f.parent/'refine'/folder/(name+'.raw')).exists())
 ev=read(p.with_suffix('.json'))['event']
 assert ev['sha256']==sha(p) and ev['locator']==a['locator'] and ev['source']['id']==name
 events[name]=dict(ev,execution=os.environ['CODEX_THREAD_ID'],retrieved_at=now(),capture='local-reopen/'+str(uuid.uuid4()))
if '--capture' in sys.argv:
 with (root/'reopen.jsonl').open('x') as out:
  for e in events.values(): print(json.dumps(e),file=out)
print(len(events),'reopened')
index={x['claim']['id']:x for x in c}
count=0
for v in q['verifications']:
 p=rec(v['record'])
 a=read(p)
 assert sha(p)==v['record_sha256'] and a['run']['execution']==v['execution'] and a['conclusion']=='supported'
 item=index[a['claim']['id']]
 if item in same:assert v in old['verifications']
 assert item['claim']==read(rec(a['claim'])) and a['claim_sha256']==sha(rec(a['claim']))
 assert item['claim']['revalidation']['due']>q['evaluated_at']
 t=a['run']['trace']
 assert sha(r/t['path'])==t['sha256']
 lines=[json.loads(x) for x in (r/t['path']).read_bytes().splitlines()]
 for d in item['dependencies']:
  assert d==read(rec(d))
  ac=next(l for l in a['acquisitions'] if l['dependency']['id']==d['id'])
  assert ac['source']==d['basis']
  assert dict({k:w for k,w in ac.items() if k!='dependency'},execution=v['execution'],event='direct-inspection') in lines
  assert ac['locator']==read(rec(d['basis']))['locator']
  if item in new:assert ac['sha256']==events[d['basis']['id']]['sha256']
  assert all(z=='pass' for z in next(l for l in a['assessments'] if l['dependency']['id']==d['id'])['checks'].values())
  count+=1
print(len(q['verifications']),count,'bindings')

from collections import Counter
m=read(r/'knowledge/mapping.json')
assert m['document_sha256']==sha(r/'knowledge/knowledge.json') and m['evidence']==k['evidence']
assert set(k['evidence'])-{'policy'}=={i+'@1' for i in index}
assert not subprocess.check_output(['git','-C',str(r),'diff','--name-only','--diff-filter=MD','8edb6de6d9c8bc3f2a021f5497431ecbac64eca9',source,'--','sces'])
for i in index:
 d=read(reg/'disposition'/('status-'+i+'--1.json'))
 assert d['target']['id']==i and d['evidence']=='supported' and d['verification']=='independently-reviewed'
 pair=[read(rec(d[z])) for z in ['research','review']]
 assert pair[0]['run']['execution']!=pair[1]['run']['execution']
 assert pair[0]['run']['completed']<=pair[1]['run']['started']
 assert all(any(z['record']==d[t] for z in q['verifications']) for t in ['research','review'])
rows={x['id']:x for x in k['records']}
val=lambda x,y:x['facts'][y]['value']
expected={'atomic':'audit response contact restore archive diff','method-specific':'submit recover copy','incomplete':'renew','shared':'sort filter grant invite post draft comment bank receive dispatch'}
local={'sort':'da','filter':'dd','grant':'ddd','audit':'a','invite':'a','response':'a','contact':'aa','post':'ad','draft':'a','submit':'ada','comment':'ddd','bank':'dd','renew':'dii','receive':'ad','dispatch':'ad','restore':'aa','recover':'ad','archive':'aa','diff':'aaa','copy':'add'}
checks={}
for item in new:
 claim=item['claim']
 i=claim['id']
 name=i[10:]
 evidence=i+'@1'
 v=json.loads(claim['value'])
 oldv=json.loads(next(x['claim']['value'] for x in prev if x['claim']['id']=='path-'+name+'-method'))
 assert v['shared']['methods']==oldv['shared']['methods']
 assert [a['form'] for a in v['routes']]==[a['form'] for a in oldv['routes']]
 success=index['path-'+name+'-success']['claim']
 assert claim['scope']==success['scope'] and all(read(rec(d['basis']))['release']==claim['scope']['edition'] for d in item['dependencies'])
 s=json.loads(success['value'])
 parent,=[x for x in rows.values() if evidence in x['evidence'] and val(x,'methods')]
 children=[rows[a] for a in val(parent,'methods')]
 children.sort(key=lambda x:v['shared']['methods'].index(x['label']))
 assert [x['label'] for x in children]==v['shared']['methods']
 assert val(parent,'decomposition')==next(t for t,b in expected.items() if name in b.split())
 assert ''.join(val(x,'decomposition')[0] for x in children)==local[name]
 checks[name]=[]
 for n,x in enumerate([parent]+children):
  parts=val(x,'parts')
  assert set(parts)=={l['id'] for l in x['links'] if l['relation']=='requires' and evidence in l['evidence']}
  assert all(val(rows[p],'parents')==[x['id']] and evidence in rows[p]['evidence'] for p in parts)
  assert sorted(rows[p]['label'] for p in parts)==sorted(v['routes'][n-1]['localParts'] if n else v['shared']['parts'])
  assert val(x,'decomposition')==(v['routes'][n-1]['localDecomposition'] if n else v['shared']['decomposition'])
  assert x['facts']['decomposition']['evidence']==[evidence]
  assert val(x,'criteria')==s['shared']['criteria']+(s['routes'][n-1]['criteria'] if n else [])
  checks[name].append([x['label'],val(x,'decomposition'),[rows[p]['label'] for p in parts],val(x,'criteria')])
print(Counter(a[1] for v in checks.values() for a in v[1:]),sum(len(a[2]) for v in checks.values() for a in v))
print(Counter(val(x,'decomposition') for x in rows.values() if val(x,'methods')))

manual=next(x for x in rows.values() if x['label']=='Privileged manual approval')
assert val(manual,'criteria')==['manually approved status','force approval applied'] and val(manual,'preconditions')==['workflow in use','force approval enabled','force approval privilege held']
paths=[f/a for a in ['claims.json','qualification.json','product.zip']]+[r/a for a in ['knowledge/knowledge.json','knowledge/cases.json','knowledge/mapping.json','sces/publication.json','research/ti03/decisions.psv','sces/releases/ti-02/qualification.json','sces/releases/ti-02/claims.json','NOTICE','sces/artifacts/ti03/independent.jsonl','sces/artifacts/ti03/structure.jsonl']]+[root/'check.py',root/'reopen.jsonl']
hashes={str(p.relative_to(r) if p.is_relative_to(r) else p.relative_to(f)).replace(chr(92),'/'):sha(p) for p in paths}
if (root/'science-decision.json').exists():
 saved=read(root/'science-decision.json')
 assert hashes==saved['sha256'] and saved['endpoints']==checks
print('reconciled')

