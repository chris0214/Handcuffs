"""The cable graph is a tree. Terminals are driven by bones, every other
point (including the two three-way rings) is free. Distances in millimetres."""
import numpy as np
from math import sin,cos,pi
from .款式 import names,desc,shell,jaw,DEFAULTS,SLUGS
from . import 构件 as F
from .构件 import X,Y,Z,O,norm,basis
# outer half-length of wire centre, bend radius, wire radius, pitch
SPECS={
 7:(9.67,4.74,1.405,15.89,'Steel'),8:(9.67,5.68,1.405,15.89,'Steel'),
 0:(9.64,5.03,1.53,14.16,'Steel'),1:(10.55,5.47,1.68,15.89,'Steel'),
 2:(11.85,8.01,2.95,16.95,'Steel'),3:(17.25,12.5,3.9,25.35,'EbonChain')}
DRUM=4
def defaults(h):return DEFAULTS[h]
def link(h,k):
    if k==DRUM:return F.types(1)[1]
    if k in (5,6):
        r,w=(12.1,1.95) if k==5 else ((16.3,3.56) if h==1 else (13.45,2.19))
        return [F.wire('三向接环','Chain','EbonChain' if k==6 and h==1 else 'Steel',O,r,r,w,n=18,steps=27)]
    a,b,w,l,mat=SPECS[k]
    if k in (7,8):
        return [F.wire('中链过渡环' if k==8 else '细椭圆中链','Chain',mat,O,a,b,w,seam=True,n=18,steps=22)]
    return [F.wire('长圆链节','Chain',mat,O,a,b,w,seam=True,n=14 if k<3 else 18,steps=16)]
def layout(h,foot=None,bridge=None):
    foot=foot or DEFAULTS[h][0]
    bridge=bridge or DEFAULTS[h][1]
    specs=[]
    def strand(a,b,key,n,ea,eb,goal=None):
        kinds=[key]*n
        if h==3:
            kinds=kinds[:n//2]+[DRUM,key,DRUM]+kinds[n//2+1:]
        offs=np.zeros(len(kinds));offs[0]+=ea;offs[-1]-=eb
        base=SPECS[key][3];pitch=base
        if goal:
            d=(goal-ea-eb-(170.6 if h==3 else 0))/n
            pitch=np.clip(d,base*.94,base*1.029)
        lens=np.array([85.3 if k==DRUM else pitch for k in kinds])
        lens[0]+=ea;lens[-1]+=eb
        specs.append(dict(a=a,b=b,kinds=kinds,lens=lens,off=offs*.5))
    def cnt(x):return max(3,round((x-1.)*.5)*2+1)
    if h<2:
        for j in (0,1):
            strand(j,4,h,3,3.19,7.67)
        for j in (2,3):
            key=3 if h else 1
            u,v=(7.81,11.97) if h else (4.33,10.18)
            strand(j,5,key,cnt((foot*.5-u-v)/SPECS[key][3]),u,v,foot*.5)
        strand(4,5,7,cnt((bridge-19.25)/SPECS[7][3]),7.82,10.26 if h else 8.38,bridge)
        # Let the two terminal eyes fit the thicker three-way junction rings.
        specs[-1]['kinds'][0]=specs[-1]['kinds'][-1]=8
    else:
        ea=5.05 if h==2 else 8.1
        n=cnt((foot-2*ea-(170.6 if h==3 else 0))/SPECS[h][3])
        strand(0,1,h,n,ea,ea,foot)
    return specs
def length(h,s):
    return np.rint([s[2]['lens'].sum()*2,s[4]['lens'].sum()] if h<2 else [s[0]['lens'].sum(),0]).astype(int).tolist()

def catenary(a,b,L,kinds):
    # Exact discrete equilibrium for one span. Solve horizontal and vertical
    # tension in the plane of gravity and the two anchors.
    d=b-a;l=np.linalg.norm(d);u=np.linspace(0,1,len(L)+1)
    xy=d-d[2]*Z;x=np.linalg.norm(xy)
    if l>L.sum()*.99995:return a+(np.r_[0,L.cumsum()]/L.sum())[:,None]*d
    mass=np.array([5.2 if k==DRUM else 1. for k in kinds])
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
    if h>=2:
        span=s[0]['lens'].sum()
        z=span*.39+35
        return np.array([np.array([i*.375*span,0,z]) for i in (-1,1)])
    # Hanging presentation. Connection rings are free during playback.
    hl,fl,cl=[s[k]['lens'].sum() for k in (0,2,4)]
    bottom=.49*fl+94
    low=np.array([0.,.443*fl,bottom+.078*fl])
    high=low+cl*np.array([0.,.200,.970])
    hand=[high+np.array([i*.714*hl,0.,.69*hl]) for i in (-1,1)]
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
                if a==4:side=norm(Y-.105*Z)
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
                f=j/(len(path)-2)
                phase=j*pi/2
                phase+=.056*sin(3.46*j+.8)
                ref=interpol(t,u,v,f)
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
        for a,b,l in self.cables:
            if self.kind[a]==DRUM:weights[[a,b]]=.27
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
