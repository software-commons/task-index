import subprocess,sys,datetime,json,hashlib,pathlib
P=pathlib.Path
idx=P('../../index')
sys.path.insert(0,'../../policy/tools/sces')
import validate as v
r=v.Registry(idx,json.loads((idx/'sces/adoption.json').read_bytes())['policy_sha256'],datetime.datetime.now(datetime.UTC),repository='software-commons/task-index')
if not r.records:r.load_records()
p=subprocess.Popen(['git','-C',str(idx),'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
orig=v.git
def batch(root,*args):
 if args[0]!='show':return orig(root,*args)
 p.stdin.write(args[1].encode()+b'\n');p.stdin.flush()
 sha,kind,n=p.stdout.readline().split();assert kind==b'blob'
 data=p.stdout.read(int(n));assert p.stdout.read(1)==b'\n'
 return data
v.git=batch
s=r.json_file('sces/publication.json','selection')
r.check_history('04897e085869c53657c014a8156c9fa1264fcf34')
r.check_releases()
out={}
for k,b in r.build(s,r.file('sces/publication.json')).items():
 assert b==(P('..')/P(k).name).read_bytes()
 out[k]=hashlib.sha256(b).hexdigest()
p.stdin.close();p.wait()
print(out)
P('sces.json').write_text(json.dumps(out))
