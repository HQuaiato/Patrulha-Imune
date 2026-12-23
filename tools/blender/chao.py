# Chão de cada órgão: ladrilho sem emenda de 32 x 32 unidades. Altura e cor em numpy, luz difusa (oclusão + espalhamento na carne) no Cycles.
# Uso: blender -b --factory-startup --python chao.py -- PASTA_SAIDA orgao [pixels]
import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
from base import _perm, _grad, gpu, objeto
SAIDA, ORG, *r = sys.argv[sys.argv.index('--') + 1:]; N = int(r[0]) if r else 2048; L = 32.; os.makedirs(SAIDA, exist_ok=True)
t = np.arange(N, dtype=np.float32)/N*L; X, Z = np.meshgrid(t, t, indexing='xy')  # linha = z, coluna = x


def pn(f, s=0, x=None, z=None):
    """ruído periódico no ladrilho; f = ondas por ladrilho (inteiro)"""
    x = (X if x is None else x)*f/L; z = (Z if z is None else z)*f/L; i = np.floor(x).astype(np.int32); j = np.floor(z).astype(np.int32); u = x - i; v = z - j; a = u*u*u*(u*(u*6 - 15) + 10); b = v*v*v*(v*(v*6 - 15) + 10); T = 0
    for di in (0, 1):
        for dj in (0, 1): g = _grad[_perm[_perm[(i + di) % f + s*7 & 255] + ((j + dj) % f + s*13 & 255)]]; n = np.hypot(g[..., 0], g[..., 1]) + 1e-6; T = T + (a if di else 1 - a)*(b if dj else 1 - b)*(g[..., 0]*(u - di) + g[..., 1]*(v - dj))/n
    return (T*1.5).astype(np.float32)
def fb(f, o=4, s=0): return sum(pn(f*2**k, s + k)*.5**k for k in range(o))/1.8
sm = lambda a, b, x: (lambda t: t*t*(3 - 2*t))(np.clip((x - a)/(b - a), 0, 1))
def cor(h): h = h.lstrip('#'); return np.array([int(h[i:i+2], 16)/255 for i in (0, 2, 4)], np.float32)
def mix(a, b, w): return a + (b - a)*np.clip(w, 0, 1)[..., None]
w_ = lambda d: (d + L/2) % L - L/2


def voronoi(S, alc, onda=.35, f=9):
    """distância à fronteira, índice e posição relativa ao centro de cada célula, periódicos"""
    x = X + onda*pn(f, 1) + onda*.4*pn(f*3, 2); z = Z + onda*pn(f, 3) + onda*.4*pn(f*3, 4); D1 = np.full((N, N), 1e9, np.float32); D2 = D1.copy(); I1 = np.zeros((N, N), np.int32); I2 = I1.copy(); w = int(alc*N/L)
    for k, (a, b) in enumerate(S):
        ix = np.arange(int(a*N/L) - w, int(a*N/L) + w + 1) % N; iz = np.arange(int(b*N/L) - w, int(b*N/L) + w + 1) % N; q = np.ix_(iz, ix); d = w_(x[q] - a)**2 + w_(z[q] - b)**2; A, B, i, j = D1[q], D2[q], I1[q], I2[q]
        c1 = d < A; c2 = ~c1 & (d < B); D2[q] = np.where(c1, A, np.where(c2, d, B)); I2[q] = np.where(c1, i, np.where(c2, k, j)); D1[q] = np.where(c1, d, A); I1[q] = np.where(c1, k, i)
    v = np.hypot(w_(S[I1, 0] - S[I2, 0]), w_(S[I1, 1] - S[I2, 1])); return (D2 - D1)/(2*v), I1, I2, w_(x - S[I1, 0]), w_(z - S[I1, 1])


def espalha(rs, dmin, fixos=(), n=20000, livre=None):
    P = [np.array(p, float) for p in fixos]
    for _ in range(n):
        p = rs.rand(2)*L
        if livre is not None and not livre(p): continue
        if not P or (np.hypot(*w_(np.array(P) - p).T) > dmin).all(): P.append(p)
    return np.array(P)


def borra(a, s):
    """desfoque gaussiano periódico (FFT), s em unidades: tira quinas do Voronoi"""
    k = np.fft.rfftfreq(N, L/N)*math.tau; q = np.fft.fftfreq(N, L/N)*math.tau; return np.fft.irfft2(np.fft.rfft2(a)*np.exp(-(q[:, None]**2 + k[None]**2)*s*s/2), (N, N)).astype(np.float32)


def capilares(f, larg, s): return np.exp(-(np.abs(pn(f, s) + .35*pn(f*2, s + 1))/larg)**2)  # rede fina sob a superfície

rs = np.random.RandomState({'colon':5, 'figado':6, 'pulmao':7, 'peritonio':8}[ORG]); gr = fb(24, 4, 20)
if ORG == 'colon':
    C = espalha(rs, 9.2, n=4000); S = list(C)
    for c in C:
        for r, n in ((1.25, 9), (2.35, 14), (3.5, 19)): f = rs.rand()*6; S += [(c + r*(1 + .06*(rs.rand() - .5))*np.array([math.cos(f + i/n*math.tau), math.sin(f + i/n*math.tau)])) % L for i in range(n)]
    nc = len(C); S = espalha(rs, 1.5, S, 9000, lambda p: np.hypot(*w_(C - p).T).min() > 4.2); e, i, j, dx, dz = voronoi(S, 4.); rho = np.sqrt(np.min([w_(X - c[0])**2 + w_(Z - c[1])**2 for c in C], 0)); a = np.hypot(dx, dz)
    k = rs.rand(len(S)); gob = (k < .2) & (np.arange(len(S)) >= nc); tint = rs.rand(len(S))[i]; lum = i < nc; g = gob[i]*(1 - sm(.3, .52, a)); anel = np.exp(-((rho - 2.1)/1.2)**2)
    dome = 1 - np.exp(-np.maximum(e, 0)/.22); H = .17*borra(dome, .13) + .26*anel - 1.5*sm(1.35, .15, rho) + .07*g + .02*gr + .05*pn(5, 9); H = np.where(lum, H - .1, H)
    cap = capilares(6, .055, 30)*(1 - sm(2.6, 1.4, rho)); nuc = (1 - sm(.22, .46, np.hypot(dx - .1, dz)))*~gob[i]*~lum
    A = mix(cor('#b8606c') + 0*X[..., None], cor('#dd9a9c'), .25 + .6*dome + .25*(tint - .5)); A = mix(A, cor('#b23a48'), cap*.42); A = mix(A, cor('#8e4a72'), nuc*.34); A = mix(A, cor('#f1dcd6'), g*.62); A = mix(A, cor('#5e1c30'), sm(1.5, .3, rho)*.85); A = A*(1 + .07*gr[..., None])
    esc, raio = .5, (1., .28, .2)
elif ORG == 'figado':
    S = espalha(rs, 2.15, n=9000); e, i, j, dx, dz = voronoi(S, 6., .4, 8); ang = [.16*L/math.tau*0]; n = len(S)
    banda = lambda p: np.floor((p[:, 0] + 2.6*np.sin(p[:, 1]/L*math.tau) + 1.4*np.sin(2*p[:, 1]/L*math.tau + 1))/L*6.).astype(int) % 6  # cordões de hepatócitos
    b = banda(S); sinus = b[i] != b[j]; se = np.where(sinus, e, 9.); w = 6
    dome = 1 - np.exp(-np.maximum(e, 0)/.3); canal = sm(.3, .72, borra(np.where(sinus, sm(.46, .3, e), 0), .17)); H = .2*borra(dome, .13) - .55*canal + .025*gr + .05*pn(5, 9)
    bi = rs.rand(n) < .33; th = rs.rand(n)*math.tau; ux, uz = np.cos(th)[i], np.sin(th)[i]; d1 = np.hypot(dx - ux*.42, dz - uz*.42); d2 = np.hypot(dx + ux*.42, dz + uz*.42); d0 = np.hypot(dx - ux*.12, dz - uz*.12); q = np.where(bi[i], np.minimum(d1, d2), d0*.86); nuc = 1 - sm(.3, .4, q)
    nlo = 1 - sm(.06, .11, np.hypot(q*0 + np.where(bi[i], np.where(d1 < d2, dx - ux*.42, dx + ux*.42), dx - ux*.12) - .08, np.where(bi[i], np.where(d1 < d2, dz - uz*.42, dz + uz*.42), dz - uz*.12) + .06)); H = H + .05*borra(nuc, .06)
    glic = sm(.0, .5, fb(16, 4, 40)); hem = sm(.36, .6, pn(44, 50))*canal; tint = rs.rand(n)[i]
    A = mix(cor('#8a3f38') + 0*X[..., None], cor('#bd705c'), .2 + .65*dome + .3*(tint - .5)); A = mix(A, cor('#d59a7c'), glic*.3*dome); A = mix(A, cor('#6d3b63'), nuc*.6); A = mix(A, cor('#43214f'), nlo*.55); A = mix(A, cor('#70101c'), canal*.9); A = mix(A, cor('#b8202c'), hem*.8); A = mix(A, cor('#6f6a34'), (1 - canal)*sm(.1, .02, e)*.3); A = A*(1 + .1*gr[..., None])
    esc, raio = .45, (1., .22, .15)
elif ORG == 'pulmao':
    S = espalha(rs, 4.3, n=6000); e, i, j, dx, dz = voronoi(S, 9., .55, 6); a = np.hypot(dx, dz); par = np.clip(borra(np.exp(-np.maximum(e - .1, 0)/.3), .14)*1.12, 0, 1); H = .1 - 1.05*(1 - borra(par, .12))**1.3 + .015*gr
    cap = capilares(11, .11, 30)*(.35 + .65*par); V = espalha(rs, 1.9, n=4000); qx = np.full((N, N), 9., np.float32)
    for v in V: ix = np.arange(int(v[0]*N/L) - 45, int(v[0]*N/L) + 46) % N; iz = np.arange(int(v[1]*N/L) - 45, int(v[1]*N/L) + 46) % N; g = np.ix_(iz, ix); qx[g] = np.minimum(qx[g], np.hypot(w_(X[g] - v[0]), w_(Z[g] - v[1])))
    nuc = (1 - sm(.2, .4, qx))*sm(.25, .7, par); H = H + .09*nuc + .035*cap
    A = mix(cor('#a87682') + 0*X[..., None], cor('#f0cfcb'), .1 + .9*par**.8); A = mix(A, cor('#c9515a'), cap*.45); A = mix(A, cor('#8a6aa4'), nuc*.5); A = A*(1 + .05*gr[..., None])
    esc, raio = .7, (1., .4, .34)
else:
    S = espalha(rs, 1.95, n=9000); e, i, j, dx, dz = voronoi(S, 5., .3, 9); n = len(S); th = rs.rand(n)*math.tau; ux, uz = np.cos(th)[i], np.sin(th)[i]; oval = np.hypot((dx*ux + dz*uz)/1.55, -dx*uz + dz*ux); nuc = 1 - sm(.2, .33, oval)
    dome = 1 - np.exp(-np.maximum(e, 0)/.16); gord = sm(-.15, .45, pn(6, 60) + .5*pn(13, 61)); cap = capilares(5, .045, 30); H = .06*borra(dome, .11) + .05*borra(nuc, .06) + .16*pn(6, 60) + .02*gr + .05*cap; tint = rs.rand(n)[i]
    A = mix(cor('#d79a84') + 0*X[..., None], cor('#ecc08c'), gord); A = A*(.86 + .14*dome[..., None] + .06*(tint[..., None] - .5)); A = mix(A, cor('#b84a44'), cap*.5); A = mix(A, cor('#a5718a'), nuc*.36); A = A*(1 + .05*gr[..., None])
    esc, raio = .7, (1., .45, .22)
A = np.clip(A, 0, 1).astype(np.float32); H = H.astype(np.float32); print(ORG, 'celulas', len(S), 'altura', H.min(), H.max(), flush=True)

# ---- luz difusa no Cycles: ladrilho deslocado 3x3 sob céu branco, câmera de cima ----
M = 1024; q = N//M; h = H.reshape(M, q, M, q).mean((1, 3)); al = A.reshape(M, q, M, q, 3).mean((1, 3)); bpy.ops.wm.read_factory_settings(use_empty=True); print('Cycles', gpu(), flush=True); sc = bpy.context.scene
m = 640; ii = np.arange(m + 1); hh = h[np.ix_((ii*M//m) % M, (ii*M//m) % M)]; px, py = np.meshgrid(ii/m*L, ii/m*L, indexing='xy'); P = np.stack([px, py, hh], -1).reshape(-1, 3); a = (ii[:-1, None]*(m + 1) + ii[None, :-1]).ravel(); o = objeto('chao', P, np.stack([a, a + 1, a + m + 2, a + m + 1], 1))
uv = o.data.uv_layers.new(name='uv'); vi = np.empty(len(o.data.loops), np.int32); o.data.loops.foreach_get('vertex_index', vi); uv.data.foreach_set('uv', (P[vi, :2]/L).astype(np.float32).ravel())
im = bpy.data.images.new('cor', M, M, float_buffer=True); lin = np.where(al <= .04045, al/12.92, ((al + .055)/1.055)**2.4); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(np.concatenate([lin, np.ones((M, M, 1))], -1).astype(np.float32).ravel())
mt = bpy.data.materials.new('carne'); mt.use_nodes = True; nt = mt.node_tree; b = nt.nodes['Principled BSDF']; tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = im; tx.extension = 'REPEAT'; nt.links.new(tx.outputs[0], b.inputs['Base Color'])
b.inputs['Subsurface Weight'].default_value = .55; b.inputs['Subsurface Radius'].default_value = raio; b.inputs['Subsurface Scale'].default_value = esc; b.inputs['Specular IOR Level'].default_value = 0; b.inputs['Roughness'].default_value = 1; o.data.materials.append(mt)
for x in (-1, 0, 1):
    for y in (-1, 0, 1):
        if x or y: k = bpy.data.objects.new('v', o.data); k.location = (x*L, y*L, 0); sc.collection.objects.link(k)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.type = 'ORTHO'; cam.data.ortho_scale = L; cam.location = (L/2, L/2, 20); sc.collection.objects.link(cam); sc.camera = cam
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1)
sc.render.resolution_x = sc.render.resolution_y = M; sc.cycles.samples = 24; sc.cycles.max_bounces = 4; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'Raw'; sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'; f = f'{SAIDA}/{ORG}_luz.exr'; sc.render.filepath = f
t0 = time.time(); bpy.ops.render.render(write_still=True); print('render', round(time.time() - t0, 1), 's', flush=True)
r = bpy.data.images.load(f); v = np.empty(M*M*4, np.float32); r.pixels.foreach_get(v); v = v.reshape(M, M, 4)[..., :3]; luz = np.clip(v/np.maximum(lin, .02), 0, 1.6)
np.savez_compressed(f'{SAIDA}/chao_{ORG}.npz', cor=(A*255 + .5).astype(np.uint8), altura=H.astype(np.float16), luz=luz.astype(np.float16)); print('ok', ORG, 'luz media', luz.mean((0, 1)).round(2), flush=True)
