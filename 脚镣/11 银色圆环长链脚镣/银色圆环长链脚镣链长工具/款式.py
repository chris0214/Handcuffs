"""Photo-derived external shells and the two smooth legacy cuffs. Units in mm."""
from .构件 import *
TITLES=['板式手脚连镣 A 型','手脚连镣 SKJL-C 型','银色圆环长链脚镣','黑色双短柱长链脚镣']
SLUGS=['PlateA','SKJL-C','OrbitLong','DrumLong']
LABELS=['板式手脚連鐐', '筒式手脚連鐐', '銀色圓環長鏈脚鐐', '黒色双短柱長鏈脚鐐']
DEFAULTS=[(552,700),(370,700),(502,0),(617,0)]
def names(h):return ['L_Hand','R_Hand','L_Cuff','R_Cuff'] if h<2 else ['L_Cuff','R_Cuff']
def jaw(name):return name[:2]+('Finger' if name.endswith('Hand') else 'Jaw')
def tooth(h,name):return h==0 or name.endswith('Hand')
def desc(name):return ('左' if name[0]=='L' else '右')+('手' if name.endswith('Hand') else '脚')
def rounded(w,h,b,n=4):
    b=min(w*.9,h*.9,b)
    return [(sx*(w-b)+b*cos(t),sy*(h-b)+b*sin(t)) for i,(sx,sy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]) for t in np.linspace(i*pi/2,(i+1)*pi/2,n)]
def cuboid(title,owner,mat,p,x,y,z,rad=.42):
    shape=[]
    for t,d in [(-z,rad),(-z+rad*.25,rad*.32),(-z+rad,0),(z-rad,0),(z-rad*.25,rad*.32),(z,rad)]:
        shape.append([p+(a*X+b*Y+t*Z) for a,b in rounded(x-d,y-d,1.3-d*.75,6)])
    return loft(title,owner,mat,shape)
def leaf(title,owner,mat,rx,ry,w,th,tlist,adjust,z,bev):
    rows=[]
    for t,v in tlist:
        lo,hi=adjust(t,v)
        x=(rx+w)*cos(t);y=(ry+w)*sin(t)
        band=[]
        for u,v in rounded((hi-lo)*.5,th,bev):
            shift=(hi+lo)*.5+u
            band.append(np.array([x+shift*cos(t),y+shift*sin(t),z+v]))
        rows.append(band)
    return loft(title,owner,mat,rows)
def ratchet(rx,ry,w,count):
    # Only the visible outer edge is notched. Profiled tips give a readable
    # silhouette in the open pose and a glint along each bevel.
    t0=pi-.042;t1=2*pi+.195
    pitch=.081 if count<=20 else .069
    first=t1-count*pitch-.038
    curve=[(t,0.) for t in np.linspace(t0,first,59,endpoint=False)]
    for i in range(count):
        curve.extend((first+pitch*(i+u),v) for u,v in [(0,.0),(.06,-.17),(.18,-.17),(.81,1.33),(.88,1.39),(.94,1.32)])
    curve.extend([(t1-.038,0.),(t1-.02,-.21),(t1,-1.2)])
    return leaf('活动齿弧','Jaw','Rhodium',rx,ry,w,1.69,curve,lambda t,v:(-w,w-.84+v),0,.37)
def stud(s,title,pt,r,z,owner='Cuff'):
    s.append(lathe(title,owner,'Rhodium',pt,Z,[(z-.43,r*.92),(z-.16,r),(z,r),(z+.18,r*.94),(z+.34,.69*r),(z+.39,.51*r)],32))
def keyhole(s,pt,z):
    for cap in (-1,1):
        f=cap*Z
        s.append(boss('钥匙孔边','Cuff','Rhodium',pt+f*(z+.022),f,2.4,.13,.078,40))
        s.append(boss('孔口','Cuff','Recess',pt+f*(z+.165),f,1.81,.042,.026,40))
        s.append(cuboid('槽口','Cuff','Recess',pt-2.21*Y+f*(z+.077),.83,1.04,.124,.048))
        s.append(boss('孔芯','Cuff','Steel',pt+f*(z+.205),f,.69,.077,.04,28))
def split_barrel(s,title,mat,lock,profile):
    for sign in (-1,1):
        rows=[]
        for u,r in profile:
            k=np.arcsin(1.88/r)
            angle=np.linspace(k,pi-k,35)
            rows.append(lock+u*Y+r*np.cos(angle[:,None])*X+sign*r*np.sin(angle[:,None])*Z)
        s.append(loft(title,'Cuff',mat,rows))
def plate(ankle=False,barrel=False):
    rx,ry,w=(44.,38.6,4.88) if ankle else ((33.8,31.4,3.76) if not barrel else (34.,32.4,3.32))
    x=rx+w
    pivot=-x*X
    s=[ratchet(rx,ry,w,23 if ankle else (19 if barrel else 20))]
    s.append(boss('齿弧轴头','Jaw','Rhodium',pivot,Z,w+.82,1.69,.32))
    if barrel:
        # Slim rounded rail above a stepped ferrule. The two cheek strips
        # converge into the polished bridge on the crown.
        for sign in (-1,1):
            s.append(leaf('筒式侧弓','Cuff','Argent',rx,ry,w,1.17,[(t,0) for t in np.linspace(.19,pi+.03,107)],lambda t,v:(-w,w),sign*3.1,.72))
        s.append(leaf('弧顶','Cuff','Rhodium',rx,ry,w,2.04,[(t,0) for t in np.linspace(.425,2.86,85)],lambda t,v:(-w+.36,w-.36),0,.55))
        for t in (-1,1):
            s.append(boss('轴耳','Cuff','Argent',pivot+t*3.1*Z,Z,w+1.,1.17,.29))
        lock=x*X
        split_barrel(s,'圆筒座','Argent',lock,[(-14.8,5.76),(-14.64,6.5),(-14.12,6.94),(-13.46,7.06),(-12.15,7.06),(-12.08,6.75),(-11.66,6.75),(-11.55,7.06),(10.7,7.06),(10.8,6.74),(11.3,6.74),(11.41,7.06),(12.4,7.06),(12.82,6.9),(13.2,6.3)])
        split_barrel(s,'筒盖','Rhodium',lock,[(-15.17,5.28),(-15.04,5.48),(-14.73,5.48)])
        s.append(cuboid('筒背','Cuff','Steel',lock+X*5.58,1.03,12.32,2.16,.41))
        s+=socket('筒座圆钉','Cuff',lock,2.57,7.23,'Rhodium')
        end=x+6.6
        top=4.27
    else:
        top=4.68
        # A continuous stamped cheek flares at the straight shoulder. A
        # rounded profile keeps a slim slot for the moving bow.
        end=rx+(21. if ankle else 18.8)
        def shape(t,v):
            u=abs(t)
            a=(end/cos(min(u,.43)))-x
            blend=min(max((u-.32)/.395,0),1)
            ease=blend*blend*(3-2*blend)
            return -w,a*(1-ease)+w*ease
        for z in [-3.31,3.31]:
            s.append(leaf('主夹板','Cuff','Argent',rx,ry,w,1.37,[(t,0.) for t in np.linspace(-.335,pi+.034,144)],shape,z,.44))
            s.append(boss('圆轴耳','Cuff','Argent',pivot+z*Z,Z,w+1.11,1.37,.37))
        s.append(cuboid('侧脊','Cuff','Steel',(end-2.4)*X,2.46,14.55,2.15,.65))
        for z in [-1,1]:
            for xx,yy in [(end-3.46,10.),(end-3.46,-10.),(rx+5.2,12.3),(rx+4.45,-9.68),(rx+2,19.6)]:
                if yy>18 and ankle:yy+=2.
                u=xx*X+yy*Y
                s.append(boss('面铆','Cuff','Rhodium',u+z*(top+.073)*Z,Z,1.38,.278,.229,32))
            s.append(cuboid('保险凹槽','Cuff','Recess',(end-4.42)*X+4.68*Y+z*(top+.04)*Z,.73,2.11,.09,.048))
            s.append(boss('槽销','Cuff','Rhodium',(end-4.42)*X+5.39*Y+z*(top+.112)*Z,Z,.67,.108,.076,28))
        keyhole(s,(rx+6.8)*X+.87*Y,top)
        # Small stamped channels on the fixed bow.
        for a in [(1.1,1.51),(2.08,2.47)]:
            s.append(leaf('压印','Cuff','Steel',rx,ry,w,.068,[(t,0.) for t in np.linspace(*a,18)],lambda t,v:(-.44,.44),top+.005,.054))
    for side in (-1,1):s.append(boss('轴肩','Cuff','Steel',pivot+side*Z*(top+1.77)*.5,Z,2.36,(top-1.77)*.5,.12))
    for sg in (-1,1):
        s.append(boss('轴边','Cuff','Steel',pivot+Z*(top+.012)*sg,Z,3.14,.162,.12))
        s.append(lathe('轴钉','Cuff','Rhodium',pivot,sg*Z,[(top,2.64),(top+.28,2.75),(top+.61,2.35),(top+.75,1.47),(top+.72,1.01),(top+.54,.83)],40))
    s.append(lathe('转颈','Cuff','Rhodium',X*end,X,[(-1.1,3.03),(.4,3.26),(.83,3.57),(2.,3.57),(2.18,2.71),(3.64,2.71),(3.83,3.21),(5.,3.21),(5.27,2.8)],40))
    eye=end+10.55
    s.append(wire('吊环','Cuff','Steel',eye*X,7.21,6.93,2.37,pi/2,n=16,steps=22))
    return s,pivot,eye
def shell(h,hand):
    if h==0 or hand:return plate(not hand,h==1)
    heavy=h!=2
    r,w,a,eye=dimensions(heavy)
    parts=half(heavy)
    if h==1:
        # SKJL-C features plain black end rings on the lower pair.
        M=np.eye(3)*.929
        for u in parts:u.points=u.points@M
        return parts,.929*r*polar(a),eye*.929
    return parts,r*polar(a),eye
