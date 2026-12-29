from base import *
sys.path.insert(0,'../../policy/tools/sces')
import validate
original=validate.git
with subprocess.Popen(['git','-C',str(R),'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as p:
 def query(root,*args):
  if args[0]!='show' or Path(root)!=R:return original(root,*args)
  p.stdin.write((args[1]+'\n').encode());p.stdin.flush()
  _,kind,size=p.stdout.readline().split()
  assert kind==b'blob'
  val=p.stdout.read(int(size));assert p.stdout.read(1)==b'\n'
  return val
 validate.git=query
 regis=validate.Registry(R,'14da3f31f697ab828d4a4560f060dbe511861020db54bea7bc531e20ea0855ce',datetime.now(timezone.utc),repository='software-commons/task-index')
 sel=regis.json_file('sces/publication.json','selection')
 assert sel['source_commit']==d['source']=='51ded83f525de1e83fc8d4b61541fa9d27d2ca25'
 regis.check_history('8edb6de6d9c8bc3f2a021f5497431ecbac64eca9')
 regis.check_releases()
 out=regis.build(sel,regis.file('sces/publication.json'))
 for f,b in out.items():
  assert b==(Path('..')/Path(f).name).read_bytes()
  print(now(),f,sha(b))
 p.stdin.close()
