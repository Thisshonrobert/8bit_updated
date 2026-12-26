from pathlib import Path
import zipfile, re, os, sys
import xml.etree.ElementTree as E
import numpy as np
import trimesh as tm
root=Path(__file__).resolve().parent
out=root/'R2'
out.mkdir(exist_ok=True)
z=zipfile.ZipFile(Path(sys.argv[1]))
def readmesh(raw):
    v=np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',raw),float)
    f=np.array(re.findall(rb'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"',raw),int)
    return tm.Trimesh(v,f,process=False)
def orig(n):return readmesh(z.read(f'3D/Objects/object_{n}.model'))
B=orig(4).apply_translation([0,-1.0528152,41.72662067])
L=orig(29).apply_translation([0,.62,59.56162-4.23729896])
R=orig(28).apply_translation([0,-1.825,29.63931735])
def box(x,y,z,u,v,w):return tm.creation.box(bounds=[[x,y,z],[u,v,w]])
def inter(a,b):return tm.boolean.intersection([a,b],engine='manifold')
def add(*a):return tm.boolean.union(list(a),engine='manifold')
def sub(a,*b):return tm.boolean.difference([a,*b],engine='manifold')
# Half-dimensions of a section, 45 degree corners, centred at Y=0
def profile(x,y,k,z):
    return [[u,v,z] for u,v in [(x,y-k),(x-k,y),(-x+k,y),(-x,y-k),(-x,-y+k),(-x+k,-y),(x-k,-y),(x,-y+k)]]
def loft(*rows):
    v=np.array([p for row in rows for p in profile(*row)])
    last=len(v)-8
    f=[[0,i+1,i] for i in range(1,7)]+[[last,last+i,last+i+1] for i in range(1,7)]
    for j in range(0,last,8):
        for i in range(8):
            a=j+i;b=j+(i+1)%8
            f += [[a,b,b+8],[a,b+8,a+8]]
    m=tm.Trimesh(v,f,process=False)
    assert m.is_volume
    return m
def prism(x,y,k,z1,z2):return loft((x,y,k,z1),(x,y,k,z2))

# R2 assembly coordinates. Body and tray centre planes inferred from the original stops.
def shift(m,x=0,y=0,z=0):return m.copy().apply_translation([x,y,z])
def info(name,m):
    print(name,m.body_count,m.is_volume,round(m.volume,5),m.bounds.round(4).tolist() if len(m.faces) else '')
# Relief confined to display edges. Keep the external viewing window intact.
B=sub(B,box(-13.53,-10.97,22.00,13.53,-8.67,55.64))
# Lower guides: OLED, controller, charge board. Rear key slots gain fore-aft play.
R=sub(R,box(7.48,9.75,26.86,10.32,14,34),box(-10.32,9.75,26.86,-7.48,14,34),box(-14,-10.97,28.08,14,-8.67,36),
      box(-9.75,-6.93,29.35,9.75,-3.83,36),
      box(-9.33,6.72,25.06,9.33,8.72,36))
# Trim the edge of the central tongue.
Z=72.8
# Trim lower edges and replace locating fingers. Preserve front and rear curves.
old=inter(L,box(-12.78,-17,54.59,12.78,17,61))
old=sub(old,box(-14,-10.99,49,14,11.72,57.99),
        box(-4,-13.65,49,4,-10.98,56.45),
        box(-12,-4,49,12,11.45,58.42))
old.vertices[:,0]=np.interp(old.vertices[:,0],[-13,-6,-5.65,-4,4,5.65,6,13],[-13,-6,-5.47,-4,4,5.47,6,13])
old=sub(old,box(-5.38,13.66,49,5.38,18,61),box(5.46,-15,54,14,-9.5,61),box(-14,-15,54,-5.46,-9.5,61))
old.vertices[old.vertices[:,2]>59.56,2]=59.58
web=shift(prism(12.78,10.59,.44,58.47,60.4),y=1.13)
shell=loft((14.45,14.45,1.95,59.57),(14.45,14.45,1.95,Z-.45),(14,14,1.7,Z))
hole=loft((11.28,8.55,.45,48),(11.28,8.55,.45,59.64),(12.98,10.25,.6,61.4),(12.98,12.98,.6,65),(12.98,12.98,.6,76))
hole.vertices[:24,1]+=.77
# Make a sheltered route at the rear of the opening for the three touch wires.
channel=box(-2.8,8.4,52,2.8,11.34,63.3)
def finger(x,y,dx,dy,base,high):
    return shift(loft((dx/2-.20,dy/2-.20,.10,base),(dx/2,dy/2,.19,base+.4),(dx/2,dy/2,.19,high)),x,y)
pins=[finger(0,-12.53,6.56,1.65,53.6,57.9)]
for sign in [-1,1]:
    pins.extend([finger(sign*12.055,.47,1.43,5.34,53.16,59.85),
                 finger(sign*10.4,13.17,2.34,1.16,51.28,57.55)])
adapter=sub(add(old,web,shell,*pins),hole,channel)
# Down-facing touch pedestal with recessed exterior. Chip and wires face rear.
top=loft((16.12,16.12,2.95,Z-4.6),(16.12,16.12,2.95,Z+.28),(15.32,15.32,2.5,Z+1.08))
socket=loft((15.24,15.24,2.14,Z-5),(15.24,15.24,2.14,Z-4.65),(14.81,14.81,1.92,Z-4.14),(14.81,14.81,1.92,Z))
boss=shift(prism(6.1,5.7,1.55,Z-2.4,Z+.4),y=-4.8)
well=shift(loft((4.8,4.4,1.0,Z-1.32),(4.8,4.4,1.0,Z+.4),(5.48,5.08,1.4,Z+1.08),(5.48,5.08,1.4,Z+2)),y=-4.8)
cover=sub(add(sub(top,socket),boss),well)
# Under the chip use the remaining flat roof as a clearance pocket.
sensor=box(-12,-12,Z-4.15,12,12,Z-2.55)
chip=box(-10,1.5,Z-2.55,10,11,Z-.35)
battery=box(-10.5,-1.02,29.6,10.5,3.98,62.6)
gauge=box(-10.91,-1.42,29.4,10.91,4.38,63.9)
oled=box(-13.25,-10.62,28.14,13.25,-9.02,55.14)
esp=box(-9.5,-6.62,29.42,9.5,-5.02,51.92)
tp=box(-9.01,6.92,25.11,9.01,8.52,53.11)
for n,m in [('shell',B),('tray',R),('frame',adapter),('cap',cover)]:
    info(n,m)
    print('small',m.area_faces.min(),m.edges_unique_length.min())
    for p in m.split(only_watertight=False):
        if p.volume<1000:info('fragment',p)
    for k,o in [('battery',gauge),('sensor',sensor),('chip',chip),('oled',oled),('esp',esp),('tp',tp)]:
        q=inter(m,o)
        assert q.volume<1e-6,(n,k,q.volume)
for a,b in [(B,R),(adapter,B),(cover,adapter)]:
    for x,y in ([(0,0),(.25,0),(-.25,0),(0,.25),(0,-.25)] if a is adapter else [(0,0),(.2,0),(0,.2),(0,-.2)]):
        q=inter(a,shift(b,x,y))
        assert q.volume<1e-6,(x,y,q.volume)


# Widen the inside shoulder of each pivot groove. Preserve the retaining head.
assembly=E.fromstring(z.read('Metadata/model_settings.config'))
mainxml=E.fromstring(z.read('3D/3dmodel.model'))
def entry(i):
    co=mainxml.find('.//{*}object[@id="%d"]'%i)[0][0]
    return next(v[1:] for k,v in co.attrib.items() if 'path' in k)
arms={}
for i in (14,18):
    a=readmesh(z.read(entry(i)))
    pos=np.fromstring(assembly.find('.//assemble_item[@object_id="%d"]'%i).get('transform'),sep=' ')[9:]
    arm=shift(a,*pos)
    s=1 if i==14 else -1
    x=arm.vertices[:,0]*s
    arm.vertices[:,0]=s*np.interp(x,[12,12.43,13.626,13.872,14.48,22],[12,12.43,13.43,13.676,14.48,22])
    info('arm',arm)
    assert inter(B,arm).volume<1e-6
    arms[i]=shift(arm,*(-pos))

from copy import deepcopy
from uuid import uuid4
from io import BytesIO
def centered(m):
    return m.copy().apply_translation(-m.bounds.mean(axis=0))
def printable(m):
    p=centered(m).apply_transform(np.diag([-1,1,-1,1]))
    return p.apply_translation([0,0,p.extents[2]/2])
def xmlmesh(mesh,extra=False,path=None):
    raw=z.read(path or '3D/Objects/object_29.model').decode()
    if extra:
        raw=re.sub('<object id="7" p:UUID="[^"]+"',f'<object id="49" p:UUID="{uuid4()}"',raw)
    v=''.join('     <vertex x="%.10g" y="%.10g" z="%.10g"/>\n'%tuple(x) for x in (mesh if path else centered(mesh)).vertices)
    f=''.join('     <triangle v1="%d" v2="%d" v3="%d"/>\n'%tuple(x) for x in mesh.faces)
    return (raw.split('<vertices>')[0]+'<vertices>\n'+v+'    </vertices>\n    <triangles>\n'+f+'    </triangles>'+raw.split('</triangles>')[1]).encode()
parts=[(8,29,'KP502030 - raised frame',adapter),(50,50,'TTP223 - touch cap',cover)]
paths={}
model='3D/3dmodel.model'
cfg='Metadata/model_settings.config'
rel='3D/_rels/3dmodel.model.rels'
cut='Metadata/cut_information.xml'
main=z.read(model).decode()
settings=E.fromstring(z.read(cfg))
plate=settings.findall('plate')[2]
def xmlbytes(node):return E.tostring(node,encoding='utf-8',xml_declaration=True)
def tag(text,expr):return re.search(expr,text,re.S).group()
newobj=tag(main,r'<object id="8".*?</object>').replace('id="8"','id="50"').replace('objectid="7"','objectid="49"').replace('object_29.model','object_50.model')
newobj=re.sub('p:UUID="[^"]+"',lambda m:'p:UUID="'+str(uuid4())+'"',newobj)
main=main.replace('</resources>',newobj+'\n </resources>')
olditem=tag(main,r'<item objectid="8".*?/>')
def item(id,x,y,h):
    return f'<item objectid="{id}" p:UUID="{uuid4()}" transform="1 0 0 0 1 0 0 0 1 {x} {y} {h:.10f}" printable="1" />'
main=main.replace(olditem,item(8,114.88983,-101.05283,adapter.extents[2]/2)+'\n  '+item(50,55,-102,cover.extents[2]/2))
for k,v in [('Title','8bit R2 | KP502030 and blue touch | FULL 25 parts'),('Description','R2 fit prototype based on tipflow. See the R2 instructions. All three plates for a complete robot.'),('ProfileTitle','R2 full robot | validate prototype first'),('Thumbnail_Small','/Auxiliaries/.thumbnails/thumbnail_small.png'),('Thumbnail_Middle','/Auxiliaries/.thumbnails/thumbnail_middle.png')]:
    main=re.sub(r'<metadata name="'+k+r'">.*?</metadata>',f'<metadata name="{k}">{v}</metadata>',main,flags=re.S)
paths[model]=main.encode()
paths[rel]=z.read(rel).replace(b'</Relationships>',b' <Relationship Target="/3D/Objects/object_50.model" Id="rel-25" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>')
paths[cut]=z.read(cut).replace(b'</objects>',b' <object id="25"><cut_id id="0" check_sum="1" connectors_cnt="0"/></object>\n</objects>')
old=settings.find('object[@id="8"]')
ass=settings.find('assemble')
for oid,n,name,m in parts:
    assert m.is_volume and m.body_count==1 and m.area_faces.min()>0
    path=f'3D/Objects/object_{n}.model'
    paths[path]=xmlmesh(m,oid==50)
    ob=old if oid==8 else deepcopy(old)
    if oid==50:
        ob.set('id','50')
        ob.find('part').set('id','49')
        settings.insert(list(settings).index(settings.find('plate')),ob)
        ident=1+max(int(a.get('value')) for a in settings.findall('.//metadata[@key="identify_id"]'))
        ins=E.SubElement(plate,'model_instance')
        for k,v in [('object_id',50),('instance_id',0),('identify_id',ident)]:
            E.SubElement(ins,'metadata',key=k,value=str(v))
    for a in ob.iter():
        if 'face_count' in a.attrib:a.set('face_count',str(len(m.faces)))
        if a.get('key')=='name':a.set('value',name)
    ai=ass.find('assemble_item[@object_id="8"]')
    if oid==50:
        ai=deepcopy(ai)
        ai.set('object_id','50')
        ass.append(ai)
    h=m.extents[2]/2
    ai.set('transform',f'1 0 0 0 1 0 0 0 1 {67.08345 if oid==8 else 7.19} 84.12648 {h}')
    ai.set('offset',f'{-9.22122 if oid==8 else -69.11467} 17.22327 {h-5.74769735}')
    stl=out/(name+'.stl')
    printable(m).export(stl)
    back=tm.load_mesh(stl)
    assert back.is_volume and back.body_count==1 and np.allclose(back.volume,m.volume,rtol=1e-5)
    print(stl.name,'STL round-trip OK')

for i,m in [(2,centered(B)),(4,centered(R)),*arms.items()]:
    path=entry(i)
    paths[path]=xmlmesh(m,path=path)
    assert m.is_volume and m.body_count==1
    ob=settings.find('object[@id="%d"]'%i)
    for a in ob.iter():
        if 'face_count' in a.attrib:a.set('face_count',str(len(m.faces)))
        if a.get('key')=='name':a.set('value','R2 '+{2:'shell',4:'electronics tray',14:'arm A',18:'arm B'}[i])
for p,name in zip(settings.findall('plate'),['R2 body','R2 trim','R2 tray and touch']):
    p[1].set('value',name)
    for a in list(p):
        if a.get('key') in ['top_file','pick_file']:p.remove(a)
paths[cfg]=xmlbytes(settings)
dummy=prism(10.5,2.5,.5,0,33)
dummy.apply_transform(np.array([[1,0,0,0],[0,0,-1,33],[0,1,0,2.5],[0,0,0,1]]))
dummy.export(out/'Optional - dummy battery 33x21x5.stl')
xy={2:(43,118),4:(98,118),8:(147,118),50:(62,54),0:(119,54)}
labels={2:'R2 shell',4:'R2 electronics tray',8:'R2 raised frame',50:'R2 touch cap',0:'33x21x5 dummy only'}
fit={2:shift(centered(B),z=B.extents[2]/2),4:shift(centered(R),z=R.extents[2]/2),8:printable(adapter),50:printable(cover),0:shift(dummy,y=-16.5)}
from PIL import Image,ImageDraw
def png(parts,size=512):
    im=Image.new('RGB',(size,size),'#f0f3f5')
    draw=ImageDraw.Draw(im)
    for mesh,col in parts:
        pts=mesh.vertices[:,:2]*[size/180,-size/180]+[0,size]
        for f in mesh.faces[mesh.face_normals[:,2]>0]:
            draw.polygon([tuple(pt) for pt in pts[f]],fill=col)
        # draw hard edges visible on top faces
        for pair,ed in zip(mesh.face_adjacency,mesh.face_adjacency_edges):
            ns=mesh.face_normals[pair]
            if ns[:,2].max()>.5 and ns[0]@ns[1]<.83:draw.line([tuple(pt) for pt in pts[ed]],fill='#193549')
    f=BytesIO();im.save(f,format='PNG');return f.getvalue()
# Single portable core 3MF, separate build items already arranged on one bed.
proto=out/'PRINT-FIRST-R2-5-parts.3mf'
models=[];items=[];flat=[]
for j,(i,(x,y)) in enumerate(xy.items(),1):
    m=fit[i]
    tx=f'1 0 0 0 1 0 0 0 1 {x} {y} 0'
    v=''.join('<vertex x="%.10g" y="%.10g" z="%.10g"/>\n'%tuple(pt) for pt in m.vertices)
    f=''.join('<triangle v1="%d" v2="%d" v3="%d"/>\n'%tuple(pt) for pt in m.faces)
    models.append(f'<object id="{j}" type="model" name="{labels[i]}"><mesh><vertices>{v}</vertices><triangles>{f}</triangles></mesh></object>')
    items.append(f'<item objectid="{j}" transform="{tx}"/>')
    flat.append((shift(m,x,y),'#46778b'))
core='<?xml version="1.0" encoding="UTF-8"?><model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" unit="millimeter" xml:lang="en-US"><metadata name="Title">8bit R2 five part fit test</metadata><metadata name="Designer">tipflow / R2 adaptation</metadata><metadata name="License">MakerWorld Exclusive License</metadata><resources>'+''.join(models)+'</resources><build>'+''.join(items)+'</build></model>'
with zipfile.ZipFile(proto,'w',zipfile.ZIP_DEFLATED) as f:
    f.writestr('[Content_Types].xml',z.read('[Content_Types].xml'))
    f.writestr('_rels/.rels','<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/><Relationship Target="/Metadata/thumbnail.png" Id="rel-2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/thumbnail"/></Relationships>')
    f.writestr(model,core)
    f.writestr('Metadata/thumbnail.png',png(flat))
def transform(a):
    t=np.eye(4)
    t[:,:3]=np.fromstring(a.get('transform'),sep=' ').reshape(4,3)
    return t.T
s=E.fromstring(paths[model])
mats={}
for el in s.findall('.//{*}item'):
    i=int(el.get('objectid'));co=s.find('.//{*}object[@id="%d"]'%i)[0][0]
    n=next(v[1:] for k,v in co.attrib.items() if 'path' in k)
    mats[i]=readmesh(paths[n] if n in paths else z.read(n)).apply_transform(transform(el)@transform(co))
for j,(p,x,y) in enumerate(zip(settings.findall('plate'),[0,216,0],[0,0,-216]),1):
    arr=[(shift(mats[int(ins[0].get('value'))],-x,-y),['#8199ab','#3975cc','#44807b'][j-1]) for ins in p.findall('model_instance')]
    pic=png(arr)
    paths[f'Metadata/plate_{j}.png']=paths[f'Metadata/plate_no_light_{j}.png']=pic
for name,sz in [('3mf',512),('middle',256),('small',128)]:
    paths[f'Auxiliaries/.thumbnails/thumbnail_{name}.png']=png(arr,sz)

target=out/'8bit22-KP502030-BlueTouch.3mf'
with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as dst:
    for n in z.namelist():
        if n.startswith(('Metadata/top_','Metadata/pick_')):continue
        if n and not n.endswith('/'):dst.writestr(n,paths[n] if n in paths else z.read(n))
    dst.writestr('3D/Objects/object_50.model',paths['3D/Objects/object_50.model'])
with zipfile.ZipFile(target) as f:
    assert f.testzip() is None
    for n in f.namelist():
        if n.endswith(('.xml','.model','.rels')):E.fromstring(f.read(n))
        if n not in paths:assert f.read(n)==z.read(n)
    xml=E.fromstring(f.read(model))
    config=E.fromstring(f.read(cfg))
    assert len(xml.findall('.//{*}item'))==len(config.findall('object'))==25
    boxes={}
    for item in xml.findall('.//{*}item'):
        oid=int(item.get('objectid'))
        comp=xml.find('.//{*}object[@id="'+str(oid)+'"]')[0][0]
        name=next(v[1:] for k,v in comp.attrib.items() if 'path' in k)
        data=f.read(name)
        assert E.fromstring(data).find('.//{*}object').get('id')==comp.get('objectid')
        m=readmesh(data)
        v=m.vertices.copy()
        for x in (comp,item):
            mat=np.fromstring(x.get('transform'),sep=' ').reshape(4,3)
            v=v@mat[:3]+mat[3]
        boxes[oid]=np.array([v.min(0),v.max(0)])
        if oid in (8,50):
            ref=adapter if oid==8 else cover
            assert np.allclose(v-boxes[oid].mean(axis=0),centered(printable(ref)).vertices,atol=1e-6)
            assert m.is_volume and m.body_count==1 and abs(v[:,2].min())<1e-5
            assert v[:,0].min()>0 and v[:,0].max()<180 and v[:,1].min()>-207 and v[:,1].max()<-27
            print(oid,boxes[oid].round(3))
    for oid in [8,50]:
        a=boxes[oid]
        for i,b in boxes.items():
            if i!=oid:assert np.max(np.maximum(a[0,:2]-b[1,:2],b[0,:2]-a[1,:2]))>4
    print('Verified archive, placements and remaining components')
from PIL import Image, ImageDraw, ImageFont, ImageColor
import math
S=2
W,H=1440,940
im=Image.new('RGB',(W*S,H*S),'#eff3f5')
dr=ImageDraw.Draw(im)
ink='#132e43'
subtext='#466073'
def font(size,bold=False):
    return ImageFont.truetype('C:/Windows/Fonts/'+('segoeuib' if bold else 'segoeui')+'.ttf',round(size*S))
def label(x,y,t,size=20,c=ink,b=False):
    dr.text((x*S,y*S),t,font=font(size,b),fill=c)
def line(points,c,w=1):
    dr.line([(round(x*S),round(y*S)) for x,y in points],fill=c,width=w*S)
def rect(x,y,x1,y1,fill,r=0):
    dr.rounded_rectangle((x*S,y*S,x1*S,y1*S),r*S,fill=fill)
def rgb(c):return np.array(ImageColor.getrgb(c))
rect(0,0,1440,132,ink)
label(48,19,'8BIT   /   KP 502030     +     BLUE TTP223',16,'#81e2cd',True)
label(46,46,'Raised frame and touch cap',43,'white',True)
label(1107,60,'R2   /   PRINT AT 100%',19,'#dfeef2',True)
rect(32,158,712,854,'white',18)
rect(734,158,1408,854,'white',18)
label(60,180,'Assembly order',26,ink,True)
label(763,180,'Fit check',26,ink,True)
label(763,222,'Side section through the battery slot',18,subtext)
# Orthographic projection of actual triangles with a depth buffer
D=np.array([.49,-.83,.49]);D/=np.linalg.norm(D)
U=np.cross([0,0,1],D);U/=np.linalg.norm(U)
V=np.cross(D,U)
M=np.stack([U,-V,D],axis=1)
pix=np.full((H*S,730*S,3),255,dtype=np.uint8)
depth=np.full(pix.shape[:2],-1e9)
def drawpart(m,shift,color):
    p=(m.vertices+[0,0,shift])@M*(5.85*S)+[266*S,830*S,0]
    faces=np.where((m.face_normals@D)>1e-6)[0]
    l=np.array([-.28,-.50,.79])
    L=np.maximum(0,m.face_normals@l)
    cols=np.clip(rgb(color)*(0.68+0.4*L[:,None])+8,0,255).astype(np.uint8)
    for i in faces:
        a,b,c=p[m.faces[i]]
        x0,y0=np.ceil(np.minimum(np.minimum(a,b),c)[:2]).astype(int)
        x1,y1=np.floor(np.maximum(np.maximum(a,b),c)[:2]).astype(int)
        if x1<x0 or y1<y0:continue
        xx=np.arange(x0,x1+1)[None,:]-a[0];yy=np.arange(y0,y1+1)[:,None]-a[1]
        b=b-a;c=c-a
        det=b[0]*c[1]-c[0]*b[1]
        beta=(xx*c[1]-yy*c[0])/det; gamma=(yy*b[0]-xx*b[1])/det
        zz=a[2]+beta*b[2]+gamma*c[2]
        z=depth[y0:y1+1,x0:x1+1]
        mask=(beta>=-1.e-7)&(gamma>=-1.e-7)&(beta+gamma<=1.0000001)&(zz>z)
        z[mask]=zz[mask];pix[y0:y1+1,x0:x1+1][mask]=cols[i]
gray='#bacbd6';green='#139783';blue='#3075be';navy='#324e6c';orange='#e8a047'
drawpart(B,-16,gray)
drawpart(R,-16,'#8296ac')
drawpart(adapter,3,green)
drawpart(box(-12,-12,68.65,12,12,70.25),16,blue)
drawpart(cover,29,navy)
mask=depth>-1e8
im.paste(Image.fromarray(pix),(0,0),Image.fromarray((mask*255).astype(np.uint8)))
for y,x,t,detail,c in [(317,374,'Touch cap','Slip fit',navy),(396,363,'Blue TTP223','Pad up, pins off',blue),(492,389,'Raised frame','Replaces old lid',green),(700,378,'R2 shell','OLED relief',subtext)]:
    line([(x,y),(461,y)],c,1);rect(x-3,y-3,x+3,y+3,c,3)
    label(473,y-19,t,20,c,True);label(473,y+8,detail,17,subtext)
# Exact 2D slices at x = 5.75 mm
def point(y,z):return (948+8.45*y,793-(z-21)*8.45)
def drawsect(m,color):
    t=m.section(plane_normal=[1,0,0],plane_origin=[0.3,0,0])
    if t is not None:
        for poly in t.discrete:
            q=[point(y,z) for _,y,z in poly]
            dr.polygon([(round(x*S),round(y*S)) for x,y in q],fill=color)
            line(q,color)
drawsect(B,gray);drawsect(R,'#8199ac');drawsect(adapter,green);drawsect(cover,navy)
drawsect(sensor,blue);drawsect(chip,navy);drawsect(battery,orange)
for zz,yy,yt,tt,dt,col in [(69.25,11.7,312,'Blue board','Header removed',blue),(64.9,2.5,406,'6.05 mm nominal','Before wiring',subtext),(49,1.6,538,'Battery','33 x 21 x 5 mm',ink),(28,7,707,'R2 tray','Wider board slots',subtext)]:
    xx,v=point(yy,zz);line([(xx,v),(1108,v),(1131,yt),(1150,yt)],col)
    rect(xx-3,v-3,xx+3,v+3,col,3);label(1160,yt-22,tt,19,col,True);label(1160,yt+6,dt,16,subtext)
label(762,800,'Pack and board shown as solid blocks. Other boards omitted.',17,subtext)
label(48,880,'Fit depends on the wrapped pack, wiring and print tolerances. Test the assembly with a dummy pack first.',20,ink,True)
im.resize((W,H),Image.Resampling.LANCZOS).save(out/'Fit-guide.png')
(out/'Read first.txt').write_text((root/'8bit_updated'/'Read first.txt').read_text(encoding='utf-8-sig'),encoding='utf-8')
with zipfile.ZipFile(target,'a',compression=zipfile.ZIP_DEFLATED) as package:
    package.write(out/'Fit-guide.png','Auxiliaries/Assembly Guide/R2 Fit-guide.png')
    package.write(out/'Read first.txt','Auxiliaries/Assembly Guide/R2 Read first.txt')
