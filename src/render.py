"""Read only the exported JSON/PNG. Render orthographic views, or sample a pose.
Usage: python3 src/render.py quick | proof | all
"""
from model import ROOT, PACK, read
from motion import sample
from functools import lru_cache
from pathlib import Path
import ctypes as ct, numpy as np, math,sys,subprocess,tempfile
from PIL import Image,ImageDraw,ImageFont,ImageFilter
OUT=ROOT/'previews'; OUT.mkdir(exist_ok=True)
temp=tempfile.TemporaryDirectory()
def raster():
    lib=Path(temp.name)/'raster.so'
    subprocess.run(['g++','-shared','-O3','-fPIC','-std=c++17',str(ROOT/'src/raster.cpp'),'-o',str(lib)],check=True)
    draw=ct.CDLL(str(lib)).draw
    p=ct.c_void_p;i=ct.c_int;f=ct.c_float
    draw.argtypes=[p,i,p,i,i,i,f,f,f,p,i,p];draw.restype=None
    return draw
texture=np.array(Image.open(PACK/'textures/default.png').convert('RGBA'))
actors=read(PACK/'animations/main.animation.json')['animations']
from rig_math import mat
# face top left, vector to the right, vector down, outward normal
dirs={
'north':([0,1,0],[1,0,0],[0,-1,0],[0,0,-1]),
'south':([1,1,1],[-1,0,0],[0,-1,0],[0,0,1]),
'east': ([0,1,1],[0,0,-1],[0,-1,0],[-1,0,0]),
'west': ([1,1,0],[0,0,1],[0,-1,0],[1,0,0]),
'up':   ([1,1,0],[-1,0,0],[0,0,1],[0,1,0]),
'down': ([1,0,1],[-1,0,0],[0,0,-1],[0,-1,0])}
def pose(anim='',t=0,overrides=None,model='main'):
    bones=read(PACK/('models/'+model+'.json'))['minecraft:geometry'][0]['bones']
    M={None:np.eye(4)};rows=[];groups=[]
    clip=actors.get(anim,{}).get('bones',{})
    for bone in bones:
        n=bone['name']; chan=clip.get(n,{})
        def at(k,default=0):
            v=sample(chan.get(k,[default]*3),t)
            if type(v)!=list:v=[v]*3
            return np.array([float(x) if not isinstance(x,str) else (10 if x.startswith('10+') else -10 if x.startswith('-10-') else 12.5 if x.startswith('12.5-') else default) for x in v])
        rot=at('rotation')+bone.get('rotation',[0,0,0])+(overrides or {}).get(n,[0,0,0])
        M[n]=M[bone.get('parent')]@mat(rot,bone['pivot'],at('position'),at('scale',1))
        for c in bone.get('cubes',[]):
            mc=M[n]
            if 'rotation' in c:mc=mc@mat(c['rotation'],c['pivot'])
            R=mc[:3,:3]
            S=np.array(c['size'])
            for f,(p,u,v,N) in dirs.items():
                uv=c['uv'][f];rows.append([*(R@(S*p+c['origin'])+mc[:3,3]),*(R@(S*u)),*(R@(S*v)),*(R@N),*uv['uv'],*uv['uv_size']]);groups.append(n)
    return np.array(rows,dtype=np.float32),groups,M
def render(q,yaw=0,el=0,wh=(720,1440),zoom=31,center=(0,21.4,0),samples=48,ss=1,shadow=True,bg=True):
    global engine
    if 'engine' not in globals():engine=raster()
    w,h=wh;dst=np.zeros((h*ss,w*ss,4),np.uint8)
    p=np.ascontiguousarray(q,dtype=np.float32);c=np.array(center,dtype=np.float32)
    engine(p.ctypes.data,len(p),texture.ctypes.data,len(texture),w*ss,h*ss,math.radians(yaw),math.radians(el),zoom*ss,c.ctypes.data,samples,dst.ctypes.data)
    im=Image.fromarray(dst)
    if ss!=1:im=im.resize(wh,Image.Resampling.LANCZOS)
    if not bg:return im
    base=Image.new('RGB',wh,(246,246,253))
    if shadow:
        mask=Image.new('L',wh);d=ImageDraw.Draw(mask)
        y=h*.5+center[1]*zoom*math.cos(math.radians(el))
        for r,a,b in [(7,30,.8),(4,52,.58),(3,70,.41)]:
            d.ellipse((w/2-r*zoom,y-zoom*b,w/2+r*zoom,y+zoom*b),fill=a)
        base.paste((95,93,139),(0,0,w,h),mask.filter(ImageFilter.GaussianBlur(zoom*.31)))
    base.paste(im,(0,0),im)
    return base
angles={'front':(0,0),'side':(90,0),'back':(180,0),'right':(-90,0),'three_quarter':(34,7)}
def sheet(full):
    q,_,_=pose()
    ratio=2 if full else 1
    w,h=464*ratio,1024*ratio
    grid=Image.new('RGB',(w*4,h))
    for i,(name,(yaw,el)) in enumerate(angles.items()):
        im=render(q,yaw,el,(w,h),21.8*ratio,samples=96 if full else 20,ss=2 if full else 1)
        if full:im.save(OUT/(name+'.png'))
        if i<4:grid.paste(im,(i*w,0))
        else:im.save(OUT/'three_quarter.png')
    grid.save(OUT/'views.png')
if __name__=='__main__' and sys.argv[-1]=='quick':sheet(False)
def grid(manifest,cols,w=350,h=490,samples=10):
    im=Image.new('RGB',(cols*w,((len(manifest)+cols-1)//cols)*h),(246,246,253))
    font=ImageFont.truetype('DejaVuSansMono.ttf',14)
    for i,item in enumerate(manifest):
        a,t,az,el,*rest=item
        q,g,m=pose(a,t,*rest)
        pts=q[:,:3]
        s,c=math.sin(math.radians(az)),math.cos(math.radians(az))
        u,v=math.sin(math.radians(el)),math.cos(math.radians(el))
        r=np.array([c,0,s]);d=np.array([s*u,-v,-c*u]);k=np.cross(r,d)
        lo,hi=pts.min(axis=0),pts.max(axis=0)
        C=(lo+hi)/2;zoom=min((w-24)/np.ptp(pts@r),(h-52)/np.ptp(pts@d))
        for V in [r,d]:C=C+V*(((pts@V).min()+(pts@V).max())/2-C@V)
        tile=render(q,az,el,(w,h-26),zoom,C,samples=samples,shadow=False)
        ox,oy=i%cols*w,i//cols*h;im.paste(tile,(ox,oy))
        ImageDraw.Draw(im).text((ox+12,oy+h-23),'%02d   %s   %.2fs   %d°'%(i+1,a or ('FP' if len(rest)>1 else 'Head'),t,az),fill='#404b6a',font=font)
    return im
def checks():
    return [('idle',.7,26,3),('walk',0,56,4),('run',.08,65,4),('sneaking',0,-33,7),('sneak',.5,61,0),('jump',.25,-31,5),('ride',0,36,3),('sit',0,-75,0),('',0,0,2,{'Head':[0,45,0]}),('',0,34,2,{'Head':[20,-20,0]}),('sleep',.15,55,4),('',0,16,12,None,'arm')]
if __name__=='__main__' and sys.argv[-1]=='proof':grid(checks(),4).save(OUT/'proof.png')
def more():
    return [('idle',0,0,0),('pre_parallel1',2.5,18,2),('walk',.26,-35,4),('run',.45,130,8),
            ('swing_hand',.16,-40,0),('swing_offhand',.16,40,0),('use_mainhand',.22,-50,0),('use_offhand',.22,50,0),
            ('swim',.25,40,25),('elytra_fly',.1,45,24),('boat',0,48,5),('jump',.6,122,3)]
def turn():
    frames=[]
    q,_,_=pose()
    for i in range(72):
        im=render(q,i*5,3,(440,880),18.8,samples=36,ss=1)
        frames.append(im)
    # One palette across views avoids flashing between rotations.
    sample=Image.new('RGB',(440*6,880))
    for i in range(6):sample.paste(frames[i*12+2],(i*440,0))
    pal=sample.quantize(256,method=Image.Quantize.MEDIANCUT)
    frames=[i.quantize(palette=pal,dither=Image.Dither.NONE) for i in frames]
    frames[0].save(OUT/'turntable.gif',save_all=True,append_images=frames[1:],duration=[640 if i in (0,36) else 70 for i in range(72)],loop=0,optimize=False)
if __name__=='__main__' and sys.argv[-1]=='all':
    sheet(True)
    print('Rendered orthographic set',flush=True)
    grid(checks(),4,w=430,h=620,samples=36).save(OUT/'proof.png')
    grid(more(),4,w=430,h=620,samples=36).save(OUT/'actions.png')
    q,_,_=pose()
    render(q,13,2,(1240,1100),82,(0,36.8,-.3),samples=84,ss=2,shadow=False).save(OUT/'portrait.png')
    turn()

def walk():
    # One walk cycle at the 1s period of the official clip. No environment or items.
    frames=[]
    for i in range(24):
        q,_,_=pose('walk',(i%24)/24)
        frames.append(render(q,39,4,(450,880),18.65,samples=44,ss=1,shadow=True))
    colors=Image.new('RGB',(450*4,880))
    for i in range(4):colors.paste(frames[i*6],(450*i,0))
    pal=colors.quantize(256,method=Image.Quantize.MEDIANCUT)
    frames=[i.quantize(palette=pal,dither=Image.Dither.NONE) for i in frames]
    frames[0].save(OUT/'walk.gif',save_all=True,append_images=frames[1:],duration=[40,40,40,40,40,50]*4,loop=0,optimize=False)
if __name__=='__main__' and sys.argv[-1] in ('all','walk'):walk()
