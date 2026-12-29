import os,datetime,hashlib,json,zipfile,pathlib
P=pathlib.Path
idx=P('../../index')
def now():return datetime.datetime.now(datetime.UTC).strftime('%Y-%m-%dT%H:%M:%SZ')
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(P(p).read_bytes())
def enc(x):return (json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
def h(x):return sha(enc(x))
C=read('../claims.json')
S={z['basis']['id'] for x in C for z in x['dependencies']}
with open('receipts.jsonl','xb') as fp:
 for name in sorted(S):
  p,=[P('../'+f+'/'+name+'.raw') for f in ['main','revisit','office','services'] if P('../'+f+'/'+name+'.raw').exists()]
  ev=read(p.with_suffix('.json'))['event']
  src=read(idx/f'sces/records/source/{name}--1.json')
  b=p.read_bytes()
  assert sha(b)==ev['sha256'] and src['locator']==ev['locator'] and src['id']==name
  rec=dict(ev,capture='local-reopen/'+os.environ['CODEX_THREAD_ID']+'/'+ev['capture'],execution=os.environ['CODEX_THREAD_ID'],retrieved_at=now())
  fp.write(enc(rec))
  if name.startswith('onet'):
   z=zipfile.ZipFile(p);assert z.testzip() is None
   if name=='onet31':print(z.namelist())
  else:print(name,len(b),src['release'])
