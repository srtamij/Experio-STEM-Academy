from pathlib import Path
from io import BytesIO
import gzip,base64,json,sys
from PIL import Image
root=Path(__file__).resolve().parent
out=root.parent/'docs'
sys.path.insert(0,str(root/'source'))
import build_models as bm
index=json.loads((root/'source/project_index.json').read_text())
summary=[]
def pack(name,obj):
    (out/(name+'.txt')).write_text(base64.b64encode(gzip.compress(json.dumps(obj,separators=(',',':')).encode(),compresslevel=9)).decode())
for g in range(7):
    details={}; meshes={}
    for row in index[g*10:(g+1)*10]:
        i=row['id']; p=root/'projects'/row['dir']
        image=Image.open(p/'reference_visual.png').convert('RGB');image.thumbnail((200,150)); b=BytesIO();image.save(b,'JPEG',quality=72)
        x={k:v for k,v in row.items() if k not in ['files','manifest','wiring','dependencies']}
        x['image']='data:image/jpeg;base64,'+base64.b64encode(b.getvalue()).decode()
        summary.append(x)
        details[i]={'files':{f.name:f.read_text() for f in (p/'code').glob('*.py')},'manifest':json.loads((p/'cad_manifest.json').read_text()),'wiring':row['wiring'],'dependencies':row['dependencies']}
        m=bm.mk(i);parts=[]
        for a in m.parts:
            vs,ts=a['placed'].tessellate(2.0,0.6);parts.append([a['name'],a['color'],[round(x,1) for v in vs for x in v.toTuple()],[int(k) for t in ts for k in t]])
        meshes[i]=parts
        print('Prepared project',i,flush=True)
    pack('details-'+str(g),details);pack('meshes-'+str(g),meshes)
pack('catalogue',summary)
