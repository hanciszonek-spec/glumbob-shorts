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
        subprocess.run([V+'/voxcpm2-cli','--cpu','--seed',str(seed),'-t',(f'({styl})' if styl else '')+text,'-r',R,'-o',d+'/o.wav',V+'/base.gguf',V+'/acoustic.gguf'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=900)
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
def plik(P,l,g):
    styl=l.get('styl',g.get('styl',''));return f"{P}/.takes/v{hashlib.sha1(f"{l['say']}|{g['ref']}|{styl}|{l.get('seed',1)}".encode()).hexdigest()[:16]}.npz",l.get('pitch',g.get('pitch',1)),l.get('tempo',g.get('tempo',1))
def takes(P,st,V,G):
    # Model głosu i Whisper nie mieszczą się razem w pamięci: najpierw nagrania, potem ocena. Przerwane wznawia się od miejsca.
    import gc
    for tura in(st.get('proby',2),4):
        L=[]
        for l in st['lines']:
            g={**V,**G.get(l.get('who'),{})};f=plik(P,l,g)[0]
            if os.path.exists(f): continue
            for k in range(tura):
                r=f'{f[:-4]}-{k}.npz'
                if not os.path.exists(r): x,sr=vox(P,l['say'],l.get('styl',g.get('styl','')),g['ref'],l.get('seed',1)*100+k);np.savez(r,x=trim(x,sr),sr=sr);print('nagrane',l['id'],k,flush=True)
            L.append((l,f))
        if not L: return
        W=asr()
        for l,f in L:
            best=None
            for k in range(tura):
                z=np.load(f'{f[:-4]}-{k}.npz');x=z['x'];sr=int(z['sr']);h=hear(W,x,sr);e=err(l.get('check',l['say']),h);m,s=pitch(x,sr);cps=len(norm(l['say']))/(len(x)/sr)
                q=(round(e,1)+(.3 if cps<7 or cps>24 else 0),round(e,2)*10-min(s,4.5)*.5)   # najpierw zrozumiałość, potem żywa intonacja
                if best is None or q<best[0]: best=(q,x,h,e)
            if best[0][0]<=.1 or tura==4: np.savez(f,x=best[1],sr=sr,h=best[2],e=best[3])
        del W;gc.collect()
def run(P):
    st=json.load(open(P+'/story.json'));V=st.get('voice',{});sid=V.get('sid',5);base=V.get('speed',1.13)
    os.makedirs(P+'/.takes',exist_ok=True);T=W=None;out=[];bad=[]
    G=st.get('voices',{})   # postacie: {"SG":{"sid":9,"speed":1.15,"pitch":1.0,"drive":2,"kolor":"#ff9a6b"}}, w kwestii "who":"SG"
    X=st.get('glos')=='vox'
    if X and not os.path.exists(C+'/vox/acoustic.gguf'): raise SystemExit('Brak VoxCPM2: uruchom scripts/setup_vox.sh (albo usuń "glos":"vox", żeby użyć Supertonic)')
    if X: takes(P,st,V,G)
    for l in st['lines']:
        if X: f,pt,te=plik(P,l,{**V,**G.get(l.get('who'),{})})
        g={'sid':sid,'speed':base,**G.get(l.get('who'),{})};vs=g['sid'];pt=l.get('pitch',g.get('pitch',1))
        if not X: sp=l.get('speed',g['speed']);key=hashlib.sha1((f"{l['say']}|{vs}|{sp}|{l.get('hot')}"+(f"|{pt}" if pt!=1 else '')).encode()).hexdigest()[:16];f=f'{P}/.takes/{key}.npz'
        if not os.path.exists(f):
            if T is None: T=load();W=asr()
            best=None
            for k in range(8):
                x,sr=gen(T,l['say'],vs,sp/pt*(1+.015*((k%5)-2))*(1 if k<5 else .93),16);x=trim(x,sr);x=resample_poly(x,100,round(100*pt)).astype(np.float32) if pt!=1 else x;h=hear(W,x,sr);e=err(l.get('check',l['say']),h);m,s=pitch(x,sr)
                q=(round(e,2),-(min(s,4.5)+(m/60 if l.get('hot') else 0)))
                if best is None or q<best[0]: best=(q,x,h)
                if k>=4 and best[0][0]<=.03: break
            np.savez(f,x=best[1],sr=sr,h=best[2],e=best[0][0])
        z=np.load(f);x=z['x'];sr=int(z['sr'])
        if X:
            if pt!=1: x=resample_poly(x,100,round(100*pt)).astype(np.float32)
            x=tempo(scisnij(x,sr,l.get('cisza',.16)),sr,te/pt)
        flag='  <-- SPRAWDŹ' if float(z['e'])>.08 else ''
        if flag: bad.append(l['id'])
        print(f"{l['id']:>6} {len(x)/sr:5.2f}s błąd {float(z['e']):.2f} | {z['h']}{flag}",flush=True)
        dr=l.get('drive',g.get('drive',0))
        if dr: x=np.tanh(x/np.abs(x).max()*dr)   # krzyk: lekkie przesterowanie
        x=x/np.sqrt((x**2).mean())*.1*10**(l.get('gain',0)/20);n=int(.006*sr);x[:n]*=np.linspace(0,1,n);x[-n:]*=np.linspace(1,0,n);out.append(x)
    t=0.;L=[]
    for l,x in zip(st['lines'],out):
        d=len(x)/sr;L.append(dict(id=l['id'],start=round(t,3),end=round(t+d,3),x=x));t+=d+l.get('gap',.17)
    D=t-st['lines'][-1].get('gap',.17)+st.get('tail',.55);v=np.zeros(int(D*sr)+1);caps=[]
    for i,(l,q) in enumerate(zip(st['lines'],L)):
        k=int(q['start']*sr);x=q.pop('x');v[k:k+len(x)]+=x[:len(v)-k];cs=l.get('cap',[]);w=[len(re.sub(r'[*|]','',c['t'] if isinstance(c,dict) else c))+4 for c in cs]
        a=q['start'];nxt=L[i+1]['start'] if i+1<len(L) else min(D,q['end']+.3)
        for j,c in enumerate(cs):
            b=nxt if j==len(cs)-1 else a+(q['end']-q['start'])*w[j]/sum(w)
            kol=G.get(l.get('who'),{}).get('kolor')
            if kol: c={**(c if isinstance(c,dict) else {'t':c}),'c':kol}
            caps.append([round(a,3),round(b,3),c]);a=b
    wavfile.write(P+'/vo.wav',sr,(v/np.abs(v).max()*30000).astype(np.int16))
    n=sr//30;am=np.array([np.sqrt((v[i:i+n]**2).mean()) for i in range(0,len(v)-n,n)]);am=np.clip(am/np.percentile(am[am>0],92),0,1)   # głośność co klatkę: ruch ust
    json.dump(dict(dur=round(D,3),lines=L,caps=caps,amp=[round(float(q),2) for q in am]),open(P+'/timing.json','w'),ensure_ascii=False)
    print(f'DŁUGOŚĆ {D:.1f}s'+''+(f' | niepewne: {bad}' if bad else ''))
