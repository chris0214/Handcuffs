"""No. 18. Dimensions are visual estimates in Blender millimetres."""
import numpy as np
from math import sin,cos,pi
from .款式 import names,desc,shell,jaw,DEFAULTS,SLUGS
from . import 构件 as F
from .构件 import X,Y,Z,O,norm,basis

# Half length, bend radius, gauge radius, free pitch
SPECS={0:(10.1,6.55,1.87,15.70),1:(16.55,7.56,1.98,28.7),
       7:(15.6,6.27,1.53,27.64),8:(15.6,6.55,1.53,27.64)}
def defaults(h):return DEFAULTS[h]
def link(h,k):
    if k in (5,6):
        a,b,r=(9.32,7.12,1.85) if k==5 else (12.79,8.68,1.96)
        return [F.wire('分链环','Chain','Steel',O,a,b,r,seam=True,n=20,steps=26)]
    a,b,w,l=SPECS[k]
    return [F.wire({0:'手链',1:'脚间长环',7:'中链长环',8:'中链端环'}[k],
                   'Chain','Steel',O,a,b,w,seam=True,n=18,steps=22)]
def layout(h,foot=None,bridge=None):
    foot=foot or DEFAULTS[h][0]
    bridge=bridge or DEFAULTS[h][1]
    specs=[]
    def strand(a,b,key,goal,ea,eb):
        base=SPECS[key][3]
        free=goal-ea-eb
        n=max(1,round(free/base))
        pitch=np.clip(free/n,base*.938,base*1.008)
        lens=np.full(n,pitch); off=np.zeros(n)
        lens[0]+=ea;lens[-1]+=eb;off[0]+=ea;off[-1]-=eb
        specs.append(dict(a=a,b=b,kinds=[key]*n,lens=lens,off=off*.5))
    for j in (0,1):strand(j,4,0,28.42,5.64,7.08)
    for j in (2,3):strand(j,5,1,foot*.5,5.38,8.42)
    strand(4,5,7,bridge,4.9,6.35)
    specs[-1]['kinds'][0]=specs[-1]['kinds'][-1]=8
    return specs
def length(h,s):
    return np.rint([s[2]['lens'].sum()*2,s[4]['lens'].sum()]).astype(int).tolist()

def catenary(a,b,L,kinds):
    # Exact discrete equilibrium for one span. Solve horizontal and vertical
    # tension in the plane of gravity and the two anchors.
    d=b-a;l=np.linalg.norm(d);u=np.linspace(0,1,len(L)+1)
    xy=d-d[2]*Z;x=np.linalg.norm(xy)
    if l>L.sum()*.99995:return a+(np.r_[0,L.cumsum()]/L.sum())[:,None]*d
    mass=np.ones(len(kinds))
    w=(mass.cumsum()-.5*mass)/mass.sum()-.5
    # Nested monotone solves remain well-conditioned for steep spans.
    lo=0.;hi=150.
    for i in range(35):
        T=(lo+hi)/2
        low=-400.;high=400.
        for j in range(40):
            V=.5*(low+high);lengths=L/np.hypot(w+V,T)
            if (lengths@(w+V))<d[2]:low=V
            else:high=V
        if lengths.sum()*T<x:lo=T
        else:hi=T
    delta=lengths[:,None]*(norm(xy)*T+(w+V)[:,None]*Z)
    return np.vstack((a,a+delta.cumsum(0)))

def pose(h,s):
    # Hanging presentation. Connection rings are free during playback.
    hl,fl,cl=[s[k]['lens'].sum() for k in (0,2,4)]
    bottom=.49*fl+94
    low=np.array([0.,.443*fl,bottom+.078*fl])
    high=low+cl*np.array([0.,.200,.970])
    hand=[high+np.array([i*.854*hl,0.,.520273006*hl]) for i in (-1,1)]
    feet=[np.array([i*.765*fl,0.,bottom]) for i in (-1,1)]
    return np.array(hand+feet+[high,low])

def transforms(H,h):
    coords={'ROOT':H[:len(names(h))].mean(0)}
    parts=[];angles={}
    for j,name in enumerate(names(h)):
        body,piv,eye=shell(h,'Hand' in name)
        sign=(-1)**j
        # Slight inclination lets the plate faces read from the front.
        t=.39 if h<2 else 0.
        M=np.array([[sign,0,0],[0,cos(t),-sin(t)],[0,sin(t),cos(t)]])
        q=H[j]-M@X*eye
        coords[name]=q
        coords[jaw(name)]=q+M@piv
        angles[name]=M@Z
        for u in body:
            if '吊环' in u.name and 'Hand' in name:
                c=cos(-.28);s=sin(-.28)
                u=u.transform(np.array([[1.,0,0],[0,c,-s],[0,s,c]]),O)
            parts.append(u.transform(M,q,desc(name)+' · ',name if u.owner=='Cuff' else jaw(name)))
    return coords,angles,parts

def orient(t,v):return norm(v-t*(v@t))
def interpol(t,a,b,f):
    a=orient(t,a);b=orient(t,b)
    rad=np.arctan2(np.cross(a,b)@t,a@b)
    return a*cos(rad*f)+np.cross(t,a)*sin(rad*f)

class Net:
    def __init__(self,h,foot=None,bridge=None,anchors=None):
        self.h=h
        self.spans=layout(h,foot,bridge)
        self.sizes=length(h,self.spans)
        H=pose(h,self.spans) if anchors is None else np.array(anchors,dtype=float);self.H=H
        grips=len(names(h))
        count=len(H)+sum(len(s['kinds'])-1 for s in self.spans)
        self.P=P=np.zeros((count,3));P[:len(H)]=H
        self.blend=W=np.zeros((count,grips));W[:grips]=np.eye(grips)
        if h<2:W[4,:2]=.5;W[5,2:]=.5
        self.to=to=np.arange(count)
        self.kind=kind=np.full(count,-1,dtype=int)
        self.shift=shift=np.zeros(count)
        self.cross=cross=np.zeros_like(P)
        self.cables=[]
        cursor=len(H)
        for e in self.spans:
            a,b=e['a'],e['b']
            l=e['lens'];n=len(l)
            path=np.r_[a,np.arange(cursor,cursor+n-1),b]
            e['path']=path
            P[path]=catenary(H[a],H[b],l,e['kinds'])
            P[b]=H[b]
            u=l.cumsum()[:-1]/l.sum()
            W[path[1:-1]]=W[a]+(W[b]-W[a])*u[:,None]
            to[path[:-1]]=path[1:];kind[path[:-1]]=e['kinds'];shift[path[:-1]]=e['off']
            cursor+=n-1
        # Junction rings sit in the plane spanned by the two outer branches.
        self.hub={}
        if h<2:
            for a,k,t in [(4,5,0),(5,6,2)]:
                side=norm(np.cross(X,P[self.spans[t]['path'][-2]]-H[a]))
                if a==4:side=norm(Y+.085*Z)
                else:side=norm(Y-.669*Z)
                if side[1]<0:side=-side
                self.hub[a]=(k,side)
        y=np.array([0.,cos(.39),sin(.39)]) if h<2 else Y
        for e in self.spans:
            path=e['path']
            u=self.hub[e['a']][1] if e['a'] in self.hub else y
            v=self.hub[e['b']][1] if e['b'] in self.hub else y
            if u@v<0:v=-v
            for j,i in enumerate(path[:-1]):
                t=norm(P[to[i]]-P[i])
                f=j/max(1,len(path)-2)
                phase=j*pi/2
                phase+=.041*sin(3.46*j+.8)
                # Even spans end with a 90 degree twist to thread the last eye.
                tip=v if (len(path)-1)%2 else np.cross(t,v)
                ref=interpol(t,u,tip,f)
                cross[i]=cos(phase)*ref+sin(phase)*np.cross(t,ref)
                self.cables.append((i,to[i],e['lens'][j]))
        self.map={k:link(h,k) for k in sorted(set(kind)-{-1}|{k for k,_ in self.hub.values()})}
        self.targets=[]
        # Order of the template groups is also the order used by Blender.
        for k in self.map:
            for i in np.where(kind==k)[0]:
                t=norm(P[to[i]]-P[i])
                self.targets.append((int(i),k,basis(t,cross[i]),.5*(P[to[i]]+P[i])+shift[i]*t))
            for i,(key,axis) in self.hub.items():
                if k==key:self.targets.append((i,k,basis(X,np.cross(axis,X)),P[i]))
        self.endpoints=grips
        self.origins=H[:grips]
    def attributes(self):
        n=len(self.P);hub=np.full(n,-1,dtype=float)
        v=np.zeros((n,3))
        for i,(k,axis) in self.hub.items():hub[i]=k;v[i]=np.cross(axis,X)
        weights=np.full(n,1.)
        weights[:self.endpoints]=0.
        weights[np.isin(self.kind,[7,8])]*=1.10
        neighbors=np.repeat(np.arange(n)[:,None],3,axis=1)
        lens=np.zeros((n,3));gain=np.zeros_like(lens)
        deg=np.zeros(n,dtype=int)
        for a,b,l in self.cables:
            for i,j in [(a,b),(b,a)]:
                k=deg[i];deg[i]+=1
                neighbors[i,k]=j;lens[i,k]=l*.001
                gain[i,k]=weights[i]/max(weights[i]+weights[j],.001)
        data=dict(fixed=1.*(weights==0),other=self.to,part=self.kind,hub=hub,
                  axial=self.shift*.001,side=self.cross,ringY=v,rest=(self.P-self.blend@self.origins)*.001)
        for j in range(self.endpoints):
            data['w%d'%j]=self.blend[:,j]
        for k in range(3 if self.h<2 else 2):
            data['id%d'%k]=neighbors[:,k]
            data['le%d'%k]=lens[:,k]
            data['gain%d'%k]=gain[:,k]*np.where(deg==3,.60,.905)
        return data
