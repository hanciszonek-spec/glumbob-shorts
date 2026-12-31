def dzwon(d=2.6):
    t=T(d);return sum(a*np.sin(2*np.pi*f*t)*np.exp(-t*k) for f,a,k in((196,1,1.3),(233,.5,1.8),(392,.6,2.2),(523,.35,3),(784,.25,4)))*.6
def telefon(d=.55):
    t=T(d);return (np.sin(2*np.pi*1250*t)+np.sin(2*np.pi*1600*t))*(np.sin(2*np.pi*22*t)>0)*.4*np.minimum((d-t)/.05,1)
def chrup(): return bp(nz(.07),900,5200)*np.exp(-T(.07)*45)*1.6
def silnik(d=1.3):
    t=T(d);return lp(np.sign(np.sin(2*np.pi*(46+6*np.sin(5*t))*t))+.5*nz(d),260)*np.sin(np.pi*t/d)
def werbel(d=1.75):
    n=int(d*SR);x=np.zeros(n+3000);a=0.0
    while a<d-.05:
        k=int(a*SR);h=bp(nz(.05),300,5000)*np.exp(-T(.05)*70)*(.35+.65*a/d);x[k:k+len(h)]+=h;a+=.036
    return x*1.4
def chor(d=2.4):
    t=T(d);x=sum(np.sin(2*np.pi*f*t+.25*np.sin(2*np.pi*5*t+i)) for i,f in enumerate((261.6,329.6,392,523.3)));return x*np.sin(np.pi*t/d)**.6*.35
