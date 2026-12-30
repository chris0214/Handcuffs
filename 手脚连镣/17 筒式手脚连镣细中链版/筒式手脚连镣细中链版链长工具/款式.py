"""Photo-derived external shells and the two smooth legacy cuffs. Units in mm."""
from .构件 import *
TITLES=['板式手脚连镣 A 型','手脚连镣 SKJL-C 型','银色圆环长链脚镣','黑色双短柱长链脚镣']
SLUGS=['PlateA','SKJL-C','OrbitLong','DrumLong']
LABELS=['板式手脚連鐐細鏈', '筒式手脚連鐐細鏈', '銀色圓環長鏈脚鐐', '黒色双短柱長鏈脚鐐']
DEFAULTS=[(552,700),(370,700),(502,0),(617,0)]
def names(h):return ['L_Hand','R_Hand','L_Cuff','R_Cuff'] if h<2 else ['L_Cuff','R_Cuff']
def jaw(name):return name[:2]+('Finger' if name.endswith('Hand') else 'Jaw')
def tooth(h,name):return h==0 or name.endswith('Hand')
def desc(name):return ('左' if name[0]=='L' else '右')+('手' if name.endswith('Hand') else '脚')

# 这两块网格来自同合集的独立道具。转颈与吊环仍由链条工具生成。
class CuffMesh:
    def __init__(self, name, owner, points, faces, normals, slots):
        self.name,self.owner = name,owner
        self.points,self.faces,self.normals,self.slots = points,faces,normals,slots
    def transform(self,R,p,pre='',owner=None):
        f=self.faces if np.linalg.det(R)>0 else self.faces[:,::-1]
        return CuffMesh(pre+self.name,owner or self.owner,self.points@R.T+p,f,self.normals@R.T,self.slots)

def silver(ankle,barrel):
    from pathlib import Path
    with np.load(Path(__file__).with_name('银色铐体.npz'),allow_pickle=False) as data:
        scale=1.0 if barrel else (2.44 if ankle else 2.04)
        end=84.1 if barrel else (26.205*scale)
        endpt=np.array([84.1,-.86,0.]) if barrel else np.array([0.,0.,0.])
        shift=end*X-scale*endpt
        pivot=scale*data['piv']+shift
        parts=[]
        for i in ('0','1'):
            label=('圆筒锁座与夹板' if barrel else '弧肩夹板与锁壳') if i=='0' else '活动齿弧'
            parts.append(CuffMesh(label,'Cuff' if i=='0' else 'Jaw',
                        data[i+'co']*scale+shift,data[i+'f'],data[i+'n'],data[i+'mat']))
    parts.append(lathe('转颈','Cuff','Rhodium',X*end,X,[(-1.1,3.03),(.4,3.26),(.83,3.57),(2.,3.57),(2.18,2.71),(3.64,2.71),(3.83,3.21),(5.,3.21),(5.27,2.8)],40))
    eye=end+10.55
    parts.append(wire('吊环','Cuff','Steel',eye*X,7.21,5.55,1.85,pi/2,n=16,steps=22))
    return parts,pivot,eye

def shell(h,hand):
    if h==0 or hand:return silver(not hand,h==1)
    heavy=h!=2
    r,w,a,eye=dimensions(heavy)
    parts=half(heavy)
    if h==1:
        # SKJL-C features plain black end rings on the lower pair.
        M=np.eye(3)*.929
        for u in parts:u.points=u.points@M
        return parts,.929*r*polar(a),eye*.929
    return parts,r*polar(a),eye
