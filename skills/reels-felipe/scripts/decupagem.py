#!/usr/bin/env python3
"""Decupagem da deNoise, para qualquer cliente (fala do bruto -> cortes colados na palavra, sem respiro).
Skill: decupagem (02. Ferramentas/02. Skills/decupagem). Nasceu nos Reels do Felipe.

Cada bruto tem uma PASTA de trabalho (em 99. Temp/decupagem/<nome>/ da leva):
  audio.wav (16 kHz mono), audio.env (energia a cada 10 ms), palavras.json (Apple, tempo por palavra),
  info.json (bruto e fps), cortes.json (frames da fonte, no fps do bruto), conferir.json.

FPS: DECUP_FPS (aceita 24, 30, 23.976, 29.97, 24000/1001) > fps gravado no info.json pelo `transcrever` > 30.
A sequência tem de estar no mesmo fps do bruto (create_sequence_from_clips).

Comandos:
  transcrever BRUTO.mp4 PASTA        extrai o áudio e transcreve (SpeechAnalyzer da Apple, via `fala` do deCupagem)
  texto PASTA                        imprime as palavras numeradas, uma frase por linha (pra decidir o que fica)
  cortar PASTA "0-81,87-99,..."      gera os cortes a partir dos índices de palavra que ficam
  tirar PASTA "41.36-43.14,..."      tira trechos (s do bruto) que a conferência mostrou repetidos
  conferir PASTA                     monta o áudio decupado, transcreve de novo e imprime (acha retake que escapou)
  jsx SEQ_ID SAIDA.jsx PASTA:ITEM ...  gera o ExtendScript que coloca tudo em V1/A1 (ITEM = nome do item no projeto)
  comparar PASTA DUMP.tsv ITEM       compara os meus cortes com a versão corrigida pelo Juliano (aprender)

Números calibrados com os cortes do Juliano (19 Reels, nov/2026): ver references/tecnica.md da skill.
"""
import sys, os, json, math, wave, array, pickle, subprocess, statistics as st
from fractions import Fraction

FALA = "/Users/julianogarrett/deNoise/02. Ferramentas/03. Dev/denoise-cortes/bin/fala"
FFMPEG = os.path.expanduser("~/.local/bin/ffmpeg")
FFPROBE = os.path.expanduser("~/.local/bin/ffprobe")
TPS = 254016000000  # ticks do Premiere por segundo
FR = 0.01

def le_fps(v):
    v = str(v).strip().rstrip(',')  # ffprobe às vezes devolve '30/1,' (MOV do iPhone com várias faixas)
    if '/' in v: v = v.split(',')[0].strip()
    v = v.replace(',', '.')
    v = {'23.976': '24000/1001', '23.98': '24000/1001', '29.97': '30000/1001', '59.94': '60000/1001'}.get(v, v)
    return Fraction(v)

def usar_fps(pasta=None):
    """define FPS (float) e FPT (ticks por frame, exato) para esta pasta"""
    global FPS, FPT
    v = os.environ.get('DECUP_FPS')
    if not v and pasta:
        try: v = json.load(open(os.path.join(pasta, 'info.json'))).get('fps')
        except Exception: v = None
    f = le_fps(v or '30'); FPS = float(f); FPT = int(TPS / f)

usar_fps()

def fps_do_bruto(bruto):
    try:
        r = subprocess.run([FFPROBE, '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=r_frame_rate',
                            '-of', 'csv=p=0', bruto], capture_output=True, text=True).stdout.strip()
        return r if r and r != '0/0' else None
    except Exception: return None

# ---------- áudio ----------
def envelope(pasta):
    c = os.path.join(pasta, 'audio.env')
    if os.path.exists(c): return pickle.load(open(c, 'rb'))
    w = wave.open(os.path.join(pasta, 'audio.wav')); a = array.array('h', w.readframes(w.getnframes())); hop = 160; out = []
    for i in range(0, len(a) - hop, hop):
        s = 0
        for v in a[i:i + hop]: s += v * v
        out.append(10 * math.log10(s / hop / 1073741824 + 1e-12))
    pickle.dump(out, open(c, 'wb')); return out

class Aud:
    def __init__(s, path):
        w = wave.open(path); s.sr = w.getframerate(); s.a = array.array('h', w.readframes(w.getnframes()))
    def frame(s, t, win=0.02):
        """(dB, cruzamentos de zero ~Hz, voz 0–1 = pico de autocorrelação 80–400 Hz)"""
        i = int(t * s.sr); n = int(win * s.sr); x = s.a[max(0, i):i + n]
        if len(x) < n: return -120, 0, 0
        m = sum(x) / n; x = [v - m for v in x]; e0 = sum(v * v for v in x)
        db = 10 * math.log10(e0 / n / 1073741824 + 1e-12)
        zc = sum(1 for k in range(1, n) if (x[k] >= 0) != (x[k - 1] >= 0)) / n * s.sr / 2
        if e0 < n: return db, zc, 0
        best = 0
        for lag in range(int(s.sr / 400), int(s.sr / 80), 2):
            r = sum(x[k] * x[k + lag] for k in range(0, n - lag, 2)) * 2
            if r > best: best = r
        return db, zc, best / e0

def niveis(E):
    s = sorted(E); return s[int(len(s) * .95)], s[len(s) // 10]  # pico da voz, piso

def regioes(E, loud=15, soft=30, maxdip=4):
    """trechos com som acima de pico-30 dB, fechando buracos <= 40 ms"""
    pk, fl = niveis(E); S = max(pk - soft, fl + 8); on = [e > S for e in E]; n = len(on); i = 0
    while i < n:
        if not on[i]:
            j = i
            while j < n and not on[j]: j += 1
            if 0 < i and j < n and j - i <= maxdip:
                for k in range(i, j): on[k] = True
            i = j
        else: i += 1
    R = []; i = 0
    while i < n:
        if on[i]:
            j = i
            while j < n and on[j]: j += 1
            R.append((i, j)); i = j
        else: i += 1
    return R

def sem_respiro(E, R, A, palavras):
    """descarta trecho que é respiração: sem palavra reconhecida E (baixo, ou curto sem tom/chiado)"""
    pk, _ = niveis(E); L = pk - 15; out = []
    for a, b in R:
        tem = any(a * FR - 0.03 <= (p0 + p1) / 2 <= b * FR + 0.03 for p0, p1 in palavras)
        alto = sum(1 for k in range(a, b) if E[k] > L) >= 3
        if not alto and not tem: continue
        if (b - a) * FR <= 0.4 and not tem:
            fs = [A.frame(a * FR + j * 0.02) for j in range(max(1, int((b - a) * FR / 0.02)))]
            v = st.mean(f[2] for f in fs); z = st.mean(f[1] for f in fs); top = max(E[a:b])
            if (v < 0.3 and z > 1200) or (top < pk - 7 and v < 0.4): continue
        out.append((a, b))
    return out

def apara_inicio(cuts, A, E, VT=0.4, LVL=8, MINB=0.21, KEEP=0.03, H=0.03):
    """respiro longo colado no começo do clipe (médio, sem tom, >= 0,21 s): corta em cima da palavra.
    Não mexe no fim do clipe (o Juliano mantém a cauda da palavra)."""
    pk, _ = niveis(E); out = []
    for fa, fb in cuts:
        a = fa / FPS; n = max(1, int((fb - fa) / FPS / H))
        fr = [A.frame(a + k * H) for k in range(min(n, 40))]; v = [f[2] for f in fr]
        vs = [sorted(v[max(0, k - 1):k + 2])[len(v[max(0, k - 1):k + 2]) // 2] for k in range(len(v))]
        k = 0
        while k < len(fr) and vs[k] < VT and fr[k][0] < pk - LVL: k += 1
        if k == len(fr) and n <= 40: continue  # clipe inteiro é respiro
        fx = round((a + k * H - KEEP) * FPS) if k * H >= MINB else fa
        if fb - fx >= 3: out.append((max(fx, fa), fb))
    return out

# ---------- comandos ----------
def transcrever(bruto, pasta):
    os.makedirs(pasta, exist_ok=True); wav = os.path.join(pasta, 'audio.wav')
    subprocess.run([FFMPEG, '-nostdin', '-loglevel', 'error', '-y', '-i', bruto, '-vn', '-ac', '1', '-ar', '16000', '-c:a', 'pcm_s16le', wav], check=True)
    subprocess.run([FALA, wav, os.path.join(pasta, 'palavras.json'), 'pt-BR'], check=True)
    fps = fps_do_bruto(bruto)
    json.dump({'bruto': os.path.abspath(bruto), 'fps': fps}, open(os.path.join(pasta, 'info.json'), 'w'), ensure_ascii=False)
    envelope(pasta); print('ok', len(palavras(pasta)), 'palavras,', f'fps {fps}' if fps else 'sem vídeo (fps: DECUP_FPS ou 30)')

def palavras(pasta):
    return [(w['t0'], w['t1'], w['p']) for w in json.load(open(os.path.join(pasta, 'palavras.json')))['palavras']]

def texto(pasta):
    W = palavras(pasta); linha = []
    for i, (t0, t1, p) in enumerate(W):
        if not linha: linha.append(f"\n{t0:7.2f}s |")
        linha.append(f"{i}:{p}")
        if p.endswith(('.', '?', '!')) or (i + 1 < len(W) and W[i + 1][0] - t1 > 1.0):
            print(' '.join(linha), end=''); linha = []
    print(' '.join(linha))

def faixa(spec):
    out = []
    for parte in spec.split(','):
        a, _, b = parte.strip().partition('-'); out += list(range(int(a), int(b or a) + 1))
    return out

def cortar(pasta, spec):
    W = palavras(pasta); keep = set(faixa(spec)); E = envelope(pasta); N = len(E)
    A = Aud(os.path.join(pasta, 'audio.wav')); pk, fl = niveis(E); th = max(fl + .35 * (pk - fl), -50)
    sp = [e > th for e in E]; fi = lambda t: max(0, min(N - 1, int(round(t / FR))))
    REG = sem_respiro(E, regioes(E), A, [(a, b) for a, b, _ in W])
    runs = []; cur = []
    for i in range(len(W)):
        if i in keep: cur.append(i)
        elif cur: runs.append(cur); cur = []
    if cur: runs.append(cur)

    def snap_start(t, prev_end):
        a, b = fi(t - 0.45), fi(t + 0.15)
        if prev_end is not None: a = max(a, fi(prev_end))
        sil = [i for i in range(a, b) if not sp[i]]
        if sil:
            j = max(sil)
            while j + 1 < N and not sp[j + 1]: j += 1
            return (j + 1) * FR
        return min(range(fi(t - 0.12), fi(t + 0.06) + 1), key=lambda i: E[i]) * FR

    def snap_end(t, next_start):
        a, b = fi(t - 0.15), fi(t + 0.30)
        if next_start is not None: b = min(b, fi(next_start))
        sil = [i for i in range(a, b) if not sp[i]]
        if sil:
            j = min(sil)
            while j - 1 >= 0 and not sp[j - 1]: j -= 1
            return j * FR
        return min(range(fi(t - 0.06), fi(t + 0.12) + 1), key=lambda i: E[i]) * FR

    segs = []
    for run in runs:
        i0, i1 = run[0], run[-1]
        t0 = W[i0][0]; t1 = min(W[i1][1], W[i1 + 1][0]) if i1 + 1 < len(W) else W[i1][1]
        prev_end = W[i0 - 1][1] if i0 > 0 and (i0 - 1) not in keep else None
        next_start = W[i1 + 1][0] if i1 + 1 < len(W) and (i1 + 1) not in keep else None
        a = snap_start(t0, prev_end); b = snap_end(t1, next_start)
        if b <= a: continue
        for ra, rb in REG:
            if rb <= fi(a) or ra >= fi(b): continue
            segs.append((max(ra, fi(a)), min(rb, fi(b) + 1)))
    segs.sort(); M = []
    for a_, b_ in segs:  # pausa < 0,12 s fica dentro do clipe
        if M and a_ - M[-1][1] < round(float(os.environ.get('DECUP_PAUSA', '0.12')) / FR): M[-1] = (M[-1][0], max(M[-1][1], b_))
        else: M.append((a_, b_))
    out = []
    for s_, e_ in M:
        fa = round(s_ * FR * FPS); fb = math.ceil(e_ * FR * FPS)
        if fb - fa < 4: continue
        if out and fa <= out[-1][1]: out[-1] = (out[-1][0], max(fb, out[-1][1])); continue
        out.append((fa, fb))
    out = apara_inicio(out, A, E)
    json.dump(out, open(os.path.join(pasta, 'cortes.json'), 'w'))
    print(f"{len(out)} cortes, {sum(b - a for a, b in out) / FPS:.1f} s")

def tirar(pasta, spec):
    E = envelope(pasta); cuts = [list(x) for x in json.load(open(os.path.join(pasta, 'cortes.json')))]
    vale = lambda t: min(range(int((t - 0.10) / FR), int((t + 0.06) / FR) + 1), key=lambda i: E[i]) * FR
    for parte in spec.split(','):
        x, y = [float(v) for v in parte.split('-')]; fx, fy = round(vale(x) * FPS), round(vale(y) * FPS); new = []
        for a, b in cuts:
            if b <= fx or a >= fy: new.append([a, b]); continue
            if a < fx: new.append([a, fx])
            if b > fy: new.append([fy, b])
        cuts = [k for k in new if k[1] - k[0] >= 4]
    json.dump(cuts, open(os.path.join(pasta, 'cortes.json'), 'w'))
    print(f"{len(cuts)} cortes, {sum(b - a for a, b in cuts) / FPS:.1f} s")

def conferir(pasta):
    cuts = json.load(open(os.path.join(pasta, 'cortes.json')))
    w = wave.open(os.path.join(pasta, 'audio.wav')); sr = w.getframerate(); data = w.readframes(w.getnframes())
    cw = os.path.join(pasta, 'conferir.wav'); o = wave.open(cw, 'wb'); o.setnchannels(1); o.setsampwidth(2); o.setframerate(sr)
    acc = []; t = 0
    for a, b in cuts:
        o.writeframes(data[int(a / FPS * sr) * 2:int(b / FPS * sr) * 2]); acc.append((t, a / FPS, b / FPS)); t += (b - a) / FPS
    o.close(); cj = os.path.join(pasta, 'conferir.json')
    subprocess.run([FALA, cw, cj, 'pt-BR'], check=True)
    P = json.load(open(cj))['palavras']
    def src(x):
        for t0, a, b in acc:
            if t0 <= x < t0 + (b - a) + 1e-6: return a + (x - t0)
        return -1
    # texto com a minutagem do bruto a cada frase (pra usar no `tirar`)
    linha = []
    for w_ in P:
        if not linha: linha.append(f"\n[{src(w_['t0']):7.2f}]")
        linha.append(f"{w_['p']}@{src(w_['t0']):.2f}" if len(linha) % 6 == 0 else w_['p'])
        if w_['p'].endswith(('.', '?', '!')): print(' '.join(linha), end=''); linha = []
    print(' '.join(linha))

def jsx(seq_id, saida, pares):
    plan = []; marks = []; t = 0
    for par in pares:
        pasta, item = par.split(':', 1)
        marks.append([t, item]); cuts = json.load(open(os.path.join(pasta, 'cortes.json')))
        for a, b in cuts: plan.append([item, a, b, t]); t += b - a
        t += round(float(os.environ.get('DECUP_VAO', '5')) * FPS)  # vão entre vídeos em s (padrão 5, regra de 10/12/2026)
    js = f'''var PLAN={json.dumps(plan)};var MARKS={json.dumps(marks)};var FPT={FPT};
function TT(f){{var x=new Time();x.ticks=String(f*FPT);return x;}}
function find(name,p){{p=p||app.project.rootItem;for(var i=0;i<p.children.numItems;i++){{var c=p.children[i];if(c.type==2){{var r=find(name,c);if(r)return r;}}else if(c.name==name)return c;}}return null;}}
function main(){{var ss=app.project.sequences,s=null;for(var i=0;i<ss.numSequences;i++)if(ss[i].sequenceID=='{seq_id}')s=ss[i];
 if(!s)return 'sequencia nao achada';
 var tr=[s.videoTracks[0],s.audioTracks[0]];for(var k=0;k<2;k++){{var cl=tr[k].clips;for(var j=cl.numItems-1;j>=0;j--)cl[j].remove(false,false);}}
 var v=s.videoTracks[0];var items={{}};var n=0;
 for(var i=0;i<PLAN.length;i++){{var p=PLAN[i];var it=items[p[0]]||(items[p[0]]=find(p[0]));if(!it)return 'item nao achado: '+p[0];
  it.setInPoint(0,4);it.setOutPoint(99999,4);
  var a=new Time();a.ticks=String(p[1]*FPT);var b=new Time();b.ticks=String(p[2]*FPT);
  it.setInPoint(a,4);it.setOutPoint(b,4);v.overwriteClip(it,TT(p[3]));n++;}}
 for(var k2 in items){{items[k2].clearInPoint(4);items[k2].clearOutPoint(4);}}
 for(var m=0;m<MARKS.length;m++){{var mk=s.markers.createMarker(MARKS[m][0]*FPT/{TPS});mk.name=MARKS[m][1]+' (decupagem Claude)';}}
 return n+' colocados; V1='+s.videoTracks[0].clips.numItems+' A1='+s.audioTracks[0].clips.numItems;}}
'''
    open(saida, 'w').write(js); print(len(plan), 'clipes ->', saida)

def comparar(pasta, dump, item):
    """dump: TSV faixa\\tstart_ticks\\tend_ticks\\tin_ticks\\tnome (dump da sequência corrigida)"""
    rows = [l.rstrip('\n').split('\t') for l in open(dump, encoding='utf-8').read().replace('\r', '\n').split('\n') if l.strip()]
    his = [(round(int(r[3]) / FPT), round(int(r[3]) / FPT + (int(r[2]) - int(r[1])) / FPT)) for r in rows if r[0] == 'A1' and r[4].strip() == item]
    mine = json.load(open(os.path.join(pasta, 'cortes.json'))); W = palavras(pasta)
    fr = lambda L: set(f for a, b in L for f in range(a, b)); H, M = fr(his), fr(mine)
    print(f"meus {len(mine)} clipes {len(M) / FPS:.1f}s | dele {len(his)} clipes {len(H) / FPS:.1f}s | ele tirou {len(M - H) / FPS:.1f}s | devolveu {len(H - M) / FPS:.1f}s")
    for tag, S in (('TIROU', M - H), ('DEVOLVEU', H - M)):
        S = sorted(S); runs = []
        for f in S:
            if runs and f == runs[-1][1]: runs[-1][1] = f + 1
            else: runs.append([f, f + 1])
        for a, b in runs:
            ws = [p for t0, t1, p in W if a / FPS - 0.05 <= (t0 + t1) / 2 <= b / FPS + 0.05]
            onde = 'início' if any(abs(a - x) <= 1 for x, _ in mine) else 'fim' if any(abs(b - y) <= 1 for _, y in mine) else 'meio'
            print(f"  {tag:8s} {a / FPS:7.2f}-{b / FPS:7.2f} ({b - a:3d} fr, {onde:6s}) {' '.join(ws) or '(sem palavra: respiro/ruído)'}")

if __name__ == '__main__':
    cmd, *args = sys.argv[1:]
    if cmd in ('texto', 'cortar', 'tirar', 'conferir'): usar_fps(args[0])
    elif cmd == 'comparar': usar_fps(args[0])
    elif cmd == 'jsx' and len(args) > 2: usar_fps(args[2].split(':', 1)[0])
    {'transcrever': transcrever, 'texto': texto, 'cortar': cortar, 'tirar': tirar, 'conferir': conferir,
     'comparar': comparar}.get(cmd, lambda *a: None)(*args) if cmd != 'jsx' else jsx(args[0], args[1], args[2:])
