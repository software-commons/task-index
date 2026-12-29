from pathlib import Path as P
from zipfile import ZipFile
from commons_engine import Engine,encode
import hashlib,sys,json,subprocess,runpy
sha=lambda b:hashlib.sha256(b).hexdigest()
read=lambda n: json.loads(P(n).read_bytes())
out=P('offline')
with ZipFile('one-kit.zip') as z:
 names=z.namelist()
 assert len(names)==len(set(names)) and all((out/n).resolve().is_relative_to(out.resolve()) for n in names)
 assert z.read('SHA256SUMS')==''.join(sha(z.read(n))+'  '+n+'\n' for n in sorted(names) if n!='SHA256SUMS').encode()
 for n in names:
  if n!='SHA256SUMS': assert z.read(n)==(P('one.zip') if n=='product.zip' else P('one')/n).read_bytes()
 z.extractall(out)
for name in ('knowledge','product.zip'):
 raw=subprocess.check_output([sys.executable,'-I','examples/client.py',name],cwd=out)
 if name=='knowledge':client=raw
 assert raw==client
attempt=runpy.run_path('offline/examples/client.py')['attempt']
engine=Engine.open(out/'product.zip')
assert sha((out/'research/ti03/expected.json').read_bytes())=='d57eaeef3056af825e4e7f052f805623834b2465e5269d8f03f95f5a74081239'
for i,case in enumerate(read(out/'research/ti03/expected.json')):
 key=engine.run('inspect',id=case['label'])['value']['id']
 ans=attempt(engine,key,str(i),proved=case['proved'][::-1],failed=case['failed'][::-1],cancelled=case['cancelled'])
 assert all(ans[k]==case[k] for k in ['eligible','complete','assess','eligibleCompleted','cancelled','label'])
 assert ans['evidence'] and set(ans['statuses'].values())=={'unqualified'}
result={'members':len(names),'client_output_sha256':sha(client),'reversed_attempts':i+1,'cases':{}}
for path in ('knowledge','history/ti-02/knowledge','history/ti-v1/knowledge'):
 e=Engine.open(out/path)
 cases=read(out/path/'cases.json')
 for c in cases:
  got=e.run(c['operation'],**c['inputs'])
  exp=c['expect']
  assert got['status']==exp['status'] and got['trace']
  if 'sha256' in exp:assert sha(encode(got['value']))==exp['sha256']
  else:assert got['value']==exp['value']
 result['cases'][path]=len(cases)
print(result)
P('offline.json').write_text(json.dumps(result))
