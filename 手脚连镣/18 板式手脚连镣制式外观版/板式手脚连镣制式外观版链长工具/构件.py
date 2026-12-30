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
