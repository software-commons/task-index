import sys, pathlib, subprocess, os, time, json, hashlib
from pathlib import Path as P
os.environ['PYTHONPATH']=str(P('../../deps').resolve())
log=[]
for root,cmds in [
 ('one',['tools/check.py','-m tools.production ../one.zip','-m tools.kit ../one-kit.zip','-m unittest discover -s tests -v','tools/build.py ../fixture.zip','examples/client.py ../fixture.zip','../../../standard/tools/qualification/knowledge.py ../fixture.zip tests/fixtures/cases.json --fixture','../../../standard/tools/qualification/knowledge.py knowledge/knowledge.json knowledge/cases.json --index . --report-sha256 ba30730be16965b381734a33eae4af1201c3786b521fe303bd9d702f6c462347','examples/client.py ../one.zip']),
 ('two',['-m tools.production ../two.zip','-m tools.kit ../two-kit.zip']),
 ('../../standard',['-m unittest discover -s tests/knowledge -v','tools/qualification/knowledge.py knowledge/v1/example knowledge/v1/example/cases.json --fixture']),
 ('.',['../../policy/tools/sces/validate.py --policy-only','batch.py'])]:
 for cmd in cmds:
  t=time.monotonic()
  p=subprocess.run([sys.executable]+cmd.split(),cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
  P(str(len(log))+'.log').write_bytes(p.stdout)
  log.append(dict(cwd=root,cmd=cmd,exit=p.returncode,seconds=round(time.monotonic()-t,2),output_sha256=hashlib.sha256(p.stdout).hexdigest()))
  print(log[-1],p.stdout[-300:],flush=True)
  P('runs.json').write_text(json.dumps(log,indent=2))
