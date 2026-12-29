from pathlib import Path as P
import hashlib,subprocess,json
pins={}
for name,repo,pin in [('policy','.github','ab26f278422772f2d9e5d4dd016407d14372a710'),('standard','.github','2db0a594e7dbc50c62659c9e306e9c2e3c48a0da'), ('engine','commons-engine','a86b40ced8a6c064b47033a14bcfcbd16f16a35f')]:
 files=subprocess.check_output(['git','-C','D:/Projects/software-commons/'+repo,'ls-tree','-r',pin]).decode().splitlines()
 for line in files:
  metadata,path=line.split('\t')
  raw=(P('../..')/name/path).read_bytes()
  if b"\0" not in raw:raw=raw.replace(b"\r\n",b"\n")
  assert hashlib.sha1(b'blob %d\0'%len(raw)+raw).hexdigest()==metadata.split()[-1],path
  if name=='engine' and path.startswith('commons_engine/'):assert (P('env/Lib/site-packages')/path).read_bytes().replace(b"\r\n",b"\n")==raw
 pins[name]={'commit':pin,'matched':len(files)}
print(pins)
P('pins.json').write_text(json.dumps(pins))


