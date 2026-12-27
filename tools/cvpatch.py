# 시네팩 부분 고치기: 바뀐 칸만 다시 부호화하고 나머지 칸은 원본 부호를 그대로 씀. 조각 길이는 원본과 똑같이(끝을 0으로 채움)
import sys;sys.path[:0]=['tools','../senna-kr-patch/tools']
import struct,numpy as np
from cvstream import *
from cvid import quads,near,rnd,_L
TAU=300.
def tob(img): h,w,_=img.shape;return img.reshape(h//4,4,w//4,4,3).transpose(0,2,1,3,4).reshape(-1,4,4,3)
def q4(b): return b.reshape(-1,2,2,2,2,3).transpose(0,1,3,2,4,5).reshape(-1,4,4,3)   # 칸→(n,4묶음,4점,3)
def err(a,b): e=((a.astype(float)-b.astype(float))**2).reshape(len(a),4,-1) if a.ndim==4 and a.shape[2]==4 and a.shape[1]==4 else None;e=e.sum(2);return (e+e*e/(4*TAU)).sum(1)
def kfit(X,w,C,it=6):
    "X 를 len(C) 묶음으로. C=처음 값(밝은·먼 것부터 고름)"
    K=C;j=[int(w.argmax())];d=((X-X[j[0]])**2).sum(1)
    while len(j)<K:
        k=int((d*np.sqrt(w)).argmax())
        if d[k]<1:break
        j.append(k);d=np.minimum(d,((X-X[k])**2).sum(1))
    C=X[j].copy()
    for _ in range(it):
        a,e=near(X,C);g=w*(1+e/TAU);S=np.bincount(a,g,len(C));ok=S>0
        for c in range(6): C[ok,c]=(np.bincount(a,g*X[:,c],len(C))/np.maximum(S,1e-9))[ok]
    return C
class Patch:
    M4,M1=72,32;MAX=15372   # MAX=원본에서 가장 큰 프레임
    def __init__(s,w,h): s.w,s.h,s.D=w,h,Dec(w,h);s.E4=np.zeros((256,6),int);s.E1=np.zeros((256,6),int);s.P=s.D.b.copy();s.st=[]
    def same(s): return np.array_equal(s.P,s.D.b) and np.array_equal(s.E4,s.D.C4) and np.array_equal(s.E1,s.D.C1)
    def merge(s,C,idx,M):
        "쓰는 부호가 너무 많으면 드물고 이웃이 가까운 것부터 합쳐 M 개를 비움 → 새 idx"
        u,c=np.unique(idx,return_counts=True);need=M-(256-len(u))
        if need<=0: return idx
        X=C[u]@_L.T;alive=np.ones(len(u),bool);mp={}
        dd=((X[:,None]-X[None])**2).sum(2)+np.eye(len(u))*1e12;cn=c.astype(float).copy()
        for _ in range(need):
            cost=cn*dd.min(1);cost[~alive]=1e30;k=int(cost.argmin());t=int(dd[k].argmin());mp[u[k]]=u[t];cn[t]+=cn[k];alive[k]=0;dd[k]=1e12;dd[:,k]=1e12
        lut=np.arange(256)
        for k in mp:
            t=k
            while t in mp:t=mp[t]
            lut[k]=t
        return lut[idx]
    def frame(s,f,edit,extra=0):
        "f=원본 프레임, edit(원본 그림)→새 그림 또는 None"
        D=s.D;D.frame(f);img=D.img();new=edit(img)
        if new is None and s.same(): return f
        T=D.b if new is None else tob(new);chg=(T!=D.b).any((1,2,3));key=D.key
        off=(s.P!=D.b).any((1,2,3))
        copy=(D.kind>0)&~chg
        # 키 프레임: 한 가지 색뿐인 칸(검은 바탕)은 1바이트 방식으로 바꿔 자리를 벎(화소는 같음)
        if key and new is not None: flat=(D.b==D.b[:,:1,:1]).all((1,2,3))&(D.kind==4);copy&=~flat
        else: flat=np.zeros(D.n,bool)
        S=chg|flat|((D.kind==0)&off)
        idx=D.idx.copy();kind=np.where(copy,D.kind,0);c4=copy&(D.kind==4);c1=copy&(D.kind==1)
        if S.any():
            idx[c4]=s.merge(D.C4,idx[c4],s.M4) if c4.any() else idx[c4];idx[c1,0]=s.merge(D.C1,idx[c1,0],s.M1) if c1.any() else idx[c1,0]
        r4=np.zeros(256,bool);r4[np.unique(idx[c4])]=1;r1=np.zeros(256,bool);r1[np.unique(idx[c1,0])]=1
        N4,N1=s.E4.copy(),s.E1.copy();N4[r4]=D.C4[r4];N1[r1]=D.C1[r1]
        si=np.nonzero(S)[0];lim=min(len(f)+extra,max(len(f),s.MAX))
        # 원본 부호를 그대로 쓰는 것만으로 한도를 넘으면(정지 화면의 아주 작은 프레임) 그 칸들도 다시 고르기
        if not key and s.size(kind,r4&(N4!=s.E4).any(1),r1&(N1!=s.E1).any(1),key)>lim-8:
            S=S|copy;kind[:]=0;r4[:]=0;r1[:]=0;N4,N1=s.E4.copy(),s.E1.copy();si=np.nonzero(S)[0]
        if len(si):
            t=T[si];Q=q4(t);X4=quads(Q.reshape(-1,4,3).astype(float))@_L.T;X1=quads(Q.astype(float).mean(2))@_L.T
            ep=err(q4(s.P[si]),Q) if not key else np.full(len(si),1e15)
            lum=t.astype(float).max((1,2,3))-t.astype(float).min((1,2,3));wt=np.where(chg[si],1.5,1)
            sel=ep>ERR_SKIP;sel1=sel&(lum<40);sel4=sel&~sel1
            for rnd_ in range(3):
                C4,C1=N4.copy(),N1.copy()
                for C,r,X,pick,n in((C4,r4,X4,np.repeat(sel4,4),4),(C1,r1,X1,sel1 if sel1.any() else sel,1)):
                    x=X[pick]
                    if not len(x) or r.all(): continue
                    # 지금 있는 부호로 충분한 것은 그대로, 모자란 것만 빈자리에 새로
                    a,e=near(x,C@_L.T);good=e<EGOOD;keep=r.copy();keep[np.unique(a[good])]=1;fr=np.nonzero(~keep)[0]
                    if good.all(): continue
                    if len(fr)==0: fr=np.nonzero(~r)[0]
                    y=x[~good];uy,iv=np.unique(np.rint(y*2)/2,axis=0,return_inverse=True);wy=np.bincount(iv.ravel(),minlength=len(uy)).astype(float)
                    c=rnd(kfit(uy,wy,min(len(fr),len(uy)))@np.linalg.inv(_L.T)).astype(int);C[fr[:len(c)]]=c
                R4,R1=entry_rgb(C4),entry_rgb(C1);a4,_=near(X4,C4@_L.T);a4=a4.reshape(-1,4);b4=blk4(R4[a4]);e4=err(q4(b4),Q)*wt
                # 1바이트: 후보 4개를 정확한 오차로
                XX=X1;CC=C1@_L.T;d=(XX*XX).sum(1)[:,None]+(CC*CC).sum(1)[None]-2*XX@CC.T;cand=np.argsort(d,1)[:,:4];es=np.stack([err(q4(blk1(R1[cand[:,k]])),Q) for k in range(4)],1);k=es.argmin(1);a1=cand[np.arange(len(si)),k];e1=es[np.arange(len(si)),k]*wt;e0=ep*wt
                def choose(lam):
                    J=np.stack([e0+lam*.125 if not key else np.full(len(si),1e18),e1+lam*1.25,e4+lam*4.25],1);return J.argmin(1)
                def build(ch):
                    ki=kind.copy();ix=idx.copy();ki[si]=np.array([0,1,4])[ch];ix[si]=a4;m=ch==1;ix[si[m],0]=a1[m]
                    u4=np.zeros(256,bool);u4[np.unique(ix[ki==4])]=1;u1=np.zeros(256,bool);u1[np.unique(ix[ki==1,0])]=1
                    d4=u4&(key|(C4!=s.E4).any(1));d1=u1&(key|(C1!=s.E1).any(1));return ki,ix,d4,d1
                def size(ch):
                    ki,ix,d4,d1=build(ch);return s.size(ki,d4,d1,key)
                lo,hi=0.,1e9
                if size(choose(0.))<=lim: lam=0.
                else:
                    for _ in range(36):
                        m=np.sqrt((lo+1)*(hi+1))-1
                        if size(choose(m))<=lim: hi=m
                        else: lo=m
                    lam=hi
                ch=choose(lam);sel1=ch==1;sel4=ch==2
                if rnd_==2 or lam==0: break
            kind,idx,d4,d1=build(ch)
        else: C4,C1=N4,N1;d4=r4&(key|(C4!=s.E4).any(1));d1=r1&(key|(C1!=s.E1).any(1))
        out=s.write(f,kind,idx,C4,C1,d4,d1,key);s.E4[d4]=C4[d4];s.E1[d1]=C1[d1]
        if key: s.E4[~d4]=UNK;s.E1[~d1]=UNK
        R4,R1=entry_rgb(s.E4),entry_rgb(s.E1);m=kind==4;s.P[m]=blk4(R4[idx[m]]);m=kind==1;s.P[m]=blk1(R1[idx[m,0]])
        e=((s.P.astype(float)-T)**2).mean((1,2,3));s.st.append((e[S].mean() if S.any() else 0,e[S].max() if S.any() else 0,e[~S].max() if (~S).any() else 0));return out
    def size(s,ki,d4,d1,key):
        top=lambda d:6*(int(np.nonzero(d)[0].max())+2 if d.any() else 0);cb=lambda d:4+(top(d) if key else (32+6*int(d.sum())+2*int(d.sum()&1) if d.any() else 0));coded=(ki>0).sum();bits=coded if key else s.D.n+coded
        v=4*int(-(-bits//32))+int((ki==4).sum())*4+int((ki==1).sum());return 12+12+cb(d4)+cb(d1)+4+v+(-v%4)
    def write(s,f,ki,ix,C4,C1,d4,d1,key):
        def cb(cid,C,d):
            row=lambda c:bytes([int(x)&255 for x in c])
            if key: b=b''.join(row(c) for c in C[:d.sum()]);return struct.pack('>HH',cid,4+len(b))+b
            b=b''
            if not d.any(): return struct.pack('>HH',cid|0x100,4)
            for i in range(0,256,32): b+=struct.pack('>I',sum(1<<31-k for k in range(32) if d[i+k]))+b''.join(row(C[i+k]) for k in range(32) if d[i+k])
            b+=bytes(-len(b)%4)   # ★조각마다 4바이트 맞춤 필수(실기 멈춤)
            return struct.pack('>HH',cid|0x100,4+len(b))+b
        if key:   # 키 프레임은 쓰는 번호까지만 보냄(길이 4의 배수)
            for d in(d4,d1): n=int(np.nonzero(d)[0].max())+1 if d.any() else 0;n+=n&1;d[:]=0;d[:n]=1
        o=bytearray();buf=bytearray();acc=nb=0
        def bit(x):
            nonlocal acc,nb,o,buf
            if nb==32: o+=struct.pack('>I',acc)+buf;buf=bytearray();acc=nb=0
            acc|=x<<31-nb;nb+=1
        for k in range(s.D.n):
            if not key:
                bit(int(ki[k]>0))
                if not ki[k]:continue
            bit(int(ki[k]==4));buf+=bytes(ix[k].tolist()) if ki[k]==4 else bytes([int(ix[k,0])])
        if nb:o+=struct.pack('>I',acc)+buf
        b=cb(0x2000,C4,d4)+cb(0x2200,C1,d1);o+=bytes(-(len(o)+len(b))%4)
        b+=struct.pack('>HH',0x3000 if key else 0x3100,4+len(o))+o;r=f[:14]+struct.pack('>H',12+len(b))+f[16:24]+b;assert len(r)%4==0;return r[:1]+(len(r)-8).to_bytes(3,'big')+r[4:]
UNK=np.array([0,0,0,0,999,999]);ERR_SKIP=250.;EGOOD=30.
