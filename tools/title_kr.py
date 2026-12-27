# 타이틀 «千年帝国の興亡» → «천년제국의 흥망»: 금속판의 파인 자국(본그림)과 금색 글자 조각을 새로 그림 → work/kr/ITITLE.DAT
import sys;sys.path[:0]=['tools']
import numpy as np,cv2,os
from PIL import Image,ImageDraw,ImageFont
b=bytearray(open('work/title/raw/ITITLE','rb').read());MO,GO=0x200,0x1dc20
def d16(o,w,h):
    a=np.frombuffer(bytes(b),'>u2',count=w*h,offset=o).reshape(h,w).astype(int);return a,np.stack([(a&31)*255//31,(a>>5&31)*255//31,(a>>10&31)*255//31],2).astype('u1')
def e16(r): r=np.clip(np.rint(np.asarray(r,float)*31/255),0,31).astype(int);return (0x8000|r[:,:,0]|r[:,:,1]<<5|r[:,:,2]<<10).astype('>u2')
a,m=d16(MO,352,160);g0,g=d16(GO,256,28);gx,gy=52,105;TEXT='천년제국의 흥망'
FONT=sys.argv[1] if len(sys.argv)>1 else 'C:/claude/utils/font/nanum-myeongjo/NanumMyeongjoBold.ttf'
# 1) 금속판 지우기: 금색 글자를 넓힌 자리(파인 테두리·빛 줄까지)
gl=np.zeros((160,352),'u1');gl[gy:gy+28,gx:gx+256]=g0!=0
mask=cv2.dilate(gl,np.ones((7,7),'u1'));mask|=np.roll(mask,(-1,3),(0,1));mask=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((5,9),'u1'))>0;Y0,Y1,XA,XB=100,137,49,310;mask[:Y0+1]=0;mask[Y1-1:]=0;mask[:,:XA+1]=0;mask[:,XB-1:]=0
clean=m.copy();pl=m[Y0:Y1,XA:XB].astype('f4');mk=mask[Y0:Y1,XA:XB]
# 큰 색 흐름은 남은 판에서, 잔 결은 같은 디스크 금속판 그림(IMASK2CG)에서
ok=(~mk).astype('f4');ok[:2]=0;ok[-2:]=0;ok[:,:2]=0;ok[:,-2:]=0
low=0
for sg,wg in((14,.35),(7,.65)):
    low=low+wg*cv2.GaussianBlur(pl*ok[:,:,None],(0,0),sg)/np.maximum(cv2.GaussianBlur(ok,(0,0),sg),1e-3)[:,:,None]
z=np.frombuffer(open('work/title/raw/IMASK2CG','rb').read(),'>u2').reshape(-1,352).astype(int);z=np.stack([(z&31),(z>>5&31),(z>>10&31)],2)*255/31.;z=z.astype('f4')
tx=z[2:2+Y1-Y0,40:40+XB-XA];hp=tx-cv2.GaussianBlur(tx,(0,0),6);r0=pl-cv2.GaussianBlur(pl,(0,0),3);hp*=.95*(r0[ok>0].std()/hp.std())
w=cv2.GaussianBlur(mk.astype('f4'),(3,3),.7)[:,:,None];w=np.where(mk[:,:,None],np.maximum(w,.85),0)
clean[Y0:Y1,XA:XB]=np.clip(pl*(1-w)+(low+hp)*w,0,255)
# 2) 한글
S=8;f=ImageFont.truetype(FONT,int(29.5*S));im=Image.new('L',(256*S,28*S));d=ImageDraw.Draw(im);x=17.;ys=[]
for ch in TEXT:
    if ch==' ': x+=12;continue
    bb=f.getbbox(ch);c=Image.new('L',(40*S,40*S));ImageDraw.Draw(c).text((20*S,20*S),ch,font=f,fill=255,anchor='mm',stroke_width=2);cb=c.getbbox();c=c.crop(cb);H=26.6*S;c=c.resize((int(min(30.5*S,c.width*1.06)),int(H)),Image.LANCZOS);im.paste(255,(int(x*S-c.width/2),int(.7*S)),c);x+=34.4
t=np.asarray(im.resize((256,28),Image.BOX)).astype(float)/255;T=np.zeros((160,352));T[gy:gy+28,gx:gx+256]=t
big=np.zeros((160*4,352*4),'u1');big[gy*4:(gy+28)*4,gx*4:(gx+256)*4]=np.asarray(im.resize((1024,112),Image.BOX));big=(big>110).astype('u1')*255
el=lambda n:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(n,n));dn=lambda z:cv2.resize(z,(352,160),interpolation=cv2.INTER_AREA).astype(float)/255
sh=lambda z,dx,dy:np.roll(z,(dy,dx),(0,1))
D=dn(cv2.dilate(big,el(13)));rim=dn(cv2.dilate(big,el(21)));HI=dn(sh(cv2.dilate(big,el(13)),6,-6));LO=dn(sh(cv2.dilate(big,el(13)),-4,4))
n=clean.astype(float);mix=lambda n,c,k:n*(1-k[:,:,None])+np.array(c,float)*k[:,:,None]
n=mix(n,(196,222,232),np.clip(HI-D,0,1)*.8);n=mix(n,(40,52,66),np.clip(LO-D,0,1)*.45);n=mix(n,(24,27,38),D*.94)
n[:Y0]=m[:Y0];n[Y1:]=m[Y1:];keep=np.zeros((160,352),bool);keep[Y0:Y1,XA:XB]=1;n[~keep]=m[~keep]
N=a.astype('>u2').copy();E=e16(n);chg=keep&(np.abs(n-m).max(2)>3);N[chg]=E[chg]
# 3) 금색: 원래 금색 무늬를 전체로 번지게 한 뒤 글자 모양으로 자름, 가장자리는 파인 색과 섞음
op=(g0!=0);core=op&(g.astype(int).max(2)>150);gt=cv2.inpaint(g,(~core).astype('u1'),4,cv2.INPAINT_TELEA);gt=cv2.addWeighted(gt,1,cv2.GaussianBlur(gt,(0,0),3),0,0).astype(float)
gt=gt.mean(2,keepdims=True)+(gt-gt.mean(2,keepdims=True))*1.45;gt=(gt-150)*1.25+165
tp=np.clip(t-np.roll(t,(1,1),(0,1)),0,1)[:,:,None];gt=gt+(np.array((255,248,190.))-gt)*tp*.55;bt=np.clip(t-np.roll(t,(-1,-1),(0,1)),0,1)[:,:,None];gt=np.clip(gt*(1-.38*bt),0,255)
k=np.clip(t*1.15,0,1);bg=n[gy:gy+28,gx:gx+256];q=gt*k[:,:,None]+np.array((70,50,30.))*(1-k[:,:,None]);q=np.where(k[:,:,None]>.5,q,q)
G=np.where(t>.3,e16(q),0).astype('>u2')
b[MO:MO+352*160*2]=N.tobytes();b[GO:GO+256*28*2]=G.tobytes();os.makedirs('work/kr',exist_ok=True);open('work/kr/ITITLE.DAT','wb').write(b)
def view(o1,o2):
    r=d16(o1,352,160)[1].copy();aa,gg=d16(o2,256,28);r[gy:gy+28,gx:gx+256][aa!=0]=gg[aa!=0];return r
v=view(MO,GO);O=m.copy();O[gy:gy+28,gx:gx+256][op]=g[op];np.save('work/title/view.npy',v)
Image.fromarray(np.vstack([O[95:142,40:318],clean[95:142,40:318],v[95:142,40:318]])).resize((278*6,141*6),0).save('work/title/t.png')
