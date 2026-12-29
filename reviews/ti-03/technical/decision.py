import json,os,hashlib,subprocess,datetime,collections
from pathlib import Path as P
read=lambda n:json.loads(P(n).read_bytes())
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
runs=read('runs.json')
assert len(runs)==15 and all(r['exit']==0 for r in runs)
head='325c8545cec35b4c2e740611818f2d0c5a1350df'
for name in ['one','two']:
 assert subprocess.check_output(['git','-C',name,'rev-parse','HEAD']).decode().strip()==head
 assert not subprocess.check_output(['git','-C',name,'status','--porcelain'])
 subprocess.run(['git','-C',name,'fsck','--full'],check=True)
for suffix in ['.zip','-kit.zip']:assert P('one'+suffix).read_bytes()==P('two'+suffix).read_bytes()
files={f.relative_to('one').as_posix():sha(f) for pattern in ['knowledge/*.json','sces/*.json','sces/releases/ti-03/*.json','tools/*.py','tests/*.py','examples/client.py','.github/workflows/*','research/ti03/*','registry/coverage/current.json','LICENSE','LICENSE-DATA','NOTICE'] for f in P('one').glob(pattern) if f.is_file()}
files.update({'product.zip':sha('one.zip'),'offline.zip':sha('one-kit.zip')})
pins=read('pins.json')
q=read('7.log')
assert q==read('../qualification-log.json')
assert q['report_sha256']==files['sces/releases/ti-03/qualification.json']
assert runs[8]['output_sha256']==read('offline.json')['client_output_sha256']
m=read('one/knowledge/mapping.json')
refs={(f"sces:claim/{c['id']}",str(c['revision'])) for c in read('one/sces/publication.json')['claims']}
used=set()
for s in m['slots']:
 assert s['basis']
 for k in s['basis']:
  b=m['evidence'][k]
  if b['status']=='policy':
   assert s['path'][0]=='operations' or s['path'][-1]=='missingProof'
  else:
   assert b['status']=='supported'
   used.add((b['locator'],b['revision']))
assert used==refs
result=dict(execution=os.environ['CODEX_THREAD_ID'],harness='Codex /root/technical03',model='GPT-6',review_start_marker_utc='2026-12-29T20:17:42Z',completed=datetime.datetime.now(datetime.timezone.utc).isoformat(),expires='2027-03-28T00:00:00Z',head=head,base='8edb6de6d9c8bc3f2a021f5497431ecbac64eca9',source_commit=q['candidate']['source'],decision='PASS for technical candidate only',scope='TI-03 frozen candidate. Technical reproduction, offline replay, CI review and evidence selection integrity. Refresh on any material change or withdrawal and by the predecessor review deadline.',limits=['No scientific or publication authorization, live trust, hosted check or landed commit assessment.','Windows Python 3.13.5 with fresh venv and pure Python reader copied to site-packages. No setuptools wheel build or Linux Python 3.12 run locally. Pinned dependencies from work/deps for checks only.','Initial direct Git clone failed. Two detached clean clones from git bundle create frozen.bundle HEAD passed git fsck --full. Git ls-tree blob comparisons allow Windows text line endings.','SCES validator git show blob reads served via git cat-file --batch. Unchanged policy files and validation logic.'],qualification=q,policy_sha256=read('one/sces/adoption.json')['policy_sha256'],pins=pins,**{k:v['commit'] for k,v in pins.items()},sha256=files,commands=runs,extra_commands=['python pins.py','env/Scripts/python.exe -I offline.py','python decision.py'],scripts={f:sha(f) for f in ['pins.py','offline.py','run.py','batch.py','decision.py']},reproduction=dict(**read('offline.json'),slots=len(m['slots']),bindings=len(used),tests=30,shared_tests=5,builds_byte_identical=True,sces=P('14.log').read_text().strip(),ci_review='domain.yml adds synthetic expansion testing. knowledge-ci.yml binds the rebuilt qualification report. SCES, standard and engine pins remain fixed.',expansion='eligible, complete, assess forward and reverse. 255, 256, 257, 1024 combined terms, both mandatory and alternative heavy and mandatory only. No larger limit asserted.'))
P('technical-decision.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
print(result['reproduction'],sha('technical-decision.json'))
