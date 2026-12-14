"""Character in absolute Bedrock bind coordinates. +X is the wearer's left, -Z is forward."""
from pathlib import Path
import json, math, copy
ROOT=Path(__file__).resolve().parents[1]
T=ROOT/'src/template'
PACK=ROOT/'pack/chihaya_anon_mygo'
def read(p): return json.loads(p.read_text(encoding='utf-8'))
def save(p,obj): p.write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,indent=2)+'\n',encoding='utf8')
def vec(v):return [round(float(x),5) for x in v]
def add(a,b):return vec(x+y for x,y in zip(a,b))
def sub(a,b):return vec(x-y for x,y in zip(a,b))
def rig(k):return read(T/(k+'_rig.json'))['minecraft:geometry'][0]['bones']
bones={b['name']:b for b in rig('main')}
parts=[]
def bone(name,parent,pivot):
    assert name not in bones and parent in bones
    bones[name]=dict(name=name,parent=parent,pivot=vec(pivot))
    return name
def box(g,mat,x,y,z,w,h,d,r=None,p=None):
    # centers in model space, with optional offset hinge
    assert min(w,h,d)>0
    c=dict(origin=vec([x-w/2,y-h/2,z-d/2]),size=vec([w,h,d]))
    if r and any(r):c.update(pivot=vec(p or (x,y,z)),rotation=vec(r))
    bones[g].setdefault('cubes',[]).append(c)
    parts.append((g,mat,c))
def span(g,m,x,lo,hi,z,w,d,r=None,p=None):
    box(g,m,x,(lo+hi)/2,z,w,hi-lo,d,r,p)
sides=[(1,'L','Left'),(-1,'R','Right')]

def foundation():
    bone('ViewLocator','Head',[0,36.47,-3.53])
    span('Head','face',0,34.06,40.83,-.27,8,6.62)
    # A second flat skin surface just inside the face switches on blink.
    bone('Blink','Face',[0,36.4,-3.58])
    box('Blink','closed',0,36.45,-3.493,7.5,2.5,.09)
    span('AllHead','neck',0,31.75,34.57,0,2.31,2.35)
    bone('JacketBody','UpperBody',[0,26,0])
    span('UpperBody','skin',0,20.75,24.59,0,5.39,3.51)
    span('UpperBody','belly',0,23.38,26.46,-.035,5.05,3.59)
    span('JacketBody','blue',0,25.99,31.87,.11,5.93,3.83)
    span('JacketBody','skin',0,29.57,32.28,-.27,4.23,3.6)
    for s,k,n in sides:
        a=n+'Arm'
        bones[a]['rotation']=[0,0,-8.7*s]
        g=bone('Sleeve'+k,a,[s*4.125,31,0])
        span(g,'stripe' if s>0 else 'blue',s*4.25,24.99,32.03,0,2.91,3.36)
        g=bone('LowerSleeve'+k,n+'ForeArm',[s*4.125,25.075,0])
        span(g,'blue',s*4.23,20.29,25.29,0,3.07,3.51)
        span(n+'Hand','palm',s*4.16,18.15,20.07,0,1.83,2.17)
        span(n+'Leg','lining',s*1.89,16.59,21.68,0,3.42,3.86)
        span(n+'Leg','leg',s*1.86,11.56,16.75,0,3.04,3.21)
        span(n+'LowerLeg','shin',s*1.85,6.74,11.94,0,2.72,2.97)
        bone('Boot'+k,n+'Foot',[s*1.85,2.5,0])
        span('Boot'+k,'boot',s*1.85,1.03,3.29,.13,3.03,3.21)
        span(n+'LowerLeg','leather',s*1.85,2.46,7.25,0,2.91,3.12)
        span('Boot'+k,'sole',s*1.85,0,1.19,-2.53,3.28,3.1)
        span('Boot'+k,'sole',s*1.85,0,1.95,1.02,3.09,1.72)

def first_person():
    # Anchor each subtree to its first-person shoulder, using the official offset.
    arms=[]
    template={b['name']:b for b in rig('arm')}
    for s,k,n in sides:
        top=n+'Arm'
        delta=sub(template[top]['pivot'],bones[top]['pivot'])
        selected={top}
        for name,b in bones.items():
            if b.get('parent') in selected and (not name.endswith('Locator') or name in template):
                selected.add(name)
            if name not in selected:continue
            z=copy.deepcopy(b)
            if name==top:z.pop('parent');z.pop('rotation')
            if name in template and 'parent' in template[name]:z['parent']=template[name]['parent']
            z['pivot']=add(z['pivot'],delta)
            for c in z.get('cubes',[]):
                for key in ['origin','pivot']:
                    if key in c:c[key]=add(c[key],delta)
            arms.append(z)
    return arms
if __name__=='__main__':
    foundation()
    for data in (list(bones.values()),first_person()):
        assert json.loads(json.dumps(data))==data
        assert all(any(j['name']==b['parent'] for j in data) for b in data if 'parent'in b)
        print('Base layout',len(data),'bones',sum(len(b.get('cubes',[]))for b in data),'solids')
    assert bones['Head']['cubes'][0]['origin'][2]==-3.58 and bones['LeftArm']['pivot'][0]>0

def hair():
    cap=bone('HairCap','Hair',[0,38,0])
    f=bone('HairFringe','Hair',[0,40,-3.6])
    # Three crown terraces and a darker underlayer below the broken fringe
    for w,lo,hi,z,d,m in [(10.05,37.64,40.04,.33,8.24,'rose'),(9.13,39.98,40.96,.29,7.56,'rose'),
                          (7.73,40.84,41.94,.34,6.27,'pink'),(5.17,41.84,42.8,.24,4.84,'lightpink')]:
        span(cap,m,0,lo,hi,z,w,d)
    span(f,'shadehair',0,38.16,40.09,-3.68,8.9,.47)
    # Free-set bangs, in discontinuous pairs instead of a mirrored fringe
    for i,(x,w,t,b,z,dx) in enumerate([
        (-4.57,1.01,39.59,37.19,-3.98,-.17),(-3.74,1.16,40.87,37.41,-4.08,-.22),
        (-2.61,1.16,40.01,38.47,-4.17,-.23),(-1.55,1.19,40.79,38.29,-4.03,.14),
        (-.62,1.25,40.93,37.92,-4.18,.08),(.23,1.37,41.05,38.23,-4.07,-.28),
        (1.43,1.34,40.97,38.24,-4.23,-.21),(2.63,1.21,40.75,38.53,-4.05,.14),
        (3.55,1.18,40.18,37.63,-4.13,.21),(4.42,1.03,39.62,37.42,-3.94,.13)]):
        m=['rose','pink','lightpink','rose','pink'][i%5]
        span(f,m,x,b,t,z,w,.91)
        if i in [0,1,3,4,5,6,7,8]:
            span(f,m,x+dx,b-[.25,.38,.45,.64,.56,1.45,.61,.78,.41,.43][i],b+.33,z+.055,w*.68,.84)
    span(f,'lightpink',-.89,38.02,39.72,-4.66,.43,.25)
    span(f,'pink',-1.01,37.52,38.31,-4.59,.32,.28)
    span(f,'pink',.91,39.91,41.92,-3.26,2.72,.93)
    span(f,'rose',-1.74,39.96,41.83,-3.14,2.41,.9)
    upper=bone('HairBackUpper','LongHair',[0,35.56,4.87])
    lower=bone('HairBackLower',upper,[0,29.92,4.89])
    span(cap,'shadehair',0,33.65,39.31,3.55,9.59,2.04)
    span(cap,'rose',0,36.92,41.07,3.21,7.82,1.88)
    span(cap,'pink',0,38.29,41.75,3.31,6.68,1.86)
    span(upper,'shadehair',0,28.61,37.82,3.97,9.49,2.03)
    span(lower,'shadehair',0,24.54,29.91,4.35,8.94,1.36)
    # Central cascade and graduated stepped tips
    for i,(x,w,hi,lo,z) in enumerate([(-3.97,1.85,39.16,24.88,4.69),(-2.51,1.86,40.52,24.15,4.96),
            (-.17,2.86,41.03,23.42,5.11),(2.05,1.89,40.74,24.12,4.95),(3.66,1.83,39.98,24.97,4.72)]):
        m=['rose','pink','pink','lightpink','rose'][i]; cut=29.72+.22*(i%3)
        span(upper,m,x,cut,hi,z,w,1.25)
        span(lower,m,x+.07,lo+1.27,cut+.23,z+.16,w+.08,1.2)
        span(lower,m,x+.11,lo+.47,lo+1.83,z+.32,w*.83,1)
        span(lower,m,x+.24,lo,lo+.63,z+.27,w*.56,.85)
    for s,k,n in sides:
        g=bone('HairSide'+k,'Hair',[s*4.4,36.4,-2.83])
        span(cap,'rose',s*4.49,37.38,39.67,-.08,1.57,6.87)
        span(cap,'pink',s*4.27,38.73,40.86,.16,1.03,5.97)
        span(cap,'pink',s*4.56,34.3,39.44,2.36,1.22,3.19)
        span(cap,'rose',s*4.18,34.13,36.96,1.16,.95,2.27)
        span(cap,'pink',s*4.83,36.86,39.58,-2.79,.98,1.69)
        span(cap,'skin',s*4.04,35.31,37.36,-.85,.92,1.72)
        span(cap,'ear',s*4.49,35.63,37.08,-.93,.24,1.07)
        span(g,'rose',s*4.29,34.24,38.44,-2.83,1.34,1.48)
        span(g,'pink',s*4.09,34.92,37.87,-3.86,1.02,1.09)
        span(g,'pink',s*3.93,34.41,35.36,-3.99,1.33,1.01)
        span(g,'lightpink',s*3.41,34.36,34.96,-4.12,.7,.88)
        span(g,'rose',s*4.57,34.18,35.31,-3.18,.62,1.17)
        tip=bone('HairTendril'+k,g,[s*4.25,34.66,-3.12])
        for x,y0,y1,z,w,d,m in [(4.18,32.48,34.51,-3.11,1.16,1.04,'rose'),(4.59,30.26,32.72,-3.18,.88,.87,'pink'),
                              (4.41,29.93,31.29,-3.38,.73,.73,'pink'),(3.96,29.92,30.35,-3.44,.61,.6,'lightpink')]:
            span(tip,m,s*x,y0+(s<0)*.16,y1+.1,z,w,d)
        # Earrings forward of the lower face frame, attached to earlobes
        e=bone('Earring'+k,'Head',[s*4.71,35.6,-1.64])
        span(e,'metal',s*4.81,35.28,35.78,-1.65,.46,.44)
        span(e,'metal',s*5.02,34.12,35.48,-1.73,.16,.19)
        span(e,'sapphire',s*5.08,33.26,34.26,-1.79,.45,.43)
        span(e,'ice',s*5.08,33.04,33.43,-1.8,.27,.32)
        span(cap,'pink',s*3.6,38.25,40.2,3.53,1.92,1.32)
        span(cap,'rose',s*3.69,39.87,40.78,3.29,1.53,1.49)
        span(upper,'rose',s*4.48,31.87,38.09,2.89,1.52,2.61)
        span(upper,'pink',s*4.86,30.13,34.32,3.56,1.36,2.31)
        for idx in range(2):
            ribbon=bone(('OuterLock' if idx==0 else 'InnerLock')+k,upper,[s*4.55,32.8,3.51])
            x0=4.74+idx*.1
            for j,(x,lo,hi,z,w,d) in enumerate([(x0,29.6,33.04,3.56,1.54,2.22),(5.26,27.55,30.97,3.78,1.35,1.84),
                    (5.82,26.26,28.98,3.87,1.17,1.57),(6.37,25.19,27.09,3.76,.88,1.09),(6.78,24.28,25.73,3.54,.58,.84)]):
                dz=idx*.88; dx=idx*(-.26-.27*j)+min(.65,.19*j)
                span(ribbon,('pink' if (j+idx)%3 else 'rose'),s*(x+dx),lo-.74*idx+.13*s,hi-.68*idx+.13*s,z+dz,w,d)
            if idx==0:
                span(ribbon,'pink',s*7.63,24.27+.13*s,25.05+.13*s,3.6,.46,.63)
        span(lower,'rose',s*4.07,24.37,30.04,4.29,1.69,1.56)
        span(lower,'lightpink',s*3.08,23.97,27.61,5.76,.64,.37)

def tailoring():
    j='JacketBody'
    span(j,'band',0,25.93,26.99,0,6.16,4.13)
    span(j,'denim',0,26.94,29.31,0,6.31,4.23)
    span(j,'blue',0,26.04,29.23,-2.139,.9,.24)
    span(j,'black',0,28.96,30.57,-2.12,3.63,.47)
    span(j,'black',0,32.78,33.29,0,2.6,2.61)
    span(j,'chain',0,32.28,32.89,-1.54,.15,1.04)
    span(j,'metal',0,31.96,32.42,-2.21,.2,.35)
    box(j,'metal',0,31.87,-2.33,.53,.53,.26,(0,0,45))
    box(j,'gem',0,31.87,-2.48,.4,.41,.14)
    for y in [26.61,27.79]:
        box(j,'button',0,y,-2.31,.46,.46,.21)
        box(j,'button',0,y,-2.353,.35,.36,.19,(0,0,45))
    for s,k,n in sides:
        box(j,'chain',s*.68,32.41,-2.15,1.51,.163,.232,(0,0,-24*s))
        span(j,'black',s*1.15,30.34,30.98,-2.14,1.42,.38)
        span(j,'charcoal',s*.88,30.48,30.82,-2.24,1.07,.26,(0,0,-15*s))
        c=bone('Collar'+k,j,[s*2.17,32.6,-1.7])
        span(c,'navy',s*2.4,29.16,32.68,-1.13,1.84,2.44)
        span(c,'blue',s*2.35,31.84,32.78,-.82,1.59,2.53)
        span(c,'blue',s*1.96,29.02,32.88,-2.55,1.12,.83,(0,0,11*s))
        span(c,'lapel',s*1.81,29.28,31.05,-2.72,1.02,.78,(0,0,9*s))
        span(c,'blue',s*.89,28.97,29.87,-2.69,1.43,.7,(0,0,-5*s))
        # Two courses of gathered ruffles around each lapel
        for i in range(5):
            x=2.82-.128*i; y=32.08-.621*i
            box(c,'blue' if i%2 else 'denim',s*x,y,-2.33-.032*i,.84,.73,.78,(0,0,(13-3*i)*s))
            box(c,'lapel' if i%2==0 else 'blue',s*(x+.49),y-.28,-2.02-.056*i,.63,.6,.66,(0,0,(8-3*i)*s))
        for i in range(4):
            x=.54+.753*i; y0=[28.43,27.94,27.78,27.54][i]
            span(c,'denim',s*x,y0,29.27-.012*i,-2.4-.015*i,.759,.57)
            span(c,'blue' if i%2 else 'lapel',s*(x+.14),y0+.17,29.28,-2.61,.45+.09*i,.51,(0,0,(-7+i*3)*s))
        box(c,'blue',s*2.15,29.21,-2.71,1.39,.52,.63,(0,0,3*s))
        box(c,'lapel',s*2.98,29.24,-2.51,.69,.61,.61)
        # Balloon sleeves, draped elbow and folded cuffs
        g='Sleeve'+k
        span(g,'denim',s*4.07,31.71,32.36,.03,2.87,3.02)
        span(g,'blue',s*4.01,32.26,32.65,.11,2.32,2.49)
        span(g,'blue',s*4.21,29.99,31.44,.02,3.05,3.53)
        span(g,'denim',s*4.33,24.54,26.11,.08,3.04,3.49)
        span(g,'blue',s*4.09,24.12,25.82,.01,2.88,3.18)
        g='LowerSleeve'+k
        span(g,'blue',s*4.27,21.03,23.96,0,3.23,3.67)
        span(g,'denim',s*5.79,21.09,22.71,.03,.42,3.19,(0,0,-4*s))
        g=bone('Cuff'+k,n+'ForeArm',[s*4.125,21,0])
        span(g,'cuff',s*4.24,21.24,23.13,.03,3.64,3.94)
        span(g,'denim',s*4.16,19.89,21.43,.02,2.95,3.24)
        span(g,'navy',s*4.16,19.86,20.13,.02,2.98,3.27)
        span(g,'blue',s*5.97,21.5,22.84,.19,.42,1.22)
        g=n+'Hand'
        box(g,'palm',s*3.11,19.12,-.87,.59,1.33,.9,(0,0,7*s))
        for i in range(4):
            span(g,'finger',s*(4.25-.16*(i==3)),17.57+.16*(i==3),18.43,-.804+.539*i,1.63,.509)
        # Stout soles, heel arch, stitched toe box and coiled zip
        g='Boot'+k;x=1.85*s
        span(n+'LowerLeg','boot',x,6.51,7.52,0,3.07,3.27)
        span(n+'LowerLeg','zip',x,3.16,7.28,-1.599,.61,.18)
        span(n+'LowerLeg','metal',x,6.8,7.5,-1.72,.97,.29)
        span(n+'LowerLeg','pull',x,6.11,7.1,-1.89,.57,.21)
        span(g,'leather',x,1.89,3.77,-.31,3.11,3.36)
        span(g,'leather',x,1.29,3.15,-1.39,3.14,2.89)
        span(g,'boot',x,1.04,2.47,-2.52,3.22,3.03)
        span(g,'welt',x,.97,1.24,-2.555,3.31,3.17)
        span(g,'sole',x,.95,1.72,-.31,3.04,2.29,(29,0,0))
        span(g,'welt',x,.2,.34,1.04,3.15,1.8)
        box(g,'leather',x,2.96,-2.36,1.81,2.52,.69,(-48,0,0))
        box(g,'zip',x,3.21,-2.64,.69,2.43,.26,(-48,0,0))
        box(g,'metal',x,2.56,-3.41,.53,.21,.36)

def dress():
    waist=bone('SkirtWaist','DownBody',[0,21.15,0])
    span(waist,'satin',0,22.54,23.73,0,6.57,4.22)
    span(waist,'pearl',0,23.49,23.76,-.01,6.6,4.26)
    span(waist,'fold',0,20.83,22.64,0,7.11,4.19)
    span(waist,'lining',0,18.66,21.15,0,7.45,4.46)
    # Continuous, opaque lining. The two underskirt legs move independently.
    for s,k,n in sides:
        span(n+'Leg','fold',s*1.89,16.38,21.32,0,3.68,4.05)
        g=bone('SkirtFront'+k,waist,[s*1.86,22.31,-1.76])
        t=bone('SkirtSide'+k,waist,[s*3.05,21.86,0])
        b=bone('SkirtBack'+k,waist,[s*1.74,21.86,1.99])
        tail=bone('Train'+k,b,[s*1.85,15.97,3.37])
        def panel(group,m,x,lo,hi,z,w,d,rx,flare=0,ry=0):
            span(group,m,s*x,lo,hi,z,w,d,(rx,s*ry,-s*flare),[s*x,hi,z])
        dy=.46 if s==1 else -.17
        # Front overskirt: stepped scallops shorten on the wearer's left.
        panel(g,'fold',1.85,16.61+dy,22.69+.018*s,-2.08+.016*s,3.86,.37,-10.5)
        panel(g,'satin',2.83,17.21+dy,22.54,-2.23,1.14,.55,-10,8)
        panel(g,'pearl',2.16,17.42+dy,22.63,-2.34,.93,.44,-12,4)
        panel(g,'satin',1.19,16.59+dy,22.64,-2.39,1.19,.61,-11,3)
        panel(g,'white',1.77,17.48+dy,21.73,-2.81,1.46,.43,-10,5)
        panel(g,'white',2.41,17.86+dy,19.89,-3.24,1.96,.45,-10,6)
        panel(g,'pearl',1.99,17.21+dy,18.46,-3.54,1.62,.52,-8,5)
        panel(g,'satin',1.57,16.67+dy,17.6,-3.68,1.05,.53,-9)
        panel(g,'fold',2.46,14.24+dy,18.93,-2.13,1.26,.85,-6,1)
        panel(g,'pearl',2.59,13.72+dy,16.18,-2.55,.85,.63,-4)
        # A short upper fan and longer inner and rear folds at each hip
        panel(t,'lining',3.49,15.31,22.26,0,.56,4.23,0,13)
        for i,(z,lo,deg) in enumerate([(-1.76,16.95,10),(-.56,15.91,14),(.8,15.62,15),(1.79,16.24,12)]):
            panel(t,['pearl','satin','white','satin'][i],3.45+i*.06,lo+dy*.3,22.51,z,.72,1.59,-5+i*3.5,deg)
            panel(t,'pearl' if i%2 else 'satin',4.39+.11*i,lo-.63+dy*.3,19.65,z*1.24,.85,1.75,-4+i*2.7,deg-1)
        panel(t,'pearl',3.66,13.96+dy,17.86,-1.36,.85,2.82,-5,3)
        panel(t,'satin',3.57,16.56,20.67,-2.31,.98,1.58,-8,12,17)
        panel(t,'pearl',4.07,16.15,18.76,-2.57,1.19,1.78,-9,12,17)
        panel(t,'satin',4.95,15.44,16.96,-2.66,.83,1.52,-6,9,21)
        panel(b,'fold',1.84,15.39+.013*s,22.54+.018*s,2.11+.015*s,3.92,.54,11)
        for i,(x,lo) in enumerate([(1,15.56),(2.36,15.71),(3.32,16.32)]):
            panel(b,['white','satin','pearl'][i],x,lo+dy*.36,22.66,2.36+.16*(i%2),1.52,.64,11.7,2+3*i)
            panel(b,'white' if i!=1 else 'pearl',x+.24*i,lo-.54,19.68,3.23+.11*i,1.75,.61,10.7,2+2*i)
        panel(tail,'fold',1.95,10.85,17.89,2.91,4.06,.83,6,1.1)
        panel(tail,'satin',1.02,10.53,17.37,3.38,2.17,.53,7,1)
        panel(tail,'pearl',2.62,10.98+dy,17.78,3.28,1.83,.83,6.8,3)
        panel(tail,'satin',3.85,10.87,17.43,2.77,1.36,1.82,6,3.7)
        panel(tail,'pearl',4.21,11.79+dy,17.05,1.35,1.09,2.1,4,5)
        panel(tail,'satin',3.95,12.81+dy,16.95,-.07,.71,1.33,3,3.8)
        panel(tail,'white',4.7,10.86,13.18,2.61,1.21,1.61,6,6)
        panel(tail,'fold',4.2,8.91+dy*.31,11.61,3.14,1.34,1.63,4,1)
        panel(tail,'satin',3.37,9.57,12.43,3.85,1.33,1.08,4,1)
    center=bone('SkirtPoint',waist,[0,22.25,-1.82])
    for i,(x,lo,hi,z,w) in enumerate([(0,15.03,22.57,-2.21,2.12),(.06,14.45,21.85,-2.65,2.48),(-.09,13.82,15.96,-3.43,2.54),
            (.09,13.45,14.57,-3.64,1.97),(.08,13.12,13.99,-3.75,.88)]):
        span(center,'white' if i<3 else 'pearl',x,lo,hi,z,w,.81,(-7,0,0),(x,hi,z))
    middle=bone('TrainCenter',waist,[0,21.82,2.26])
    span(middle,'pearl',0,15.17,22.5,2.71,1.97,.58,(11,0,0),(0,22.5,2.71))
    span(middle,'white',.13,10.02,16.78,3.87,2.11,.66,(6,0,0),(0,16.78,3.87))
    span(middle,'pearl',-.08,9.02,11.62,4.51,1.8,.63)
