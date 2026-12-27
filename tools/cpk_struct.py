# 동영상 조각 구조를 원본과 전수 대조: 4바이트 맞춤·크기 칸·띠·빈 코드북·프레임 최대 크기
import sys;sys.path[:0]=['tools','../senna-kr-patch/tools']
import filmcpk,struct,collections
def scan(p):
    F=filmcpk.read(open(p,'rb').read());c=collections.Counter();mx=0;big=collections.Counter()
    for f,e in zip(F['chunks'],F['stab']):
        if e[2]==0xffffffff:c['소리 길이%4',e[1]%4]+=1;continue
        c['위치%4',e[0]%4]+=1;c['길이%4',e[1]%4]+=1;c['크기 칸 차이',len(f)-int.from_bytes(f[1:4],'big')]+=1;mx=max(mx,len(f));key=f[0];c['머리',f[0],f[10:12].hex()]+=1
        sid,sz=struct.unpack_from('>HH',f,12);c['띠 길이%4',sz%4]+=1;c['띠 뒤 남음',len(f)-12-sz]+=1;q=24
        while q<12+sz:
            i,s=struct.unpack_from('>HH',f,q);c['조각',hex(i),'길이%4',s%4,'시작%4',q%4]+=1
            if i!=0x3000 and i!=0x3100 and s<=8:c['짧은 코드북',hex(i),s]+=1
            q+=s
        assert q==12+sz
    return F,c,mx
if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8');A,a,m=scan(sys.argv[1]);B,b,n=scan(sys.argv[2]);print('최대 프레임',m,n)
    for k in sorted(set(a)|set(b),key=str): print(k,a[k],b[k],'' if (a[k]>0)>=(b[k]>0) else '  ← 원본에 없음')
    print('소리 같음',all(x==y for x,y,e in zip(A['chunks'],B['chunks'],A['stab']) if e[2]==0xffffffff),'시각표 같음',all(x[2:]==y[2:] for x,y in zip(A['stab'],B['stab'])))
