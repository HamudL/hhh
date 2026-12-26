"""Turns the ink drawing into a solid: every brush stroke becomes a rounded body that sits on the relief of a head.
Writes tiger.npz: V (n,3) in drawing units (x right, y down, z towards the viewer), T triangles, N normals, S = distance to the stroke edge."""
import numpy as np, cv2, sys
from scipy import ndimage as nd
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from paths import D,HERE
m=cv2.imread(HERE+'tiger_mask.png',0)<128
G=int(sys.argv[1]) if len(sys.argv)>1 else 3          # grid step in drawing units
H,W=m.shape
sd=(nd.distance_transform_edt(m)-nd.distance_transform_edt(~m)).astype(np.float32)
sd=cv2.GaussianBlur(sd,(0,0),1.6)
def relief(x,y):
    """height of the head under a point of the drawing"""
    qx,qy=(x-1145)/1010,(y-1140)/980
    z=np.sqrt(np.maximum(0,1-qx**2-qy**2))*430
    g=lambda cx,cy,rx,ry,h:h*np.exp(-((x-cx)/rx)**2-((y-cy)/ry)**2)
    z+=g(1140,1200,330,250,300)                      # muzzle
    z+=g(1145,1090,150,110,70)                       # nose
    z+=g(1150,980,120,330,95)                        # bridge of the nose
    z+=g(870,770,240,90,75)+g(1465,770,240,90,75)    # brows
    z-=g(866,868,130,95,80)+g(1468,868,140,95,80)    # eye sockets
    z-=g(1140,1560,215,230,330)                      # throat
    z+=g(1140,1880,260,120,150)                      # chin
    z-=g(420,480,260,240,150)+g(1890,480,260,240,150)# ears lie back
    return z
def main():
    ys=np.arange(300,H-60,G);xs=np.arange(180,W-100,G)
    X,Y=np.meshgrid(xs,ys); D=sd[Y,X]
    # marching squares on a regular grid: cells cut at the stroke edge
    ny,nx=D.shape; idx=-np.ones((ny,nx),np.int64); inside=D>0
    V=[];n=0
    idx[inside]=np.arange(inside.sum()); n=int(inside.sum())
    px=X[inside].astype(np.float32);py=Y[inside].astype(np.float32);pd=D[inside]
    ex={};EX=[];EY=[]
    def edge(j,i,jj,ii):
        k=(j,i,jj,ii) if (j,i)<(jj,ii) else (jj,ii,j,i)
        if k not in ex:
            a,b=D[k[0],k[1]],D[k[2],k[3]];t=a/(a-b)
            ex[k]=n+len(EX);EX.append(X[k[0],k[1]]*(1-t)+X[k[2],k[3]]*t);EY.append(Y[k[0],k[1]]*(1-t)+Y[k[2],k[3]]*t)
        return ex[k]
    T=[]
    c=inside[:-1,:-1].astype(int)+inside[:-1,1:]+inside[1:,:-1]+inside[1:,1:]
    J,I=np.nonzero(c==4); a,b,d,e=idx[J,I],idx[J,I+1],idx[J+1,I],idx[J+1,I+1]
    T.append(np.stack([a,d,b],1));T.append(np.stack([b,d,e],1))
    P=[]
    J,I=np.nonzero((c>0)&(c<4))
    for j,i in zip(J,I):
        q=[(j,i),(j+1,i),(j+1,i+1),(j,i+1)]
        s=[inside[k] for k in q]
        if sum(s)==2 and s[0]==s[2]:             # saddle: two corners
            for k in range(4):
                if s[k]: P.append((idx[q[k]],edge(*q[k],*q[(k+1)%4]),edge(*q[(k-1)%4],*q[k])))
            continue
        poly=[]
        for k in range(4):
            if s[k]: poly.append(idx[q[k]])
            if s[k]!=s[(k+1)%4]: poly.append(edge(*q[k],*q[(k+1)%4]))
        for k in range(1,len(poly)-1): P.append((poly[0],poly[k],poly[k+1]))
    T.append(np.array(P,np.int64))
    T=np.concatenate(T)
    px=np.concatenate([px,np.array(EX,np.float32)]);py=np.concatenate([py,np.array(EY,np.float32)]);pd=np.concatenate([pd,np.zeros(len(EX),np.float32)])
    return px,py,pd,T,n
if __name__=='__main__':
    px,py,pd,T,n=main()
    R=30.;r=np.minimum(pd,R)
    h=np.sqrt(np.maximum(0,R*R-(R-r)**2))             # quarter circle up to a flat top
    z=relief(px,py)
    m0=len(px)
    front=np.stack([px,py,z+h*1.15],1);back=np.stack([px,py,z-h*.75],1)
    V=np.concatenate([front,back]);b=np.arange(m0)+m0;b[n:]=np.arange(n,m0)   # both halves share the rim
    T2=np.concatenate([T,b[T][:,::-1]])
    used=np.unique(T2);re=-np.ones(len(V),np.int64);re[used]=np.arange(len(used));V=V[used];T2=re[T2]
    np.savez(D+'tiger.npz',V=V.astype(np.float32),T=T2.astype(np.int32),D=np.concatenate([pd,-pd])[used].astype(np.float32))
    print('verts',len(V),'tris',len(T2),V.min(0),V.max(0))
