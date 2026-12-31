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
def asr():
    from faster_whisper import WhisperModel
    return WhisperModel(C+'/asr',device='cpu',compute_type='int8')
def hear(W,x,sr):
    y=np.pad(resample_poly(x,160,sr//100).astype(np.float32),(4000,6000))
    return ' '.join(q.text for q in W.transcribe(y,language='pl',beam_size=3,condition_on_previous_text=False,without_timestamps=True)[0]).strip()
def norm(s): return re.sub(r'[^a-ząćęłńóśźż0-9]','',s.lower())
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
def run(P):
    st=json.load(open(P+'/story.json'));V=st.get('voice',{});sid=V.get('sid',5);base=V.get('speed',1.13)
    os.makedirs(P+'/.takes',exist_ok=True);T=W=None;out=[];bad=[]
    for l in st['lines']:
        sp=l.get('speed',base);key=hashlib.sha1(f"{l['say']}|{sid}|{sp}|{l.get('hot')}".encode()).hexdigest()[:16];f=f'{P}/.takes/{key}.npz'
        if not os.path.exists(f):
            if T is None: T=load();W=asr()
            best=None
            for k in range(8):
                x,sr=gen(T,l['say'],sid,sp*(1+.015*((k%5)-2))*(1 if k<5 else .93),16);x=trim(x,sr);h=hear(W,x,sr);e=err(l.get('check',l['say']),h);m,s=pitch(x,sr)
                q=(round(e,2),-(min(s,4.5)+(m/60 if l.get('hot') else 0)))
                if best is None or q<best[0]: best=(q,x,h)
                if k>=4 and best[0][0]<=.03: break
            np.savez(f,x=best[1],sr=sr,h=best[2],e=best[0][0])
        z=np.load(f);x=z['x'];sr=int(z['sr']);flag='  <-- SPRAWDŹ' if float(z['e'])>.08 else ''
        if flag: bad.append(l['id'])
        print(f"{l['id']:>6} {len(x)/sr:5.2f}s błąd {float(z['e']):.2f} | {z['h']}{flag}",flush=True)
        x=x/np.sqrt((x**2).mean())*.1*10**(l.get('gain',0)/20);n=int(.006*sr);x[:n]*=np.linspace(0,1,n);x[-n:]*=np.linspace(1,0,n);out.append(x)
    t=0.;L=[]
    for l,x in zip(st['lines'],out):
        d=len(x)/sr;L.append(dict(id=l['id'],start=round(t,3),end=round(t+d,3),x=x));t+=d+l.get('gap',.17)
    D=t-st['lines'][-1].get('gap',.17)+st.get('tail',.55);v=np.zeros(int(D*sr)+1);caps=[]
    for i,(l,q) in enumerate(zip(st['lines'],L)):
        k=int(q['start']*sr);x=q.pop('x');v[k:k+len(x)]+=x[:len(v)-k];cs=l.get('cap',[]);w=[len(re.sub(r'[*|]','',c['t'] if isinstance(c,dict) else c))+4 for c in cs]
        a=q['start'];nxt=L[i+1]['start'] if i+1<len(L) else D
        for j,c in enumerate(cs):
            b=nxt if j==len(cs)-1 else a+(q['end']-q['start'])*w[j]/sum(w)
            caps.append([round(a,3),round(b,3),c]);a=b
    wavfile.write(P+'/vo.wav',sr,(v/np.abs(v).max()*30000).astype(np.int16))
    json.dump(dict(dur=round(D,3),lines=L,caps=caps),open(P+'/timing.json','w'),ensure_ascii=False)
    print(f'DŁUGOŚĆ {D:.1f}s'+(' (cel 45–65)' if not 45<=D<=65 else '')+(f' | niepewne: {bad}' if bad else ''))
