# Retratos das células (legenda e cartões), ícones dos tratamentos e arte de capa, renderizados no Cycles com os mesmos modelos do jogo.
# Uso: blender -b --factory-startup --python retratos.py -- PASTA_NPZ [nomes... | capa [largura] | corpo]     (sem nomes: todos os retratos)
import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
from mathutils import Vector
from base import *
NPZ, *QUAIS = sys.argv[sys.argv.index('--') + 1:]
lin = lambda h: np.array([(lambda c: c/12.92 if c <= .04045 else ((c + .055)/1.055)**2.4)((h >> s & 255)/255) for s in (16, 8, 0)], np.float32)
mix = lambda a, b, w: a + (b - a)*np.clip(w, 0, 1)[..., None]
bl = lambda P: np.stack([P[..., 0], -P[..., 2], P[..., 1]], -1)  # jogo (y para cima) -> Blender (z para cima)
# mesmas cores do jogo (PAL em index.html)
PAL = dict(base=(0x8f63ad, 0xc79ae4, 0x2c1058), pdl1=(0xf5721c, 0xffa040, 0x5a1c30), mdr=(0x2eb56b, 0x7af0a0, 0x0c3a3c), hif=(0x2b3c8c, 0x5a78e0, 0x0c1030), ag=(0xcfcfda, 0xffffff, 0x5a4a80), atg=(0xdc4098, 0xff80c0, 0x4a0c44),
           sen=(0xc9a468, 0xf0cf94, 0x5a2f94), senE=(0xd08a42, 0xffbc70, 0x5a2f94), mhc=(0xa878cc, 0xd8b0ff, 0x5a3590), T=(0x3fa6cf, 0x7be4ff, 0x2b34a8), nk=(0xb9dc4c, 0xf0ff9a, 0x5a6a1c), cart=(0xf0b840, 0xffe890, 0x8a5a1c), core=(0x5e2286, 0xa94fe0, 0x1c0836), dc=(0x9fd8f0, 0xe8fbff, 0x2f5fa0), qx=(0x2aa9dc, 0x9af4ff, 0x0c3a5a), il2=(0xf08a24, 0xffd08a, 0x7a3a08), il12=(0xc4e2ff, 0xffffff, 0x3a7ab8), tc17=(0xe0600e, 0xffa040, 0x6a2408))
NEVOA = None  # (cor, alcance): só na capa


def material(nome, alfa=(1, 1), asp=.34, sss=.5, grao=.12, esc=9., brilho=0., nucleos=()):
    """carne translúcida; alfa = opacidade de frente e na borda; nucleos = (centro, raio, cor) vistos através da membrana, como no shader do jogo"""
    m = bpy.data.materials.new(nome); m.use_nodes = True; t = m.node_tree; N, L = t.nodes.new, t.links.new; b = t.nodes['Principled BSDF']; sai = t.nodes['Material Output']; c = N('ShaderNodeAttribute'); c.attribute_name = 'cor'
    fim = c.outputs['Color']
    if nucleos:
        geo = N('ShaderNodeNewGeometry')
        for p, r, k in nucleos:
            v = N('ShaderNodeVectorMath'); v.operation = 'SUBTRACT'; v.inputs[0].default_value = [float(q) for q in p]; L(geo.outputs['Position'], v.inputs[1]); x = N('ShaderNodeVectorMath'); x.operation = 'CROSS_PRODUCT'; L(v.outputs[0], x.inputs[0]); L(geo.outputs['Incoming'], x.inputs[1]); d = N('ShaderNodeVectorMath'); d.operation = 'LENGTH'; L(x.outputs[0], d.inputs[0])
            w = N('ShaderNodeMapRange'); w.interpolation_type = 'SMOOTHSTEP'; w.inputs['From Min'].default_value = r*.62; w.inputs['From Max'].default_value = r*1.08; w.inputs['To Min'].default_value = .78; w.inputs['To Max'].default_value = 0; L(d.outputs['Value'], w.inputs['Value']); y = N('ShaderNodeMix'); y.data_type = 'RGBA'; L(w.outputs[0], y.inputs[0]); L(fim, y.inputs[6]); y.inputs[7].default_value = (*[float(q) for q in k], 1); fim = y.outputs[2]
    L(fim, b.inputs['Base Color']); b.inputs['Roughness'].default_value = asp; b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (1, .55, .5); b.inputs['Subsurface Scale'].default_value = .3; b.inputs['Coat Weight'].default_value = .35; b.inputs['Coat Roughness'].default_value = .18
    if brilho: L(c.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = brilho
    if grao:
        g = N('ShaderNodeTexCoord'); r = N('ShaderNodeTexVoronoi'); r.feature = 'SMOOTH_F1'; r.inputs['Scale'].default_value = esc; u = N('ShaderNodeBump'); u.inputs['Strength'].default_value = grao; u.inputs['Distance'].default_value = .06; u.invert = True; L(g.outputs['Object'], r.inputs['Vector']); L(r.outputs['Distance'], u.inputs['Height']); L(u.outputs['Normal'], b.inputs['Normal'])
    s = b.outputs[0]
    if alfa != (1, 1):
        w = N('ShaderNodeLayerWeight'); w.inputs['Blend'].default_value = .42; k = N('ShaderNodeMapRange'); k.inputs['To Min'].default_value, k.inputs['To Max'].default_value = alfa; x = N('ShaderNodeMixShader'); y = N('ShaderNodeBsdfTransparent'); L(w.outputs['Facing'], k.inputs['Value']); L(k.outputs[0], x.inputs[0]); L(y.outputs[0], x.inputs[1]); L(s, x.inputs[2]); s = x.outputs[0]
    if NEVOA:
        d = N('ShaderNodeCameraData'); q = N('ShaderNodeMath'); q.operation = 'MULTIPLY'; q.inputs[1].default_value = -1/NEVOA[1]; e = N('ShaderNodeMath'); e.operation = 'EXPONENT'; o = N('ShaderNodeMath'); o.operation = 'SUBTRACT'; o.inputs[0].default_value = 1; f = N('ShaderNodeEmission'); f.inputs[0].default_value = (*[float(v) for v in NEVOA[0]], 1); x = N('ShaderNodeMixShader')
        L(d.outputs['View Distance'], q.inputs[0]); L(q.outputs[0], e.inputs[0]); L(e.outputs[0], o.inputs[1]); L(o.outputs[0], x.inputs[0]); L(s, x.inputs[1]); L(f.outputs[0], x.inputs[2]); s = x.outputs[0]
    L(s, sai.inputs[0]); return m


def gira(rot):
    a, b, c = rot; return np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]]) @ np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]) @ np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])


def poe(P, F, C, mat, pos=(0, 0, 0), rot=(0, 0, 0), esc=1.):
    """malha do jogo com cor por vértice; rot em torno de x, y e z do jogo"""
    o = objeto('o', bl((P*np.asarray(esc)) @ gira(rot).T + np.array(pos)), F); at = o.data.attributes.new('cor', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.concatenate([np.broadcast_to(C, (len(P), 3)), np.ones((len(P), 1))], 1).astype(np.float32).ravel()); o.data.materials.append(mat); return o


def esfera(n=48):
    a, b = np.meshgrid(np.arange(2*n)/(2*n)*math.tau, (np.arange(n + 1)/n - .5)*math.pi); i, j = np.meshgrid(np.arange(2*n), np.arange(n)); k = lambda x, y: (y*2*n + x % (2*n)).ravel()
    return np.stack([np.cos(b)*np.cos(a), np.sin(b), np.cos(b)*np.sin(a)], -1).reshape(-1, 3).astype(np.float32), np.stack([k(i, j), k(i, j + 1), k(i + 1, j + 1), k(i + 1, j)], 1)


def pinta(d, pal, m1=None, m2=None):
    """mesma receita de cor do shader do jogo: relevo, sulcos e canais pintados"""
    A = d['A0']; c = lin(pal[0])*(.74 + .36*A[:, 2:3])*(.45 + .55*np.clip(A[:, :1]*1.2, 0, 1)); c = mix(c, lin(pal[1]), A[:, 1]*.3)
    if m2 is not None and A.shape[1] > 4: c = mix(c, lin(m2), A[:, 4]*.7)
    return mix(c, lin(m1), A[:, 3]*.85) if m1 is not None else c


def celula(nome, pal, pos=(0, 0, 0), rot=(0, 0, 0), esc=1., nucleos=((0, 0, 0, .5),), en=(1, 1, 1), m1=None, m2=None, alfa=(1, 1), grao=.14):
    d = np.load(f'{NPZ}/{nome}.npz'); p = PAL[pal] if isinstance(pal, str) else pal; vidro = alfa != (1, 1)
    dentro = [] if vidro else [(bl(np.array([x + i*r*max(0, en[0] - 1), y, z])*esc @ gira(rot).T + np.array(pos)), r*esc*(en[0] if en[0] < 1.5 else .8), lin(p[2])) for x, y, z, r in nucleos for i in ((0,) if en[0] < 1.5 else (-.8, 0, .8))]
    o = poe(d['P0'], d['F0'], pinta(d, p, m1, m2), material(nome, alfa, grao=grao, nucleos=dentro), pos, rot, esc)
    if not vidro: return o
    S, Q = esfera(24); mn = material('nuc', asp=.5, sss=.3, grao=.3, esc=5.)
    for x, y, z, r in nucleos:
        a, b, c = rot; v = S*r*np.array(en) + np.array([x, y, z]); poe(v, Q, lin(p[2])*1.5, mn, pos, rot, esc)
    return o


def cena(px, py, transparente, amostras):
    bpy.ops.wm.read_factory_settings(use_empty=True); gpu(); s = bpy.context.scene; s.render.resolution_x, s.render.resolution_y = px, py; s.cycles.samples = amostras; s.cycles.use_denoising = True; s.cycles.max_bounces = 8; s.cycles.transparent_max_bounces = 12; s.render.film_transparent = transparente
    s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Punchy' if transparente else 'AgX - Medium High Contrast'; w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.32, .24, .4, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .55; return s


def luz(p, tam, w, cor, alvo=(0, 0, 0)):
    l = bpy.data.lights.new('l', 'AREA'); l.size = tam; l.energy = w; l.color = cor; o = bpy.data.objects.new('l', l); a = Vector(bl(np.array(p, float))); o.location = a; o.rotation_euler = (a - Vector(bl(np.array(alvo, float)))).to_track_quat('Z', 'Y').to_euler(); bpy.context.scene.collection.objects.link(o)


def camera(p, alvo, lente, foco=None, f=2.8):
    c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); a = Vector(bl(np.array(p, float))); c.location = a; c.rotation_euler = (a - Vector(bl(np.array(alvo, float)))).to_track_quat('Z', 'Y').to_euler(); c.data.lens = lente; bpy.context.scene.collection.objects.link(c); bpy.context.scene.camera = c
    if foco: c.data.dof.use_dof = True; c.data.dof.focus_distance = foco; c.data.dof.aperture_fstop = f


def grava(arq, fmt='PNG'):
    s = bpy.context.scene; s.render.image_settings.file_format = fmt; s.render.image_settings.color_mode = 'RGBA' if s.render.film_transparent else 'RGB'; s.render.filepath = arq; t = time.time(); bpy.ops.render.render(write_still=True); print('ok', os.path.basename(arq), f'{time.time() - t:.1f} s', flush=True)


def cap(a, b, r, cor, mat):  # cápsula simples
    c = Campo(np.minimum(a, b) - r - .06, np.maximum(a, b) + r + .06, max(.012, r/14)); c.cone(a, b, r, r, 0); P, Q, _ = c.malha(1); poe(P, Q, lin(cor), mat)


def nucs(n, F):  # núcleos das senescentes, como em sincN()
    f = lambda i: (.3 if F else .26) if i else (.05 if n > 4 else .16)
    return [(math.cos(i*2.4)*f(i)*(n > 1), .3 if F else .12, math.sin(i*2.4)*f(i)*(n > 1), .145 if n > 1 else .22) for i in range(n)]


def celulaT(p0, bracos, rs, pal='T', nuc=0x2b34a8, braco=0x4fb4da):
    """o jogador: corpo, grânulos e tentáculos; bracos = (ângulo, alcance, altura da ponta)"""
    p0 = np.asarray(p0, float); d = np.load(f'{NPZ}/celT.npz'); S, Q = esfera(20); mT = material('T', asp=.28, sss=.5, grao=.28, esc=15., nucleos=[(bl(p0), .56, lin(nuc))]); mB = material('Tb', asp=.28, sss=.5, grao=.28, esc=15.); poe(d['P0'], d['F0'], pinta(d, PAL[pal]), mT, p0, (0, .6, 0)); mg = material('grao', asp=.3, sss=0, grao=0, brilho=4.)
    for v in fib(70, rs, .25): poe(S*(.018 + .022*rs.rand()), Q, lin(0xffc46a), mg, p0 + v*(.93 + .06*rs.rand()))
    for a, L, y in bracos:
        f = p0 + np.array([math.cos(a)*L, -1.2 + y, math.sin(a)*L]); v = f - p0; v /= np.linalg.norm(v); A0 = p0 + v*.55; m0 = (A0 + f)/2 + np.array([0, .95, 0]); u = np.linspace(0, 1, 60)[:, None]; E = (1 - u)**2*A0 + 2*u*(1 - u)*m0 + u*u*f; T = np.gradient(E, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); U = np.cross(T, (.01, 1, .02)); U /= np.linalg.norm(U, axis=1, keepdims=True); V = np.cross(U, T); u = u[:, 0]
        r = .3 + (.09 - .3)*u**.75 + .2*np.clip(1 - u/.36, 0, 1)**2 + .09*np.exp(-((u - .955)/.05)**2); r = r*np.sqrt(np.maximum(0, 1 - np.clip((u - .94)/.06, 0, 1)**2)); b = np.arange(28)/28*math.tau; P = (E[:, None] + (U[:, None]*np.cos(b)[None, :, None] + V[:, None]*np.sin(b)[None, :, None])*r[:, None, None]).reshape(-1, 3); i, j = np.meshgrid(np.arange(28), np.arange(59)); k = lambda x, y: (y*28 + x % 28).ravel(); poe(P, np.stack([k(i, j), k(i + 1, j), k(i + 1, j + 1), k(i, j + 1)], 1), lin(braco), mB)


C1 = dict(rot=(.25, .5, 0), esc=.98)
R = dict(T=(lambda: celulaT((0, .25, 0), [(a, 2., 0) for a in (.35, 1.45, 2.6, 3.9, 5.2)], np.random.RandomState(4)), 6.6, (0, -.1, 0), .9))
R['tc17'] = ((lambda: celulaT((0, .25, 0), [(a, 2., 0) for a in (.35, 1.45, 2.6, 3.9, 5.2)] + [(.9, 1.5, 3.), (3.3, 1.5, 3.1)], np.random.RandomState(4), 'tc17', 0x4a1a10, 0xe8701a)), 7.4, (0, .15, 0), .9)
def retrato(nome, dist=4.6, alvo=(0, 0, 0), alto=1.1):
    def deco(f): R[nome] = (f, dist, alvo, alto); return f
    return deco
for n, g, k in (('base', 'c0', 'base'), ('pdl1', 'c1', 'pdl1'), ('mdr', 'c1', 'mdr'), ('hif', 'c1', 'hif'), ('ag', 'c1', 'ag'), ('atg', 'c2', 'atg')):
    R[n] = ((lambda g=g, k=k: celula(g, k, **C1, nucleos=[(.05, .02, 0, .5)])), 5.4 if g == 'c2' else 4.6, (0, 0, 0), 1.1)
retrato('mhc')(lambda: celula('c1', 'mhc', **C1, nucleos=[(.05, .02, 0, .46)], alfa=(.12, .75)))
retrato('core', 5.4)(lambda: celula('core', 'core', rot=(.3, .4, 0), nucleos=[], m1=0xc8283c, m2=0x1c0836))
retrato('emt', 5.6, (0, -.05, 0), 1.3)(lambda: celula('e0', 'base', rot=(0, -.45, .12), nucleos=[(0, 0, 0, .4)], en=(1.7, .66, .66)))
retrato('senE', 6.4, (0, -.1, 0), 3.2)(lambda: celula('senE', 'senE', rot=(0, .3, 0), nucleos=nucs(1, False), en=(1.1, .72, 1.1)))
retrato('sen', 6.4, (0, -.1, 0), 3.2)(lambda: celula('senE', 'sen', rot=(0, .9, 0), nucleos=nucs(1, False), en=(1.1, .72, 1.1)))
retrato('senF', 5.6, (0, 0, 0), 3.4)(lambda: celula('senF', 'sen', nucleos=nucs(1, True), en=(1.3, .55, 1.3), grao=.05))
retrato('pg', 5.6, (0, 0, 0), 3.4)(lambda: celula('senF', 'sen', rot=(0, 1.2, 0), nucleos=nucs(5, True), en=(1.15, .62, 1.15), grao=.05))
retrato('nk', 4.9)(lambda: celula('nk', 'nk', rot=(.2, .4, 0), nucleos=[(.1, 0, 0, .52)], m1=0x6c8f14))
retrato('cart', 4.9)(lambda: celula('cart', 'cart', rot=(.2, .4, 0), nucleos=[(0, 0, 0, .54)], m1=0xff6a2c))
retrato('dc', 6.2, (0, 0, 0), 1.6)(lambda: celula('dc', 'dc', rot=(.15, .5, 0), nucleos=[(.05, .02, 0, .42)], en=(1.1, .85, 1)))
retrato('qx', 4.4)(lambda: celula('quimio', 'qx', rot=(.1, .5, .2), nucleos=[], m1=0xc4faff, grao=.06))
retrato('il12', 4.4)(lambda: celula('il2', 'il12', rot=(.1, .5, .2), nucleos=[], m1=0x4aa8ff, grao=.06))
retrato('il2', 4.4)(lambda: celula('il2', 'il2', rot=(.1, .5, .2), nucleos=[], m1=0xffb84a, grao=.06))


@retrato('chemo', 5.2)
def quimio5fu():  # 5-fluorouracila em bola e bastão: anel C2 N1 C6 C5 C4 N3, oxigênios em C2 e C4, flúor em C5
    m = material('atomo', asp=.22, sss=.1, grao=0); S, Q = esfera(32); an = [np.array([math.cos(a), math.sin(a), 0])*.78 for a in np.radians([90, 30, -30, -90, -150, 150])]; el = [('C', 0), ('N', 1), ('C', 2), ('C', 3), ('C', 4), ('N', 5)]; cor = dict(C=0x39424f, N=0x3e6cff, O=0xff4030, F=0x7dff9a, H=0xe8ecf4)
    for (e, i), p in zip(el, an): poe(S*.27, Q, lin(cor[e]), m, p)
    fora = [('O', 0), ('H', 1), ('H', 2), ('F', 3), ('O', 4), ('H', 5)]
    for i in range(6): cap(an[i], an[(i + 1) % 6], .085, 0x9aa4b4, m)
    for e, i in fora: q = an[i]*(1.98 if e != 'H' else 1.72); cap(an[i], q, .075, 0x9aa4b4, m); poe(S*(.27 if e != 'H' else .17), Q, lin(cor[e]), m, q)

@retrato('radio', 5.2, (0, 0, 0), 1.6)
def feixe():  # feixe de radiação atingindo um alvo
    m = material('luz', asp=.4, sss=0, grao=0, brilho=5.); S, Q = esfera(32); c = Campo((-1.4, -1.2, -1.4), (1.4, -.6, 1.4), .02); X, Y, Z = np.meshgrid(*c.ax, indexing='ij', sparse=True)
    for r, e in ((1.12, .075), (.62, .055)): c.une((slice(None),)*3, (np.sqrt((np.sqrt(X*X + Z*Z) - r)**2 + (Y + .9)**2) - e).astype(np.float32), 0)
    P, F, _ = c.malha(1, True); poe(P, F, lin(0xffb52e), m); cap(np.array([0, -.9, 0]), np.array([.25, 1.5, 0]), .16, 0xffe9a0, material('luz2', asp=.4, sss=0, grao=0, brilho=9.)); v = material('halo', (.04, .4), asp=.5, sss=0, grao=0, brilho=2.5); cap(np.array([0, -.9, 0]), np.array([.25, 1.5, 0]), .4, 0xffc040, v)
    for a in (0, 2.1, 4.2): poe(S*.12, Q, lin(0xffd060), m, (math.cos(a)*1.12, -.9, math.sin(a)*1.12))

@retrato('pd1', 5., (0, .05, 0))
def anticorpo():  # imunoglobulina em Y, como superfície molecular
    rs = np.random.RandomState(6); c = Campo((-1.6, -1.6, -.6), (1.6, 1.5, .6), .018)
    for a, b, r in (((-.16, -.05, 0), (-.16, -1.2, 0), .22), ((.16, -.05, 0), (.16, -1.2, 0), .22), ((-.22, .1, 0), (-1.05, 1.0, .05), .25), ((.22, .1, 0), (1.05, 1.0, -.05), .25)):
        a, b = np.array(a), np.array(b); w = np.cross(b - a, (0, 0, 1)); w = w/np.linalg.norm(w)*.15*(abs(b[0] - a[0]) > .1)
        for t in np.linspace(0, 1, 7):
            for s in ((-1, 1) if w.any() else (0,)): c.esfera(a + (b - a)*t + w*s + rs.normal(size=3)*.035, r*(.78 + .3*rs.rand()), .09, m=float(t > .72 and abs(b[0] - a[0]) > .1))
    P, F, m = c.malha(2); poe(P, F, mix(np.broadcast_to(lin(0x22b98a), (len(P), 3)), lin(0xb8ffdc), m), material('ig', asp=.3, sss=.4, grao=.1, esc=12.), rot=(0, .35, .06))

@retrato('seno', 4.6)
def comprimido():  # cápsula de senolítico
    c = Campo((-.75, -1.5, -.75), (.75, 1.5, .75), .02); c.cone((0, -.7, 0), (0, .7, 0), .56, .56, 0); P, F, _ = c.malha(1); cor = mix(np.broadcast_to(lin(0xff8a2a), (len(P), 3)), lin(0xfff1dc), np.clip((P[:, 1] + .02)/.03, 0, 1)); k = np.exp(-(P[:, 1]/.05)**2)[:, None]; poe(P*(1 + .03*k*np.array([1, 0, 1])), F, cor, material('caps', asp=.16, sss=.25, grao=0), rot=(.2, 0, .75))


def capa(larg=1920):
    """arte da tela de carregamento: a célula T diante do tumor, dentro do cólon"""
    global NEVOA
    s = cena(larg, larg*9//16, False, 44 if larg > 1000 else 20); NEVOA = (lin(0xa85478)*1.15, 46.); rs = np.random.RandomState(9); w = s.world.node_tree.nodes['Background'].inputs; w[0].default_value = (*[float(v) for v in lin(0xa85478)], 1); w[1].default_value = .7
    d = np.load(f'{NPZ}/chao_colon.npz'); n = 512; H = d['altura'].astype(np.float32); q = H.shape[0]//n; h = H.reshape(n, q, n, q).mean((1, 3)); A = d['cor'].astype(np.float32).reshape(n, q, n, q, 3).mean((1, 3))/255; A = np.where(A <= .04045, A/12.92, ((A + .055)/1.055)**2.4); m = material('chao', asp=.38, sss=.35, grao=0)
    ii = np.arange(n + 1); X, Z = np.meshgrid(ii/n*32 - 16, ii/n*32 - 16, indexing='xy'); hh = h[np.ix_(ii % n, ii % n)]; P = np.stack([X, hh, Z], -1).reshape(-1, 3); C = A[np.ix_(ii % n, ii % n)].reshape(-1, 3); a = (ii[:-1, None]*(n + 1) + ii[None, :-1]).ravel(); F = np.stack([a, a + n + 1, a + n + 2, a + 1], 1)
    sobe = lambda x, z: 9*max(0, (math.hypot(x, z + 6) - 34)/30)**1.6
    for i in range(-2, 3):
        for j in range(-3, 2): p = P + np.array([i*32, 0, j*32]); r = np.hypot(p[:, 0], p[:, 2] + 6); p[:, 1] += 9*np.maximum(0, (r - 34)/30)**1.6; poe(p, F, C, m)
    mt = material('relevo', asp=.4, sss=.4, grao=.05)
    for x, z, k, e in ((-9, -8, 'cripta1', 1.), (8.5, -4.5, 'cripta2', .9), (13, -20, 'cripta1', 1.2), (-17, -22, 'cripta2', 1.3), (2, -31, 'cripta1', 1.4), (-6.5, 4.2, 'cripta2', .8)): v = np.load(f'{NPZ}/{k}.npz'); B = v['A0']; c = lin(0xd8878e)*(.6 + .4*B[:, :1])*(.86 + .22*B[:, 2:3]); c = mix(c, lin(0x7e3e68), B[:, 3]*.5); c = mix(c, lin(0xf6e4de), B[:, 4]*.8); poe(v['P0'], v['F0'], c, mt, (x, sobe(x, z) - .05, z), (0, rs.rand()*6, 0), e)
    mf = material('fibra', asp=.45, sss=.3, grao=0)
    for x, z, t1, t2, k in ((-7.6, -3.5, .16, -.1, 1), (10.5, -9, -.12, .16, 2), (-14, -15, .1, .1, 2), (4, -24, .05, -.14, 1), (17, -26, -.1, -.1, 1), (-3.4, -19, -.12, .06, 2)): v = np.load(f'{NPZ}/fibra{k}.npz'); B = v['A0']; poe(v['P0'], v['F0'], mix(lin(0x8a5a54)*np.ones((len(B), 3)), lin(0xdcc4b6), B[:, 0]*1.1), mf, (x, 5.6, z), (t1, rs.rand()*6, t2), (.8, 1.05, .8))
    # vaso com hemácias
    t = np.linspace(0, 1, 160)[:, None]; E = (1 - t)**2*np.array([-30, 6., -20.]) + 2*t*(1 - t)*np.array([0, 13.5, -14.]) + t*t*np.array([34, 6.5, -26.]); T = np.gradient(E, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); U = np.cross(T, (0, 1, 0)); U /= np.linalg.norm(U, axis=1, keepdims=True); V = np.cross(U, T); a = np.arange(40)/40*math.tau
    r = 1.55 + .12*np.sin(t[:, 0]*31)[:, None] + .07*np.sin(3*a + t[:, 0:1]*50); P = (E[:, None] + U[:, None]*(np.cos(a)[None, :, None]*r[..., None]) + V[:, None]*(np.sin(a)[None, :, None]*r[..., None])).reshape(-1, 3); i, j = np.meshgrid(np.arange(40), np.arange(159)); k = lambda x, y: (y*40 + x % 40).ravel(); poe(P, np.stack([k(i, j), k(i + 1, j), k(i + 1, j + 1), k(i, j + 1)], 1), lin(0xa01428), material('vaso', (.3, .85), asp=.22, sss=.2, grao=.08, esc=1.5))
    S, Q = esfera(20); mh = material('hem', asp=.3, sss=.3, grao=0); G = S*np.array([.5, 1, .5]); rr = np.hypot(G[:, 0], G[:, 2])/.5; G[:, 1] = np.sign(S[:, 1])*.35*np.sqrt(np.maximum(0, 1 - rr**2))*(.35 + 1.5*rr**2 - .9*rr**4)*.6
    for _ in range(46): u = rs.rand(); e = E[int(u*159)] + rs.normal(size=3)*.42; poe(G, Q, lin(0xc4182a), mh, e, rs.rand(3)*6, 1.1)
    # tumor, clones e aliados
    celula('core', 'core', (5.6, 2.4, -12.5), (.2, .7, 0), 3.6, [], m1=0xc8283c, m2=0x1c0836, grao=.08); k = [(.05, .02, 0, .5)]
    for g, c, p, e in (('c0', 'base', (-.2, .8, -7.8), 1), ('c1', 'pdl1', (9.6, .8, -7.2), 1.05), ('c0', 'base', (1.4, .8, -11.5), 1), ('c2', 'atg', (12.4, .8, -13), 1), ('c1', 'mdr', (-4.4, .8, -13.5), 1), ('c3', 'pdl1', (3.6, .8, -17.5), 1), ('c0', 'base', (-8.5, .8, -17.5), 1)): celula(g, c, p, (rs.rand(), rs.rand()*6, 0), e, k)
    celula('e0', 'base', (3.9, .56, -4.6), (0, .5, 0), 1, [(0, 0, 0, .4)], (1.7, .66, .66)); celula('senF', 'sen', (-11.5, .3, -9.5), (0, 1, 0), 1.4, nucs(4, True), (1.15, .62, 1.15), grao=.05)
    p0 = np.array([-2.7, 1.25, 1.1]); celulaT(p0, ((.5, 2.3, 0), (1.75, 2.2, 0), (2.9, 2.3, 0), (4.1, 2.2, 0), (5.55, 4.1, 2.9)), rs)  # o último avança na direção do tumor
    luz((22, 34, 14), 12, 26000, (1, .88, .76), (0, 0, -8)); luz((-24, 12, -30), 16, 5500, (.78, .5, 1), (0, 1, -6)); luz((-7, 5, 9), 5, 260, (.6, .9, 1), p0)
    c0 = np.array([0, 2.9, 9.8]); camera(c0, (-.9, 2.15, 0), 30, float(np.linalg.norm(c0 - p0)), 1.2); grava(f'{NPZ}/capa.png')


def corpo():
    """corpo translúcido do mapa: 280 x 440 unidades do desenho, 40 por unidade daqui, com o centro em (140, 220)"""
    s = cena(560, 880, True, 48); c = Campo((-2.5, -5.45, -.95), (2.5, 5.35, .95), .025)
    c.esfera((0, 4.42, 0), .68, .1, (.74, 1, .82)); c.cone((0, 3.95, 0), (0, 3.3, 0), .27, .3, .3); c.cone((-1.02, 2.98, 0), (1.02, 2.98, 0), .34, .34, .45); c.esfera((0, 2.35, 0), 1.2, .5, (.86, 1, .5)); c.esfera((0, .95, 0), 1., .6, (.8, 1.1, .5)); c.esfera((0, -.15, 0), .8, .5, (1.14, .95, .68))
    for x in (-1, 1):
        c.cadeia([(x*1.18, 2.92, 0), (x*1.55, 1.25, 0), (x*1.78, -.25, .12)], [.33, .23, .15], .12); c.esfera((x*1.86, -.68, .16), .36, .14, (.42, 1, .34)); c.cadeia([(x*.48, -.4, 0), (x*.55, -2.7, 0), (x*.52, -4.75, -.05)], [.52, .31, .17], .2); c.cone((x*.52, -4.95, -.05), (x*.6, -5.08, .4), .17, .13, .16)
    P, F, _ = c.malha(3); poe(P, F, lin(0xffc2ae), material('vidro', (.05, .7), asp=.3, sss=0, grao=0, brilho=.35))
    def orgao(cor, f, grao=.1, esc=5.): o = Campo((-1.2, -1.6, -.7), (1.2, 3.7, .75), .02); f(o); P, F, _ = o.malha(2, True); poe(P, F, lin(cor), material('org', asp=.35, sss=.45, grao=grao, esc=esc))
    def pulmoes(o):
        for x in (-1, 1): o.esfera((x*.52, 2.35, 0), .86, .1, (.46, 1, .5)); o.esfera((x*.62, 1.95, 0), .5, .2, (.7, 1, .8))
        o.cadeia([(0, 3.4, 0), (0, 2.85, 0), (-.3, 2.6, 0)], [.09, .09, .07], .08); o.cone((0, 2.85, 0), (.3, 2.6, 0), .09, .07, .08)
    def figado(o): o.esfera((-.42, 1.3, .22), .62, .1, (1.05, .62, .6)); o.esfera((.12, 1.42, .28), .42, .3, (1.15, .55, .6))
    def colo(o):
        E = np.array([(-.5, -.62), (-.66, -.35), (-.68, .1), (-.64, .55), (-.4, .72), (0, .6), (.36, .68), (.64, .86), (.7, .45), (.7, -.05), (.62, -.45), (.35, -.62), (.1, -.5), (0, -.8), (0, -1.1)]); u = np.linspace(0, len(E) - 1, 90); L = np.stack([np.interp(u, np.arange(len(E)), E[:, k]) for k in (0, 1)], 1); L = np.stack([np.convolve(np.pad(L[:, k], 4, mode='edge'), np.ones(9)/9, 'valid') for k in (0, 1)], 1)
        for i in range(0, 90, 2): o.esfera((L[i, 0], L[i, 1], .3), .15*(1.12 if i//2 % 2 else .86), .05)
    orgao(0xf0a0ae, pulmoes, .2, 7.); orgao(0xa63c30, figado); orgao(0xe8907c, colo, 0)
    luz((3, 5, 8), 5, 900, (1, .93, .88)); luz((-6, 2, -4), 4, 900, (1, .6, .5)); luz((6, -2, -4), 4, 700, (.55, .85, 1)); camera((0, 0, 12), (0, 0, 0), 50); k = bpy.context.scene.camera.data; k.type = 'ORTHO'; k.ortho_scale = 11; grava(f'{NPZ}/corpo.png')


if QUAIS[:1] == ['capa']: capa(*map(int, QUAIS[1:]))
elif QUAIS == ['corpo']: corpo()
else:
    for n in (QUAIS or list(R)):
        f, dist, alvo, alto = R[n]; cena(320, 320, True, 48); f(); luz((3, 5, 4), 3, 520, (1, .93, .86)); luz((-4, 1.5, -4), 3, 620, (.75, .6, 1)); luz((4, -1, -3), 2, 260, (.55, .85, 1)); p = np.array([.6, alto, 1.]); p = p/np.linalg.norm(p)*dist*1.9; camera(p + alvo, alvo, 85); grava(f'{NPZ}/retrato_{n}.png')
