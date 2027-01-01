def drap(d=.13):
    t=T(d);return bp(nz(d),1500,7500)*np.sin(np.pi*t/d)**.7*(.6+.4*np.sign(np.sin(2*np.pi*95*t)))*1.1
def tupot(d=.05): return bp(nz(d),700,4200)*np.exp(-T(d)*90)*2
def skok(d=.3):
    t=T(d);return np.sin(2*np.pi*(260*t+900*t*t))*np.sin(np.pi*t/d)*.8
def plask(d=.3):
    t=T(d);return np.tanh(3*bp(nz(d),250,3200)*np.exp(-t*26))+.5*np.sin(2*np.pi*120*t)*np.exp(-t*18)
def klik(d=.22):
    x=np.zeros(int(d*SR));a=bp(nz(.03),900,6000)*np.exp(-T(.03)*130)*3;x[:len(a)]+=a;k=int(.11*SR);x[k:k+len(a)]+=a*.7;return x
def szmer(d=2.2): t=T(d);return bp(nz(d),250,1100)*(.5+.5*np.sin(2*np.pi*3.1*t)*np.sin(2*np.pi*1.7*t))*np.sin(np.pi*t/d)
def terkot(d=1.3): t=T(d);return bp(nz(d),1200,5000)*(np.sin(2*np.pi*19*t)>.55)*np.sin(np.pi*t/d)**.3
def alarm(d=1.4): t=T(d);return np.tanh(2*np.sin(2*np.pi*(640*t-130/(2*np.pi*2.6)*np.cos(2*np.pi*2.6*t))))*np.sin(np.pi*t/d)**.5*.5
