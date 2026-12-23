# Relevos de tecido saudável, colágeno e vasos. Uso: blender -b --factory-startup --python tecidos.py -- PASTA_SAIDA [nomes...]
# Canal m1 = núcleo; canal m2 = detalhe do órgão (muco, capilar, luz da cripta)
import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
from base import *

SAIDA, *NOMES = sys.argv[sys.argv.index('--') + 1:]
os.makedirs(SAIDA, exist_ok=True)
M = {}
def modelo(f): M[f.__name__] = f; return f
sm = lambda a, b, x: (lambda t: t*t*(3 - 2*t))(np.clip((x - a)/(b - a), 0, 1))
fino = lambda a, f, s=3: (lambda P, N: a*fbm(P*f, 3, s))


def mosaico(c, S, H, solido, perfil=None, sulco=.17, larg=.12, arred=.3, aba=.3, base=-.4, ondula=.09, sd=0):
    """epitélio em relevo: células poligonais fundidas de lado (Voronoi), topo abaulado, sulco raso entre vizinhas e borda que abre em aba até o chão"""
    x, z = np.meshgrid(c.ax[0], c.ax[2], indexing='ij'); q = np.stack([x, z, 0*x], -1)*.9; xx = x + ondula*ruido(q, sd) + ondula*.4*ruido(q*3, sd + 1); zz = z + ondula*ruido(q, sd + 4) + ondula*.4*ruido(q*3, sd + 5)
    d = np.stack([np.hypot(xx - a, zz - b) for a, b in S]); o = np.argsort(d, 0)[:2]; d1, d2 = np.take_along_axis(d, o, 0); i, j = o; e = (d2**2 - d1**2)/(2*np.hypot(S[i, 0] - S[j, 0], S[i, 1] - S[j, 1]))
    w = np.exp(-(d - d1)/.1); alt = (w*H[:, None, None]).sum(0)/w.sum(0); topo = alt - sulco*np.exp(-np.maximum(e, 0)/larg)
    if perfil is not None: topo = topo + perfil(x, z)
    y = c.ax[1][None, :, None]; f = (y - topo[:, None, :])*.8
    if not solido.all():
        ds, dn = d[solido].min(0), d[~solido].min(0); E = (dn**2 - ds**2)/(2*np.maximum(.6, np.hypot(*(S[solido][d[solido].argmin(0)] - S[~solido][d[~solido].argmin(0)]).transpose(2, 0, 1)))); lado = -E[:, None, :] - aba*np.exp(-np.maximum(y + .05, 0)/.16)
        h = np.maximum(arred - np.abs(f - lado), 0)/arred; f = np.maximum(f, lado) + h*h*arred*.25
    c.une((slice(None),)*3, np.maximum(f, base - y).astype(np.float32), 0)


def empacota(C, R, f):
    for _ in range(300):  # encosta círculos no plano sem deixar buraco
        for i in range(len(R)):
            for j in range(i): v = C[i] - C[j]; l = np.hypot(*v) + 1e-6; g = (R[i] + R[j])*f - l; C[i] += v/l*g*.25*(g > 0); C[j] -= v/l*g*.25*(g > 0)
        C *= .992
    return C - C.mean(0)


# ---------- cólon: cripta em relevo, um monte macio com a boca no meio, células colunares e caliciformes ----------
def cripta(nome, sd):
    rs = np.random.RandomState(sd); c = Campo((-4.3, -.75, -4.3), (4.3, 1.35, 4.3), .032); S = []
    for r, n in ((.55, 6), (1.25, 11), (1.98, 17), (2.72, 23), (3.48, 29), (4.3, 34)):
        f = rs.rand()*6; S += [(rr*math.cos(a), rr*math.sin(a)) for i in range(n) for a, rr in ((f + (i + .4*(rs.rand() - .5))/n*math.tau, r*(1 + .07*(rs.rand() - .5))),)]
    S = np.array(S); H = .05*rs.normal(size=len(S)); R = np.hypot(S[:, 0], S[:, 1]); f1, f2 = rs.rand(2)*6
    def perfil(x, z):  # rosca larga: sobe do chão sem degrau, boca funda no centro
        a = np.arctan2(z, x); r = np.hypot(x, z)*(1 + .09*np.sin(2*a + f1) + .05*np.sin(3*a + f2)); return -.34 + 1.22*sm(4.05, 1.35, r) - 1.15*sm(1.15, .1, r)
    mosaico(c, S, H, np.ones(len(S), bool), perfil, .15, .11, base=-.72, sd=sd); gob = (rs.rand(len(S)) < .2) & (R > .9) & (R < 3.3)
    for k in np.nonzero(gob)[0]: h = float(perfil(*S[k])); c.esfera((S[k, 0], h - .02, S[k, 1]), .2 + .05*rs.rand(), .1, (1, .8, 1))  # caliciforme: gota de muco no topo
    def naq(P, r, sel): d = np.hypot(P[:, None, 0] - S[None, sel, 0], P[:, None, 2] - S[None, sel, 1]).min(1); return 1 - sm(r*.55, r, d)
    finaliza(SAIDA, nome, *c.malha(2, True), (15000, 8000), lambda P, N: .005*ruido(P*9, 2)*(N[:, 1] > .3), dist=.7, m1=lambda P, N: naq(P, .27, ~gob & (R > .9))*(N[:, 1] > .4), m2=lambda P, N: naq(P, .3, gob)*(P[:, 1] > .02))

@modelo
def cripta1(): cripta('cripta1', 61)

@modelo
def cripta2(): cripta('cripta2', 62)


# ---------- fígado: cordão de hepatócitos poligonais, cerca de um terço binucleado ----------
def placa(nome, sd, S, bi):
    rs = np.random.RandomState(sd); S = np.array(S, float); n = len(S); S += rs.normal(size=S.shape)*.1; lim = np.abs(S).max(0) + 1.9
    G = [(x, z) for x in np.arange(-lim[0] - 1, lim[0] + 1.1, 1.5) for z in np.arange(-lim[1] - 1, lim[1] + 1.1, 1.5) if np.hypot(S[:, 0] - x, S[:, 1] - z).min() > 1.28]
    T = np.concatenate([S, G]); sol = np.arange(len(T)) < n; H = .6 + .16*rs.rand(len(T)); c = Campo((-lim[0], -.45, -lim[1]), (lim[0], 1.15, lim[1]), .03); mosaico(c, T, H, sol, None, .24, .17, .42, .34, sd=sd)
    C = []
    for k in range(n): a = rs.rand()*6.28; v = np.array([math.cos(a), math.sin(a)]); C += [(S[k] + v*.31, .23), (S[k] - v*.31, .23)] if k in bi else [(S[k] + v*.08, .29)]
    for p, r in C: c.esfera((p[0], .53, p[1]), r, .14, (1, .95, 1))  # núcleo empurra de leve a membrana
    nuc = lambda P: np.max([1 - sm(r*.8, r*1.04, np.hypot(P[:, 0] - p[0], P[:, 2] - p[1])) for p, r in C], 0)
    nucl = lambda P: np.max([1 - sm(.045, .085, np.hypot(P[:, 0] - p[0] - .06, P[:, 2] - p[1] + .05)) for p, r in C], 0)
    finaliza(SAIDA, nome, *c.malha(2, True), (12000, 6500), lambda P, N: .009*fbm(P*6.5, 3, 7), dist=.7, m1=lambda P, N: nuc(P)*(N[:, 1] > .3), m2=lambda P, N: nucl(P)*(N[:, 1] > .3))

@modelo
def hepato1(): placa('hepato1', 63, [(-2.4, -.75), (-.8, -.85), (.8, -.7), (2.4, -.8), (-1.6, .7), (0, .75), (1.65, .8)], {1, 4})

@modelo
def hepato2(): placa('hepato2', 64, [(0, 0), (1.6, .15), (-1.55, -.1), (.8, 1.45), (-.75, 1.4), (.75, -1.45), (-.85, -1.4), (2.35, -1.3)], {0, 5, 6})


# ---------- pulmão: favo de alvéolos abertos, parede fina com capilares e núcleos presos ----------
def favo(nome, sd, n):
    rs = np.random.RandomState(sd); R = 1.05 + .5*rs.rand(n); q = empacota(rs.normal(size=(n, 2))*1.3, R, .8); C = [np.array([x, .12 + .2*rs.rand(), z]) for x, z in q]
    L = float((np.hypot(q[:, 0], q[:, 1]) + R).max() + .25); c = Campo((-L, -.3, -L), (L, 1.75, L), .037); X, Y, Z = np.meshgrid(*c.ax, indexing='ij', sparse=True)
    d = np.stack([np.sqrt((X - p[0])**2 + (Y - p[1])**2 + (Z - p[2])**2) - r for p, r in zip(C, R)]).astype(np.float32); d.partition(1, 0); d1, d2 = d[0], d[1]; th = .055
    par = np.minimum(np.abs(d1) - th, np.maximum((d2 - d1)*.5 - th, d1)); x, z = X[:, 0, :1], Z[:1, 0, :]; x, z = np.broadcast_arrays(x, z)
    corte = 1.02 + .28*ruido(np.stack([x*.55, z*.55, 0*x], -1), sd) - .035*np.hypot(x, z)**1.5; k = .09; e = Y - corte[:, None, :]; h = np.maximum(k - np.abs(par - e), 0)/k
    c.une((slice(None),)*3, np.maximum(np.maximum(par, e) + h*h*k*.25, -.28 - Y).astype(np.float32), 0); N = []
    for p, r in zip(C, R):  # pneumócitos: tipo 1 achatado na parede, tipo 2 cuboide saliente
        for q in range(5):
            a = rs.rand()*math.tau; y = .1 + .6*rs.rand(); s = math.sqrt(max(.1, 1 - ((y - p[1])/r)**2)); v = np.array([p[0] + math.cos(a)*r*s, y, p[2] + math.sin(a)*r*s])
            if min(np.linalg.norm(v - o) - ro for o, ro in zip(C, R)) > -.12: c.esfera(v, .15 if q else .2, .1, m=1); N.append(v)
    cap = lambda P: np.exp(-(ruido(P*1.5, 5)/.085)**2)
    finaliza(SAIDA, nome, *c.malha(2), (15000, 7500), lambda P, N_: .022*cap(P) + .004*fbm(P*8, 2, 1), dist=.9, esp=.35, m2=lambda P, N_: cap(P)*.8)

@modelo
def alveo1(): favo('alveo1', 65, 8)

@modelo
def alveo2(): favo('alveo2', 66, 6)


# ---------- peritônio: lóbulo de adipócitos, núcleo espremido na borda e capilares nos sulcos ----------
def lobulo(nome, sd, n):
    rs = np.random.RandomState(sd); R = 1.0 + .42*rs.rand(n); C = rs.normal(size=(n, 2))*1.2
    C = empacota(C, R, .86)
    L = float((np.hypot(C[:, 0], C[:, 1]) + R).max() + .25); y0 = .36*R; c = Campo((-L, -.35, -L), (L, float((y0 + R).max() + .2), L), .037); X, Y, Z = np.meshgrid(*c.ax, indexing='ij', sparse=True)
    d = np.stack([np.sqrt((X - p[0])**2 + (Y - h)**2 + (Z - p[1])**2) - r for p, h, r in zip(C, y0, R)]).astype(np.float32); d.partition(1, 0); d1, d2 = d[0], d[1]
    e = .03 - (d2 - d1)*.5; k = .16; h = np.maximum(k - np.abs(d1 - e), 0)/k; c.une((slice(None),)*3, np.maximum(np.maximum(d1, e) + h*h*k*.25, -.33 - Y), 0)
    V = [uni((math.cos(a), .34 + .3*rs.rand(), math.sin(a))) for a in rs.rand(n)*6.28]; K = np.stack([C[:, 0], y0, C[:, 1]], 1)  # núcleo achatado contra a membrana, na lateral: só cor, sem saliência
    def nuc(P, N):
        m = 0
        for k, v, r in zip(K, V, R): q = P - k; l = np.linalg.norm(q, axis=1); w = uni(np.cross(v, (0, 1, 0))); d = q/np.maximum(l, 1e-6)[:, None]; m = np.maximum(m, (1 - sm(.17, .3, np.hypot((d @ w)/1.5, d @ np.cross(w, v))))*(d @ v > 0)*(np.abs(l - r) < .12))
        return m
    vaso = lambda P: np.exp(-(ruido(P*[.5, .5, .5], 8)/.035)**2)*sm(.15, .5, P[:, 1])
    finaliza(SAIDA, nome, *c.malha(2, True), (10000, 5000), lambda P, N: .012*vaso(P), dist=1., m1=nuc, m2=lambda P, N: vaso(P))

@modelo
def adipo1(): lobulo('adipo1', 67, 7)

@modelo
def adipo2(): lobulo('adipo2', 68, 5)


# ---------- matriz extracelular: feixe de fibrilas de colágeno torcidas, desfiando nas pontas ----------
def feixe(nome, sd, n):
    rs = np.random.RandomState(sd); H = 6.; c = Campo((-1.3, -H - .1, -1.3), (1.3, H + .1, 1.3), .03); ys = np.linspace(-H, H, 61); f1, f2 = rs.rand(2)*6
    eixo = lambda y: np.array([.16*math.sin(y*.42 + f1), 0, .14*math.sin(y*.5 + f2)])
    for i in range(n):
        a0 = i/n*math.tau + rs.rand()*.4; volta = (.55 + .12*rs.rand())*math.tau/12; r0 = .15 + .17*rs.rand(); e = .085 + .06*rs.rand(); f = rs.rand()*6; ab = .5 + .9*rs.rand()
        P = []; R = []
        for y in ys:
            u = abs(y)/H; r = (r0 + .05*math.sin(y*1.1 + f))*(1.18 - .2*(1 - u)) + ab*max(0, u - .82)**1.5*3; a = a0 + y*volta*2 + .25*math.sin(y*.7 + f)
            P.append(eixo(y) + [r*math.cos(a), y, r*math.sin(a)]); R.append(e*(1 - .55*max(0, u - .8)/.2))
        c.cadeia(P, R, .045)
    for i in range(7):  # fibrilas soltas em volta
        y0 = rs.uniform(-4.5, 3.5); a = rs.rand()*6.28; L = 1.6 + 1.6*rs.rand(); P = [eixo(y0 + L*t) + [(.3 + .4*math.sin(math.pi*t))*math.cos(a + t), y0 + L*t, (.3 + .4*math.sin(math.pi*t))*math.sin(a + t)] for t in np.linspace(0, 1, 14)]; c.cadeia(P, [.035]*14, .04)
    finaliza(SAIDA, nome, *c.malha(1), (9000, 2600), lambda P, N: .006*np.sin(P[:, 1]*34) + .006*fbm(P*[6, 1.2, 6], 2, 3), dist=.5, esp=.4)

@modelo
def fibra1(): feixe('fibra1', 71, 11)

@modelo
def fibra2(): feixe('fibra2', 72, 8)


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True); gpu()
    for n in (NOMES or list(M)):
        t = time.time(); M[n](); print(f'  {n} total {time.time()-t:.1f} s', flush=True)
