"""Adapt the official player tracks. Extra drapery uses local Euler angles in degrees."""
from model import *

def sample(track,t):
    if not isinstance(track,dict):return track
    if 'post' in track:return track['post']
    times=sorted((float(k),v.get('post',v.get('pre')) if isinstance(v,dict) else v) for k,v in track.items())
    if t<=times[0][0]:return times[0][1]
    for (ta,va),(tb,vb) in zip(times,times[1:]):
        if t<=tb:
            return [a+(b-a)*(t-ta)/(tb-ta) if type(a)!=str and type(b)!=str else a for a,b in zip(va,vb)]
    return times[-1][1]
def key(t):return str(round(t,4))
def drape(name,anim):
    tr=anim.get('bones',{})
    if not any(g in tr for g in ['LeftLeg','RightLeg','UpBody']) or 'Root' not in tr and name not in ('jump','fly'):return
    # All new panels have their own hinges. Do not stack the old uniform skirt offset.
    tr.pop('Skirt',None)
    length=anim.get('animation_length',0)
    amp={'idle':1.6,'walk':3.1,'run':4.7,'sneak':2.1,'jump':2.3,'swim':3.2,'elytra_fly':1.7}.get(name,1.1)
    tracks={}
    def at(t,b,x=0,y=0,z=0):
        v=[round(a,3) for a in (x,y,z)]
        rb=tracks.setdefault(b,{})
        if length:rb.setdefault('rotation',{})[key(t)]=v
        else:rb['rotation']=v
    count=max(12,min(48,int(length*24))) if length else 0
    for j in range(count+1):
        phase=j/max(count,1); t=length*phase
        a=math.sin(phase*math.tau);b=math.cos(phase*math.tau)
        wave=math.sin(phase*math.tau*(2 if name in ('walk','sneak','run') else 1)-.7)
        at(t,'HairBackUpper',amp*wave*.46,0,-amp*.18*a)
        at(t,'HairBackLower',amp*(wave*.86-.29*b),amp*.31*a,amp*.39*b)
        fore=[];aft=[]
        for s,k,n in sides:
            ang=sample(tr.get(n+'Leg',{}).get('rotation',[0,0,0]),t)
            pitch,yaw,roll=[x if type(x)!=str else 0 for x in ang]
            front=min(106,max(0,-pitch)*.93);back=min(56,max(0,pitch)*1.06)
            if name in ('ride','ride_pig','sit','boat'):front+=4
            if name in ('sneaking','sneak'):front*=.9
            if name=='run':back+=11
            yaw=yaw if front>33 else yaw*.25
            if name in ('ride','ride_pig'):yaw*=.78
            fore.append(front);aft.append(back)
            at(t,'SkirtFront'+k,-front-amp*.34*(1+wave),yaw,roll*.65)
            at(t,'SkirtSide'+k,-front*.7+back*.58, yaw*.52,roll*.54-s*(abs(yaw)*.32+amp*(.5+.4*b)))
            at(t,'SkirtBack'+k,back+amp*.44*(1+wave),0,-s*amp*.34*a)
            at(t,'Train'+k,(amp*.68*(1-b)+back*.1),s*.56*a,s*amp*.33*b)
            at(t,'HairTendril'+k,amp*.73*wave,.5*a,s*amp*.4*b)
            at(t,'OuterLock'+k,amp*.58*(1+wave),0,s*amp*.6*a)
            at(t,'InnerLock'+k,amp*.32*(1+wave),0,s*amp*.32*b)
            at(t,'Earring'+k,amp*1.13*a,0,amp*.52*b)
        at(t,'SkirtPoint',-max(fore)*.94-amp*.41*(1+wave),0,amp*.42*a)
        at(t,'TrainCenter',max(aft)*.94+amp*.63*(1+wave),0,-amp*.49*a)
    tr.update(tracks)

def fit_silhouette(an):
    # The stock crouch folds the knee > 140 degrees through a floor-length train.
    # Use a half crouch, with planted feet and alternating flexion for movement.
    for keyname in ('sneaking','sneak'):
        tr=an[keyname]['bones'];still=keyname=='sneaking'
        tr['DownBody']={'rotation':[0,0,0]};tr['AllBody']={'position':[0,0,0]}
        tr['UpBody']={'rotation':[26,0,0]}
        tr['Head']={'rotation':[-20,0,0]}
        tr['LongHair']={'rotation':[20,0,0]}
        tr['Root']={'position':[0,-4.14,1.4]}
        for s,k,n in sides:
            def channel(fn):
                if still:return fn(0,0)
                return {key(i/24):vec(fn(s*math.cos(math.pi*i/12),s*math.sin(math.pi*i/12))) for i in range(25)}
            tr[n+'Leg']={'rotation':channel(lambda a,b:[-39-13*a-5*max(0,-b),-4*s,0])}
            tr[n+'LowerLeg']={'rotation':channel(lambda a,b:[78+9*max(0,-b),0,0])}
            tr[n+'Foot']={'rotation':channel(lambda a,b:[-39+13*a,0,0])}
            tr[n+'Arm']={'rotation':channel(lambda a,b:[-13+13*a,2*s,-6*s])}
            tr[n+'ForeArm']={'rotation':channel(lambda a,b:[-28+4*a,0,0])}
    # The existing foot and shin rotations are additive in the leg hierarchy.
    for s,k,n in sides:
        for keyname in ('run','jump','fly'):
            tr=an[keyname]['bones']
            sh=tr[n+'LowerLeg']['rotation']
            for v in sh.values() if isinstance(sh,dict) else [sh]:
                f=v['post'] if isinstance(v,dict) else v
                if isinstance(f[0],(float,int)) and f[0]>53:f[0]=round(53+(f[0]-53)*.35,4)
        tr=an['sit']['bones']
        tr[n+'Leg']={'rotation':[-86,0,0]}
        tr[n+'LowerLeg']={'rotation':[82,0,0]}
        tr[n+'Foot']={'rotation':[4,0,0]}
        tr[n+'Arm']={'rotation':[-13,0,0]};tr[n+'ForeArm']={'rotation':[-56,0,0]}
        for keyname in ('ride','ride_pig','boat'):
            tr=an[keyname]['bones']
            tr[n+'Leg']={'rotation':[-82,-23*s if keyname!='boat' else -4*s,0]}
            tr[n+'LowerLeg']={'rotation':[78,0,0]}
            tr[n+'Foot']={'rotation':[4,0,0]}

def plant_boots(an):
    """Solve the vertical offset against every corner of both soles in neutral view."""
    from rig_math import mat
    import numpy as np
    from itertools import product
    corners={}
    for k in ['BootL','BootR']:
        pts=[]
        for c in bones[k]['cubes']:
            p=np.array(c['origin'])+np.array(list(product([0,1],repeat=3)))*c['size']
            if 'rotation'in c:
                M=mat(c['rotation'],c['pivot']);p=p@M[:3,:3].T+M[:3,3]
            pts.extend(p)
        corners[k]=np.column_stack([pts,np.ones(len(pts))])
    for name in ['walk','sneak','sneaking','run']:
        a=an[name];length=a.get('animation_length',0);tr=a['bones']
        results={}
        count=round(length*96)
        for i in range(count+1):
            t=round(length*i/max(1,count),4)
            def at(node,channel):
                raw=sample(tr.get(node,{}).get(channel,[0,0,0]),t)
                return np.array([float(v) if type(v)!=str else 0. for v in raw])
            def evaluate(node):
                b=bones[node];local=mat(at(node,'rotation')+b.get('rotation',[0,0,0]),b['pivot'],at(node,'position'))
                return evaluate(b['parent'])@local if 'parent'in b else local
            floor=min((pts@evaluate(k)[1]).min() for k,pts in corners.items())
            goal=0 if name!='run' else max(0,floor-.08)**1.15*.76
            pos=at('Root','position');pos[1]+=goal-floor
            results[key(t)]=vec(pos)
        tr['Root']['position']=results if count else results['0.0']

def motions():
    idx={}
    for typ in ['main','arm','fp_arm','extra']:
        file=typ.replace('_','.')+'.animation.json';idx[typ]='animations/'+file
        d=read(T/file);an=d['animations']
        if typ=='main':
            fit_silhouette(an)
            plant_boots(an)
            # These two unbound channels are present even in the stock 2.6.5 sample.
            an['ride_pig']['bones'].pop('LongHead')
            an['passenger$touhou_little_maid:maid']['bones'].pop('clothe')
            for k in ('parallel0','parallel1'): an[k]={'loop':True}
            # Keep stock pitch correction. Limit lateral/vertical kick on a longer cut.
            pp=an['pre_parallel0']['bones']['MLongHair']['rotation']
            pp[0]='0.38*('+pp[0]+')';pp[2]='0.22*('+pp[2]+')'
            an['pre_parallel1']={'loop':True,'animation_length':4,'bones':{'Blink':{'position':{
                '0.0':[0,0,0],'2.43':[0,0,0],'2.46':[0,0,-.08],'2.57':[0,0,-.08],'2.6':[0,0,0],'4.0':[0,0,0]}}}}
            an['sleep']['bones']['Blink']={'position':[0,0,-.08]}
            for name,anim in an.items():drape(name,anim)
        elif typ=='extra':
            for name,anim in an.items():drape(name,anim)
        if typ!='fp_arm':
            # Original sleeves start at 18 degrees. Preserve the old angle in hand gestures.
            for name,anim in an.items():
                if typ=='main' and name not in ['swing_hand','swing_offhand','use_mainhand','use_offhand']:continue
                for s,k,n in sides:
                    tr=anim.get('bones',{}).get(n+'Arm',{})
                    if 'rotation' not in tr:continue
                    def adapt(v):
                        if type(v)==dict:
                            for key,x in v.items():
                                if key!='lerp_mode':adapt(x)
                        elif isinstance(v,list) and len(v)==3:
                            v[2]=round(v[2]-s*9.3,5) if type(v[2])!=str else '('+v[2].rstrip('; ')+')'+('%+.1f'%(-s*9.3))
                    adapt(tr['rotation'])
        save(PACK/idx[typ],d)
    return idx
