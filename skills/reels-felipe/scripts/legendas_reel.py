# Legendas dos Reels do Felipe em duas faixas (tela dividida / tela cheia), padrão de dez/2026.
# Nenhuma legenda atravessa um corte da V1; o gancho sai do SRT (vira PNG).
#
# uso (rodar na pasta 99. Temp da leva):
#   python3 legendas_reel.py audio  dump_n.tsv BRUTO.mp4            -> legendas/timeline_a1.wav + timeline_palavras.json (fala)
#   python3 legendas_reel.py srt    dump_n.tsv GANCHO_FIM NOME [correcoes.py]
#        -> ../00. Projeto/Legendas_<NOME>_tela_dividida.srt e _tela_cheia.srt, legendas/segs.json
# correcoes.py (opcional) define fix(words,T,find,merge,sub) e/ou REP={'errado':'certo'} (troca palavra inteira).
import json,re,sys,os,subprocess
FF=os.path.expanduser('~/.local/bin/ffmpeg')
FALA='/Users/julianogarrett/deNoise/02. Ferramentas/03. Dev/denoise-cortes/bin/fala'

def ler_dump(p):
    rows=[l.split('\t') for l in open(p).read().replace('\r','\n').splitlines() if l.strip()]
    v1=sorted((float(r[1]),float(r[2]),float(r[3])) for r in rows if r[0]=='V1')
    v3=sorted((float(r[1]),float(r[2])) for r in rows if r[0]=='V3')
    return v1,v3

def audio(dump,bruto):
    v1,_=ler_dump(dump); os.makedirs('legendas',exist_ok=True)
    for a,b in zip(v1,v1[1:]): assert abs(a[1]-b[0])<0.002,('vao na V1',a,b)
    fl=';'.join('[0:a]atrim=%.4f:%.4f,asetpts=PTS-STARTPTS[a%d]'%(i0,i0+(e-s),k) for k,(s,e,i0) in enumerate(v1))
    fl+=';'+''.join('[a%d]'%k for k in range(len(v1)))+'concat=n=%d:v=0:a=1[o]'%len(v1)
    subprocess.run([FF,'-v','error','-y','-i',bruto,'-filter_complex',fl,'-map','[o]','-ac','1','-ar','16000','legendas/timeline_a1.wav'],check=True)
    subprocess.run([FALA,'legendas/timeline_a1.wav','legendas/timeline_palavras.json','pt-BR'],check=True)
    W=json.load(open('legendas/timeline_palavras.json')); W=W['palavras'] if isinstance(W,dict) else W
    print('palavras',len(W)); print(' '.join(w['p'] for w in W))

def srt(dump,gancho,nome,corr=None):
    W=json.load(open('legendas/timeline_palavras.json')); W=W['palavras'] if isinstance(W,dict) else W
    words=[w['p'] for w in W]; T=[[w['t0'],w['t1']] for w in W]
    def find(seq,start=0):
        for i in range(start,len(words)-len(seq)+1):
            if [x.lower() for x in words[i:i+len(seq)]]==[x.lower() for x in seq]: return i
        raise Exception('nao achei '+' '.join(seq))
    def merge(i,n,new):
        t=[T[i][0],T[i+n-1][1]]; words[i:i+n]=[new]; T[i:i+n]=[t]
    def sub(i,new):
        t0,t1=T[i]; m=len(new); words[i:i+1]=new; T[i:i+1]=[[t0+(t1-t0)*q/m,t0+(t1-t0)*(q+1)/m] for q in range(m)]
    REP={'para':'pra'}
    if corr:
        ns={}; exec(open(corr).read(),ns)
        if 'fix' in ns: ns['fix'](words,T,find,merge,sub)
        REP.update(ns.get('REP',{}))
    for k,w in enumerate(words):
        b=re.sub(r'[.,!?]$','',w); tail=w[len(b):]
        if b in REP: words[k]=REP[b]+tail
    assert len(words)==len(T)
    ends=[bool(re.search(r'[.?!]$',w)) for w in words]
    clean=[re.sub(r'(?<!\d)[.,!]|[.,!](?!\d)','',w) for w in words]
    open('legendas/texto_corrigido.txt','w').write(' '.join(words))
    v1,v3=ler_dump(dump)
    END=max(e for s,e,i in v1)
    CUTS=sorted({0,END}|{round(s,3) for s,e,i in v1})
    def zone(t): return 'dividida' if any(a-0.01<=t<b for a,b in v3) else 'cheia'
    def zint(t):
        for a,b in zip(CUTS,CUTS[1:]):
            if a<=t<b: return a,b
        return CUTS[-2],END
    GANCHO=float(gancho)
    mid=lambda i:(T[i][0]+T[i][1])/2-0.02
    segs=[];cur=[]
    for i,w in enumerate(clean):
        if cur:
            j=cur[-1]; line=' '.join(clean[k] for k in cur+[i])
            if len(line)>15 or ends[j] or zint(mid(i))!=zint(mid(cur[0])) or T[i][0]-T[j][1]>0.6 or (mid(i)<GANCHO)!=(mid(cur[0])<GANCHO):
                segs.append(cur); cur=[]
        cur.append(i)
    segs.append(cur)
    out=[]
    for sg in segs:
        m=mid(sg[0]); zs,ze=zint(m)
        out.append({'z':zone((zs+ze)/2),'s':max(T[sg[0]][0]-0.06,zs),'last':T[sg[-1]][1],'zs':zs,'ze':ze,'t':' '.join(clean[k] for k in sg),'g':m<GANCHO})
    for k,o in enumerate(out):
        nx=out[k+1]['s'] if k+1<len(out) else END
        o['e']=min(nx if nx-o['last']<0.6 else o['last']+0.25, o['ze'], END)
        if k and o['s']<out[k-1]['e']: o['s']=out[k-1]['e']
    fr=lambda t:round(t*30)/30
    for o in out:
        if o['s']-o['zs']<0.1: o['s']=o['zs']
        o['s']=fr(o['s']); o['e']=fr(o['e'])
    for k in range(len(out)-1):
        if 0<out[k+1]['s']-out[k]['e']<0.1: out[k]['e']=out[k+1]['s']
    for o in out: o['e']=min(o['e'],fr(o['ze']))
    bad=[o for o in out if any(o['s']<x-0.001 and o['e']>x+0.001 for x in CUTS) or len(o['t'])>15]
    mix=[o for o in out if any(not(o['e']<=a+0.001 or o['s']>=b-0.001) for a,b in v3) and not all(any(a-0.02<=t<=b+0.02 for a,b in v3) for t in (o['s'],o['e']-0.001))]
    print('legendas',len(out),'atravessam corte/grandes',len(bad),[o['t'] for o in bad],'zona mista',[(o['s'],o['t']) for o in mix])
    def ts(t):
        ms=int(round(t*1000)); return '%02d:%02d:%02d,%03d'%(ms//3600000,ms//60000%60,ms//1000%60,ms%1000)
    for z in ('dividida','cheia'):
        L=[o for o in out if o['z']==z and not o['g']]
        with open('../00. Projeto/Legendas_%s_tela_%s.srt'%(nome,z),'w',encoding='utf-8-sig') as f:
            for k,o in enumerate(L,1): f.write('%d\n%s --> %s\n%s\n\n'%(k,ts(o['s']),ts(o['e']),o['t']))
        print(z,len(L))
    json.dump(out,open('legendas/segs.json','w'),ensure_ascii=False,indent=0)
    print('GANCHO:',[(round(o['s'],2),round(o['e'],2),o['t']) for o in out if o['g']])

if __name__=='__main__':
    c,*a=sys.argv[1:]
    {'audio':audio,'srt':srt}[c](*a)
