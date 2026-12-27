# 엔딩 그림 만들기: 글자 없는 바탕 = 같은 엔딩 동영상의 마지막 정지 장면을 색만 맞춤 → work/kr/ENDn.PIC
import sys;sys.path[:0]=['tools']
import numpy as np,cv2,glob,os
from PIL import Image,ImageDraw,ImageFont
from end_kr import END
RNG=[(17,23),(76,83),(136,143)];BF='C:/Windows/Fonts/NotoSansKR-VF.ttf';W,H=352,224;Y0=[69,69,69,26,26,26,26]
PX=(38,313)
def font(sz,wg):
    f=ImageFont.truetype(BF,sz);f.set_variation_by_axes([wg]);return f
el=lambda n:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(n,n))
def fitmap(f,p,ok):
    "동영상 색 → 그림 색 (채널마다 2차식, 벗어난 점 버리며)"
    out=np.zeros_like(p)
    for c in range(3):
        x,y=f[:,:,c],p[:,:,c];m=ok.copy()
        for _ in range(6):
            k=np.polyfit(x[m]/255,y[m],2);e=y-np.polyval(k,x/255);s=max(6,1.6*np.median(np.abs(e[m])));m=ok&(np.abs(e)<s*2)
        out[:,:,c]=np.polyval(k,x/255)
    return np.clip(out,0,255)
def make(n):
    raw=np.frombuffer(open(f'work/open/orig/END{n}.PIC','rb').read(),'>u2').reshape(672,W);a=raw.astype(int);pic=np.stack([(a&31),(a>>5&31),(a>>10&31)],2)*255/31
    fr=sorted(glob.glob(f'work/open/e/{n}-*.png'));title,pages=END[n];py0=Y0[n];py1=py0+131;res=[];chgs=[];pals=[]
    top=n<3
    for k in range(3):
        p=pic[224*k:224*k+224];f=np.mean([np.asarray(Image.open(q)).astype(float) for q in fr[RNG[k][0]:RNG[k][1]]],0)
        pan=np.zeros((H,W),bool);pan[py0:py1,PX[0]:PX[1]]=1;band=np.zeros((H,W),bool);band[(slice(0,py0) if top else slice(py1-6,H))]=1
        inn=np.zeros((H,W),bool);inn[py0+3:py1-3,PX[0]+3:PX[1]-3]=1
        cp=fitmap(f,p,inn);co=fitmap(f,p,~cv2.dilate(pan.astype('u1'),np.ones((5,5),'u1')).astype(bool)&~band)
        L=p.mean(2);Lc=cp.mean(2)
        # 본문: 흰 획과 그림자
        core=inn&(L>Lc+38)&(L>150);dn=cv2.dilate(core.astype('u1'),np.ones((9,9),'u1'))>0;m=cv2.dilate(core.astype('u1'),np.ones((5,5),'u1'))>0;m|=np.roll(cv2.dilate(core.astype('u1'),np.ones((5,5),'u1')),(2,2),(0,1))>0
        m&=inn;soft=cv2.GaussianBlur(m.astype(float),(3,3),.8)[:,:,None];soft=np.where(m[:,:,None],np.maximum(soft,.97),soft*inn[:,:,None])
        c=p*(1-soft)+cp*soft
        # 제목 띠: 통째로 바탕 그림으로
        if top: tb=np.zeros((H,W));tb[:py0-1]=1;sd=~pan;sd[:py0-1]=0;sd[py0+16:]=0;tb[sd]=1
        else: tb=np.zeros((H,W));tb[py1:]=1
        tb=cv2.GaussianBlur(tb,(1,1),0)[:,:,None]
        # 판 가장자리에 걸친 제목 획
        ed=np.zeros((H,W),bool);ed[(slice(py0-2,py0+4) if top else slice(py1-8,py1+1))]=1;d=np.abs(p-np.where(pan[:,:,None],cp,co)).mean(2)>14;edm=(cv2.dilate((d&ed).astype('u1'),np.ones((3,3),'u1'))>0)&ed
        tb=np.maximum(tb,edm[:,:,None]*1.);c=c*(1-tb)+np.where(pan[:,:,None],cp,co)*tb
        res.append((p,c,cp,co,pan,band,m))
        # 원래 제목 글자의 줄별 색(가장 많은 밝기) — 세 장 평균
        dm=(np.abs(p-co).mean(2)>25)&band&(p.mean(2)>45);pals.append((dm,p,co))
    # 제목 색: 줄마다 원래 글자 안쪽 화소의 색
    rows=np.nonzero(sum(d for d,_,_ in pals).sum(1)>20)[0];t0,t1=rows[0],rows[-1]
    outs=[]
    for k in range(3):
        p,c,cp,co,pan,band,m=res[k];dm=pals[k][0]
        colr=np.zeros((H,3))
        for y in range(H):
            z=p[y][dm[y]]
            colr[y]=np.percentile(z,60,0) if len(z)>15 else np.nan
        ys=np.arange(H);
        for ch in range(3):
            g=~np.isnan(colr[:,ch]);colr[:,ch]=np.interp(ys,ys[g],colr[g,ch])
        colr=cv2.GaussianBlur(colr[:,None].astype('f4'),(1,9),2)[:,0] if 0 else np.stack([np.convolve(np.pad(colr[:,ch],4,'edge'),np.ones(9)/9,'valid') for ch in range(3)],1)
        S=4;ty0,ty1=(9,65) if top else (161,216);h=ty1-ty0
        # 글자 하나씩 고르게 놓기
        f=font(int(66*S),900);wd=[ (0.42 if ch==' ' else 1) for ch in title];full=338 if len(title)>=6 else {2:150,5:270}[len(title)];x0=9 if (top and len(title)<6) else (W-full)/2;u=min(full/sum(wd),62);im=Image.new('L',(W*S,H*S));x=x0+(0 if len(title)<6 else (full-u*sum(wd))/2)
        for ch,w in zip(title,wd):
            if ch!=' ':
                g=Image.new('L',(100*S,100*S));ImageDraw.Draw(g).text((50*S,50*S),ch,font=f,fill=255,anchor='mm');g=g.crop(g.getbbox());g=g.resize((int((u-3)*S),h*S),Image.LANCZOS);im.paste(255,(int((x+1.5)*S),ty0*S),g)
            x+=u*w
        big=np.asarray(im);al=np.asarray(im.resize((W,H),Image.BOX)).astype(float)/255
        # 튀어나온 느낌: 거리 높이의 기울기로 왼쪽 위 밝게/오른쪽 아래 어둡게
        dt=cv2.distanceTransform((big>127).astype('u1'),cv2.DIST_L2,5);ht=np.minimum(dt/(2.6*S),1);ht=cv2.GaussianBlur(ht.astype('f4'),(0,0),1.2);gyv,gxv=np.gradient(ht);lt=(gxv+gyv)*(2.6*S);lt=np.asarray(Image.fromarray(lt.astype('f4')).resize((W,H),Image.BOX))
        tex=co.mean(2)-cv2.GaussianBlur(co.mean(2),(0,0),2.5);tone=cv2.GaussianBlur(co.mean(2),(0,0),2.5);tone=(tone-tone[band].mean())*.16
        body=colr[:,None,:]+(tex*1.5+tone)[:,:,None];body=body+np.clip(lt,0,1.2)[:,:,None]*62-np.clip(-lt,0,1.2)[:,:,None]*body*.62
        body=np.clip(body,0,255);shd=cv2.GaussianBlur(np.roll(al,(5,6),(0,1)),(0,0),2.6)*.88;shd=np.maximum(shd,cv2.GaussianBlur(cv2.dilate(al,el(3)),(0,0),.7)*.8)
        lim=np.ones((H,W));lim[pan]=0;
        shd*=lim;al2=al*lim
        o=c*(1-shd[:,:,None]);o=o*(1-al2[:,:,None])+body*al2[:,:,None]
        # 본문
        S2=8;L=pages[k];pitch=20;sz=15.0;bf=font(int(sz*S2),600);im=Image.new('L',(W*S2,H*S2));d=ImageDraw.Draw(im);cy=(py0+py1)/2-1;y=cy-(len(L)-1)*pitch/2
        for t in L:
            if t[0]=='>': d.text(((PX[1]-14)*S2,y*S2),t[1:],font=bf,fill=255,anchor='rm')
            else:
                w=d.textlength(t.rstrip('…'),font=bf)/S2;assert d.textlength(t,font=bf)/S2<264,(t,d.textlength(t,font=bf)/S2);d.text(((W/2-.5-w/2)*S2,y*S2),t,font=bf,fill=255,anchor='lm')
            y+=pitch
        tt=np.asarray(im.resize((W,H),Image.BOX)).astype(float)/255;tt=np.clip(tt*1.12,0,1);s=np.maximum(np.roll(tt,(1,1),(0,1)),np.roll(tt,(2,2),(0,1))*.9);s=np.clip(cv2.GaussianBlur(s,(3,3),.7)*1.05,0,.92)
        o=o*(1-s[:,:,None]);o=o*(1-tt[:,:,None])+252*tt[:,:,None];outs.append(o)
    O=np.vstack(outs)
    # 15비트로: 바뀐 화소만, 계단이 안 보이게 4×4 순서 흩뿌리기는 하지 않고 반올림
    q=np.clip(np.rint(O*31/255),0,31).astype(int);e=0x8000&raw|(q[:,:,0]|q[:,:,1]<<5|q[:,:,2]<<10);same=np.abs(O-pic).max(2)<1;e=np.where(same,raw,e).astype('>u2')
    assert (raw&0x8000).all();os.makedirs('work/kr',exist_ok=True);open(f'work/kr/END{n}.PIC','wb').write(e.tobytes())
    a=e.astype(int);v=(np.stack([(a&31),(a>>5&31),(a>>10&31)],2)*255/31).astype('u1');cl=np.vstack([r[1] for r in res]).clip(0,255).astype('u1');Image.fromarray(v).save(f'work/open/kend{n}.png');Image.fromarray(cl).save(f'work/open/cend{n}.png')
if __name__=='__main__':
    for n in(map(int,sys.argv[1:]) if len(sys.argv)>1 else range(7)): make(n)
