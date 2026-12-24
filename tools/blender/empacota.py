# Junta o que saiu do Blender em scripts que o jogo carrega (funcionam até abrindo o index.html direto do disco).
# Uso: python empacota.py PASTA_NPZ ../../assets [modelos] [chao] [fundo] [retratos]
import sys, os, io, glob, json, zlib, base64
import numpy as np
from PIL import Image
NPZ, SAI, *QUAIS = sys.argv[1:]; os.makedirs(SAI, exist_ok=True); QUAIS = QUAIS or ['modelos', 'chao', 'fundo', 'retratos']
b64 = lambda b: base64.b64encode(b).decode()


def planos(a):
    """separa os bytes baixos dos altos: comprime bem melhor"""
    b = a.astype('<u2').view(np.uint8).reshape(-1, 2); return b[:, 0].tobytes() + b[:, 1].tobytes()


def morton(p):
    q = np.clip((p - p.min(0))/(np.ptp(p, axis=0).max() + 1e-9)*1023, 0, 1023).astype(np.int64); k = np.zeros(len(p), np.int64)
    for b in range(10):
        for e in range(3): k |= ((q[:, e] >> b) & 1) << (3*b + e)
    return k


def malha(P, N, F, A):
    F = F[np.argsort(morton(P[F].mean(1)), kind='stable')]; _, i = np.unique(F.ravel(), return_index=True); ordem = F.ravel()[np.sort(i)]; novo = np.empty(len(P), np.int64); novo[ordem] = np.arange(len(ordem))
    F = novo[F]; P, N, A = P[ordem], N[ordem], A[ordem]; assert len(P) < 65536
    lo, hi = P.min(0), P.max(0); q = np.rint((P - lo)/(hi - lo)*65535).astype(np.int64); dq = np.diff(q, axis=0, prepend=0) & 0xffff
    n = np.rint(N*127).astype(np.int64); dn = (np.diff(n, axis=0, prepend=0) & 0xff).astype(np.uint8); a = np.rint(np.clip(A, 0, 1)*255).astype(np.int64); da = (np.diff(a, axis=0, prepend=0) & 0xff).astype(np.uint8)
    f = F.ravel(); topo = np.maximum.accumulate(np.concatenate([[-1], f[:-1]])) + 1; cod = topo - f  # distância até o maior índice já visto: quase sempre pequena
    bruto = b''.join(planos(dq[:, k]) for k in range(3)) + dn.T.tobytes() + da.T.tobytes() + planos(cod); z = zlib.compress(bruto, 9)
    return [len(P), len(F), A.shape[1], [round(float(x), 4) for x in lo], [round(float(x), 4) for x in hi], b64(z)], len(bruto), len(z)


if 'modelos' in QUAIS:
    for nivel, arq in ((0, 'modelos.js'), (1, 'modelos-leve.js')):
        M = {}; tb = tz = tt = 0
        for f in sorted(glob.glob(f'{NPZ}/*.npz')):
            n = os.path.basename(f)[:-4]
            if n.startswith(('chao_', 'fundo_')): continue
            d = np.load(f); M[n], b, z = malha(d[f'P{nivel}'], d[f'N{nivel}'], d[f'F{nivel}'], d[f'A{nivel}']); tb += b; tz += z; tt += len(d[f'F{nivel}'])
        with open(f'{SAI}/{arq}', 'w', encoding='utf-8', newline='\n') as h: h.write('// Modelos feitos no Blender (tools/blender). Gerado por empacota.py, não editar à mão.\nwindow.MALHAS = {\n' + ',\n'.join(f'{k}:{json.dumps(v, separators=(",", ":"))}' for k, v in M.items()) + '\n};\n')
        print(arq, len(M), 'modelos', tt, 'triangulos', f'bruto {tb/1e6:.2f} MB, comprimido {tz/1e6:.2f} MB, arquivo {os.path.getsize(f"{SAI}/{arq}")/1e6:.2f} MB')


def img(a, fmt, **k): b = io.BytesIO(); Image.fromarray(a).save(b, fmt, **k); return b.getvalue()

if 'chao' in QUAIS:
    for f in sorted(glob.glob(f'{NPZ}/chao_*.npz')):
        o = os.path.basename(f)[5:-4]; d = np.load(f); H = d['altura'].astype(np.float32); N = H.shape[0]; px = 32/N; cor = (d['cor']/255.)**2.2
        luz = np.asarray([np.asarray(Image.fromarray(d['luz'][..., k].astype(np.float32)).resize((N, N), Image.BICUBIC)) for k in range(3)]).transpose(1, 2, 0)
        c = np.clip(cor*np.clip(luz, 0, 1.3)**.85, 0, 1)**(1/2.2); gx = (np.roll(H, -1, 1) - np.roll(H, 1, 1))/(2*px); gz = (np.roll(H, -1, 0) - np.roll(H, 1, 0))/(2*px); n = np.stack([-gx, -gz, np.ones_like(H)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
        k = np.fft.rfftfreq(N, 32/N)*2*np.pi; q = np.fft.fftfreq(N, 32/N)*2*np.pi; liso = np.fft.irfft2(np.fft.rfft2(H)*np.exp(-(q[:, None]**2 + k[None]**2)*.21**2/2), (N, N)).astype(np.float32)  # grade de 0,25: tira o que ela não consegue desenhar (serrilhado); o detalhe fica na textura
        for T, suf in ((N, ''), (1024, '-leve')):
            red = lambda a: a if T == N else a.reshape(T, N//T, T, N//T, -1).mean((1, 3))
            C = (red(c)*255 + .5).astype(np.uint8); nn = red(n); nn = nn/np.linalg.norm(nn, axis=-1, keepdims=True); NM = np.clip(np.stack([nn[..., 0], nn[..., 1], luz.mean(-1)[::N//T, ::N//T]*2 - 1], -1)*127.5 + 128, 0, 255).astype(np.uint8)
            jc = img(C, 'WEBP', quality=84, method=6); jn = img(NM, 'JPEG', quality=84, subsampling=0, optimize=True); G = 128; h = liso[::N//G, ::N//G]; lo, hi = float(h.min()), float(h.max()); hb = np.rint((h - lo)/(hi - lo)*65535).astype('<u2').tobytes()
            with open(f'{SAI}/chao-{o}{suf}.js', 'w', encoding='utf-8', newline='\n') as w: w.write(f'// Chão de {o}: altura em numpy, luz difusa assada no Cycles (tools/blender/chao.py). Gerado, não editar à mão.\n(window.CHAO = window.CHAO || {{}}).{o} = {json.dumps(dict(cor="data:image/webp;base64," + b64(jc), nor="data:image/jpeg;base64," + b64(jn), lo=round(lo, 4), hi=round(hi, 4), alt=b64(zlib.compress(hb, 9))))};\n')
            print(o + suf, T, f'cor {len(jc)/1e3:.0f} KB, normal {len(jn)/1e3:.0f} KB, arquivo {os.path.getsize(f"{SAI}/chao-{o}{suf}.js")/1e6:.2f} MB')

if 'fundo' in QUAIS:
    from scipy.ndimage import gaussian_filter1d as g1, zoom
    ALVO = dict(colon=(.27, 2.6), figado=(.21, 2.6), pulmao=(.38, 2.2), peritonio=(.33, 2.4), placa=(.56, 3.))  # brilho médio na altura do horizonte e desfoque em graus
    for f in sorted(glob.glob(f'{NPZ}/fundo_*.npz')):
        o = os.path.basename(f)[6:-4]; v = np.load(f)['v'].astype(np.float32); h, w = v.shape[:2]; alvo, borr = ALVO[o]
        l = v @ np.float32([.2126, .7152, .0722]); v = v/(1 + l/np.median(l)*.55)[..., None]  # comprime lâmpadas e reflexos
        lat = (np.arange(h) + .5)/h*np.pi - np.pi/2; s = borr/360*w
        for y in range(h): v[y] = g1(v[y], min(w/3, s/max(.02, np.cos(lat[y]))), axis=0, mode='wrap')
        v = g1(v, s, axis=0, mode='nearest'); faixa = v[int(h*.36):int(h*.52)] @ np.float32([.2126, .7152, .0722]); v = v*alvo/faixa.mean(); v = np.where(v > .7, .7 + .3*(1 - np.exp(-(v - .7)/.3)), v)
        q = np.where(v <= .0031308, v*12.92, 1.055*np.maximum(v, 1e-9)**(1/2.4) - .055)*255; q = zoom(q, (512/h, 1024/w, 1), order=1) if h != 512 else q; q = np.clip(q + np.random.RandomState(1).rand(*q.shape), 0, 255).astype(np.uint8); j = img(q, 'JPEG', quality=92, subsampling=0, optimize=True)
        with open(f'{SAI}/fundo-{o}.js', 'w', encoding='utf-8', newline='\n') as W: W.write(f'// Panorama de fundo renderizado no Blender (tools/blender/fundos.py). Gerado, não editar à mão.\n(window.FUNDO = window.FUNDO || {{}}).{o} = "data:image/jpeg;base64,{b64(j)}";\n')
        print('fundo', o, f'{len(j)/1e3:.0f} KB', 'media', v.mean((0, 1)).round(3))

if 'retratos' in QUAIS:  # folha de retratos 5 x 5 (mesma ordem de RET em index.html), ícone, capa e corpo do mapa
    NOMES = 'T base core pdl1 mhc mdr hif ag emt atg sen senE senF pg nk cart chemo radio pd1 seno dc il2 qx il12 tc17'.split(); L = 192; folha = Image.new('RGBA', (L*5, L*5))
    for i, n in enumerate(NOMES):
        a = Image.open(f'{NPZ}/retrato_{n}.png').convert('RGBA'); x0, y0, x1, y1 = a.getchannel('A').point(lambda v: 255 if v > 24 else 0).getbbox(); m = max(x1 - x0, y1 - y0)*.53; cx, cy = (x0 + x1)/2, (y0 + y1)/2
        a = a.convert('RGBa').crop((round(cx - m), round(cy - m), round(cx + m), round(cy + m))).resize((L, L), Image.LANCZOS).convert('RGBA'); folha.paste(a, (i % 5*L, i//5*L))
        if n == 'T': a.resize((96, 96), Image.LANCZOS).save(f'{SAI}/icone.png', optimize=True)
    folha.save(f'{SAI}/retratos.webp', quality=86, method=6); Image.open(f'{NPZ}/corpo.png').save(f'{SAI}/corpo.webp', quality=84, method=6); Image.open(f'{NPZ}/capa.png').convert('RGB').save(f'{SAI}/capa.jpg', quality=84, optimize=True, progressive=True)
    print({n: f'{os.path.getsize(f"{SAI}/{n}")/1e3:.0f} KB' for n in ('retratos.webp', 'icone.png', 'corpo.webp', 'capa.jpg')})
