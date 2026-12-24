# Células do jogo. Uso: blender -b --factory-startup --python celulas.py -- PASTA_SAIDA [nomes...]
# Cada modelo é um campo de distância em que corpo, bolhas, microvilos e prolongamentos se fundem como membrana.
import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
from base import *

SAIDA, *NOMES = sys.argv[sys.argv.index('--') + 1:]
os.makedirs(SAIDA, exist_ok=True)
M = {}
def modelo(f): M[f.__name__] = f; return f


def corpo(c, r, amp=.05, fr=1.7, sd=0, esc=(1, 1, 1)):
    """esfera de base com ondulação suave; devolve a função raio(direção)"""
    esc = np.array(esc, float)
    def raio(d): d = np.atleast_2d(d); return r*(1 + amp*ruido(d*fr, sd) + amp*.45*ruido(d*fr*2.6, sd + 5))
    X, Y, Z = np.meshgrid(*c.ax, indexing='ij', sparse=True); n = np.sqrt((X/esc[0])**2 + (Y/esc[1])**2 + (Z/esc[2])**2)
    e = (n - r)*esc.min(); w = np.abs(n - r) < r*amp*2 + .12; i = np.nonzero(w)
    p = np.stack([c.ax[k][i[k]]/esc[k] for k in range(3)], 1); nn = np.linalg.norm(p, axis=1); e = e.astype(np.float32)
    e[w] = (nn - raio(p/nn[:, None]))*esc.min(); c.une((slice(None),)*3, e, 0)
    return lambda d: (np.atleast_2d(d)*raio(d)[:, None])*esc


def tang(d, rs):
    t = np.cross(d, rs.normal(size=3)); return uni(t)


def villi(c, sup, n, L, r0, r1, rs, k=.035, tomba=.25, agrupa=0, m=0, jit=.03):
    """microvilos: dedos curtos sobre a superfície; 'agrupa' faz tufos como na microscopia de varredura"""
    D = fib(n, rs, jit); g = ruido(D*3.1, 11)
    for d, gg in zip(D, g):
        l = (L[0] + (L[1] - L[0])*rs.rand())*(1 + agrupa*gg)
        if l < .02: continue
        p = sup(d)[0]; q = p + uni(d + tang(d, rs)*tomba*rs.rand())*l; c.cone(p - d*r0*.8, q, r0, r1, k, m)


def babados(c, sup, n, rs, alt=.13, r=.034, k=.04, passo=.05):
    """pregas de membrana (ruffles): paredes onduladas correndo sobre a célula"""
    for d in fib(n, rs, .3):
        t = tang(d, rs); s = uni(np.cross(d, t)); m = int(rs.randint(9, 17)); f = rs.rand()*6
        for i in range(m):
            u = (i - m/2)*passo; dd = uni(d + t*u + s*.09*math.sin(u*9 + f)); h = alt*math.sin(math.pi*(i + .5)/m)**.6
            p = sup(dd)[0]; c.cone(p - dd*r, p + uni(dd + s*.3)*h, r, r*.72, k)


def bolhas(c, sup, n, R, rs, k=.09, fundo=.35, m=0, jit=.12):
    for d in fib(n, rs, jit):
        r = R[0] + (R[1] - R[0])*rs.rand()**1.6; p = sup(d)[0]; c.esfera(p - d*r*fundo, r, k, m=m)


def braco(c, p, d, L, r0, r1, rs, curva=.5, seg=9, k=.12, puxa=(0, 0, 0), ponta=0, contas=0):
    """prolongamento curvo que afina; devolve os pontos"""
    P = [np.asarray(p, float)]; R = [r0]; d = uni(d); w = rs.normal(size=3)
    for i in range(seg):
        u = (i + 1)/seg; w = w*.7 + rs.normal(size=3)*.5; d = uni(d + w*curva/seg + np.asarray(puxa)/seg)
        P.append(P[-1] + d*L/seg); R.append((r1 + (r0 - r1)*(1 - u)**1.35)*(1 + contas*max(0, math.sin(u*17))*u))
    c.cadeia(P, R, k)
    if ponta: c.esfera(P[-1], ponta, .06, esc=(1, .7, 1))
    return P, R


fino = lambda a, f, s=3: (lambda P, N: a*fbm(P*f, 3, s))


# ---------- células T, NK e CAR-T ----------
@modelo
def celT():  # linfócito T: corpo redondo e macio, com elevações largas e baixas (os microvilos vêm da textura de relevo)
    rs = np.random.RandomState(3); c = Campo(1.2, None, .0095); s = corpo(c, .95, .055, 1.5, 2)
    bolhas(c, s, 34, (.16, .3), rs, .26, .72, jit=.15)
    finaliza(SAIDA, 'celT', *c.malha(3), (16000, 5000), None, dist=.45, esp=.7)

@modelo
def nk():  # linfócito granular grande: grânulos citotóxicos empurram a membrana
    rs = np.random.RandomState(5); c = Campo(1.45, None, .014); s = corpo(c, .92, .07, 1.5, 9, (1.12, .96, 1))
    bolhas(c, s, 40, (.09, .17), rs, .06, .45, m=1); villi(c, s, 250, (.04, .11), .03, .02, rs, agrupa=.4)
    for d in fib(7, rs, .3): braco(c, s(d)[0]*.93, d, .42, .06, .018, rs, .7, 6, .06)
    finaliza(SAIDA, 'nk', *c.malha(1), (14000, 4500), fino(.006, 9), dist=.4, esp=.6)

@modelo
def cart():  # CAR-T: hastes com dois domínios na ponta = receptores quiméricos
    rs = np.random.RandomState(8); c = Campo(1.42, None, .0135); s = corpo(c, .9, .045, 1.7, 4)
    villi(c, s, 230, (.04, .09), .03, .02, rs, agrupa=.4)
    for d in fib(44, rs, .05):
        p = s(d)[0]; t = tang(d, rs); q = p + d*.2; c.cone(p - d*.03, q, .036, .026, .03, 1)
        for g in (-1, 1): c.cone(q, q + d*.075 + t*.07*g, .028, .058, .02, 1)
    finaliza(SAIDA, 'cart', *c.malha(1), (17000, 6000), fino(.005, 9), dist=.35, esp=.6)


# ---------- clones: quanto mais formas de escape, mais atípicos ----------
@modelo
def c0():  # arredondado, com bolhas de membrana
    rs = np.random.RandomState(11); c = Campo(1.36, None, .0135); s = corpo(c, .86, .1, 1.4, 21)
    bolhas(c, s, 46, (.09, .3), rs, .1, .3); bolhas(c, s, 90, (.035, .075), rs, .03, .2)
    finaliza(SAIDA, 'c0', *c.malha(1), (11000, 3500), fino(.009, 7), dist=.45, esp=.6)

@modelo
def c1():  # lobulado
    rs = np.random.RandomState(12); c = Campo(1.45, None, .014); c.esfera((0, 0, 0), .58, .1); L = []
    for d in fib(9, rs, .18): L.append((d*(.5 + .1*rs.rand()), .36 + .16*rs.rand()))
    for p, r in L: c.esfera(p, r, .13)
    for p, r in L:
        d0 = uni(p)
        for d in fib(22, rs, .2):
            if d @ d0 > .15: c.esfera(p + d*r*.98, .03 + .04*rs.rand(), .03)
        for d in fib(7, rs, .3):
            if d @ d0 > .1: c.esfera(p + d*r*.95, .07 + .07*rs.rand(), .05)
    c.desloca(lambda p: .03*fbm(p*2.4, 3, 4), .16); finaliza(SAIDA, 'c1', *c.malha(1), (12000, 3800), fino(.009, 7), dist=.45, esp=.55)

@modelo
def c2():  # pseudópodes desiguais que terminam em lamelipódio (leque de membrana)
    rs = np.random.RandomState(13); c = Campo(1.75, None, .0165); s = corpo(c, .74, .16, 1.5, 33)
    for i, d in enumerate(fib(7, rs, .22)):
        g = .75 + .5*rs.rand(); P, R = braco(c, s(d)[0]*.6, d, .62 + .42*rs.rand(), .33*g, .085*g, rs, 1.5, 9, .2)
        v = uni(P[-1] - P[-2]); t = tang(v, rs)
        for a in np.linspace(-1.15, 1.15, 9): q = uni(v*math.cos(a) + t*math.sin(a)); L = .2 + .09*math.cos(a*1.3) + .05*rs.rand(); c.cone(P[-1] - v*.05, P[-1] + q*L, .07*g, .036, .085)
    bolhas(c, s, 26, (.1, .24), rs, .09); bolhas(c, s, 60, (.035, .07), rs, .03, .2)
    finaliza(SAIDA, 'c2', *c.malha(1), (13000, 4200), fino(.01, 7), dist=.5, esp=.5)

@modelo
def c3():  # o mais atípico: corpo irregular em lobos, filopódios longos e curvos em tufos e bolhas
    rs = np.random.RandomState(14); c = Campo((-1.9, -1.75, -1.9), (1.9, 1.75, 1.9), .0165); s = corpo(c, .74, .24, 1.35, 41)
    for d in fib(6, rs, .3): c.esfera(s(d)[0]*.72, .3 + .14*rs.rand(), .22)
    for d0 in fib(9, rs, .25):  # tufos: filopódios vizinhos nascem de uma base comum
        for k in range(rs.randint(2, 4)):
            d = uni(d0 + rs.normal(size=3)*.24); braco(c, s(d)[0]*.8, d, .5 + .5*rs.rand(), .15, .02, rs, .95, 10, .16)
    bolhas(c, s, 24, (.09, .2), rs, .09); bolhas(c, s, 50, (.035, .07), rs, .03, .2)
    finaliza(SAIDA, 'c3', *c.malha(1), (15000, 5000), fino(.01, 7), dist=.5, esp=.45)


# ---------- migratórios (EMT): fuso simétrico, as duas pontas afinam igual e o meio é o mais largo (sem "cabeça") ----------
def fuso(nome, sd, ext, prega, espinhos):
    rs = np.random.RandomState(sd); c = Campo((-2.35, -.85, -.85), (2.35, .85, .85), .0165)
    X, Y, Z = np.meshgrid(*c.ax, indexing='ij', sparse=True); u = np.clip(np.abs(X)/2.02, 0, 1); r = .57*(1 - u*u)**1.5 + .03*(1 - u)
    cy = .05*np.sin(X*1.9 + .4); cz = .07*np.sin(X*1.5 + 1.1); y = Y - cy; z = Z - cz; th = np.arctan2(z, y)
    sul = prega*np.sin(7*th + X*1.3 + .7*np.sin(X*2.1))*(1 - u)*np.clip(r/.3, 0, 1)  # fibras de estresse ao longo do corpo
    c.une((slice(None),)*3, np.maximum((np.sqrt(y*y + z*z) - r - sul)*.82, np.abs(X) - 2.0).astype(np.float32), 0)
    for lado in (-1, 1):  # pontas finas iguais dos dois lados
        for k in range(ext):  # poucos filopódios finos, espalhados ao longo da cauda
            x0 = lado*(.95 + .85*(k + rs.rand())/ext); p = np.array([x0, .05*math.sin(x0*1.9 + .4), .07*math.sin(x0*1.5 + 1.1)])
            d = np.array([lado*1.6, 1.1*(rs.rand() - .4), 1.6*(rs.rand() - .5)]); braco(c, p, d, .3 + .25*rs.rand(), .04, .011, rs, .3, 7, .07)
    for k in range(espinhos):
        x0 = 2.3*(rs.rand() - .5); a = rs.rand()*6.28; r0 = .57*(1 - (x0/2.02)**2)**1.5; n = np.array([0, math.cos(a), math.sin(a)])
        p = np.array([x0, .05*math.sin(x0*1.9 + .4), .07*math.sin(x0*1.5 + 1.1)]) + n*r0*.9; braco(c, p, n + [.7*np.sign(x0), 0, 0], .2 + .22*rs.rand(), .06, .014, rs, .3, 5, .06)
    finaliza(SAIDA, nome, *c.malha(1), (10000, 3200), fino(.007, 7), dist=.4, esp=.45)

@modelo
def e0(): fuso('e0', 21, 3, .02, 0)

@modelo
def e1(): fuso('e1', 22, 5, .035, 26)


# ---------- senescentes: E = corpo pequeno com extensões longas; F = grande, achatada, borda em véu ----------
@modelo
def senE():
    rs = np.random.RandomState(31); c = Campo((-2.5, -.75, -2.5), (2.5, .85, 2.5), .019); s = corpo(c, .66, .09, 1.6, 51, (1.05, .72, 1))
    n = 10
    for i in range(n):
        a = (i + .5*(rs.rand() - .5))/n*math.tau; d = np.array([math.cos(a), .02, math.sin(a)])
        P, R = braco(c, d*.5, d, 1.2 + .75*rs.rand(), .085, .021, rs, 1.1, 14, .15, (0, -.5, 0), contas=.9)
        c.cone(d*.35, d*.8, .2, .06, .13)  # base larga que afina rápido
        for j in ((5, 9) if i % 2 == 0 else (7,)):  # ramificações finas
            q = uni(P[j] - P[j-1]); t = uni(np.cross(q, (0, 1, 0)))*rs.choice([-1, 1]); braco(c, P[j], q + t*(.7 + .5*rs.rand()), .35 + .4*rs.rand(), R[j]*.75, .017, rs, .7, 7, .05, (0, -.15, 0), contas=.8)
    bolhas(c, s, 16, (.06, .15), rs, .07)
    finaliza(SAIDA, 'senE', *c.malha(1), (14000, 4600), fino(.007, 8), dist=.5, esp=.4)

@modelo
def senF():
    rs = np.random.RandomState(32); c = Campo((-2.15, -.3, -2.15), (2.15, .85, 2.15), .0165)
    X, Y, Z = np.meshgrid(*c.ax, indexing='ij', sparse=True); x, z = np.broadcast_arrays(X[:, 0, :1], Z[:1, 0, :]); r = np.hypot(x, z); th = np.arctan2(z, x)
    ang = np.stack([np.cos(th), np.sin(th), 0*th], -1); pl = np.stack([x, z, 0*x], -1)
    R = 1.6 + .2*ruido(ang*1.4, 3) + .13*ruido(ang*3.4, 9) + .05*ruido(ang*8, 2); u = r/R  # contorno irregular, em lobos
    g = x*.8 + z*.6 + .35*ruido(pl*.9, 5); fib_ = np.abs(np.sin(g*15 + 2*ruido(pl*1.2, 6)))**6  # feixes de actina paralelos (fibras de estresse)
    veu = np.clip((u - .55)/.4, 0, 1); topo = .055 + .13*np.clip(1 - u, 0, 1) + .36/(1 + (r/.78)**5) + .016*fib_*np.clip(1.15 - u, 0, 1) + .055*np.exp(-((u - .95)/.045)**2)*(1 + .8*ruido(ang*7, 4)) + .05*ruido(pl*1.7, 8)*(1 - veu) + .02*ruido(pl*5, 1)*veu
    yy = Y - .02; h = np.where(yy > 0, yy - np.maximum(topo, .02)[:, None, :], -yy - .1)*.8; b = (r - R)[:, None, :]
    q = np.maximum(.11 - np.abs(h - b), 0)/.11; c.une((slice(None),)*3, (np.maximum(h, b) + q*q*.11*.25).astype(np.float32), 0)
    for i in range(38):  # fibras de retração presas ao chão
        a = rs.rand()*math.tau; d = np.array([math.cos(a), -.02, math.sin(a)]); w = np.array([[math.cos(a), math.sin(a), 0]]); rr = 1.6 + .2*ruido(w*1.4, 3)[0] + .13*ruido(w*3.4, 9)[0]
        braco(c, d*(rr - .1), d, .12 + .34*rs.rand()**2, .042, .012, rs, .4, 5, .07)
    finaliza(SAIDA, 'senF', *c.malha(1), (14000, 4600), fino(.005, 9), dist=.5, esp=.35)



# ---------- massa tumoral: esferoide de muitas células com vasos por cima ----------
@modelo
def core():
    rs = np.random.RandomState(41); c = Campo(1.6, None, .0135); s = corpo(c, .82, .26, 1.35, 61); B = []
    for d in fib(300, rs, .05):  # células encostadas umas nas outras, de tamanhos bem diferentes (pleomorfismo)
        p = s(d)[0]; r = .09 + .11*rs.rand()**1.6; q = p + d*(.0 + .06*rs.rand()); e = 1 + .3*(rs.rand(3) - .5); c.esfera(q, r, .035, esc=e); B.append((*q, *uni(d + rs.normal(size=3)*.28), r))
    B = np.array(B)
    for k in range(7):  # vasos recrutados pelo tumor
        d = uni(rs.normal(size=3)); t = tang(d, rs); P = []; b = uni(np.cross(d, t)); f = rs.rand()*6
        for i in range(19):
            a = i*.115; dd = uni(d*math.cos(a) + t*math.sin(a) + b*(.16*math.sin(a*5 + f) + .05*math.sin(a*13 + f))); P.append(s(dd)[0] + dd*(.17 + .02*math.sin(i)))
        c.cadeia(P, [.052 - .0016*i for i in range(19)], .05, 1)
        for i in (4, 8, 13): dd = uni(P[i]); v = uni(P[i+1] - P[i]); braco(c, P[i], v + uni(np.cross(dd, v))*rs.choice([-1, 1]), .45, .034, .014, rs, .4, 7, .03, -dd*.35, )
    P, Q, vaso = c.malha(1)
    def nuc(p, n):  # núcleo grande e escuro no polo de fora de cada célula
        i = np.array([np.argmin(((B[:, :3] - x)**2).sum(1) - B[:, 6]**2) for x in p]); v = p - B[i, :3]; v /= np.linalg.norm(v, axis=1, keepdims=True); a = np.einsum('ij,ij->i', v, B[i, 3:6]); return np.clip((a - .72)/.16, 0, 1)
    finaliza(SAIDA, 'core', P, Q, vaso, (46000, 13000), fino(.007, 8), dist=.45, esp=.5, m1=None, m2=nuc)


# ---------- quimiocina: proteína pequena, três fitas e uma hélice, vista como superfície molecular ----------
@modelo
def quimio():
    rs = np.random.RandomState(51); c = Campo(1.2, None, .013); P = []
    for k, x in enumerate((-.36, 0, .36)):  # fitas beta antiparalelas
        ys = np.linspace(-.5, .5, 9); ys = ys if k % 2 == 0 else ys[::-1]; P += [(x + .05*math.sin(i*2.4), y, .12*math.sin(y*3) - .1) for i, y in enumerate(ys)]
    P += [(.62, -.15, .12), (.58, .1, .32)] + [(.42 - i*.055, .17*math.cos(i*1.75) + .02, .4 + .17*math.sin(i*1.75)) for i in range(17)]  # hélice alfa
    c.esfera((0, 0, .08), .42, .12, (1.15, 1, .6))
    for i, p in enumerate(P): c.esfera(np.array(p) + rs.normal(size=3)*.02, .15 + .04*rs.rand(), .07, m=float(i > 28))
    for p in P: d = uni(rs.normal(size=3)); c.esfera(np.array(p) + d*.14, .08 + .045*rs.rand(), .05)
    finaliza(SAIDA, 'quimio', *c.malha(2), (7000, 2400), None, dist=.35, esp=.5)


# ---------- IL-2: feixe de quatro hélices antiparalelas, vista como superfície molecular ----------
@modelo
def il2():
    rs = np.random.RandomState(61); c = Campo(1.3, None, .014); c.esfera((0, 0, 0), .42, .12, (1, 1.45, 1)); X = [(-.3, -.27), (.31, -.25), (.27, .31), (-.29, .28)]; P = []; L = []
    for k, (x, z) in enumerate(X):  # cada hélice sobe ou desce, um pouco inclinada
        y = np.linspace(-.74, .74, 24); y = y if k % 2 == 0 else y[::-1]; t = .1*(1 if k % 2 else -1)
        h = [(x + t*q + .14*math.cos(i*1.75 + k), q, z - t*q*.6 + .14*math.sin(i*1.75 + k)) for i, q in enumerate(y)]
        if P: a, b = np.array(P[-1]), np.array(h[0]); L += [a + (b - a)*u + np.array([0, .24*math.sin(u*math.pi)*(1 if a[1] > 0 else -1), 0]) for u in np.linspace(.12, .88, 7)]  # alças
        P += h
    for p in P: c.esfera(np.array(p) + rs.normal(size=3)*.012, .125 + .02*rs.rand(), .05, m=1)
    for p in L: c.esfera(p + rs.normal(size=3)*.02, .1 + .03*rs.rand(), .06)
    finaliza(SAIDA, 'il2', *c.malha(2), (7000, 2400), None, dist=.35, esp=.5)


# ---------- célula dendrítica: corpo pequeno e irregular, dendritos longos que se ramificam e véus de membrana ----------
@modelo
def dc():
    rs = np.random.RandomState(71); c = Campo((-2.35, -1.5, -2.35), (2.35, 1.75, 2.35), .021); s = corpo(c, .7, .13, 1.6, 71, (1.05, .92, 1))
    for i, d in enumerate(fib(15, rs, .2)):
        d = uni(d*np.array([1.15, .8, 1.15])); L = .85 + .75*rs.rand()*(1 - .4*abs(d[1])); g = .8 + .4*rs.rand()
        P, R = braco(c, s(d)[0]*.62, d, L + .35, .26*g, .034, rs, .95, 12, .2)
        for j in (5, 8):  # galhos
            q = uni(P[j] - P[j-1]); t = tang(q, rs); braco(c, P[j], q + t*.9, .3 + .4*rs.rand(), R[j]*.8, .026, rs, .7, 7, .08)
        if i % 2 == 0:  # véu: lâmina fina e ondulada na metade de fora do dendrito
            t = tang(uni(P[8] - P[5]), rs); f = rs.rand()*6; a = None
            for j in range(4, 11): h = (.2 + .1*rs.rand())*math.sin((j - 3)/8*math.pi); w = t + uni(np.cross(t, P[j] - P[j-1]))*.35*math.sin(j*1.1 + f); q = P[j] + w*h; c.cone(P[j], q, .036, .03, .05); a is not None and c.cone(a, q, .03, .03, .06); a = q
    bolhas(c, s, 18, (.07, .16), rs, .08)
    finaliza(SAIDA, 'dc', *c.malha(1), (17000, 5600), fino(.008, 7), dist=.5, esp=.45)



if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True); print('Cycles em', gpu(), flush=True)
    for n in (NOMES or list(M)):
        t = time.time(); M[n](); print(f'  {n} total {time.time()-t:.1f} s', flush=True)
