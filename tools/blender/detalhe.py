# Relevo fino que se repete sem emenda: membrana celular (microvilos e pregas) e mucosa úmida (rugas macias).
# Vermelho e verde = inclinação, azul = altura. Só numpy e Pillow. Uso: python detalhe.py ../../assets
import sys, io, base64, math
import numpy as np
from PIL import Image
SAI = sys.argv[1]; N = 512
rs = np.random.RandomState(4); G = rs.normal(size=(64, 64, 2)); G /= np.linalg.norm(G, axis=2, keepdims=True)
X, Y = np.meshgrid(np.arange(N)/N, np.arange(N)/N)
sm = lambda a, b, x: (lambda t: t*t*(3 - 2*t))(np.clip((x - a)/(b - a), 0, 1))


def pn(f, s=0, dx=0, dy=0):
    """ruído de gradiente periódico; f = ondas por ladrilho"""
    x = (X + dx)*f; y = (Y + dy)*f; i = np.floor(x).astype(int); j = np.floor(y).astype(int); u = x - i; v = y - j; a = u**3*(u*(u*6 - 15) + 10); b = v**3*(v*(v*6 - 15) + 10); T = 0
    for di in (0, 1):
        for dj in (0, 1): g = G[((i + di) % f + s*7) % 64, ((j + dj) % f + s*13) % 64]; T = T + (a if di else 1 - a)*(b if dj else 1 - b)*(g[..., 0]*(u - di) + g[..., 1]*(v - dj))
    return T*1.5


def borra(a, s):
    k = np.fft.rfftfreq(N)*math.tau; q = np.fft.fftfreq(N)*math.tau; return np.fft.irfft2(np.fft.rfft2(a)*np.exp(-(q[:, None]**2 + k[None]**2)*s*s/2), (N, N))


def grava(H, nome):
    H = (H - H.mean())/H.std(); gx = (np.roll(H, -1, 1) - np.roll(H, 1, 1))/2; gy = (np.roll(H, -1, 0) - np.roll(H, 1, 0))/2; m = np.percentile(np.hypot(gx, gy), 99.3)
    v = np.clip(np.stack([gx/m, gy/m, H/2.6], -1), -1, 1); b = io.BytesIO(); Image.fromarray((v*127.5 + 128).clip(0, 255).astype(np.uint8)).save(b, 'JPEG', quality=90, subsampling=0, optimize=True); print(nome, len(b.getvalue())//1000, 'KB'); return base64.b64encode(b.getvalue()).decode()


# membrana: microvilos rombos em tufos, mais pregas finas
P = []; tufo = pn(4, 1) + .5*pn(9, 2)
for _ in range(9000):
    p = rs.rand(2); d = (np.array(P) - p + .5) % 1 - .5 if P else np.ones((1, 2))
    if np.hypot(*d.T).min() > .021: P.append(p)
M = np.zeros((N, N)); w = 13
for a, b in P:
    k = tufo[int(b*N) % N, int(a*N) % N]; r = (4.6 + 2.6*rs.rand())*(1 + .35*k); h = .35 + .9*sm(-.35, .5, k) + .2*rs.rand(); ix = np.arange(int(a*N) - w, int(a*N) + w + 1); iy = np.arange(int(b*N) - w, int(b*N) + w + 1)
    d = np.hypot(ix[None] - a*N, iy[:, None] - b*N)/r; q = np.ix_(iy % N, ix % N); M[q] = np.maximum(M[q], h*np.sqrt(np.clip(1 - d*d, 0, 1)))
dx, dy = .03*pn(5, 5), .03*pn(5, 6); prega = np.clip(1 - np.abs(pn(7, 3, dx, dy) + .4*pn(15, 4, dx, dy))/.1, 0, 1)**1.5*sm(-.1, .45, pn(3, 8))
mem = borra(M, 1.5) + .9*borra(prega, 1.6) + .5*pn(6, 9) + .16*pn(48, 10)
# mucosa: rugas largas e macias, sem mancha dura
dx, dy = .05*pn(4, 11), .05*pn(4, 12); q = pn(9, 13, dx, dy) + .45*pn(19, 14, dx, dy); muc = 1.2*np.sqrt(borra(q*q, 2.4) + .004) + .45*pn(5, 16) + .16*pn(36, 17) + .06*pn(64, 18)
with open(f'{SAI}/detalhe.js', 'w', encoding='utf-8', newline='\n') as w: w.write('// Relevo fino de membrana e mucosa (tools/blender/detalhe.py). Gerado, não editar à mão.\nwindow.DETALHE = {membrana:"data:image/jpeg;base64,' + grava(mem, 'membrana') + '", mucosa:"data:image/jpeg;base64,' + grava(muc, 'mucosa') + '"};\n')
if len(sys.argv) > 2: Image.fromarray(np.hstack([np.clip((a - a.mean())/a.std()*48 + 128, 0, 255).astype(np.uint8) for a in (mem, muc)])).save(sys.argv[2])
