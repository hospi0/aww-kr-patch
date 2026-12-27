# 오프닝 1편: 글자 지우고 한글 얹은 프레임 만들기 → work/open/new.npy (전체 프레임), work/open/chg.npy (바뀐 4×4 칸)
import sys;sys.path[:0]=['tools']
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
from open_kr import CAPS
X0=290;FONT='C:/Windows/Fonts/NanumGothicBold.ttf';import os
if not os.path.exists(FONT): FONT=next(p for p in('C:/Windows/Fonts/NotoSansKR-Bold.ttf','C:/Windows/Fonts/malgunbd.ttf') if os.path.exists(p))
def vtext(lines,size=12.6,pitch=14,S=8,shear=.22,w=62,h=152):
    "세로글: lines=[(가운데 x, 위 y, 글)] → 흰 글자 농도(0~1)"
    f=ImageFont.truetype(FONT,int(size*S));im=Image.new('L',(w*S,h*S));
    for cx,y,t in lines:
        for ch in t:
            if ch==' ': y+=pitch*.5;continue
            c=Image.new('L',(24*S,24*S));ImageDraw.Draw(c).text((12*S,12*S),ch,font=f,fill=255,anchor='mm',stroke_width=1,stroke_fill=255)
            # 글자마다 원본처럼 오른쪽으로 기울임
            c=c.transform(c.size,Image.AFFINE,(1,shear,-shear*12*S,0,1,0),Image.BICUBIC)
            im.paste(255,(int((cx-12)*S),int((y+pitch/2-12)*S)),c);y+=pitch
    return np.asarray(im.resize((w,h),Image.BOX)).astype(float)/255
def main():
    A=np.load('work/open/right.npy');N=A.copy().astype('u1');n=len(A);info=[]
    for k,(a,b,_,l1,l2) in enumerate(CAPS):
        a,b=int(a*30),int(b*30);s=A[a:b].astype(float).mean(3);m=s.mean(0);lo=np.percentile(s,8,0)
        th=cv2.morphologyEx(m.astype('f4'),cv2.MORPH_TOPHAT,np.ones((7,7)));area=np.zeros_like(m,bool);area[8:118,10:50]=1
        core=(th>38)&(lo>95)&area;cc,lab,st,_c=cv2.connectedComponentsWithStats(core.astype('u1'),connectivity=8)
        for i in range(1,cc):
            if st[i,4]<3: core[lab==i]=0
        ys,xs=np.nonzero(core);mask=cv2.dilate(core.astype('u1'),np.ones((3,3),'u1'));mask|=np.roll(cv2.dilate(core.astype('u1'),np.ones((3,3),'u1')),(1,1),(0,1));mask|=np.roll(core.astype('u1'),(2,2),(0,1))
        # 옅게 번진 그림자까지: 글자 둘레 4픽셀 안에서 주변보다 어두운 화소 + 한 겹
        bh=cv2.morphologyEx(cv2.GaussianBlur(m.astype('f4'),(3,3),.5),cv2.MORPH_BLACKHAT,np.ones((9,9)));nr=cv2.dilate(core.astype('u1'),np.ones((9,9),'u1'))>0
        mask|=cv2.dilate(((bh>(22 if k==2 else 30))&nr).astype('u1'),np.ones((3,3),'u1'));mask|=cv2.dilate(mask,np.array([[0,1,0],[1,1,1],[0,1,0]],'u1'))
        # 줄 자리: 원문의 두 줄 가운데 x·위 y
        col=core.sum(0);half=(xs.min()+xs.max()+1)/2;R=core.copy();R[:,:int(half)]=0;L=core&~R
        f=lambda c:(np.nonzero(c)[1].min()+np.nonzero(c)[1].max()+1)/2;g=lambda c:np.nonzero(c)[0].min()
        t=vtext([(f(R),g(R)-1,l1),(f(L),g(L)-1,l2)])
        sh=np.maximum(np.roll(t,(1,1),(0,1)),np.roll(t,(2,2),(0,1))*.75);sh=np.clip(cv2.GaussianBlur(sh,(3,3),.5)*1.15,0,.95)
        dark=(mask>0)&~core;bg0=cv2.inpaint(np.rint(s.mean(0) if 0 else A[a:b].mean(0)).astype('u1'),mask,3,cv2.INPAINT_TELEA).astype(float).mean(2)
        wh=core&(m>np.percentile(m[core],55))&(245-bg0>40);dk=dark&(bg0-m>45);tgt=np.where(wh,245.,10.);use=wh|dk
        # 앞뒤로 넓혀 농도 재기
        p,q=max(0,a-45),min(n,b+45);bgs={}
        def alpha(i):
            bg=cv2.inpaint(A[i],mask,3,cv2.INPAINT_TELEA);bgs[i]=bg
            y=A[i].astype(float).mean(2)[use];z=bg.astype(float).mean(2)[use];w=tgt[use]-z
            return float((w*(y-z)).sum()/max(1,(w*w).sum()))
        al=np.array([alpha(i) for i in range(p,q)]);full=np.nanmedian(al[a-p:b-p]);r=np.clip(al/full,0,1.05);r=np.where(np.isnan(r),1,r)
        # 시작·끝: 가운데서 바깥으로 0.04 아래가 될 때까지
        i=a-p
        while i>0 and r[i]>.04:i-=1
        j=b-p-1
        while j<q-p-1 and r[j]>.04:j+=1
        print(k,l1,'농도',round(full,2),'프레임',p+i,p+j,'앞',np.round(r[i:i+14],2),'뒤',np.round(r[j-14:j+1],2),'글자 화소',core.sum(),'줄',f(R),g(R),f(L),g(L))
        info.append((p+i,p+j,mask,t,sh,r[i:j+1]))
        for z in range(p+i,p+j+1):
            e=min(1,r[z-p]) if r[z-p]<.93 else 1;bg=bgs[z].astype(float)
            c=bg*(1-(sh*e)[:,:,None]);c=c*(1-(t*e)[:,:,None])+245*(t*e)[:,:,None]
            hit=(mask>0)|(t>0)|(sh>.01);N[z][hit]=np.clip(np.rint(c[hit]),0,255)
    np.save('work/open/new.npy',N)
    # 앞머리 제공 표기(검은 바탕): 원본 최고 밝기를 그대로 농도로
    C=np.stack([np.asarray(Image.open(f'work/open/f1/{i+1:04d}.png'))[24:52,72:152] for i in range(0,345)]);O=C.copy();S=8
    for a,b,w in((20,178,'영상제공'),(178,335,'사진제공')):
        im=Image.new('L',(80*S,28*S));d=ImageDraw.Draw(im);f=ImageFont.truetype(FONT,int(13.2*S))
        for x,ch in zip((87.5,104.2,121,138.3),w): d.text(((x-72+.5)*S,(39-24-.3)*S),ch,font=f,fill=255,anchor='mm')
        t=np.asarray(im.resize((80,28),Image.BOX)).astype(float)/255
        for i in range(a,b):
            if C[i].max()>12: O[i]=np.rint(t*min(250,C[i].max()))[:,:,None]
    np.save('work/open/cred_new.npy',O);Image.fromarray(np.vstack([np.hstack([C[i],O[i]]) for i in(60,120,200,260)])).resize((960,672),0).save('work/open/cred_cmp.png');return info
if __name__=='__main__':
    main();A=np.load('work/open/right.npy');N=np.load('work/open/new.npy');o=[]
    for t in(25.5,28,33,38.2,42,45,49.5,53.6,57.5,62.5,67.4,1/30*(int(31.0*30))):
        i=int(t*30);o.append(np.hstack([A[i],N[i]]))
    im=np.vstack([np.hstack(o[:6]),np.hstack(o[6:])]);Image.fromarray(im).resize((im.shape[1]*2,im.shape[0]*2),3).save('work/open/cmp.png')
