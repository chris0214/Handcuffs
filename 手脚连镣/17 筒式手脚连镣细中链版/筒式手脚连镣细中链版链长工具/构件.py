"""Dimensioned in local art units (mm). Reference estimates, not mechanical drawings."""
from math import pi, sin, cos, sqrt, atan2, radians
from dataclasses import dataclass
import numpy as np
X,Y,Z=np.eye(3)
O=np.zeros(3)
def norm(v):
    return v/np.maximum(1e-12,np.linalg.norm(v,axis=-1,keepdims=True))
def polar(a):
    return cos(a)*X+sin(a)*Y
def basis(x,y):
    x=norm(x);z=norm(np.cross(x,y))
    return np.stack((x,np.cross(z,x),z),axis=1)
@dataclass
class Part:
    name:str
    owner:str
    mat:str
    points:np.ndarray
    faces:list
    dims:tuple
    def transform(self,R,p,pre='',owner=None):
        f=self.faces if np.linalg.det(R)>0 else [f[::-1] for f in self.faces]
        return Part(pre+self.name,owner or self.owner,self.mat,self.points@R.T+p,f,self.dims)

def loft(name,owner,mat,rows,loop=False):
    r=np.array(rows,dtype='f8')
    m,n,_=r.shape
    v=r.reshape(-1,3)
    faces=[]
    for i in range(m if loop else m-1):
        a=i*n;b=(i+1)%m*n
        for j in range(n):
            k=(j+1)%n
            faces.append((a+j,a+k,b+k,b+j))
    if not loop:
        # Capped cylinders, sockets and the ends of the two arcs.
        faces.extend([tuple(range(n-1,-1,-1)),tuple(range((m-1)*n,m*n))])
    a,b,c=v[np.asarray(faces[:m*n if loop else (m-1)*n],int)[:,:3]].transpose(1,0,2)
    # Direction from section centre determines orientation, also on a torus.
    d=np.cross(b-a,c-a)
    s=d[0]@(a[0]-r[0].mean(0))
    if abs(s)<1.e-10:
        s=np.sum(d*(a-np.repeat(r.mean(axis=1),n,axis=0)[:len(a)]))
    if s<0:faces=[f[::-1] for f in faces]
    return Part(name,owner,mat,v,faces,(m,n,loop))
def lathe(name,owner,mat,mid,axis,profile,n=48):
    # Closed radial section with independently controllable narrow edge catches.
    B=basis(axis,Z if abs(axis@Z)<.9 else X)
    a=np.arange(n)*2*pi/n
    rays=np.cos(a[:,None])*B[:,1]+np.sin(a[:,None])*B[:,2]
    rows=[]
    for z,r in profile:
        if r<0:  # actual hexagonal recess
            r=(-r/cos(pi/6))*cos(pi/6)/np.cos((a+pi/6)%(pi/3)-pi/6)
        rows.append(mid+z*B[:,0]+rays*np.asarray(r).reshape(-1,1))
    part=loft(name,owner,mat,rows)
    # Each profile runs from the back face round the outside to the inset face.
    f=part.faces
    if f[0][0]!=0:part.faces=[p[::-1] for p in f]
    return part
def boss(name,owner,mat,mid,axis,r,half,b=.25,n=48):
    return lathe(name,owner,mat,mid,axis,[(-half,r-b),(-half+b*.23,r-b*.37),(-half+b,r),(half-b,r),(half-b*.23,r-b*.37),(half,r-b)],n)
def bearing(mid,r,half):
    outer=[(-half,r-.35),(-half+.08,r-.15),(-half+.35,r),(half-.35,r),(half-.08,r-.15),(half,r-.35)]
    inner=[(half,4.11),(half-.15,3.98),(-half+.15,3.98),(-half,4.11)]
    t=np.arange(56)*2*pi/56
    return loft('活动轴套','Jaw','Onyx' if r<7.3 else 'Argent',
                [mid+z*Z+rad*(np.cos(t[:,None])*X+np.sin(t[:,None])*Y) for z,rad in outer+inner],True)
def arc(name,owner,mat,R,r,t0,t1,steps,roll=.33):
    # Round stock with an eased edge at each joint.
    ang=np.arange(32)*2*pi/32
    ring=[(t0,r-roll),(t0+roll*.25/R,r-.3*roll)]
    ring.extend((t,r) for t in np.linspace(t0+roll/R,t1-roll/R,steps))
    ring.extend([(t1-roll*.25/R,r-.3*roll),(t1,r-roll)])
    return loft(name,owner,mat,[(R+w*np.cos(ang[:,None]))*polar(t)+w*np.sin(ang[:,None])*Z for t,w in ring])
def pad(name,owner,mat,R,width,thick,t0,t1):
    rows=[]
    for a in np.linspace(t0,t1,36):
        section=[]
        for i in range(4):
            for b in np.linspace(i*pi/2,(i+1)*pi/2,6):
                x=(width-1.3)*(1 if i in (0,3) else -1)+1.3*cos(b)
                z=(thick-1.3)*(1 if i<2 else -1)+1.3*sin(b)
                section.append((R+x)*polar(a)+z*Z)
        rows.append(section)
    return loft(name,owner,mat,rows)
def wire(name,owner,mat,mid,a,b,w,phi=0,seam=False,n=20,steps=24):
    # Racetrack (including the circular case) along X. Seam is a small upset
    # in the wire itself, not a loose floating ring.
    line=[]
    for sg in (1,-1):
        for t in np.linspace(-pi/2,pi/2,steps,endpoint=False):
            line.append((sg*(a-b+b*cos(t)),sg*b*sin(t),sg*cos(t),sg*sin(t),1.))
        if a>b+1.e-6:
            for u in ([1,.53,.32,.235,.173,.1,0,-.1,-.173,-.235,-.32,-.53] if seam and sg==1 else [1,0]):
                rad=1.
                if seam and sg==1:
                    rad=1.+(.055 if .14<abs(u)<.26 else -.016 if abs(u)<.05 else 0)
                line.append((sg*(a-b)*u,sg*b,0,sg,rad))
    t=np.arange(n)*2*pi/n
    v=cos(phi)*Y+sin(phi)*Z
    W=np.cross(X,v)
    return loft(name,owner,mat,[mid+x*X+y*v+w*k*(np.cos(t[:,None])*(u*X+h*v)+np.sin(t[:,None])*W) for x,y,u,h,k in line],True)
def socket(name,owner,pos,r,z,mat):
    # Inset socket walls, shallow shoulder and rounded rim with a dark floor.
    k=r/3.
    return [lathe(name,owner,mat,pos+z*Z,Z,[(v*k,t*k) for v,t in [(-1.95,2.8),(-1.75,3),(-.44,3),(-.27,2.97),(-.12,2.84),(-.025,2.65),(0,2.29),(-.02,1.9),(-.165,-1.39),(-.29,-1.28),(-.96,-1.28),(-1.1,-1.17)]]),
            lathe(name+' · 底',owner,'Recess',pos+(z-.99*k)*Z,Z,[(-.21*k,-1.21*k),(.02*k,-1.21*k)],24)]
def half(heavy):
    R,r,angle,eye=dimensions(heavy)
    p=R*polar(angle);cut=(r+3.3)/R
    m='Onyx' if heavy else 'Argent'
    rim='BlackTrim' if heavy else 'Rhodium'
    link='EbonChain' if heavy else 'Steel'
    stop=pi if heavy else 1.5*pi
    ds=.211 if heavy else .0035
    s=[arc('下弧','Cuff',m,R,r,stop+ds,angle+2*pi-cut,106),
       arc('上弧','Jaw',m,R,r,angle+cut,stop-ds,106)]
    # Hinge: two stepped leaves on a common pin, giving the moving arc
    # clearance from the opposite shoulder in both open and closed poses.
    for k,sign in [('Cuff',-1),('Jaw',1)]:
        a=angle+sign*cut*.90
        end=angle+sign*cut*1.18
        s.append(boss('轴座 · '+k,k,m,p+Z*sign*r*.427,Z,r+1.54,r*.407,.38,56)
                 if sign<0 else bearing(p+Z*sign*r*.427,r+1.54,r*.407))
        ab=sorted((angle+sign*cut*.615,end))
        u=pad('轴肩 · '+k,k,m,R,r*.905,r*.365,*ab)
        u.points+=sign*Z*r*.433
        s.append(u)
    s+=[boss('合页轴','Cuff',rim,p-Z*.45,Z,3.55,r*.874,.33),
        boss('轴垫','Cuff','Recess',p+Z*r*.868,Z,r*.754,.09,.055)]
    s+=socket('合页圆头','Cuff',p,3.78,r*1.113,rim)
    if heavy:
        # Outer cylinder, dark open recess and turned grooves.
        q=-R*X
        s.append(lathe('端筒','Cuff',m,q,-X,[(-6.3,9.1),(-6.1,9.8),(-5.8,10.15),(-5.1,10.4),(13.8,10.4),(14.4,10.25),(14.83,9.88),(15,9.34),(15,8.7),(14.57,8.45),(14.57,8.22),(14.93,8),(14.93,7.28),(14.68,6.8),(14.3,6.56),(10.1,6.56),(9.9,6.4)],72))
        s.append(boss('筒底','Cuff','Recess',q-10.27*X,-X,6.53,.12,.06))
        s.append(lathe('肩环','Cuff',rim,q,-X,[(-6.44,8.88),(-6.39,9.7),(-6,9.95),(-5.5,9.95)],56))
        # The visible shoe sits on both sides of the round bar.
        tip=s[1].points
        for j in range(10):
            face=tip[-(j+1)*32:len(tip)-j*32]
            face[:,1]+=(10.52-R*sin(ds)-sin(ds)*(np.sqrt(face[:,0]**2+face[:,1]**2)-R))*(1-j/10)
        s.append(pad('弧形连接座','Cuff',m,R,7.45,5.81,-.374,angle-cut*1.07))
        s.append(boss('底销','Cuff',rim,R*polar(-.263)-.21*Z,Z,3.48,6.05,.29))
        s+=socket('小轴','Cuff',R*polar(-.263),2.5,6.81,rim)
        s.append(boss('耳根','Cuff',m,X*(R+7.1),X,5.2,3.44,.55))
        s.append(wire('吊环','Cuff',link,X*eye,13.0,13.0,4.33,pi/2,n=24,steps=32))
    else:
        u=R*polar(stop+.115)
        # Pressed flat around the recessed head.
        face=s[0].points
        within=np.linalg.norm((face-u)[:,:2],axis=1)
        face[:,2]=np.minimum(face[:,2],5.05+np.maximum(within-3.3,0.)*.66)
        s.append(boss('圆环嵌座','Cuff','Steel',u+4.57*Z,Z,3.94,.68,.22))
        s+=socket('沉头螺钉','Cuff',u,3.31,6.56,rim)
        s.append(boss('接环座','Cuff',m,X*(R+4.8),X,4.17,2.0,.84))
        s.append(wire('吊环','Cuff',link,X*eye,8.7,8.1,3.16,pi/2,n=20,steps=32))
    return s
def dimensions(heavy):
    return (48.5,5.55,.407,67.4) if heavy else (46.,6.,pi/2,59.)
def types(heavy):
    if not heavy:
        return [[wire('短椭圆链','Chain','Steel',O,11.85,8.01,2.95,seam=True)]]
    link=[wire('锻链','Chain','EbonChain',O,17.25,12.5,3.9,seam=True,n=24)]
    drum=[lathe('短柱','Chain','Lacquer',O,X,[(-28.6,29.75),(-28.47,30.3),(-28.24,30.72),(-27.86,31.06),(-27.44,31.25),(-26.95,31.3),(26.95,31.3),(27.44,31.25),(27.86,31.06),(28.24,30.72),(28.47,30.3),(28.6,29.75)],96)]
    for i,sg in enumerate((-1,1)):
        q=sg*X
        drum.extend([lathe('端盖'+str(i),'Chain','Onyx',O,q,[(28.3,29.31),(28.68,29.23),(28.97,28.95),(29.12,28.52),(29.12,27.64),(28.96,27.35),(28.86,27.15),(28.86,26.55),(29.06,26.32),(29.06,10.5),(29.21,10.35),(29.72,9.5)],96),
                     boss('焊座'+str(i),'Chain','BlackTrim',29.7*q,q,9.0,1.1,.78,64),
                     wire('端耳'+str(i),'Chain','EbonChain',37.45*q,11.7,11.7,3.91,n=24,steps=28)])
    return [link,drum]
