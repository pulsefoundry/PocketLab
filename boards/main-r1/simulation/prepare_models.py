"""Download the exact official TI models used for this review and apply one syntax fix."""
from pathlib import Path
import hashlib,io,json,re,urllib.request,zipfile
root=Path(__file__).resolve().parent
meta=json.loads((root/'model-provenance.json').read_text())
for part,m in meta.items():
 req=urllib.request.Request(m['official_zip_url'],headers={'User-Agent':'PocketLab-model-reproduction'})
 data=urllib.request.urlopen(req,timeout=60).read()
 if hashlib.sha256(data).hexdigest()!=m['zip_sha256']:raise RuntimeError(part+': official download changed; review before using the new version')
 z=zipfile.ZipFile(io.BytesIO(data));name=next(n for n in z.namelist() if n.upper().endswith(part+'_TRANS.LIB'));original=z.read(name)
 assert hashlib.sha256(original).hexdigest()==m['original_model_sha256']
 text=original.decode('utf-8').replace('\r\n','\n').replace('\r','\n')
 text,count=re.subn(r'V\(A\) > \{VTHRESH\}\s*\^\s*\n\+\s*V\(B\) > \{VTHRESH\}',r'(V(A) > {VTHRESH}) != (V(B) > {VTHRESH})',text)
 assert count==(2 if part=='TPS62160' else 1)
 text='* ngspice compatibility: logical XOR changed to Boolean inequality.\n'+text
 result=text.encode();assert hashlib.sha256(result).hexdigest()==m['compatibility_model_sha256']
 (root/(part+'_ngspice.lib')).write_bytes(result)
 print(part,'model prepared; original TI copyright and notices retained')
