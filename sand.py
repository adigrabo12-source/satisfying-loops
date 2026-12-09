import numpy as np,math,subprocess,sys,json,os
from PIL import Image,ImageDraw,ImageFilter
W,H,FPS=720,1280,30
v=int(sys.argv[1]);out=sys.argv[2];SECS=12
CFG=[ # sand rgb, ball kind, rim rgb, bg rgb, pattern
((224,196,145),'brass',(70,110,115),(40,28,22),('rose',5,2)),
((236,230,220),'silver',(60,60,70),(30,30,36),('rose',7,3)),
((226,176,170),'copper',(150,110,90),(48,30,30),('spiro',5,3)),
((70,66,68),'silver',(150,130,100),(20,20,22),('spiro',7,2)),
((205,140,100),'brass',(90,60,45),(36,22,16),('rose',3,1)),
((184,196,170),'copper',(220,215,205),(40,44,38),('lissa',3,2)),
((232,210,160),'silver',(40,70,100),(22,30,40),('spiro',8,3)),
((214,190,200),'brass',(110,90,120),(36,28,40),('rose',9,4))]
sand,bk,rim,bgc,(pk,pa,pb)=CFG[v]
CX,CY,R=W/2,H/2+10,330
# path
N=6000;th=np.linspace(0,1,N)
if pk=='rose':
    k=pa/pb;ang=th*2*math.pi*pb*2;rad=np.cos(k*ang)*0.92;x=rad*np.cos(ang);y=rad*np.sin(ang)
elif pk=='spiro':
    rr,r_=1.0,pa/(pa+pb+1.0)*0.9;ang=th*2*math.pi*pb;d=0.8
    x=(rr-r_)*np.cos(ang)+d*r_*np.cos((rr-r_)/r_*ang);y=(rr-r_)*np.sin(ang)-d*r_*np.sin((rr-r_)/r_*ang)
    m=max(abs(x).max(),abs(y).max());x/=m/0.92;y/=m/0.92
else:
    ang=th*2*math.pi*2;x=np.sin(pa*ang+0.6)*0.9;y=np.sin(pb*ang)*0.9
px=CX+x*(R-45);py=CY+y*(R-45)
seg=np.hypot(np.diff(px),np.diff(py));s=np.concatenate([[0],np.cumsum(seg)]);s/=s[-1]
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
rr=np.hypot(xx-CX,yy-CY)
rng=np.random.default_rng(v+5)
Hm=0.5*np.sin(rr/6.5)*(rr<R)+rng.standard_normal((H,W)).astype(np.float32)*0.12
Hm=Hm.astype(np.float32);base=Hm.copy()
lz=np.array([-0.55,-0.6,0.58]);lz/=np.linalg.norm(lz)
grain=rng.standard_normal((H,W)).astype(np.float32)*0.05
# precompute blob
bs=17;gy,gx=np.mgrid[-bs:bs+1,-bs:bs+1];blob=np.exp(-(gx**2+gy**2)/(2*7.5**2)).astype(np.float32)
def ballsprite(kind,r=26):
    S=r*2+8;g=np.mgrid[-S//2:S//2,-S//2:S//2].astype(np.float32);d=np.hypot(g[0],g[1]);m=(d<=r)
    nx=g[1]/r;ny=g[0]/r;nz=np.sqrt(np.clip(1-nx**2-ny**2,0,1))
    dif=np.clip(-0.5*nx-0.55*ny+0.65*nz,0,1);spec=np.clip(-0.5*nx-0.55*ny+0.7*nz,0,1)**28
    base_={'brass':(215,170,70),'silver':(205,210,220),'copper':(205,120,80)}[kind]
    refl=0.5+0.5*(-ny)
    rgb=np.stack([base_[i]*(0.35+0.75*dif)*(0.75+0.35*refl)+255*spec*0.9 for i in range(3)],-1)
    a=np.clip((r+1.2-d)/1.6,0,1)
    return np.clip(rgb,0,255).astype(np.uint8),a
spr,spa=ballsprite(bk);SB=spr.shape[0]
def render(Hm,bx,by):
    gy_,gx_=np.gradient(Hm);nx=-gx_*1.4;ny=-gy_*1.4;nz=np.ones_like(Hm);inv=1/np.sqrt(nx*nx+ny*ny+1)
    sh=(nx*lz[0]+ny*lz[1]+lz[2])*inv;sh=np.clip(0.28+0.85*sh,0,1.4)
    img=np.empty((H,W,3),np.float32)
    for c in range(3):img[...,c]=sand[c]*(sh+grain*(1 if c>=0 else 0))
    # rim
    band=(rr>=R)&(rr<R+26);inner=np.clip((rr-R)/26,0,1)
    ang_l=((xx-CX)*-0.55+(yy-CY)*-0.6)/np.maximum(rr,1)
    rimlit=0.6+0.5*ang_l*(1-np.abs(inner*2-1)*0.2)+0.35*np.sin(inner*math.pi)
    for c in range(3):
        img[...,c]=np.where(band,rim[c]*rimlit,np.where(rr>=R+26,bgc[c]*(0.8+0.3*np.clip(1-(rr-R)/500,0,1)),img[...,c]))
    # inner shadow at rim
    sh2=np.clip(1-(R-rr)/30,0,1)*(rr<R)*0.35
    img*=(1-sh2[...,None])
    im=Image.fromarray(np.clip(img,0,255).astype(np.uint8))
    # ball shadow
    sh_=Image.new('L',(W,H),0);ImageDraw.Draw(sh_).ellipse([bx-24+10,by-24+14,bx+24+10,by+24+14],fill=110)
    sh_=sh_.filter(ImageFilter.GaussianBlur(7));im.paste((0,0,0),(0,0),sh_)
    sp=Image.fromarray(spr);al=Image.fromarray((spa*255).astype(np.uint8))
    im.paste(sp,(int(bx-SB/2),int(by-SB/2)),al);return im
nf=SECS*FPS;draw_f=int(nf*0.82)
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-i',out+'.wav','-vf','scale=1080:1920:flags=lanczos,format=yuv420p','-c:v','libx264','-crf','24','-preset','veryfast','-c:a','aac','-b:a','128k','-shortest',out],stdin=subprocess.PIPE)
last=0;ix=np.arange(N)
for f in range(nf):
    u=min(1,f/draw_f);u=u*u*(3-2*u) if u<1 else 1
    idx=int(np.searchsorted(s,u));idx=min(idx,N-1)
    for i in range(last,idx+1):
        cx_,cy_=int(px[i]),int(py[i]);y0,y1,x0,x1=cy_-bs,cy_+bs+1,cx_-bs,cx_+bs+1
        if y0>=0 and x0>=0 and y1<=H and x1<=W:
            Hm[y0:y1,x0:x1]=Hm[y0:y1,x0:x1]*(1-0.55*blob)+(-0.9*blob)*0.55+base[y0:y1,x0:x1]*0*blob
    last=idx
    bx,by=px[idx],py[idx]
    p.stdin.write(render(Hm,bx,by).tobytes())
p.stdin.close();assert p.wait()==0
