from pathlib import Path
import json,re,hashlib,collections
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(v):return json.dumps(v,sort_keys=True)
root=Path('../transfer-private')
assert sha(Path('plan.md').read_bytes())=='e87129af787c4a0949e4575eb02cb88f65d3aaec0d2474c972d96eb9e76cd63c'
claims=Path('../../index/sces/records/claim')
refs={}
keys={}
for p in sorted(claims.glob('*.json')):
 x=json.loads(p.read_bytes())
 if x['id'].startswith('frame-'):
  for a in json.loads(x['value']):keys[a['sourceKey']]=x['id']
 elif x['predicate'] not in ('method','success') or x['id'].startswith('path-'): continue
 refs[p.name]=sha(p.read_bytes())
assert len(refs)==59
rows=[];events=[];sources={}
for i,(k,url) in enumerate(json.loads(Path('urls.json').read_bytes()).items()):
 r=json.loads((root/(k+'.json')).read_bytes());e=r['event'];events.append(e)
 b=(root/(k+'.raw')).read_bytes()
 assert sha(b)==e['sha256'] and e['locator']==url==r['final'] and e['source']['id']==k
 meta=dict(re.findall(r'<meta name="dcterms\.(\w+)"[^>]*?content="([^"]+)"',b.decode()))
 assert meta['title'].startswith('NOC 2021 Version 1.0 - '+k[3:]) and 'Statistics Canada' in meta['creator']
 start=b.index(b'<strong>Main duties</strong>');end=b.index(b'<strong>Employment requirements',start)
 ls=list(re.compile(b'<li>(.*?)</li>',re.S).finditer(b,start,end))
 sources[k]=dict(issued=meta['issued'],modified=meta['modified'],titleLocator='meta dcterms.title',n=len(ls),capture=e['capture'])
 for j,m in enumerate([ls[0],ls[-1]]):
  code,intent,key,proof,why=Path('cases.psv').read_text().splitlines()[2*i+j].split('|')
  assert code==k[3:]
  key='4.A.'+key if key!='-' else None
  rows.append(dict(source=k,section='Main duties',bullet=len(ls) if j else 1,byteInterval=[m.start(),m.end()],sha256=sha(m.group()),intent=intent,proof=proof,overall='E' if intent==proof=='E' else 'U' if intent==proof=='U' else 'P',anchor=key,frame=keys[key] if key else None,reason=why))
for name,items in [('receipts',events),('scores',rows)]:
 Path(name+'.jsonl').write_bytes(''.join(dump(item)+'\n' for item in items).encode())
Path('inputs.json').write_bytes(dump(dict(claims=refs,sources=sources)).encode())
for name in ['intent','proof','overall']:print(name,collections.Counter(r[name] for r in rows))
