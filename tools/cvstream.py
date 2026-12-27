# 새턴식 시네팩 «띠 1개» 흐름 해독기 — 프레임마다 코드북 상태와 칸별 선택(건너뜀 0 / 1바이트 1 / 4바이트 4)을 돌려준다
import struct,numpy as np
def entry_rgb(C):
    "C=(n,6) y0..y3,u,v(부호) → (n,4,3), ffmpeg·새턴 식 정수 계산"
    C=C.astype(int);y=C[:,:4];u=C[:,4:5];v=C[:,5:6]
    return np.clip(np.stack([y+2*v,y-(u>>1)-v,y+2*u],2),0,255).astype('u1')
class Dec:
    def __init__(s,w,h):
        s.w,s.h=w,h;s.C4=np.zeros((256,6),int);s.C1=np.zeros((256,6),int);s.n=w*h//16;s.b=np.zeros((s.n,4,4,3),'u1')
    def codebook(s,C,cid,d):
        p=0;i=0
        if cid&0x100:   # 골라 바꾸기
            while p<len(d) and i<256:
                m=struct.unpack_from('>I',d,p)[0];p+=4
                for k in range(32):
                    if m>>(31-k)&1 and i<256: C[i]=np.concatenate([np.frombuffer(d[p:p+4],'u1'),np.frombuffer(d[p+4:p+6],'i1')]);p+=6
                    i+=1
        else:
            n=len(d)//6;a=np.frombuffer(d[:n*6],'u1').reshape(n,6).astype(int);a[:,4:]=(a[:,4:]+128)%256-128;C[:n]=a
    def frame(s,f):
        assert struct.unpack_from('>H',f,8)[0]==1;p=12;sid,sz=struct.unpack_from('>HH',f,p);q=p+12;s.key=sid==0x1000;kind=np.zeros(s.n,int);idx=np.zeros((s.n,4),int);s.up=[0,0]
        while q<p+sz:
            cid,cs=struct.unpack_from('>HH',f,q);d=f[q+4:q+cs]
            if cid>>8 in(0x20,0x21): s.up[0]=cs;s.codebook(s.C4,cid,d)
            elif cid>>8 in(0x22,0x23): s.up[1]=cs;s.codebook(s.C1,cid,d)
            else:
                r=0;bits=0;nb=0
                def bit():
                    nonlocal r,bits,nb
                    if nb==0: bits=struct.unpack_from('>I',d,r)[0];r+=4;nb=32
                    nb-=1;return bits>>nb&1
                for k in range(s.n):
                    if cid==0x3100 and not bit(): continue
                    if cid==0x3200 or not bit(): kind[k]=1;idx[k]=d[r];r+=1
                    else: kind[k]=4;idx[k]=list(d[r:r+4]);r+=4
            q+=cs
        s.kind,s.idx=kind,idx;R4=entry_rgb(s.C4);R1=entry_rgb(s.C1)
        m=kind==4;s.b[m]=blk4(R4[idx[m]]);m=kind==1;s.b[m]=blk1(R1[idx[m,0]])
    def img(s): return s.b.reshape(s.h//4,s.w//4,4,4,3).transpose(0,2,1,3,4).reshape(s.h,s.w,3)
def blk4(q): # (n,4묶음,4점,3)
    return q.reshape(-1,2,2,2,2,3).transpose(0,1,3,2,4,5).reshape(-1,4,4,3)
def blk1(e): # (n,4점,3): 점 하나가 2×2
    return np.repeat(np.repeat(e.reshape(-1,2,2,3),2,1),2,2)
