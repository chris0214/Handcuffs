"""No. 18 silhouette study. Points in a normalised photo plane, converted to art units.
Only the external surfaces of the prop are represented.
"""
from .构件 import *
TITLES=['板式手脚连镣制式外观版']
SLUGS=['Plate18']
LABELS=['板式連鐐18']
DEFAULTS=[(600,735)]
def names(h):return ['L_Hand','R_Hand','L_Cuff','R_Cuff']
def jaw(name):return name[:2]+('Finger' if name.endswith('Hand') else 'Jaw')
def tooth(h,name):return True
def desc(name):return ('左' if name[0]=='L' else '右')+('手' if name.endswith('Hand') else '脚')

def corner(t):
    return np.array([-sin(t),-cos(t)])
def spline(knots,steps=7):
    p=np.asarray(knots)
    for j in range(len(p)-1):
        a,b=p[j],p[j+1]
        m=(b-p[max(j-1,0)])*.5
        n=(p[min(j+2,len(p)-1)]-a)*.5
        for t in np.arange(steps)/steps:
            yield a+(t*m+t*t*(3*(b-a)-2*m-n)+t**3*(2*(a-b)+m+n))
    yield p[-1]
def rails():
    # A closed half-round crown where the two cheeks enclose the pivot.
    axis=corner(-.173)
    perp=np.array([axis[1],-axis[0]])
    for a in np.linspace(-1.487,0,14,endpoint=False):
        m=68.*axis+11.35*sin(a)*perp
        v=11.35*cos(a)*axis
        yield m-v,m+v,-.173+.167*a
    for t in np.linspace(-.173,2.14,135,endpoint=False):
        yield 56.65*corner(t),79.35*corner(t),t
    # Inner and outer rails wrap around the shoulder, into a radiused lower
    # corner, a shallow offset under the chain boss and the open-side lip.
    k=[]
    for t in [2.14,2.25,2.36,2.47]:
        k.append([*(56.65*corner(t)),*({2.14:79.35*corner(t),2.25:[-62,51],2.36:[-56.9,61],2.47:[-52.4,70]}[t]),t])
    k.extend([
       [-28,49.8,-49.8,78.,2.615],[-22,52.8,-48.4,85.8,2.73],
       [-17.5,54.3,-47.8,92,2.81],[-14.6,55.2,-46.3,95.9,2.88],
       [-11,56.1,-43,98.0,2.93],[-7.0,56.7,-37.1,98.6,3.0],
       [-2.8,57.0,-27.1,99.0,3.08],[2.0,57.1,-17,99.3,3.16],
       [7.5,57.0,-11.7,100.2,3.26],[12.7,56.4,-7,102.8,3.35],
       [18,55.3,-.5,104.3,3.46],[25.,53.7,12.4,104.8,3.6],
       [32.,52.6,26.2,104.9,3.73],[38.6,52.,38.9,104.5,3.91],
       [43.2,52.,45.0,103.,4.0],[46.8,52.6,48.8,99.1,4.07],
       [50.8,53.7,51.7,91.8,4.17],[54.7,55.7,54.9,81.9,4.28],
       [57.,58.4,57.7,72.7,4.34],[58.6,61.7,59.0,67.2,4.39],
       [59.25,63.6,59.4,65.25,4.45]])
    for c in spline(k,5):
        yield c[:2],c[2:4],c[4]

def shell(h,hand):
    # Model local +X points towards the connector. +Y points to the fixed bow.
    scale=.684*(.845 if hand else 1.)
    def pt(x,y,z=0):return np.array([y*scale,-x*scale,z])
    def ray(t,r):return pt(*corner(t)*r)
    top=4.73 if hand else 5.23
    bottom=1.985 if hand else 2.23
    arm=bottom-.21
    pivot=ray(-.173,68)
    parts=[]
    def add(item):parts.append(item)
    # U-channel pressed directly into each continuous plate. The rim catches
    # a thin line of light and the long trough fades out with a rounded end.
    slices=[]
    for u,v,t in rails():
        w=np.linalg.norm(v-u)*scale
        e=min(w*.084,.56 if hand else .67)
        cap=max(0.,-t+.004,t-2.316)*68.
        mask=np.sqrt(max(.0004,1-(cap/4.6)**2))
        deep=min(1.,max(0.,(4.6-cap)/3.38))
        deep=deep*deep*(3-2*deep)
        width=min(w*.354,5.1*scale)*max(.41,mask)
        z=1.34 if hand else 1.52
        def side(depth):
            return top-z*deep*depth
        mid=w*.484
        # The top face retains a broad flat land on both sides of the die.
        section=[(0,bottom+e*.78),(0,top-e),(.085*e,top-.60*e),(.31*e,top-.28*e),(.615*e,top-.067*e),(e,top)]
        section.extend((mid+f*width,side(d)) for f,d in [
           (-1.12,0),(-1.018,-.042),(-.91,-.049),(-.82,-.005),(-.72,.105),(-.56,.615),
           (-.47,.825),(-.36,.945),(-.26,.994),(0,1),(.26,.994),(.36,.945),(.47,.825),
           (.56,.615),(.72,.105),(.82,-.005),(.91,-.049),(1.018,-.042),(1.12,0)])
        section.extend([(w-e,top),(w-.615*e,top-.067*e),(w-.31*e,top-.28*e),(w-.085*e,top-.60*e),(w,top-e),
            (w,bottom+.78*e),(w-.105*e,bottom+.4*e),(w-.4*e,bottom+.105*e),(w-.78*e,bottom),
            (.78*e,bottom),(.4*e,bottom+.105*e),(.105*e,bottom+.4*e)])
        slices.append([pt(*(u+(v-u)*(d/w)),zz) for d,zz in section])
    cheek=loft('主夹板','Cuff','Argent',slices)
    add(cheek)
    add(cheek.transform(np.diag([1.,1.,-1.]),O,'背面'))
    # The visible tip is smooth when closed. Individual teeth emerge when opened.
    ts=[(t,0.) for t in np.linspace(.171,2.465,113,endpoint=False)]
    count=14 if hand else 17
    pitch=.775/count
    for i in range(count):
        ts.extend((2.465+(i+u)*pitch,v) for u,v in [(0,0),(.058,-.17),(.158,-.17),(.79,2.17),(.86,2.24),(.92,2.05)])
    ts.extend([(3.24,0),(3.256,-1.2),(3.268,-2.3),(3.274,-3.3)])
    rows=[]
    for a,d in ts:
        u=56.8+min(2.75,110*max(0.,a-3.25))
        v=78.95+d-2.7*max(0.,min(1.,(a-2.379)/.086))
        band=[]
        for i,(i1,i2) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
            for angle in np.linspace(i*pi/2,(i+1)*pi/2,5):
                bevel=.58
                r=(v if i1>0 else u)+(cos(angle)-i1)*bevel/scale
                band.append(ray(-a,r)+Z*(i2*(arm-bevel)+bevel*sin(angle)))
        rows.append(band)
    add(loft('活动齿弧','Jaw','Rhodium',rows))
    add(boss('弧轴座','Jaw','Rhodium',pivot,Z,11.01*scale,arm,.47))
    # Solid perimeter band inside the shell. Leave the space between the upper
    # cheeks clear for the moving tongue.
    def insert(title,poly,z,mat):
        rows=[]
        for a,b,c,d in spline(poly,4):
            u=pt(a,b);v=pt(c,d);w=np.linalg.norm(v-u)
            rd=min(.39,w*.18)
            row=[]
            for i,(i1,i2) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
                for phi in np.linspace(i*pi*.5,(i+1)*pi*.5,4):
                    t=(1 if i1>0 else 0)+(cos(phi)-i1)*rd/w
                    row.append(u+t*(v-u)+Z*(i2*(z-rd)+rd*sin(phi)))
            rows.append(row)
        add(loft(title,'Cuff',mat,rows))
    insert('夹层边框',[(-46,84,-46,91),(-43,80,-42,97),(-25,80,-25,98),(-16,81,-16,98),(-6,81.3,-6,101),
        (4,82,4,103.8),(14,82.2,14,104.1),(24,81.7,24,104.1),(40,79.6,40,103.6),
        (47,78.1,47,99.3),(51.8,76.6,51.8,88.),(54.4,75.9,54.4,80.),(55.,75.7,55.,77.4)],bottom+.06,'Steel')
    # Folded lips at the outer shoulder and on the open side above the slot.
    # Each leaf stops on its own side of the free arm.
    for sign in (-1,1):
        for label,track in [('导口包边',[(39.6,52.4,39.6,55.5),(42.4,51.5,42.4,58.4),
                         (50.8,51.4,50.8,61.1),(58.8,51.3,58.8,61.8),(61.8,52.1,61.8,59.4),(62.7,54,62.7,57.4)]),
                     ('侧压耳',[(-73.2,25.8,-75,26.2),(-71.2,28.4,-76.1,31.3),
                         (-68,33.4,-73.3,37.4),(-63.3,42.0,-67.5,45.8),(-58.7,49.6,-60.9,51.2)])]:
            insert(label,track,(top-bottom)*.382,'Argent')
            parts[-1].points[:,2]+=sign*(top+bottom)*.5
    # Small dark drawn pockets, punched tabs, peened rivets and dimpled pivot cap.
    def seat(label,x,y,r,sg,kind='pin'):
        r*=scale;pos=pt(x,y,sg*top);axis=sg*Z
        def turn(n,mat,profile):
            add(lathe(n,'Cuff',mat,pos,axis,[(zz*r,rr*r) for zz,rr in profile],36))
        turn(label+'·座','Steel',[(-.075,.93),(-.02,1.),(.036,.99),(.065,.96),(.068,.89),(.052,.86),(.024,.84)])
        if kind=='hole':
            turn(label+'·孔','Recess',[(.048,.85),(.057,.858),(.061,.81),(.058,.7),(.051,.63)])
            return
        turn(label+'·缝','Recess',[(.012,.86),(.038,.853),(.048,.795)])
        if kind=='axis':
            turn(label,'Rhodium',[(.014,.77),(.107,.78),(.178,.74),(.237,.64),(.258,.49),(.253,.42),(.224,.37),(.208,.30),(.153,.265)])
            turn('轴心','Recess',[(.137,.275),(.16,.25),(.173,.21)])
        else:
            turn(label,'Rhodium',[(.024,.78),(.093,.77),(.156,.713),(.187,.59),(.176,.53),(.119,.439),(.089,.32),(.078,.23)])
            turn(label+'·压心','Steel',[(.081,.43),(.113,.408),(.123,.34),(.102,.29)])
    def slot(label,x,y,length,width,angle,sg,black=False):
        pos=pt(x,y,sg*top)
        u=np.array([sin(angle),-cos(angle),0.])
        v=np.cross(sg*Z,u)
        def stamp(label,mat,z0,z1,l,w):
            rr=w*.5*scale;ll=(l-w)*.5*scale
            prof=[]
            for z,k in [(z0,.855),(z0+.028,1.),(z1-.03,.99),(z1,.81)]:
                prof.append([pos+sg*Z*z+side*((ll+cos(a)*k*rr)*u+sin(a)*k*rr*v)
                    for side in (1,-1) for a in np.linspace(-pi*.5,pi*.5,11)])
            add(loft(label,'Cuff',mat,prof))
        stamp(label+'·翻边','Rhodium',-.057,.129,length+1.37,width+1.37)
        stamp(label,'Recess',.106,.176,length,width)
    for sg in (-1,1):
        seat('铰轴',11.71,-66.99,6.74,sg,'axis')
        seat('侧铆',-38.4,70.6,3.78,sg)
        seat('侧铆',45.0,78.2,3.72,sg)
        seat('底铆',-16.4,95.35,3.59,sg)
        seat('底铆',17.1,99.4,3.74,sg)
        seat('冲孔',-23.6,87.6,4.81,sg,'hole')
        slot('上压口',2.1,64.6,23.8,2.52,.016,sg)
        slot('边压口',37.6,61.9,10.83,3.12,-.18,sg)
        slot('下压口',.09,97.5,10.56,2.84,-.002,sg)
        x,y=29.75,86.7
        slot('钥匙孔尾',x,y-3.43,8.05,4.0,pi/2-.035,sg,True)
        pos=pt(x,y,sg*(top+.12))
        add(lathe('钥匙孔边','Cuff','Rhodium',pos,sg*Z,[(-.24,4.48*scale),(-.1,5.17*scale),(-.009,4.98*scale),(.04,4.51*scale),(.031,4.11*scale)],40))
        add(lathe('钥匙孔','Cuff','Recess',pos,sg*Z,[(.007,4.33*scale),(.043,4.32*scale),(.05,3.98*scale)],40))
        add(boss('孔心','Cuff','Steel',pos+sg*.09*Z,Z,.87*scale,.086,.056,28))
    end=103.1*scale
    add(lathe('旋颈','Cuff','Rhodium',end*X,X,[(-2.4,3.56),(-.45,3.58),(.57,3.74),(1.12,3.71),(1.38,3.32),(1.47,2.81),(2.89,2.8),(3.12,3.24),(3.66,3.23),(4.17,2.86)],44))
    eye=end+9.73
    add(wire('吊环','Cuff','Steel',eye*X,7.64,6.64,1.89,pi/2,n=18,steps=26))
    return parts,pivot,eye
