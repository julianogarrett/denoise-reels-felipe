import json,sys,re,difflib,unicodedata
SP=sys.argv[1]
L=json.load(open(SP+'/legenda.json')); E={e['i']:e['para'] for e in json.load(open(SP+'/edicoes.json'))}
W=json.load(open(SP+'/timeline_palavras.json'))['palavras']
def norm(s):
    s=unicodedata.normalize('NFD',s.lower()); s=''.join(c for c in s if unicodedata.category(c)!='Mn')
    s=re.sub(r"[^a-z0-9 ]"," ",s); return s.split()
syn={'para':'pra','esta':'ta','seis':'6','cinco':'5','v':'5','vi':'6'}
nz=lambda t:[syn.get(x,x) for x in t]
caps=[]
for x in L:
    t=E.get(x['i'],x['text'])
    if t: caps.append({'i':x['i'],'words':t.split(),'s0':x['start'],'e0':x['end']})
A=[];own=[]
for k,c in enumerate(caps):
    for wi,wd in enumerate(c['words']):
        for tk in nz(norm(wd)): A.append(tk); own.append((k,wi))
B=[];bw=[]
for j,w in enumerate(W):
    for tk in nz(norm(w['p'])): B.append(tk); bw.append(j)
sm=difflib.SequenceMatcher(None,A,B,autojunk=False)
wt={}
for a,b,n in sm.get_matching_blocks():
    for q in range(n): wt.setdefault(own[a+q],bw[b+q])
# tempo por palavra da legenda (interpola as sem match dentro da legenda / pelo tempo original)
for k,c in enumerate(caps):
    ts=[]
    for wi in range(len(c['words'])):
        j=wt.get((k,wi)); ts.append((W[j]['t0'],W[j]['t1']) if j is not None else None)
    known=[t for t in ts if t]
    if not known:
        n=len(ts); d=(c['e0']-c['s0'])/n; ts=[(c['s0']+d*q,c['s0']+d*(q+1)) for q in range(n)]
    else:
        for q in range(len(ts)):
            if ts[q] is None:
                p=next((ts[r] for r in range(q-1,-1,-1) if ts[r]),None); nx=next((ts[r] for r in range(q+1,len(ts)) if ts[r]),None)
                ts[q]=(p[1],p[1]+0.15) if p else (nx[0]-0.15,nx[0])
    c['wt']=ts
FULL=[(5.13,8.80),(18.48,19.85),(40.12,42.63),(55.51,57.89),(95.76,97.26),(116.32,119.62),(134.43,999)]
CUTS=sorted({x for a,b in FULL for x in (a,b) if x<900})
isfull=lambda t:any(a<=t<b for a,b in FULL)
# quebra legendas que cruzam troca
segs=[]
for c in caps:
    cur=[];zone=None
    for wd,(t0,t1) in zip(c['words'],c['wt']):
        z=isfull((t0+t1)/2)
        if zone is None or z==zone: cur.append((wd,t0,t1)); zone=z
        else: segs.append((zone,cur,c['i'])); cur=[(wd,t0,t1)]; zone=z
    if cur: segs.append((zone,cur,c['i']))
# tempos: inicio = 1a palavra -0,06 (sem passar da troca), fim = proximo inicio na mesma zona/troca
out=[]
for n,(z,ws,i) in enumerate(segs):
    s=ws[0][1]-0.06; e=ws[-1][2]
    prevcut=max([x for x in CUTS if x<=ws[0][1]+0.02],default=0)
    s=max(s,prevcut)
    out.append({'zona':'cheia' if z else 'dividida','s':s,'e':e,'t':' '.join(w for w,_,_ in ws),'i':i})
for n,o in enumerate(out):
    nxt=out[n+1]['s'] if n+1<len(out) else o['e']+0.3
    cut=min([x for x in CUTS if x>o['s']+0.01],default=999)
    end=nxt if nxt-o['e']<0.6 else o['e']+0.25
    o['e']=min(end,cut) if cut<end+0.001 else end
    if o['e']>cut: o['e']=cut

END=142.93
def zint(t):
    pts=[0]+CUTS+[END]
    for a,b in zip(pts,pts[1:]):
        if a<=t<b: return a,b
    return pts[-2],END
for o in out:
    zs,ze=zint((o['s']+o['e'])/2+0.0)
    # usa o meio das palavras
for n,(z,ws,i) in enumerate(segs):
    m=(ws[0][1]+ws[0][2])/2; zs,ze=zint(m)
    out[n]['s']=max(out[n]['s'],zs); out[n]['e']=min(out[n]['e'],ze)
    if out[n]['e']-out[n]['s']<0.1: out[n]['e']=min(out[n]['s']+0.1,ze)

for n,o in enumerate(out):
    zs,ze=zint((o['s']+min(o['e'],o['s']+0.2))/2)
    last=segs[n][1][-1][2]
    nx=out[n+1]['s'] if n+1<len(out) else END
    o['e']=min(nx if nx-last<0.6 else last+0.25, ze)

# conferencias
bad=[o for o in out if any(o['s']<x-0.001 and o['e']>x+0.001 for x in CUTS) or o['e']>142.931]
print('segmentos',len(out),'quebras',len(out)-len(caps),'cruzando troca',len(bad))
print('dividida',sum(o['zona']=='dividida' for o in out),'cheia',sum(o['zona']=='cheia' for o in out))
for o in out:
    if o['zona']=='cheia' or any(abs(o['s']-x)<0.05 or abs(o['e']-x)<0.05 for x in CUTS): print('%-8s %6.2f-%6.2f %s'%(o['zona'],o['s'],o['e'],o['t']))
json.dump(out,open(SP+'/segs.json','w'),ensure_ascii=False)
