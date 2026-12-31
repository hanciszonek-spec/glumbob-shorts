import re,json,base64,sys
dl,o=sys.argv[1:3]
v=open(f'{dl}/donki-lle-voice-multi/package/voice.js').read();j=json.loads(v[v.index('{'):v.rindex('}')+1])
for n,f in j['files'].items():
    assert re.fullmatch(r'[\w.]+',n);b=b''
    for q in f['parts']:
        m=re.fullmatch(r'@3sln/(donki-lle-voice-multi[-\d]*)@[\d.]+/(c/\d+\.js)',q)
        b+=base64.b64decode(re.search(r'"([A-Za-z0-9+/=]+)"',open(f'{dl}/{m[1]}/package/{m[2]}').read())[1])
    assert len(b)==f['size'],n
    open(f'{o}/{n}','wb').write(b)
