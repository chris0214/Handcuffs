# SPDX-License-Identifier: GPL-3.0-or-later
"""Position dynamics for 11 and 14. Millimetres, seconds, right-handed Z-up.
The endpoints are attached to sliding collars. A braced tree Jacobian enforces
the wire pitch simultaneously across all branches. No external dependencies."""
import numpy as np

def unit(V):
    return V/np.maximum(np.linalg.norm(V,axis=-1,keepdims=True),1.e-10)
def dot(A,B):return (A*B).sum(-1)
def carry(old,t,y):
    # Minimal rotation of the transverse frame. Avoid roll flips near vertical.
    v=old+t
    skip=dot(v,v)<.00001
    w=y-(dot(y,t)/np.maximum(1.+dot(old,t),1.e-6))[:,None]*v
    w[skip]=y[skip]
    return unit(w-dot(w,t)[:,None]*t)
def solve(net,frames,fps,mu,damping,slide,substeps=4,pre=14):
    P=net.P.copy()
    count=net.endpoints
    A,B,L=np.array(net.cables).T
    A=A.astype(int);B=B.astype(int)
    kinds=net.kind[A]
    # Stadium-shaped wire centreline (straight half-length, radius, wire).
    profile=np.array([[4.61,5.03,1.53],[5.08,5.47,1.68],[3.84,8.01,2.95]])[kinds]
    arc,radius,wire=profile.T
    off=net.shift[A]
    mass=np.ones(len(P));mass[:count]=1/22
    ishub=count==4
    if ishub:mass[4:6]=.48
    G=np.eye(len(P))[B]-np.eye(len(P))[A]
    Gm=mass[:,None]*G.T
    H=G@Gm
    iedge=np.diag_indices(len(L))
    s0=frames[0]
    U=unit(P[B]-P[A]);Y=unit(net.cross[A])
    anchors=s0[0]+s0[1][:,:,0]*s0[2][:,None]
    P+=net.blend@(anchors-net.origins)
    V=np.zeros_like(P)
    U2=unit(P[B]-P[A]);Y=carry(U,U2,Y);U=U2
    dt=1./fps/substeps
    result=[]
    # Non-neighbour link centres repel. The two links sharing a joint must interlock.
    ix,jx=np.triu_indices(len(A),1)
    ok=(A[ix]!=A[jx])&(B[ix]!=B[jx])&(A[ix]!=B[jx])&(B[ix]!=A[jx])
    ix,jx=ix[ok],jx[ok]
    limit=(arc+radius+wire)*.88
    avoid=(limit[ix]+limit[jx])**2
    def separate():
        mid=(P[A]+P[B])*.5
        d=mid[ix]-mid[jx]
        dist=dot(d,d)
        close=dist<avoid
        if not close.any():return
        u,v=ix[close],jx[close]
        move=d[close]*(np.sqrt(avoid[close]/np.maximum(1.e-8,dist[close]))-1.)[:,None]
        move*=.88/(wpair[u]+wpair[v])[:,None]
        for e in (A,B):
            np.add.at(P,e[u],mass[e[u],None]*move)
            np.add.at(P,e[v],-mass[e[v],None]*move)
    # Limit the sag at a junction by the actual circular ring radius.
    hubZ=np.array([14.05,15.64]) if ishub else None
    scatter=(G!=0).T.astype(float)
    degree=scatter.sum(1)
    # Each bend retains its order and moves with the two adjacent links.
    rad=np.max(scatter*(radius+wire)[None,:],axis=1)
    if ishub:rad[4:6]=hubZ
    wpair=mass[A]+mass[B]
    wc=2*mass/np.maximum(1,degree)
    def floorpush(ground):
        d=P[B]-P[A];t=unit(d)
        y=carry(U,t,Y)
        z=t[:,2]
        height=arc*abs(z)+radius*np.hypot(z,y[:,2])+wire+(.16 if ishub else .29)
        gap=ground+height-(P[A,2]+P[B,2])*.5-off*z
        P[:,2]+=wc*(scatter@(np.maximum(gap,0.)/wpair))
        if ishub:P[4:6,2]=np.maximum(P[4:6,2],ground+hubZ+.08)
        return (scatter@(gap>-.5))>0
    for frame in range(-pre,len(frames)):
        now=frames[max(0,frame)];last=frames[max(0,frame-1)]
        for sub in range(substeps):
            a=(sub+1)/substeps
            center,basis,arm,gap,colliders,ground=[(1-a)*x+a*y for x,y in zip(last,now)]
            axis=unit(basis[:,:,2]);side=unit(basis[:,:,0])
            anchor=side*arm[:,None]+center
            # Sleeve endpoints are capsule centres, not collision geometry for rendering.
            start=colliders[:,:3];seg=colliders[:,3:6]-start
            den=np.maximum(1.e-8,dot(seg,seg))
            field=colliders[:,6]+rad[count:,None]+.5
            def project():
                local=P[:count]-anchor
                v=dot(local,axis)
                d=local-v[:,None]*axis
                travel=np.clip(v,-slide,slide) if frame>0 else 0*v
                P[:count]=anchor+travel[:,None]*axis+d*np.minimum(1.,gap/np.maximum(np.linalg.norm(d,axis=1),1.e-8))[:,None]
                p=P[count:]
                delta=p[:,None]-start
                t=np.clip(dot(delta,seg)/den,0.,1.)
                dr=delta-seg*t[:,:,None]
                d2=dot(dr,dr)
                if np.any(d2<field*field):
                    norm=np.sqrt(np.maximum(d2,1.e-10))
                    p[:]+=np.sum((np.maximum(0,field/norm-1))[:,:,None]*dr,axis=1)
            old=P.copy()
            V[:,2]-=9810*dt
            V*=np.exp(-damping*dt)
            P+=V*dt
            for it in range(10):
                delta=P[B]-P[A]
                lengths=np.maximum(np.linalg.norm(delta,axis=1),1.e-9)
                D=delta/lengths[:,None]
                K=H*(D@D.T)
                K[iedge]+=1.e-6
                lam=np.linalg.solve(K,L-lengths)
                dx=Gm@(lam[:,None]*D)
                P+=dx*np.minimum(1,8/np.maximum(np.linalg.norm(dx,axis=1),1.e-8))[:,None]
                if it in (1,4,7):separate()
                if P[:,2].min()<ground+16:
                    touch=floorpush(ground)
                else:touch=np.zeros(len(P),bool)
                project()
            U2=unit(P[B]-P[A]);Y=carry(U,U2,Y);U=U2
            V=(P-old)/dt
            if touch.any():
                speed=np.linalg.norm(V[touch,:2],axis=1)
                V[touch,:2]*=np.maximum(0.,1.-mu*9810*dt/np.maximum(speed,1.e-8))[:,None]
            speed=np.linalg.norm(V,axis=1)
            V*=np.minimum(1.,2400/np.maximum(speed,1.e-8))[:,None]
        if frame<0:continue
        t=unit(P[B]-P[A])
        mat=np.stack((t,Y,np.cross(t,Y)),axis=2)
        loc=(P[A]+P[B])*.5+off[:,None]*t
        if ishub:
            loc=np.vstack((loc,P[4:6]))
            hub=[]
            for j in (4,5):
                left,right=P[A[B==j][:2]]-P[j]
                x=unit(right-left)
                z=unit(np.cross(x,(left+right)*.5))
                if np.linalg.norm(z)<.95:z=unit(np.cross(x,[0.,0.,1.]))
                if result and dot(z,result[-1][2][len(A)+j-4,:,2])<0:z=-z
                hub.append(np.column_stack((x,np.cross(z,x),z)))
            mat=np.concatenate([mat,hub])
        clearance=loc[:len(A),2]-ground-arc*abs(t[:,2])-radius*np.hypot(t[:,2],Y[:,2])-wire
        stretch=np.linalg.norm(P[B]-P[A],axis=1)-L
        if not np.all(np.isfinite(P)):raise ValueError('模拟异常，检查目标位置与链长。')
        result.append((P[:count]-arm[:,None]*side,loc,mat,float(np.max(abs(stretch))),float(clearance.min()),int(np.sum(clearance<.6)),P.copy()))
    return result
