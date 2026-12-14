"""Procedural pixel art. One unmirrored, extruded UV island for each face."""
from PIL import Image,ImageDraw,ImageColor
from model import *
SIZE=512
palette=dict(face='ffe8df',closed='ffe8df',skin='fbe2d9',ear='f2b5a9',neck='f5c9c0',belly='ffe5dc',
             leg='ffe5db',shin='ffe6dc',palm='fee2d8',finger='ffe6db',
             pink='f7aec5',rose='ef9fb8',lightpink='ffbcd0',shadehair='ce799b',
             band='405779',blue='445e84',denim='384f73',lapel='506c94',navy='2d4163',stripe='455f84',cuff='475f83',
             pearl='f9f7f8',white='fbf8f9',satin='f4f1f5',fold='e6e3ee',lining='d6d5e3',
             charcoal='414048',black='2c2b35',chain='26212b',button='eacdc1',
             sapphire='3a75bc',ice='80e2ff',gem='637ba1',metal='b0b7c4',
             leather='383842',boot='313139',welt='202029',sole='292930',zip='414048',pull='ced2de')
faces=['north','south','east','west','up','down']
def rgb(c):return ImageColor.getrgb('#'+palette.get(c,c))
def offset(color,t):
    if isinstance(color,str):color=rgb(color)
    if type(t)!=tuple:t=(t,t,t)
    return tuple(max(0,min(255,round(a+b)))for a,b in zip(color,t))
def portrait(blink=False):
    w,h=64,54
    im=Image.new('RGB',(w,h),rgb('face'));d=ImageDraw.Draw(im)
    def rect(x,y,a,b,c,reflect=False):
        if reflect:x,a=w-1-a,w-1-x
        d.rectangle([x,y,a,b],rgb(c))
    rect(0,0,63,24,'f3bcb9');rect(0,25,63,28,'fbd0c9')
    rect(0,29,63,31,'ffddd4');rect(0,52,63,53,'ffddd3')
    for s in [False,True]:
        R=lambda *a:rect(*a,s)
        R(0,27,4,52,'f9c7c4');R(5,29,6,48,'ffd7ce')
        R(7,46,16,47,'ffdfd6');R(5,45,13,46,'ffc8c2')
        R(7,45,7,46,'f5aea9');R(10,45,10,46,'f7b3ab')
        # Eyebrows and a muted fringe shadow
        R(9,27,18,27,'d69292');R(17,27,21,27,'e5a39b')
        R(23,28,28,29,'f5bdba');R(27,30,30,31,'ffd1ca')
        if blink:
            R(7,40,10,41,'442c39');R(10,41,20,42,'442c39')
            R(19,40,22,41,'442c39');R(6,39,8,40,'432a34')
            R(10,43,19,43,'edb9b3')
            continue
        # White corner, cool blue iris, dark upper lid and square catchlights.
        R(6,32,22,42,'fff8f6');R(8,43,20,43,'fffbf9')
        R(6,32,22,34,'c8bec9');R(6,35,10,36,'e5dce2')
        R(10,34,21,43,'536881');R(11,43,20,44,'b7a7b3')
        R(10,38,21,42,'8097b1');R(10,41,21,43,'acbfd5')
        R(13,40,19,42,'a4bbd3');R(10,35,12,38,'607690')
        R(14,34,19,39,'344560');R(15,39,18,40,'455c7a')
        R(10,33,21,34,'3c4d68');R(13,33,19,35,'293954')
        R(18,34,21,36,'ecf5ff');R(19,34,21,35,'ffffff')
        R(11,40,12,41,'dae3ef');R(15,42,18,43,'c4daed')
        R(6,31,22,33,'281f2e');R(8,30,20,30,'382834')
        R(5,30,8,32,'352635');R(4,30,6,30,'452c38')
        R(5,31,7,39,'241f2a');R(6,39,7,41,'653c4c')
        R(8,33,15,33,'382d3c');R(9,31,12,31,'433041')
        R(22,32,23,33,'442d3b');R(8,44,10,44,'efb5b1')
    # Just the mouth below the eyes. The center of the face is unmarked.
    rect(30,48,33,48,'db9192');rect(34,47,34,47,'e1a399')
    rect(29,47,29,47,'edb6ab')
    if blink:return im.crop((2,25,62,45))
    return im

def dims(g,m,c,f):
    x,y,z=c['size'];w,h=(x,y) if f in faces[:2] else ((z,y) if f in faces[2:4] else (x,z))
    if f=='north' and m in ['closed','face']:return portrait(m=='closed').size
    res=3.55
    if f in faces[4:]:res=2.65
    if m in ('zip','pull','gem','button','sapphire','metal','ice'):res=9
    if m in ('stripe','belly','cuff') and f in faces[:4]:res=5
    if m in ('skin','face','closed','neck','palm','finger'):res=2.6
    return max(2,round(w*res)),max(2,round(h*res))

def paint(g,m,c,f,w,h,i):
    if f=='north' and m in ['closed','face']:return portrait(m=='closed')
    x0,y0,z0=c['origin'];dx,dy,dz=c['size']
    col=rgb(m)
    top=f=='up'; bot=f=='down';side=f in ('east','west')
    t=6 if top else -9 if bot else -3 if side else 0
    tile=Image.new('RGB',(w,h));p=tile.load()
    for y in range(h):
        v=(y+.5)/h; Y=y0+dy*(1-v)
        for x in range(w):
            u=(x+.5)/w
            l=t
            if m in ('pink','shadehair','rose','lightpink'):
                if not (top or bot):
                    l+=(-4 if x==w-1 and w>=4 else 0)+(4 if x==0 and w>3 else 0)
                    if w>4 and x==(i*17)%w and y<h*.63:l+=4
                    if 38.77<=Y+.21*((i+x//3)%3)<=39.51:l+=13 if (x+i*2)%11>1 else 4
                    if 39.79<=Y<=39.99 and (x+2*i)%7<2:l+=9
                    if 26.7<Y<28.33 and (x//2+i)%4==2:l+=6
                    if 32.91<Y<34.35:l-=7
                    if y==h-1 and h>2:l-=7
                    elif y==0:l+=5
                    if v>.8 and h>6 and (i*2+x)%5==1:l-=6
                elif top and x%7==0:l+=4
                color=offset(col,(l*.76,l*1.27,l))
            elif m in ('white','pearl','satin','fold','lining'):
                if not (top or bot):
                    if w>=4 and x==w-1:l-=8
                    if h>6 and y==h-1:l-=7
                    elif h>6 and y==h-2:l+=4
                    if u<.25 and y<h*.59:l-=4
                    if Y>22.3 and g.startswith('Skirt') and g!='SkirtWaist':l-=12
                    if w>=5 and (x+3*i)%6==1 and y<3:l-=6
                    if 14.3<Y<16.7 and g.startswith('Train'):l-=11
                    if y==0 and h>5:l-=4
                color=offset(col,(l,l,l*.67))
            elif m in ('denim','blue','band','navy','lapel','stripe','cuff'):
                if not (top or bot):
                    if m=='band' and x%5==0:l-=8
                    if x==w-1 and w>=4:l-=6
                    if x==0 and w>=4:l+=4
                    if y==h-1 and h>3:l-=7
                    if y==0 and h>3:l+=5
                    if g.startswith(('Sleeve','LowerSleeve','Cuff')):
                        if 24<Y<25.47 and abs(x-w*.39)<(25.5-Y)*3:l-=7
                        if (i+x//2)%7==3 and y<3:l+=4
                        if m=='cuff' and y>=h-2 and x in (3,4,w-4,w-5):l-=12
                        if m=='stripe':
                            # north goes from inner arm to outer, west faces +X
                            line={'west':29.21-1.03*abs(u-.51)*2,'east':27.51+.17*abs(u-.5),
                                  'north':27.48+.84*u,'south':28.32-.84*u}[f]
                            if abs(Y-line)<.57:
                                p[x,y]=offset('ffe292',-8 if Y<line-.29 else 1 if Y<line+.29 else 9);continue
                    if g=='JacketBody' and 27.93<Y<29:l-=8
                color=offset(col,(l,l,l*1.15))
            elif m in ('neck','skin','leg','shin','palm','finger','belly','face','closed'):
                if m=='belly' and Y>25.48:l-=10
                if m=='belly' and Y>25.71:l-=7
                if m=='leg' and Y>14.4:l-=9
                if m=='leg' and Y<12:l-=5
                if m=='shin' and Y>11.45:l-=6
                if m=='palm' and y<h*.22:l-=8
                if m=='finger' and (x==0 or y==h-1):l-=9
                if w>=5 and x in (0,w-1):l-=5
                color=offset(col,(l*.32,l,l*.87))
            elif m in ('leather','boot','sole','welt','black','charcoal'):
                if y==0:l+=7
                if y==h-1:l-=5
                if x==0:l+=3
                if w>4 and x==w-1:l-=4
                if m=='leather' and w>5 and (x==1 or x==w-3):l+=5
                color=offset(col,l)
            elif m in ('metal','sapphire','ice','button','gem'):
                l+=24 if (u+v<.73) else -35 if u+v>1.25 else -4
                color=offset(col,l)
                if x==1 and y==1:color=rgb('fffaf5')
                if m=='sapphire' and v>.64:color=rgb('6ccbeb')
            else:color=offset(col,l)
            p[x,y]=color
    d=ImageDraw.Draw(tile)
    if m=='zip' and f=='north':
        for y in range(h):
            x=1+(y//2)%2
            d.line((x,y,w-3+x-1,y),fill=rgb('e5e1e5' if y%2==0 else '98959f'))
    if m=='pull' and f=='north':
        d.rectangle((1,2,w-2,h-3),fill=rgb('413e48')); d.line((0,0,0,h-1),fill=rgb('fdfaf8'))
    if m=='belly' and f=='north':
        d.rectangle([w//2-1,h-6,w//2,h-5],fill=rgb('eca59e'))
    if m=='ear':d.rectangle((1,1,max(1,w-2),max(1,h-2)),fill=rgb('f9d4bd'))
    return tile

def build_texture():
    atlas=Image.new('RGBA',(SIZE,SIZE),(0,0,0,0));jobs=[]
    for i,(g,m,c) in enumerate(parts):
        c['uv']={}
        for f in faces:
            w,h=dims(g,m,c,f);jobs.append((w,h,i,f))
    # Height sorted shelf packing with one texel of bleed on each side.
    rows=[]
    for w,h,i,f in sorted(jobs,key=lambda a:(-a[1],-a[0])):
        for row in rows:
            if row[0]+w+2<=SIZE:break
        else:
            row=[0,sum(j[2] for j in rows),h+2];rows.append(row)
        u,v=row[0]+1,row[1]+1;row[0]+=w+2
        assert v+h<SIZE,(v+h,'overflow')
        g,m,c=parts[i];c['uv'][f]=dict(uv=[u,v],uv_size=[w,h])
        tile=paint(g,m,c,f,w,h,i)
        atlas.paste(tile,(u,v))
        for x in [0,w-1]:atlas.paste(tile.crop((x,0,x+1,h)),(u-1 if not x else u+w,v))
        for y in [0,h-1]:atlas.paste(atlas.crop((u-1,v+y,u+w+1,v+y+1)),(u-1,v-1 if not y else v+h))
    atlas.save(PACK/'textures/default.png')
    print('Atlas',SIZE,'rows used',sum(j[2] for j in rows))
