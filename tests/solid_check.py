"""Static oriented-box contact and coplanarity tests on the actual model JSON."""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from render import pose,mat,read,PACK

def inspect(model):
 bones=read(PACK/('models/'+model+'.json'))['minecraft:geometry'][0]['bones']
 _,_,transforms=pose(model=model)
 xyz=[];axes=[];radii=[];labels=[]
 for b in bones:
  g=b['name']
  for idx,c in enumerate(b.get('cubes',[])):
   m=transforms[g]@(mat(c['rotation'],c['pivot']) if 'pivot' in c else np.eye(4))
   r=np.array(c['size'])/2
   xyz.append(m[:3,:3]@(np.array(c['origin'])+r)+m[:3,3])
   axes.append(m[:3,:3].T);radii.append(r);labels.append(f'{g}#{idx}')
 p,R,h=map(np.array,(xyz,axes,radii))
 bounds=np.einsum('nji,nj->ni',abs(R),h)
 edges=[set()for _ in p]
 coplanar=[]
 for i,(a,x,u) in enumerate(zip(p,R,h)):
  for j in np.flatnonzero((abs(a-p[:i])<bounds[i]+bounds[:i]+.0005).all(axis=1)):
   b,y,v=p[j],R[j],h[j]
   dirs=np.vstack([x,y,np.cross(x[:,None,:],y[None,:,:]).reshape(-1,3)])
   dirs=dirs[np.linalg.norm(dirs,axis=1)>1e-7]
   dirs/=np.linalg.norm(dirs,axis=1)[:,None]
   gap=(np.abs(dirs@(a-b))-np.abs(dirs@x.T)@u-np.abs(dirs@y.T)@v).max()
   if gap<=.0005:
    edges[i].add(j);edges[j].add(i)
    if gap<-.0001 and abs(x-y).max()<1e-6 and np.any(abs(abs(x@(a-b))-abs(u-v))<1e-6):
     coplanar.append((labels[i],labels[j]))
 unseen=set(range(len(p)));groups=[]
 while unseen:
  component=set();queue=[unseen.pop()]
  while queue:
   k=queue.pop();component.add(k)
   queue.extend(edges[k]&unseen);unseen-=edges[k]
  groups.append(component)
 print(model,'components:',[len(g) for g in groups], 'co-oriented overlapping coplanar pairs:',coplanar)
 assert len(groups)==(1 if model=='main' else 2)
 assert not coplanar
for k in ('main','arm'):inspect(k)
print('PASS  Rest pose oriented-box contact graph and aligned-face checks.')
