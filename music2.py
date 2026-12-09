import numpy as np,soundfile as sf,sys,random
from numpy.fft import rfft,irfft
SR=24000
def make(seed,secs,out):
    r=random.Random(seed);rng=np.random.default_rng(seed)
    bpm=r.choice([60,80,100,120]);beat=60/bpm;nb=int(round(secs/beat))
    key=r.choice([0,2,3,5,7,8,10]);style=r.choice(['ep','bell','pluck','harp']);drums=r.random()<0.6
    progs=[[(0,'maj7'),(9,'m7'),(5,'maj7'),(7,'6')],[(9,'m7'),(5,'maj7'),(0,'maj7'),(7,'6')],[(5,'maj7'),(4,'m7'),(2,'m7'),(0,'maj7')],[(0,'maj7'),(4,'m7'),(5,'maj7'),(7,'6')],[(2,'m7'),(7,'6'),(0,'maj7'),(9,'m7')],[(0,'maj7'),(5,'maj7'),(9,'m7'),(2,'m7')],[(5,'maj7'),(0,'maj7'),(7,'6'),(9,'m7')],[(9,'m7'),(2,'m7'),(7,'6'),(0,'maj7')]]
    prog=r.choice(progs);tp={'maj7':[0,4,7,11],'m7':[0,3,7,10],'6':[0,4,7,9]}
    n=int(secs*SR);a=np.zeros(n+SR*3,np.float32)
    mid=lambda m:440*2**((m-69)/12)
    def put(w,t,g=1.0):
        i=int(t*SR);m=min(len(w),len(a)-i)
        if m>0:a[i:i+m]+=g*w[:m]
    def tone(f,dur=1.8):
        t=np.arange(int(dur*SR))/SR
        if style=='ep':
            env=np.exp(-t*3.2)*(1-np.exp(-t*90));w=np.sin(2*np.pi*f*t+1.6*np.sin(2*np.pi*f*t)*np.exp(-t*4))+0.25*np.sin(4*np.pi*f*t)*np.exp(-t*6)
        elif style=='bell':
            env=np.exp(-t*2.2)*(1-np.exp(-t*200));w=np.sin(2*np.pi*f*t)+0.4*np.sin(2*np.pi*f*2.76*t)*np.exp(-t*5)+0.2*np.sin(2*np.pi*f*5.4*t)*np.exp(-t*9)
        elif style=='harp':
            env=np.exp(-t*4.5)*(1-np.exp(-t*300));w=np.sin(2*np.pi*f*t)+0.5*np.sin(4*np.pi*f*t)*np.exp(-t*7)+0.25*np.sin(6*np.pi*f*t)*np.exp(-t*10)
        else:
            env=np.exp(-t*6)*(1-np.exp(-t*400));w=np.sign(np.sin(2*np.pi*f*t))*0.15+np.sin(2*np.pi*f*t)*0.7+0.3*np.sin(4*np.pi*f*t)
        return (w*env*0.17).astype(np.float32)
    def pad(f,dur):
        t=np.arange(int(dur*SR))/SR;env=np.minimum(1,t/0.8)*np.minimum(1,(dur-t)/0.8)
        return (sum(np.sin(2*np.pi*f*(1+d)*t) for d in (-0.003,0,0.003))*env*0.035).astype(np.float32)
    def bass(f,dur):
        t=np.arange(int(dur*SR))/SR;return (np.sin(2*np.pi*f*t)*np.exp(-t*1.4)*(1-np.exp(-t*40))*0.22).astype(np.float32)
    def kick():
        t=np.arange(int(0.35*SR))/SR;f=50+70*np.exp(-t*25);return (np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*9)*0.26).astype(np.float32)
    def hat():
        t=np.arange(int(0.08*SR))/SR;x=rng.standard_normal(len(t))*np.exp(-t*60);return (np.diff(x,prepend=0)*0.05).astype(np.float32)
    patt=r.choice([[0,1,2,3,2,1,2,3],[0,2,1,3,2,3,1,2],[0,1,2,1,3,2,1,0]])
    scale=[0,2,4,7,9];mnote=72+key
    for b in range(nb//4+1):
        root,typ=prog[b%4];t0=b*4*beat;ch=[60+key+root+x for x in tp[typ]]
        for m in ch:put(pad(mid(m-12),4*beat+0.6),t0)
        put(bass(mid(ch[0]-24),2*beat),t0);put(bass(mid(ch[0]-24+(7 if r.random()<.5 else 0)),2*beat),t0+2*beat,0.8)
        for k in range(8):
            put(tone(mid(ch[patt[k]]+12)),t0+k*beat/2,0.5)
            if r.random()<0.4:
                mnote=min(88+key,max(66+key,mnote+r.choice([-4,-2,0,2,4,3,-3])));put(tone(mid(mnote),2.2),t0+k*beat/2+0.02,0.85)
        if drums:
            put(kick(),t0,0.8);put(kick(),t0+2*beat,0.6)
            for k in range(4):put(hat(),t0+k*beat+beat/2)
    a=a[:n]
    ir=(rng.standard_normal(int(1.4*SR))*np.exp(-np.arange(int(1.4*SR))/SR*3.2)).astype(np.float32)
    n2=len(a)+len(ir);wet=irfft(rfft(a,n2)*rfft(ir,n2),n2)[:len(a)].astype(np.float32);wet*=np.abs(a).max()/max(1e-6,np.abs(wet).max())
    o=0.78*a+0.42*wet;o=o/np.abs(o).max()*0.62
    f=int(.2*SR);o[:f]*=np.linspace(0,1,f);f2=int(1.0*SR);o[-f2:]*=np.linspace(1,0,f2)
    sf.write(out,o.astype(np.float32),SR);return dict(bpm=bpm,key=key,style=style,drums=drums)
if __name__=='__main__':print(make(int(sys.argv[1]),float(sys.argv[2]),sys.argv[3]))
