from oracle import *
from commons_engine import Engine
sys.path.append(str(R))
from tools.rules import decide
from copy import deepcopy
def depth(x):
 k,v=next(iter(x.items()))
 if k in ('const','field','input'):return 1
 assert 1<=len(v)<=256
 return 1+max(map(depth,v))
with open('expansion.jsonl','wb') as out:
 for n in [255,256,257,1024]:
  z=['t%04d'%i for i in range(n)]
  for cut in [0,n//2,n]:
   for rev in (False,True):
    doc=deepcopy(d);doc['dataset']='synthetic-ops'
    r=deepcopy(lookup('Privileged manual approval'));r['links']=[];doc['records']=[r]
    a,b=z[:cut],z[cut:]
    for name,l in [('criteria',a),('anyProof',b),('options',b),('preconditions',a)]:
     r['facts'][name]['value']=l[::-1] if rev else l
    ops=('assess','complete','eligible')
    depths={}
    for op in ops:
     expr=decide([r],op=='eligible',op=='assess')
     depths[op]=depth(expr);assert depths[op]<=32
     doc['rules']['operations'][op]['expression']=expr
    engine=Engine(doc)
    for p,q,cancel in [(z,[],False),([],[],False),([],z,False),([z[-1]],[],False),(z[:-1],[z[-1]],False),(z,[z[-1]],True),([],z,True),(a+b[-1:],b[:-1],False),(a,b[:-1],False),(z[1:],[z[0]],False),([z[254]],[z[254]],False)]:
     for op in ops:
      i=dict(id=r['id'],proved=p[::-1] if rev else p,failed=q[::-1] if rev else q)
      if op=='assess':i.update(cancelled=cancel)
      want=rule(op,facts(r),p,q,cancel)
      ans=engine.run(op,**i)
      assert ans['status']=='unqualified' and ans['value']==want
      out.write(enc([n,cut,rev,op,depths[op],sha(enc(i)),want,sha(enc(ans))]))
print(now(),'OK')
