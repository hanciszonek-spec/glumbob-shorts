def _tr(f,d):
    t=T(d);return np.tanh(1.6*sum(np.sin(2*np.pi*f*k*t+.05*np.sin(2*np.pi*6*t))/k for k in range(1,9)))*np.minimum(t/.02,1)*np.minimum((d-t)/.04,1)*.5
def fanfara(): return np.concatenate([_tr(392,.11),_tr(523,.11),_tr(659,.11),_tr(784,.42)])
def falsz(): return np.concatenate([_tr(392,.16),_tr(370,.16),_tr(349,.16),_tr(311,.5)])
def plask(): return lp(nz(.07),900)*np.exp(-T(.07)*45)*2.6+.3*pop(260)[:int(.07*SR)]
def tupot(): return lp(nz(.16),700)*np.exp(-T(.16)*26)*3.4
def werble(d=1.2):
    n=int(d*SR);x=np.zeros(n+4000);a=0.
    while a<d-.05:
        k=int(a*SR);h=bp(nz(.05),400,5200)*np.exp(-T(.05)*65)*(.4+.6*a/d);x[k:k+len(h)]+=h;a+=.042
    return x*1.2
def zdarta(): t=T(.35);return bp(nz(.35),500,4200)*np.abs(np.sin(2*np.pi*(9*t+14*t*t)))*np.exp(-t*3)*1.3
def brawa(d=1.6):
    n=int(d*SR);x=np.zeros(n+3000)
    for i in range(150):
        k=int(abs(np.sin(i*91.7))*n);h=bp(nz(.02),900,5200)*np.exp(-T(.02)*160);x[k:k+len(h)]+=h
    return x*.7
def kaszk(): t=T(.16);return bp(nz(.16),300,2200)*np.exp(-t*24)*1.6
def chrap(d=.9): t=T(d);return lp(np.sign(np.sin(2*np.pi*38*t)),380)*np.sin(np.pi*t/d)**2*.9
def swierszcz(d=1.0): t=T(d);return np.sin(2*np.pi*4300*t)*(np.sin(2*np.pi*28*t)>0)*(np.sin(2*np.pi*2.6*t)>0)*.35
