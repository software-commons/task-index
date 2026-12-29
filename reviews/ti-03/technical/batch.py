import subprocess,sys
sys.path.insert(0,'../../policy/tools/sces')
import validate
git=validate.git
p=subprocess.Popen(['git','-C','one','cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
count=0
def fetch(root,*args):
 global count
 if args[0]!='show':return git(root,*args)
 assert len(args)==2 and '\n' not in args[1]
 p.stdin.write((args[1]+'\n').encode())
 p.stdin.flush()
 oid,kind,size=p.stdout.readline().split()
 assert kind==b'blob'
 data=p.stdout.read(int(size))
 assert len(data)==int(size) and p.stdout.read(1)==b'\n'
 count+=1
 return data
validate.git=fetch
result=validate.main(['--repo','one','--repository','software-commons/task-index','--base','8edb6de6d9c8bc3f2a021f5497431ecbac64eca9'])
p.stdin.close()
assert p.wait()==0
print(count,'blob reads')
sys.exit(result)
