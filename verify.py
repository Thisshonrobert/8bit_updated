"""Read both exported R2 files and test placements. Run with standard Python, assertions on."""
from pathlib import Path
import itertools
import zipfile,io,xml.etree.ElementTree as E
import numpy as np
import trimesh as tm
folder=Path(__file__).resolve().parent/'8bit_updated'
def blob(n):return (folder/n).read_bytes()
z=zipfile.ZipFile(io.BytesIO(blob('8bit22-KP502030-BlueTouch.3mf')))
r=E.fromstring(z.read('3D/3dmodel.model'))
c=E.fromstring(z.read('Metadata/model_settings.config'))
def mat(el):
 a=np.eye(4);a[:,:3]=np.fromstring(el.get('transform'),sep=' ').reshape(4,3);return a.T
def obj(i,mode='build'):
 a=r.find('.//{*}object[@id="%d"]'%i)[0][0]
 n=next(v[1:] for k,v in a.attrib.items() if 'path' in k)
 raw=z.read(n)
 root=E.fromstring(raw)
 assert root.find('.//{*}object').get('id')==a.get('objectid')
 v=np.array([list(e.attrib.values())[:3] for e in root.findall('.//{*}vertex')],float)
 f=np.array([[e.get(x) for x in ['v1','v2','v3']] for e in root.findall('.//{*}triangle')],int)
 m=tm.Trimesh(v,f,process=False)
 if mode=='build':m.apply_transform(mat(r.find('.//{*}item[@objectid="%d"]'%i))@mat(a))
 elif mode=='asm':m.apply_transform(mat(c.find('.//assemble_item[@object_id="%d"]'%i))@mat(a))
 return m
def stl(n):return tm.load_mesh(io.BytesIO(blob(n+'.stl')),file_type='stl')
def bnd(m):return m.bounds.round(4).tolist() if len(m.faces) else []
def box(a,b):return tm.creation.box(bounds=[a,b])
def move(m,*a):return m.copy().apply_translation(a)
def hit(a,b):return tm.boolean.intersection([a,b],engine='manifold')

def valid(m):
    assert m.is_volume and m.body_count==1 and m.area_faces.min()>0
    assert abs(m.bounds[0,2])<.0001
def clear(a,b):
    t=hit(a,b)
    assert abs(t.volume)<.000001,(bnd(a),bnd(b),t.volume,bnd(t))
def apart(parts):
    for a,b in itertools.combinations(parts,2):
        l,h=a.bounds[:,:2];u,v=b.bounds[:,:2]
        assert np.linalg.norm(np.maximum(0,np.maximum(l-v,u-h)))>4.8
def norm(m):return m.triangles-m.bounds.mean(0)
assert z.testzip() is None
assert z.read('Auxiliaries/Assembly Guide/R2 Fit-guide.png')==blob('Fit-guide.png')
assert z.read('Auxiliaries/Assembly Guide/R2 Read first.txt').splitlines()==blob('Read first.txt').splitlines()
full={int(e.get('objectid')):obj(int(e.get('objectid'))) for e in r.findall('.//{*}item')}
assert len(full)==25
for m in full.values():valid(m)
ids=[]
for p,count in zip(c.findall('plate'),[7,8,10]):
    ns=[int(k[0].get('value')) for k in p.findall('model_instance')]
    assert len(ns)==count
    ids.extend(ns)
    apart([full[n] for n in ns])
assert sorted(ids)==sorted(full)
print('25 solid objects on full plates 7/8/10')
f=zipfile.ZipFile(folder/'PRINT-FIRST-R2-5-parts.3mf')
assert f.testzip() is None
xml=E.fromstring(f.read('3D/3dmodel.model'))
assert xml.get('unit')=='millimeter' and len(xml.findall('.//{*}item'))==len(xml.findall('.//{*}object'))==5
proto={}
for i,el in zip([2,4,8,50,0],xml.findall('.//{*}item')):
    o=xml.find('.//{*}object[@id="'+el.get('objectid')+'"]')
    v=np.array([[e.get(q) for q in ['x','y','z']] for e in o.findall('.//{*}vertex')],float)
    t=np.array([[e.get(q) for q in ['v1','v2','v3']] for e in o.findall('.//{*}triangle')],int)
    m=tm.Trimesh(v,t,process=False).apply_transform(mat(el))
    valid(m)
    assert min(m.bounds[0,:2])>=10 and max(m.bounds[1,:2])<=170
    proto[i]=m
    if i:
        a=full[i].copy()
        if i==2:
            # Undo the stock 0.1545 degree bed rotation.
            a.apply_transform(np.linalg.inv(mat(r.find('.//{*}item[@objectid="2"]'))))
        assert np.allclose(norm(a),norm(m),atol=.00001)
    print(o.get('name'),m.extents.round(4))
apart(proto.values())
for i,name in [(8,'KP502030 - raised frame'),(50,'TTP223 - touch cap'),(0,'Optional - dummy battery 33x21x5')]:
    m=stl(name)
    valid(m)
    assert np.allclose(norm(m),norm(proto[i]),atol=.00001)
print('Both projects and standalone STLs agree')
B=obj(2,'asm')
R=move(obj(4,'raw'),0,-1.825,29.63931735)
F=move(obj(8,'raw'),0,.6197,62.04)
C=move(obj(50,'raw'),0,0,71.04)
for i in [14,18]:clear(B,obj(i,'asm'))
for a,b in itertools.combinations([B,R,F,C],2):clear(a,b)
for dx,dy in [(.25,0),(-.25,0),(0,.25),(0,-.25)]:
    clear(B,move(F,dx,dy,0))
    clear(F,move(C,dx,dy,0))
for dz in [.1,.5,1,2,4,6,8,10]:clear(B,move(F,0,0,dz))
mock=[box([-13.25,-10.62,28.14],[13.25,-9.02,55.14]),
      box([-9.5,-6.62,29.42],[9.5,-5.02,51.92]),
      box([-9.01,6.92,25.11],[9.01,8.52,53.11]),
      box([-10.5,-1.02,29.6],[10.5,3.98,62.6]),
      box([-12,-12,68.65],[12,12,70.25]),
      box([-10,1.5,70.25],[10,11,72.45])]
for a,b in itertools.combinations(mock,2):clear(a,b)
for a,b in itertools.product(mock,[B,R,F,C]):clear(a,b)
for dz in [.25,1,3,6,10,16,22,27,31,33,36]:
    for m in [R]+mock[:4]:clear(B,move(m,0,0,-dz))
print('Static board envelopes, arms, offset and sampled insertion checks passed')
