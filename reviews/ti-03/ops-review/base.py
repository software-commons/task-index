from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,sys,subprocess
R=Path("D:/Projects/software-commons/task-index")
def now():return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def read(f):return json.loads(Path(f).read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return (json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
def put(f,x):Path(f).write_bytes(enc(x))
def reg(x):return R/'sces/records'/x['kind']/(x['id']+'--'+str(x['revision'])+'.json')
c=read('../claims.json');d=read(R/'knowledge/knowledge.json');rows=d['records'];m=read(R/'knowledge/mapping.json')
if __name__=='__main__':
 run=os.environ['CODEX_THREAD_ID']
 put('start.json',dict(execution=run,start=now()))
 with open('receipts.jsonl','xb') as log:
  for k in ('office','services','main','revisit'):
   for f in sorted(Path('../../refine',k).glob('*.raw')):
    e=read(f.with_suffix('.json'))['event']; b=f.read_bytes(); assert sha(b)==e['sha256']
    print(f.stem,len(b),e['locator'],reg(e['source']).exists())
    if reg(e['source']).exists():assert read(reg(e['source']))['locator']==e['locator']
    log.write(enc(dict(e,execution=run,retrieved_at=now(),capture=run+'/inspect/'+k+'/'+f.name)))
