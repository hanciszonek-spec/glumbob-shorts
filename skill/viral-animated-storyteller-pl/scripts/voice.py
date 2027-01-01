"""Lektor: story.json -> vo.wav + timing.json (dokładne czasy każdej kwestii i napisu)."""
import os,re,json,difflib,hashlib,numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly
C=os.environ.get('STORY_CACHE',os.path.expanduser('~/.cache/storyteller'))
def load():
    import sherpa_onnx as s
    c=s.OfflineTtsConfig();q=c.model.supertonic;d=C+'/tts/'
    for k,f in dict(duration_predictor='duration_predictor.onnx',text_encoder='text_encoder.onnx',vector_estimator='vector_estimator.onnx',vocoder='vocoder.onnx',tts_json='tts.json',unicode_indexer='unicode_indexer.bin',voice_style='voice.bin').items(): setattr(q,k,d+f)
    c.model.num_threads=os.cpu_count() or 2;assert c.validate();return s.OfflineTts(c)
def gen(t,text,sid,speed,steps=16):
    import sherpa_onnx as s
    g=s.GenerationConfig();g.sid=sid;g.speed=speed;g.num_steps=steps;g.extra={'lang':'pl'}
    a=t.generate(text,g);return np.array(a.samples,dtype=np.float32),a.sample_rate
def vox(P,text,styl,ref,seed):   # VoxCPM2: głos z próbki (assets/glosy) + styl gry po angielsku
    import subprocess,tempfile
    H=os.path.dirname(os.path.abspath(__file__));V=C+'/vox';R=next(q for q in(f'{P}/{ref}',f'{H}/../assets/glosy/{ref}') if os.path.exists(q))
    with tempfile.TemporaryDirectory() as d:
        for proba in range(4):   # czasem nagranie się zapętla i zjada pamięć: inny seed
            try: subprocess.run([V+'/voxcpm2-cli','--cpu','--seed',str(seed+proba*1000),'-t',(f'({styl})' if styl else '')+text,'-r',R,'-o',d+'/o.wav',V+'/base.gguf',V+'/acoustic.gguf'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=max(120,40+6*len(text)));break
            except (subprocess.CalledProcessError,subprocess.TimeoutExpired):
                if proba==3: raise
                print('ponawiam nagranie:',text[:40],flush=True)
        sr,x=wavfile.read(d+'/o.wav')
    return (x/32768 if x.dtype==np.int16 else x).astype(np.float32),sr
def scisnij(x,sr,mx=.16):   # cisza w środku kwestii najwyżej mx sekundy
    n=int(.01*sr);e=np.array([np.sqrt((x[i:i+n]**2).mean()) for i in range(0,len(x)-n,n)]);c=e<max(.006,e.max()*.03);o=[];r=0;m=int(mx*100)
    for i,q in enumerate(c):
        r=r+1 if q else 0
        if r<=m: o.append(x[i*n:i*n+n])
    return np.concatenate(o+[x[len(e)*n:]]).astype(np.float32)
def tempo(x,sr,v):
    import subprocess
    if abs(v-1)<.01: return x
    return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-f','f32le','-ar',str(sr),'-ac','1','-i','-','-af',f'atempo={v:.3f}','-f','f32le','-'],input=x.tobytes(),stdout=subprocess.PIPE,check=True).stdout,np.float32)
def asr():
    from faster_whisper import WhisperModel
    return WhisperModel(C+'/asr',device='cpu',compute_type='int8')
def hear(W,x,sr):
    y=np.pad(resample_poly(x,160,sr//100).astype(np.float32),(4000,6000))
    return ' '.join(q.text for q in W.transcribe(y,language='pl',beam_size=3,condition_on_previous_text=False,without_timestamps=True)[0]).strip()
def norm(s): return re.sub(r'p[ei]n[gk][uw]{1,2}in','pingwin',re.sub(r'[^a-ząćęłńóśźż0-9]','',s.lower()))
def err(a,b): return 1-difflib.SequenceMatcher(None,norm(a),norm(b),autojunk=False).ratio()
def fon(w):   # zapis zbliżony do wymowy: końcowe rz = sz, ó = u, ch = h
    w=re.sub(r'[^a-ząćęłńóśźż0-9]','',w.lower());w=re.sub(r'^p[ei]n[gk]?[uw]*w?i','pingwi',w)
    for a,b in(('rz','ż'),('ch','h'),('ó','u'),('ł','l')): w=w.replace(a,b)
    return re.sub('ż$','sz',w)
def zle_slowa(a,b):   # słowa z tekstu, których nie słychać poprawnie: jedno wystarcza, żeby odrzucić nagranie
    A=[fon(w) for w in a.split() if fon(w)];B=[fon(w) for w in b.split() if fon(w)];B+=[x+y for x,y in zip(B,B[1:])];o=[]
    J=''.join(fon(w) for w in b.split())
    if J==''.join(A): return o   # różnica tylko w spacjach
    for w in A:
        q=max([difflib.SequenceMatcher(None,w,v,autojunk=False).ratio() for v in B] or [0])
        if q<(.99 if len(w)<4 else .88) and not(len(w)>3 and w in J): o.append(w)
    return o
def pitch(x,sr):
    o=[];n=int(.04*sr)
    for i in range(0,len(x)-n,int(.02*sr)):
        w=x[i:i+n]
        if np.sqrt((w**2).mean())<.03: continue
        w=w-w.mean();r=np.correlate(w,w,'full')[n-1:];a,b=int(sr/380),int(sr/65);k=a+r[a:b].argmax()
        if r[k]>.5*r[0]: o.append(sr/k)
    o=np.array(o) if o else np.array([100.]);m=np.median(o);o=o[(o>m*.6)&(o<m*1.7)];return m,np.std(12*np.log2(o/m))
def trim(x,sr):
    n=int(.01*sr);e=np.array([np.sqrt((x[i:i+n]**2).mean()) for i in range(0,len(x)-n,n)]);k=np.where(e>max(.012,e.max()*.035))[0]
    return x[max(0,k[0]*n-n):min(len(x),(k[-1]+4)*n)]
PAUZA={'.':.24,'!':.20,'?':.28,'…':.34}   # cisza po zdaniu w środku kwestii; interpunkcja musi być słyszalna
def _slysz(F):   # Whisper w osobnym procesie, żeby po ocenie oddał całą pamięć modelowi głosu
    W=asr();o={}
    for f in F: q=np.load(f);o[f]=hear(W,q['x'],int(q['sr']))
    return o
def slysz(F):
    import multiprocessing as mp
    with mp.get_context('spawn').Pool(1) as P: return P.apply(_slysz,(F,))
def zdania(t): return [q for q in re.split(r'(?<=[.!?…])\s+(?=[A-ZĄĆĘŁŃÓŚŹŻ])',t.strip()) if q]
def pauza(z):
    z=z.rstrip()
    return PAUZA['…'] if z.endswith(('...','…')) else PAUZA['?'] if '?' in z[-2:] else PAUZA.get(z[-1],.2)
def plik(P,zd,l,g):
    k=hashlib.sha1(f"{zd}|{g['ref']}|{l.get('styl',g.get('styl',''))}|{l.get('seed',1)}".encode()).hexdigest()[:16];return f'{P}/.takes/w{k}.npz',f'{P}/.takes/v{k}'
def takes(P,st,V,G):
    # Każde zdanie nagrywane osobno: ma własną intonację, a pauzę dodaje montaż. Model głosu i Whisper nie mieszczą się razem w pamięci,
    # więc najpierw nagrania, potem ocena. Przerwane wznawia się od miejsca.
    import gc
    for tura in(st.get('proby',2),4):
        L=[]
        for l in st['lines']:
            g={**V,**G.get(l.get('who'),{}),**({'ref':l['ref']} if 'ref' in l else {})};Z=[l['say']] if l.get('calosc') else zdania(l['say']);K=[l.get('check',l['say'])] if l.get('calosc') else zdania(l.get('check',l['say']))
            for n,z in enumerate(Z):
                f,v=plik(P,z,l,g)
                if os.path.exists(f) or any(q[1]==f for q in L): continue
                for k in range(tura):
                    if not os.path.exists(f'{v}-{k}.npz'): x,sr=vox(P,z,l.get('styl',g.get('styl','')),g['ref'],l.get('seed',1)*100+k);np.savez(f'{v}-{k}.npz',x=trim(x,sr),sr=sr);print('nagrane',l['id'],n+1,'próba',k+1,flush=True)
                L.append((z,f,v,K[n] if len(K)==len(Z) else z))
        if not L: return
        S=slysz([f'{v}-{k}.npz' for _,_,v,_ in L for k in range(tura)])
        for z,f,v,wz in L:
            best=None
            for k in range(tura):
                q=np.load(f'{v}-{k}.npz');x=q['x'];sr=int(q['sr']);h=S[f'{v}-{k}.npz'];e=err(wz,h);m,s=pitch(x,sr);cps=len(norm(z))/(len(x)/sr)
                py=.12 if ('?' in z and '?' not in h) else 0   # pytanie ma brzmieć jak pytanie
                sl=zle_slowa(wz,h);o=(round(e,1)+py+.2*len(sl)+(.3 if cps<(5 if len(norm(z))<9 else 7) or cps>24 else 0),round(e,2)*10-min(s,4.5)*.5)
                if best is None or o<best[0]: best=(o,x,h,e,py,' '.join(sl))
            if best[0][0]<=.1 or tura==4: np.savez(f,x=best[1],sr=sr,h=best[2],e=best[3],py=best[4],sl=best[5])
        gc.collect()
def sklej(P,l,g):
    o=[];H=[];E=[];cz=[];t=0.;Z=[l['say']] if l.get('calosc') else zdania(l['say']);te=l.get('tempo',g.get('tempo',1));pt=l.get('pitch',g.get('pitch',1));zle=''
    for n,z in enumerate(Z):
        q=np.load(plik(P,z,l,g)[0]);x=q['x'];sr=int(q['sr'])
        if pt!=1: x=resample_poly(x,100,round(100*pt)).astype(np.float32)
        x=tempo(scisnij(x,sr,l.get('cisza',.22)),sr,te/pt);x=x/np.sqrt((x**2).mean())*.1;m=int(.005*sr);x[:m]*=np.linspace(0,1,m);x[-m:]*=np.linspace(1,0,m)
        cz.append(t);o.append(x);t+=len(x)/sr;H.append(str(q['h']));E.append(float(q['e']))
        if float(q['py']): zle+=' PYTANIE BEZ INTONACJI'
        if 'sl' in q and str(q['sl']): zle+=' ŹLE SŁYCHAĆ: '+str(q['sl'])
        if n<len(Z)-1: p=l.get('pauza',pauza(z));o.append(np.zeros(int(p*sr),np.float32));t+=p
    k=len(zdania(l['say']))-1
    if l.get('calosc') and k>0:   # nagrane razem: początki zdań z najdłuższych cisz, żeby napisy i tak trafiały w słowa
        x=o[0];m=int(.01*sr);e=np.array([np.sqrt((x[i:i+m]**2).mean()) for i in range(0,len(x)-m,m)]);b=e<max(.006,e.max()*.05);R=[];r=0
        for i,q in enumerate(b):
            if q: r+=1
            else:
                if r>3: R.append((r,i))
                r=0
        R=sorted(sorted(R,reverse=True)[:k],key=lambda q:q[1])
        if len(R)==k: cz=[0.]+[i*.01 for _,i in R]
    return np.concatenate(o),sr,' / '.join(H),max(E),cz,zle
def run(P):
    st=json.load(open(P+'/story.json'));V=st.get('voice',{});sid=V.get('sid',5);base=V.get('speed',1.13)
    os.makedirs(P+'/.takes',exist_ok=True);T=W=None;out=[];bad=[]
    G=st.get('voices',{})   # postacie: {"SG":{"sid":9,"speed":1.15,"pitch":1.0,"drive":2,"kolor":"#ff9a6b"}}, w kwestii "who":"SG"
    X=st.get('glos')=='vox'
    if X and not os.path.exists(C+'/vox/acoustic.gguf'): raise SystemExit('Brak VoxCPM2: uruchom scripts/setup_vox.sh (albo usuń "glos":"vox", żeby użyć Supertonic)')
    if X: takes(P,st,V,G)
    for l in st['lines']:
        if X: x,sr,h,e,cz,zle=sklej(P,l,{**V,**G.get(l.get('who'),{}),**({'ref':l['ref']} if 'ref' in l else {})})
        g={'sid':sid,'speed':base,**G.get(l.get('who'),{})};vs=g['sid'];pt=l.get('pitch',g.get('pitch',1))
        if not X: sp=l.get('speed',g['speed']);key=hashlib.sha1((f"{l['say']}|{vs}|{sp}|{l.get('hot')}"+(f"|{pt}" if pt!=1 else '')).encode()).hexdigest()[:16];f=f'{P}/.takes/{key}.npz'
        if not X and not os.path.exists(f):
            if T is None: T=load();W=asr()
            best=None
            for k in range(8):
                x,sr=gen(T,l['say'],vs,sp/pt*(1+.015*((k%5)-2))*(1 if k<5 else .93),16);x=trim(x,sr);x=resample_poly(x,100,round(100*pt)).astype(np.float32) if pt!=1 else x;h=hear(W,x,sr);e=err(l.get('check',l['say']),h);m,s=pitch(x,sr)
                q=(round(e,2),-(min(s,4.5)+(m/60 if l.get('hot') else 0)))
                if best is None or q<best[0]: best=(q,x,h)
                if k>=4 and best[0][0]<=.03: break
            np.savez(f,x=best[1],sr=sr,h=best[2],e=best[0][0])
        if not X: z=np.load(f);x=z['x'];sr=int(z['sr']);h=z['h'];e=float(z['e']);cz=[0.];zle=''
        flag=('  <-- SPRAWDŹ' if e>.08 else '')+zle
        if flag: bad.append(l['id'])
        print(f"{l['id']:>6} {len(x)/sr:5.2f}s błąd {e:.2f} | {h}{flag}",flush=True)
        dr=l.get('drive',g.get('drive',0))
        if dr: x=np.tanh(x/np.abs(x).max()*dr)   # krzyk: lekkie przesterowanie
        x=x/np.sqrt((x**2).mean())*.1*10**(l.get('gain',0)/20);n=int(.006*sr);x[:n]*=np.linspace(0,1,n);x[-n:]*=np.linspace(1,0,n);out.append((x,cz))
    t=0.;L=[]
    for l,(x,cz) in zip(st['lines'],out):
        d=len(x)/sr;L.append(dict(id=l['id'],start=round(t,3),end=round(t+d,3),zd=[round(t+q,3) for q in cz],x=x));t+=d+l.get('gap',.17)
    D=t-st['lines'][-1].get('gap',.17)+st.get('tail',.55);v=np.zeros(int(D*sr)+1);caps=[]
    for i,(l,q) in enumerate(zip(st['lines'],L)):
        k=int(q['start']*sr);x=q.pop('x');v[k:k+len(x)]+=x[:len(v)-k];cs=l.get('cap',[]);w=[len(re.sub(r'[*|]','',c['t'] if isinstance(c,dict) else c))+4 for c in cs]
        a=q['start'];nxt=L[i+1]['start'] if i+1<len(L) else min(D,q['end']+.3)
        for j,c in enumerate(cs):
            b=nxt if j==len(cs)-1 else q['zd'][j+1] if len(q['zd'])==len(cs) else a+(q['end']-q['start'])*w[j]/sum(w)   # napis zmienia się razem ze zdaniem
            if not (c['t'] if isinstance(c,dict) else c): a=b;continue   # pusty napis: tekst pokazuje scena
            kol=G.get(l.get('who'),{}).get('kolor')
            if kol: c={**(c if isinstance(c,dict) else {'t':c}),'c':kol}
            caps.append([round(a,3),round(b,3),c]);a=b
    wavfile.write(P+'/vo.wav',sr,(v/np.abs(v).max()*30000).astype(np.int16))
    n=sr//30;am=np.array([np.sqrt((v[i:i+n]**2).mean()) for i in range(0,len(v)-n,n)]);am=np.clip(am/np.percentile(am[am>0],92),0,1)   # głośność co klatkę: ruch ust
    json.dump(dict(dur=round(D,3),lines=L,caps=caps,amp=[round(float(q),2) for q in am]),open(P+'/timing.json','w'),ensure_ascii=False)
    print(f'DŁUGOŚĆ {D:.1f}s'+''+(f' | niepewne: {bad}' if bad else ''))
