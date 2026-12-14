"""Offline validation of the concrete Bedrock 1.12 / 1.8 + YSM 2.6.5 spec 2 subset emitted here."""
from pathlib import Path, PurePosixPath
import json, zipfile, hashlib, math, re, sys, io,base64
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from model import PACK,rig,T,add,sub
from render import pose
if not __debug__:raise SystemExit('Run without -O')
def pairs(kvs):
 z=dict(kvs);assert len(z)==len(kvs),'duplicate key';return z
def num(v):return type(v) in (int,float) and math.isfinite(v)
def vec(v,n=3):return isinstance(v,list) and len(v)==n and all(map(num,v))
def scan(v):
 if isinstance(v,dict):
  for x in v.values():scan(x)
 elif isinstance(v,list):
  for x in v:scan(x)
 elif isinstance(v,float):assert math.isfinite(v)
def parse(p):
 b=p.read_bytes();assert not b.startswith(b'\xef\xbb\xbf')
 obj=json.loads(b.decode('utf8'),object_pairs_hook=pairs);scan(obj);return obj
def approx(a,b):
 if type(a)==dict:return a.keys()==b.keys() and all(approx(a[k],b[k])for k in a)
 if type(a)==list:return len(a)==len(b) and all(approx(x,y) for x,y in zip(a,b))
 if num(a):return num(b) and abs(a-b)<1e-6
 return a==b
def validpath(p):
 return str(PurePosixPath(p))==p and not(p.startswith('/') or '\\'in p or ':'in p or '..'in p.split('/'))
def files():
 idx=parse(PACK/'ysm.json');assert idx['spec']==2 and idx['metadata']['name']
 assert set(idx)=={'spec','metadata','properties','files'}
 props=idx['properties'];p=idx['files']['player']
 assert all(props[k]==.7 for k in ['height_scale','width_scale'])
 assert set(p['model'])=={'main','arm'} and set(p['animation'])=={'main','arm','fp_arm','extra'}
 assert p['texture']==['textures/'+props['default_texture']+'.png'] and props['preview_animation']=='idle'
 assert p['animation_controllers']==[]
 expected=['ysm.json',*p['model'].values(),*p['animation'].values(),*p['texture']]
 fs=[x.relative_to(PACK).as_posix() for x in PACK.rglob('*') if x.is_file()]
 assert sorted(fs)==sorted(expected) and len(set(x.lower() for x in fs))==len(fs)
 for path in fs:assert validpath(path) and not(PACK/path).is_symlink()
 zpath=ROOT/'dist'/f'{PACK.name}.zip'
 with zipfile.ZipFile(zpath) as z:
  assert z.testzip() is None and sorted(z.namelist())==sorted(fs)
  for k in z.infolist():
   assert validpath(k.filename) and not k.is_dir() and not(k.flag_bits&1)
   assert z.read(k)==(PACK/k.filename).read_bytes()
 print('PASS  YSM spec 2, UTF-8, exact path closure, ZIP CRC + byte comparison:',len(fs),'files')
 print('SHA256',hashlib.sha256(zpath.read_bytes()).hexdigest(),zpath.name)
 img=Image.open(PACK/p['texture'][0]);img.load()
 assert img.format=='PNG' and img.mode=='RGBA' and img.size==(512,512)
 assert len(img.getcolors(1<<24))>=90
 return p,np.array(img),props
idx,tex,props=files()
def geometry(k):
 obj=parse(PACK/idx['model'][k])
 assert obj['format_version']=='1.12.0' and len(obj['minecraft:geometry'])==1
 g=obj['minecraft:geometry'][0];d=g['description']
 assert d['identifier']=='geometry.chihaya_anon.'+k and vec(d['visible_bounds_offset'])
 H,W,_=tex.shape
 assert [d['texture_width'],d['texture_height']]==[W,H]
 bs={b['name']:b for b in g['bones']};assert len(bs)==len(g['bones'])
 seen=np.zeros((H,W),bool);count=0
 rootnames={n for n,b in bs.items() if 'parent' not in b}
 assert rootnames==({'Root'} if k=='main' else {'LeftArm','RightArm'})
 for b in rig(k):
  actual=bs[b['name']]; assert b.get('parent')==actual.get('parent') and b['pivot']==actual['pivot'],b['name']
  if b['name'] not in ('LeftArm','RightArm'):assert b.get('rotation')==actual.get('rotation')
 if k=='main':assert bs['ViewLocator']['parent']=='Head'
 for name,b in bs.items():
  assert re.fullmatch('[A-Za-z0-9_]+',name) and vec(b['pivot']) and vec(b.get('rotation',[0]*3))
  assert set(b)<={'name','parent','pivot','rotation','cubes'}
  ancestors=set();n=name
  while n:
   assert n in bs and n not in ancestors
   ancestors.add(n);n=bs[n].get('parent')
  for c in b.get('cubes',[]):
   count+=1
   assert set(c) in ({'origin','size','uv'},{'origin','size','uv','pivot','rotation'})
   for key in set(c)-{'uv'}:assert vec(c[key])
   assert min(c['size'])>0
   assert set(c['uv'])=={'north','south','east','west','up','down'}
   for f in c['uv'].values():
    assert set(f)=={'uv','uv_size'} and all(vec(v,2)for v in f.values())
    x,y=f['uv'];w,h=f['uv_size']
    assert min(x,y,w,h)>0 and x+w<W and y+h<H
    padded=seen[y-1:y+h+1,x-1:x+w+1]
    assert not padded.any(),(name,f)
    padded[:]=True
    assert (tex[y-1:y+h+1,x-1:x+w+1,3]==255).all()
    tile=tex[y:y+h,x:x+w]
    assert np.array_equal(np.pad(tile,((1,1),(1,1),(0,0)),mode='edge'),tex[y-1:y+h+1,x-1:x+w+1])
 if k=='main':assert (seen==(tex[:,:,3]==255)).all()
 print(f'PASS  {k}: {len(bs)} bones, {count} cuboids, {count*6} unique islands, 1 px gutter each edge')
 return bs,g
main,g1=geometry('main');arm,g2=geometry('arm')
for side,s in [('Left',1),('Right',-1)]:
 delta=sub(arm[side+'Arm']['pivot'],main[side+'Arm']['pivot'])
 assert delta==[-2.25*s,-1.25,0] and 'rotation' not in arm[side+'Arm']
 for n,b in arm.items():
  a=n
  while 'parent' in arm[a]:a=arm[a]['parent']
  if a!=side+'Arm':continue
  assert add(main[n]['pivot'],delta)==b['pivot']
  source=main[n].get('cubes',[]);cubes=b.get('cubes',[])
  assert len(source)==len(cubes)
  for x,y in zip(source,cubes):
   assert {k:add(v,delta) if k in ('origin','pivot')else v for k,v in x.items()}==y
manifest=parse(ROOT/'src/parts.json')
assert [p['bone']for p in manifest if p['material']=='stripe']==['SleeveL']
assert [p['bone']for p in manifest if p['material']=='belly']==['UpperBody']
for b,has in [('SleeveL',True),('SleeveR',False)]:
 found=False
 for c in main[b]['cubes']:
  for f in c['uv'].values():
   x,y=f['uv'];w,h=f['uv_size'];t=tex[y:y+h,x:x+w]
   found|=bool(((t[:,:,0]>220)&(t[:,:,1]>199)&(t[:,:,2]<180)).any())
 assert found==has
print('PASS  First-person pivots, full source cube/UV comparison, one yellow sleeve, abdomen material')
def atom(v):
 if num(v):return
 assert type(v)==str and v.strip() and v.count('(')==v.count(')') and ';)' not in v,v
def vector(v):
 if type(v)!=list:return atom(v)
 assert len(v)==3
 for a in v:atom(a)
def test_anims():
 ids={}
 for typ,f in idx['animation'].items():
  content=parse(PACK/f);assert content['format_version']=='1.8.0'
  an=content['animations'];ids[typ]=set(an)
  assert ids[typ]==set(parse(T/Path(f).name)['animations'])
  refs=set();nkeys=0
  for name,a in an.items():
   assert set(a)<={'loop','animation_length','bones','timeline'}
   assert a.get('loop',False) in [True,False,'hold_on_last_frame']
   duration=a.get('animation_length',1e6)
   assert num(duration) and duration>=0
   for time,elem in a.get('timeline',{}).items():
    assert float(time)>=0
    for s in elem if isinstance(elem,list) else [elem]:atom(s)
   for bone,b in a.get('bones',{}).items():
    refs.add(bone)
    assert set(b)<={'rotation','position','scale'}
    for ch,seq in b.items():
     if type(seq)!=dict:vector(seq);continue
     assert len(set(map(float,seq)))==len(seq)
     for key,frame in seq.items():
      nkeys+=1;assert 0<=float(key)<=duration+.0001
      if type(frame)==dict:
       assert set(frame)<={'pre','post','lerp_mode'} and 'post'in frame
       assert frame.get('lerp_mode','linear') in ('linear','catmullrom')
       for side in set(frame)-{'lerp_mode'}:vector(frame[side])
      else:vector(frame)
  missing=refs-(arm if typ=='fp_arm' else main).keys();assert not missing,missing
  print(f'PASS  {f}: {len(an)} entries, {len(refs)} referenced groups, {nkeys} timed samples')
 required='idle walk run sneaking sneak jump swing_hand swing_offhand use_mainhand use_offhand swim ride sleep elytra_fly'.split()
 assert set(required)<=ids['main'] and set(props['extra_animation'])==ids['extra']
 return ids,required
ids,required=test_anims()
def blockbench(k,geo,anim):
 name='chihaya_anon'+('_arm' if k=='arm' else '')
 bb=parse(ROOT/'editable'/(name+'.bbmodel'))
 assert bb['meta']['model_format']=='bedrock'
 assert len(bb['groups'])==len(geo['bones'])
 assert len(bb['elements'])==sum(len(b.get('cubes',[]))for b in geo['bones'])
 assert set(v['name'] for v in bb['animations'])==anim
 png=base64.b64decode(bb['textures'][0]['source'].split(',')[1])
 assert np.array_equal(np.array(Image.open(io.BytesIO(png)).convert('RGBA')),tex)
 rt=parse(ROOT/'tests'/('roundtrip_'+k+'.json'))['minecraft:geometry'][0]
 assert approx(geo['description'],rt['description'])
 assert approx({b['name']:b for b in geo['bones']},{b['name']:b for b in rt['bones']})
 print('PASS  Saved BB project + offline roundtrip snapshot:',name,len(anim),'animation entries')
if '--pack-only' not in sys.argv:
 blockbench('main',g1,ids['main']|ids['arm']|ids['extra'])
 blockbench('arm',g2,ids['fp_arm'])
def bounds():
 from render import actors
 q,groups,_=pose();p=q[:,:3];lo,hi=p.min(axis=0),p.max(axis=0)
 print('Bind min/max',np.round(lo,3),np.round(hi,3))
 assert abs(lo[1])<1e-6
 for n in ['BootL','BootR']:assert p[np.array(groups)==n,1].min()==0
 d=g1['description'];r=d['visible_bounds_width']*8;v=d['visible_bounds_height']*8
 cnt=0;mx=np.zeros(3);ground={}
 for name in required+['boat','sit','pre_parallel1']:
  clip=actors[name]
  n=round(clip.get('animation_length',0)*96)+1 if name in ['walk','run','sneak'] else 13 if 'animation_length'in clip else 1
  for t in np.linspace(0,clip.get('animation_length',0),n):
   q,groups,m=pose(name,t);assert np.isfinite(q).all()
   lo=q[:,:3]+np.minimum(0,q[:,3:6])+np.minimum(0,q[:,6:9])
   hi=q[:,:3]+np.maximum(0,q[:,3:6])+np.maximum(0,q[:,6:9])
   rel=np.abs(np.vstack((lo,hi))-np.array(d['visible_bounds_offset'])*16)
   if name in ['walk','run','sneak','sneaking']:
    ground.setdefault(name,[]).append(float(lo[:,1].min()))
   mx=np.maximum(mx,rel.max(axis=0))
   assert (rel<=[r,v,r]).all(),(name,t,rel.max(axis=0))
   cnt+=1
 for name,test in ground.items():
  print('Foot range',name,len(test),round(min(test),4),round(max(test),4))
  assert min(test)>-.16 and (name=='run' or max(test)<.16)
 print('PASS  Both boot soles at zero, sampled motion bounds:',cnt,'poses, max offset',mx.round(3),'limit',[r,v,r])
bounds()
print('PASS  Static checks only. No Minecraft session, YSM engine or MoLang runtime.')
