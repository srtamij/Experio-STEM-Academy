import ast,csv,json,struct,zipfile,sys,re,math
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
d=json.loads((ROOT/'source/project_index.json').read_text())
assert [x['id'] for x in d]==list(range(1,71))
stls=0;triangles=0;issues=[]
for x in d:
    dest=ROOT/'projects'/x['dir']
    st=dest/'assembly_concept.step'
    assert st.stat().st_size>100 and st.read_bytes()[:20].startswith(b'ISO-10303-21'),str(st)
    with Image.open(dest/'reference_visual.png') as im:
        assert im.width>=600 and im.height>=600
        im.verify()
    man=json.loads((dest/'cad_manifest.json').read_text())
    assert len([v for v in man if v['stl']])==x['stl_count']
    for v in man:
        if not v['stl']:continue
        f=dest/v['stl'];raw=f.read_bytes()
        count=struct.unpack_from('<I',raw,80)[0]
        assert count>0 and len(raw)==84+50*count,str(f)
        arr=np.frombuffer(raw,offset=84,dtype=np.dtype([('n','<f4',(3,)),('v','<f4',(3,3)),('attr','<u2')]))
        assert np.isfinite(arr['v']).all(),str(f)
        stls+=1;triangles+=count
    assert (dest/'README.md').exists()
    for rel in x['code_files']:assert (dest/rel).exists(),(x['id'],rel)
    assert len(list((dest/'printable_STL').glob('*.stl')))==x['stl_count'],x['id']
files=list(ROOT.rglob('*.py'))
for f in files:ast.parse(f.read_text(),filename=str(f))
# Pure-Python checks of actual files (no hardware).
def module_func(path,n):
    mod=ast.parse(path.read_text());sel=[x for x in mod.body if isinstance(x,ast.FunctionDef) and x.name==n]
    d={};exec(compile(ast.Module(body=sel,type_ignores=[]),str(path),'exec'),d);return d[n]
p=module_func(ROOT/'projects/33_path_planning/code/planner.py','bfs')
path=p(['...','.#.','...'],(0,0),(2,2))
assert len(path)==5 and path[0]==(0,0) and path[-1]==(2,2)
assert p(['.#','##'],(0,0),(1,1))==[]
prime=module_func(ROOT/'projects/42_even_odd_prime_machine/code/main.py','isprime')
assert [n for n in range(1,19) if prime(n)]==[2,3,5,7,11,13,17]
crc=module_func(ROOT/'shared/kit.py','crc8')
assert crc(bytes([0xbe,0xef]))==0x92
report=f"""Engineering starter archive validation
70/70 project directories, STEP headers, PNG images and CAD manifests verified.
{stls} individual binary STL files verified for declared triangle counts and finite vertex coordinates ({triangles} triangles total).
All {len(files)} Python files parsed successfully with Python AST.
45 projects have code entries (44 programmable projects + optional seismograph plotter).
Pure-Python checks passed: shortest path BFS including no-path case; prime classification for 1–18; SHT31 CRC test vector.
Every referenced project file exists. CAD shapes were checked for validity during generation; exported STEP assemblies have not been mechanically interference-checked.
No board flashing, real sensor/actuator tests, physical printing, certification or mechanical fit tests were performed. STL header/triangle checks do not establish printability or watertightness.
"""
(ROOT/'Validation_Report.txt').write_text(report)
print(report)
