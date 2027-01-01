#!/usr/bin/env python3
"""python3 make.py nowy|glos|podglad|film|miniatura KATALOG_FILMU [opcje]"""
import sys,os,json,shutil,subprocess,base64,re
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H)
def fmt(P): return json.load(open(P+'/story.json')).get('format','9:16')
def page(P,F=None,plik='film.html',tim=None):
    a=os.path.abspath;F=F or fmt(P);w,h=(1920,1080) if F=='16:9' else (1080,1920)
    shutil.copy(H+'/../assets/anton.ttf',P+'/anton.ttf');shutil.copy(H+'/engine.js',P+'/engine.js')
    open(P+'/'+plik,'w').write("<!doctype html><meta charset=utf8><style>@font-face{font-family:An;src:url(anton.ttf)}body{margin:0}</style><canvas id=c width=%d height=%d></canvas><script>window.FMT='%s';window.TIMING="%(w,h,F)+(tim or open(P+'/timing.json').read())+"</script><script src=engine.js></script><script src=scenes.js></script>")
    return 'file://'+a(P+'/'+plik)
class Br:
    def __init__(s,url):
        from playwright.sync_api import sync_playwright
        s.pw=sync_playwright().start();x=next((shutil.which(b) for b in('google-chrome','chromium','chromium-browser') if shutil.which(b)),None)
        s.b=s.pw.chromium.launch(executable_path=x,args=['--allow-file-access-from-files']);s.g=s.b.new_page();s.e=[];s.g.on('pageerror',lambda e:s.e.append(str(e)));s.g.goto(url)
        if s.e: sys.exit('BŁĄD w scenes.js: '+s.e[0])
        s.g.evaluate('window.ready')
    def shot(s,t): return base64.b64decode(s.g.evaluate(f'shot({t})'))
    def close(s): s.b.close();s.pw.stop()
def podglad(P,ts):
    b=Br(page(P));inf=b.g.evaluate('info()')
    if not ts:
        ts=[0.1]
        for _,a,z in inf: ts+=[a+(z-a)*.35,a+(z-a)*.9]
    d=P+'/.k';shutil.rmtree(d,ignore_errors=True);os.makedirs(d)
    for i,t in enumerate(ts): open(f'{d}/{i:03}.jpg','wb').write(b.shot(t))
    du=b.g.evaluate('dubel()')
    if du: print('DUBEL NAPISÓW (usuń tekst ze sceny albo daj pusty napis):',du)
    b.close();n=min(5 if fmt(P)=='16:9' else 8,len(ts));subprocess.run(['ffmpeg','-y','-loglevel','error','-i',d+'/%03d.jpg','-vf',f'scale=250:-1,tile={n}x{-(-len(ts)//n)}:padding=4','-frames:v','1',P+'/podglad.jpg'],check=True)
    print('Sceny:',[(i,round(a,1),round(z-a,1)) for i,a,z in inf]);dl=[i for i,a,z in inf if z-a>7]
    if dl: print('Za długie sceny (>7 s), dodaj zmianę obrazu:',dl)
    print(P+'/podglad.jpg')
def miniatura(P):
    # rysuje window.thumb z pliku miniatura.js (poziomo, 1920x1080) i zapisuje miniatura.jpg (1280x720, do 2 MB)
    u=page(P,'16:9','mini.html','{"lines":[],"caps":[],"dur":1}');h=P+'/mini.html';t=open(h).read().replace('scenes.js','miniatura.js');open(h,'w').write(t)
    b=Br(u);open(P+'/.m.jpg','wb').write(base64.b64decode(b.g.evaluate('mini()')));b.close()
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',P+'/.m.jpg','-vf','scale=1280:720:flags=lanczos','-q:v','2',P+'/miniatura.jpg'],check=True);print(P+'/miniatura.jpg',os.path.getsize(P+'/miniatura.jpg')//1024,'KB')
def part(P,a,z,o):
    b=Br('file://'+os.path.abspath(P+'/film.html'));f=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','image2pipe','-framerate','30','-c:v','mjpeg','-i','-','-c:v','libx264','-preset','veryfast','-crf','18' if fmt(P)!='16:9' else '22','-vf','scale=out_range=tv,format=yuv420p','-r','30',o],stdin=subprocess.PIPE)
    for i in range(a,z): f.stdin.write(b.shot(i/30))
    f.stdin.close();b.close();sys.exit(f.wait())
def film(P):
    import sound,voice,numpy as np
    if os.path.getmtime(P+'/story.json')>os.path.getmtime(P+'/timing.json'): print('story.json jest nowszy od nagrania: nagrywam głos od nowa');voice.run(P)
    page(P);b=Br('file://'+os.path.abspath(P+'/film.html'));inf=b.g.evaluate('info()');du=b.g.evaluate('dubel()');b.close()
    if du: sys.exit('STOP, DUBEL NAPISÓW: '+str(du)+'. Ten sam tekst jest na dole i w rysunku. Usuń go ze sceny albo ustaw pusty napis "" w cap.')
    q=json.load(open(P+'/cues.json')) if os.path.exists(P+'/cues.json') else {}
    q['scenes']=[i for i,_,_ in inf[1:]];json.dump(q,open(P+'/cues.json','w'),ensure_ascii=False,indent=1);sound.run(P)
    D=json.load(open(P+'/timing.json'))['dur'];N=int(D*30);k=max(1,os.cpu_count() or 2);ps=[]
    for j in range(k): ps.append(subprocess.Popen([sys.executable,__file__,'_part',P,str(N*j//k),str(N*(j+1)//k),f'{P}/.p{j}.mp4']))
    if any([x.wait() for x in ps]): sys.exit('Render nie powiódł się')
    open(P+'/.l','w').write(''.join(f"file '.p{j}.mp4'\n" for j in range(k)));out=P+'/'+re.sub(r'[^\w-]+','_',json.load(open(P+'/story.json'))['title']).strip('_')+'.mp4'
    fl=f"[2:a]aresample=48000,pan=stereo|c0=c0|c1=c0,highpass=f=75,loudnorm=I=-15:TP=-2,aresample=48000,apad=whole_dur={D},asplit[v][k];[1:a]aresample=48000,volume=0.55[s];[s][k]sidechaincompress=threshold=0.03:ratio=5:attack=15:release=220[d];[v][d]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5,aresample=48000,alimiter=limit=0.78:level=false[a]"
    subprocess.run(['ffmpeg','-y','-loglevel','error','-f','concat','-safe','0','-i',P+'/.l','-i',P+'/sfx.wav','-i',P+'/vo.wav','-filter_complex',fl,'-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','192k','-t',str(N/30),'-movflags','+faststart',out],check=True)
    if os.path.getsize(out)>90e6:   # limit pliku na GitHubie to 100 MB
        kb=int(84e6*8/1000/(N/30))-192;t=P+'/.maly.mp4'
        for n in('1','2'): subprocess.run(['ffmpeg','-y','-loglevel','error','-i',out,'-c:v','libx264','-preset','medium','-b:v',f'{kb}k','-pass',n,'-passlogfile',P+'/.pass']+(['-an','-f','null','/dev/null'] if n=='1' else ['-c:a','copy','-movflags','+faststart',t]),check=True)
        os.replace(t,out);print('Zmniejszono do',os.path.getsize(out)//1000000,'MB')
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',out,'-ac','1','-ar','16000',P+'/.mix.wav'],check=True)
    from scipy.io import wavfile
    x=wavfile.read(P+'/.mix.wav')[1].astype(np.float32)/32768
    print('CO SŁYCHAĆ W FILMIE:',' '.join(s.text.strip() for s in voice.asr().transcribe(x,language='pl',beam_size=3,condition_on_previous_text=False)[0]));print(f'GOTOWE {N/30:.1f}s',out)
if __name__=='__main__':
    m,P=sys.argv[1],sys.argv[2].rstrip('/')
    if m=='nowy': shutil.copytree(H+'/../assets/szablon',P);print('Utworzono',P)
    elif m=='glos': import voice;voice.run(P)
    elif m=='podglad': podglad(P,[float(x) for x in sys.argv[3:]])
    elif m=='film': film(P)
    elif m=='miniatura': miniatura(P)
    elif m=='_part': part(P,int(sys.argv[3]),int(sys.argv[4]),sys.argv[5])
