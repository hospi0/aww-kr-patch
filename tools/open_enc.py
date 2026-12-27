import sys;sys.path[:0]=['tools','../senna-kr-patch/tools']
import numpy as np,filmcpk,time
from cvpatch import *
d=open('work/open/orig/OPENING1.CPK','rb').read();F=filmcpk.read(d);A=np.load('work/open/right.npy');N=np.load('work/open/new.npy');Cn=np.load('work/open/cred_new.npy')
P=Patch(352,152);v=bank=0;dl=[];out=[];lim=int(sys.argv[1]) if len(sys.argv)>1 else 10**9;t0=time.time()
def edit(img):
    ch=(N[v]!=A[v]).any(2);r=None
    if ch.any(): r=img.copy();q=r[:,290:];q[ch]=N[v][ch]
    if v<len(Cn) and (Cn[v]!=img[24:52,72:152]).any() and Cn[v].max()>12: r=img.copy();r[24:52,72:152]=Cn[v]
    return r
for c,e in zip(F['chunks'],F['stab']):
    if e[2]==0xffffffff or v>=lim: out.append(c);continue
    # 남긴 용량(bank)을 모자란 프레임에 돌려씀: 앞머리 정지 화면은 먼저 빌리고 뒤 프레임이 조금씩 갚음
    x=1500 if v<345 else max(-160,min(1200,(bank-2000)//8//4*4))
    o=P.frame(c,edit,x);bank+=len(c)-len(o);out.append(o);v+=1;dl.append(len(o)-len(c))
    if v%200==0: print(v,round(time.time()-t0),np.array(P.st[-150:]).mean(0) if P.st else '','남긴 용량',bank,flush=True)
b=filmcpk.write(F,out,[e[2] for e in F['stab']]);print('최대 커진 프레임',max(dl),'합',sum(dl));assert len(b)<=len(d);b+=bytes(len(d)-len(b));import os;os.makedirs('work/kr',exist_ok=True);open('work/kr/OPENING1.CPK','wb').write(b);np.save('work/open/st.npy',np.array(P.st));print('끝',time.time()-t0,'바뀐 바이트',sum(x!=y for x,y in zip(b,d)))
