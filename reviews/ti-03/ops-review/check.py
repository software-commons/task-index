from oracle import *
from commons_engine import Engine
e=Engine.open('../product.zip')
counts=[Counter(),Counter()];miss=Counter()
with open('checks.jsonl','wb') as log:
 for j,line in enumerate(open('oracle.jsonl','rb')):
  op,i,want,test=json.loads(line)
  ans=e.run(op,**i)
  counts[int(test is None)][op]+=1
  got=sha(enc(ans['value']))
  assert ans['explanation']==d['rules']['operations'][op]['explanation'] and ans['operation_sha256']==sha(enc(d['rules']['operations'][op])) and ans['status']=='unqualified' and ans['identity']['sha256']==m['document_sha256'] and not ans['unknown']
  if got!=want or test and test not in (dict(status='unqualified',sha256=want),dict(status='unqualified',value=ans['value'])):
   if not miss[op]:print(j,op,i,str(ans['value'])[:200],str(expect(op,i))[:200],want,got,test)
   miss[op]+=1
  log.write(enc([j,got,ans['status'],sha(enc(ans))]))
print(now(),counts,miss)
assert not miss
