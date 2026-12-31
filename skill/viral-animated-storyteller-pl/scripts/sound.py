"""Dźwięk: cues.json + timing.json -> sfx.wav (wszystko syntetyczne, bez praw osób trzecich)."""
import json,os,numpy as np,importlib.util
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.io import wavfile
SR=44100;rg=np.random.default_rng(4)
def T(d): return np.arange(int(d*SR))/SR
def nz(d): return rg.standard_normal(int(d*SR))
def bp(x,a,b): return sosfilt(butter(2,[a,b],'band',fs=SR,output='sos'),x)
def lp(x,a): return sosfilt(butter(2,a,'low',fs=SR,output='sos'),x)
def whoosh(d=.45,hi=2600): t=T(d);return bp(nz(d),300,hi)*np.sin(np.pi*(t/d)**1.4)*.8
def boom(d=1.1,f=48): t=T(d);return np.tanh(2*np.sin(2*np.pi*(f*t+55*(1-np.exp(-t*18))/18))*np.exp(-t*4))
def hit(d=.35): t=T(d);return np.tanh(3*lp(nz(d),1800)*np.exp(-t*22))+.6*boom(d,70)
def pop(f=600): t=T(.09);return np.sin(2*np.pi*(f*t+900*t**3))*np.exp(-t*45)
def bell(f=900,d=.9): t=T(d);return (np.sin(2*np.pi*f*t)+.5*np.sin(2*np.pi*f*2.76*t))*np.exp(-t*7)
def tick(f=2100): t=T(.04);return np.sin(2*np.pi*f*t)*np.exp(-t*160)
def step(): return lp(nz(.09),1400)*np.exp(-T(.09)*40)*2.5
def riser(d=1.2): t=T(d);return (bp(nz(d),500,5000)*(t/d)**3+.5*np.sin(2*np.pi*(90*t+160*t*t/d))*(t/d)**2)*.7
def heart(): x=np.zeros(int(.6*SR));a=boom(.25,50);x[:len(a)]+=a;k=int(.24*SR);x[k:k+len(a)]+=.7*a;return x
def wind(d=3): return lp(nz(d),700)*(.6+.4*np.sin(2*np.pi*.5*T(d)))*np.sin(np.pi*T(d)/d)*1.6
def splash(d=.9): t=T(d);return bp(nz(d),600,6000)*np.exp(-t*5)*np.minimum(t/.02,1)
def creak(d=.7): t=T(d);f=120+260*(t/d)**2;return bp(np.sign(np.sin(2*np.pi*np.cumsum(f)/SR)),500,2600)*np.sin(np.pi*t/d)*.8
def squeak(d=.18,f=1700): t=T(d);return np.sin(2*np.pi*(f*t+900*np.sin(np.pi*t/d)*t))*np.sin(np.pi*t/d)*.7
def growl(d=.9,f=75): t=T(d);x=sum(np.sin(2*np.pi*f*k*t+.4*np.sin(2*np.pi*23*t))/k for k in range(1,14));return np.tanh(bp(x+.5*nz(d),90,900)*1.4)*np.sin(np.pi*t/d)
def crackle(d=1.2): t=T(d);return bp(nz(d)*(rg.random(len(t))>.992)*9,900,7000)+lp(nz(d),400)*.25
def pluck(f,d=.5): t=T(d);return (np.sin(2*np.pi*f*t)+.4*np.sin(4*np.pi*f*t)+.2*np.sin(6*np.pi*f*t))*np.exp(-t*8)*np.minimum(t/.004,1)
def run(P):
    tm=json.load(open(P+'/timing.json'));D=tm['dur'];S={l['id']:l['start'] for l in tm['lines']};S['KONIEC']=D
    q=json.load(open(P+'/cues.json')) if os.path.exists(P+'/cues.json') else {}
    fx={k:v for k,v in globals().items() if callable(v)}
    if os.path.exists(P+'/moje_dzwieki.py'):
        s=importlib.util.spec_from_file_location('mine',P+'/moje_dzwieki.py');m=importlib.util.module_from_spec(s);m.__dict__.update(fx,np=np,SR=SR);s.loader.exec_module(m);fx.update({k:v for k,v in m.__dict__.items() if callable(v)})
    N=int(D*SR);O=np.zeros((N+SR*4,2))
    def add(x,t,g=1,pan=0):
        i=max(0,int(t*SR));n=min(len(x),len(O)-i)
        if n>0: O[i:i+n,0]+=x[:n]*g*np.sqrt((1-pan)/2);O[i:i+n,1]+=x[:n]*g*np.sqrt((1+pan)/2)
    notes=[110,0,130.8,0,146.8,130.8,0,103.8]
    for m in q.get('music',[]):   # p=skradanie, t=napięcie, h=pościg
        t,b,k=S[m['from']],S[m['to']],0
        while t<b-.05:
            if m['mode']=='p':
                f=notes[k%8]
                if f: add(pluck(f*2),t,.2,-.3);add(pluck(f),t,.24,.2)
                if k%4==0: add(boom(.3,60),t,.16)
            elif m['mode']=='t':
                if k%2==0: add(boom(.5,42),t,.34)
                add(pluck(110*(1 if k%8<4 else .944)*2,.3),t,.1)
            else: add(boom(.35,55),t,.42);add(pluck([110,116.5][k%2]*2,.2),t,.18)
            t+=.24;k+=1
    if q.get('bed',True):
        add(lp(nz(D),350)*.1,0,1)
        for f in(55,82.6,110.7): add(np.sin(2*np.pi*f*T(D)+np.sin(T(D)*.7))*.03,0,1)
    if q.get('auto_whoosh',True):
        for s in q.get('scenes',[]): add(whoosh(.4),S[s]-.18,.5)
    for c in q.get('fx',[]):
        for i in range(c.get('n',1)): add(fx[c['name']](**c.get('args',{})),S[c['at']]+c.get('dt',0)+i*c.get('every',.3),c.get('g',.6),c.get('pan',0) if c.get('n',1)==1 else float(rg.uniform(-.8,.8)))
    x=O[:N];ir=nz(1.1)*np.exp(-T(1.1)*5.5);ir/=np.sqrt((ir**2).sum());x=x+.13*np.stack([fftconvolve(x[:,i],ir)[:N] for i in(0,1)],1)
    x=np.tanh(x*1.15);x/=np.abs(x).max()*1.06+1e-9;x[-1200:]*=np.linspace(1,0,1200)[:,None];wavfile.write(P+'/sfx.wav',SR,(x*32767).astype(np.int16))
