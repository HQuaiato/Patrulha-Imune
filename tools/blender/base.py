# Ferramentas comuns: campo de distância (SDF) em numpy -> malha pelo OpenVDB do Blender -> oclusão e espessura assadas no Cycles
import math, time
import numpy as np
import bpy, openvdb as vdb
from mathutils.kdtree import KDTree

_r = np.random.RandomState(7)
_perm = np.tile(_r.permutation(256), 3)
_grad = _r.normal(size=(256, 3)).astype(np.float32); _grad /= np.linalg.norm(_grad, axis=1, keepdims=True)


def ruido(p, s=0):
    """ruído de gradiente 3D, aproximadamente em [-1, 1]"""
    p = np.asarray(p, np.float32) + s*17.137
    i = np.floor(p).astype(np.int32); f = p - i; i &= 255
    u = f*f*f*(f*(f*6 - 15) + 10); tot = 0
    for dx in (0, 1):
        hx = _perm[(i[..., 0] + dx) & 255]; wx = u[..., 0] if dx else 1 - u[..., 0]
        for dy in (0, 1):
            hy = _perm[hx + ((i[..., 1] + dy) & 255)]; wy = u[..., 1] if dy else 1 - u[..., 1]
            for dz in (0, 1):
                g = _grad[_perm[hy + ((i[..., 2] + dz) & 255)]]; wz = u[..., 2] if dz else 1 - u[..., 2]
                tot = tot + wx*wy*wz*(g[..., 0]*(f[..., 0]-dx) + g[..., 1]*(f[..., 1]-dy) + g[..., 2]*(f[..., 2]-dz))
    return tot*1.6


def fbm(p, o=4, s=0, g=.5):
    t = 0; a = 1; n = 0; p = np.asarray(p, np.float32)
    for k in range(o):
        t = t + a*ruido(p*2**k, s + k*3); n += a; a *= g
    return t/n


def fib(n, rs=None, jit=0):
    """n direções bem espalhadas na esfera"""
    i = np.arange(n) + .5; ph = np.arccos(1 - 2*i/n); th = math.pi*(1 + 5**.5)*i
    d = np.stack([np.cos(th)*np.sin(ph), np.cos(ph), np.sin(th)*np.sin(ph)], 1)
    if rs is not None and jit: d = d + rs.normal(size=d.shape)*jit
    return d/np.linalg.norm(d, axis=1, keepdims=True)


def uni(v): v = np.asarray(v, float); return v/max(1e-9, np.linalg.norm(v))


class Campo:
    """grade de distâncias; cada forma é fundida com união suave, como membrana"""
    def __init__(s, lo, hi, vox):
        if np.isscalar(lo): lo, hi = [-lo]*3, [lo]*3 if hi is None else hi
        s.vox = vox; s.lo = np.array(lo, float); s.n = np.ceil((np.array(hi, float) - s.lo)/vox).astype(int) + 1
        s.ax = [(s.lo[i] + np.arange(s.n[i])*vox).astype(np.float32) for i in range(3)]
        s.d = np.full(s.n, 9., np.float32); s.m = np.zeros(s.n, np.float32)

    def reg(s, lo, hi):
        a = np.clip(np.floor((np.asarray(lo) - s.lo)/s.vox).astype(int), 0, s.n - 1); b = np.clip(np.ceil((np.asarray(hi) - s.lo)/s.vox).astype(int) + 1, 1, s.n)
        sl = tuple(slice(x, max(x + 1, y)) for x, y in zip(a, b))
        return sl, s.ax[0][sl[0]][:, None, None], s.ax[1][sl[1]][None, :, None], s.ax[2][sl[2]][None, None, :]

    def une(s, sl, e, k, m=0):
        a = s.d[sl]; s.m[sl] = np.where(e < a, m, s.m[sl])
        if k > 0:
            h = np.maximum(k - np.abs(a - e), 0)/k; s.d[sl] = np.minimum(a, e) - h*h*k*.25
        else: s.d[sl] = np.minimum(a, e)

    def tira(s, sl, e, k):
        a = s.d[sl]; h = np.maximum(k - np.abs(a + e), 0)/k if k > 0 else 0
        s.d[sl] = np.maximum(a, -e) + (h*h*k*.25 if k > 0 else 0)

    def esfera(s, c, r, k=.1, esc=(1, 1, 1), m=0, tira=False):
        c = np.asarray(c, float); esc = np.asarray(esc, float); R = r*esc + k + 3*s.vox
        sl, x, y, z = s.reg(c - R, c + R); f = esc.min()
        e = (np.sqrt(((x - c[0])/esc[0])**2 + ((y - c[1])/esc[1])**2 + ((z - c[2])/esc[2])**2) - r)*f
        s.tira(sl, e, k) if tira else s.une(sl, e, k, m)

    def cone(s, a, b, ra, rb, k=.05, m=0):
        a = np.asarray(a, float); b = np.asarray(b, float); R = max(ra, rb) + k + 3*s.vox
        sl, x, y, z = s.reg(np.minimum(a, b) - R, np.maximum(a, b) + R); ba = b - a; L = max(1e-9, ba @ ba)
        t = np.clip(((x - a[0])*ba[0] + (y - a[1])*ba[1] + (z - a[2])*ba[2])/L, 0, 1)
        e = np.sqrt((x - a[0] - t*ba[0])**2 + (y - a[1] - t*ba[1])**2 + (z - a[2] - t*ba[2])**2) - (ra + (rb - ra)*t)
        s.une(sl, e, k, m)

    def cadeia(s, P, R, k=.05, m=0):
        for i in range(len(P) - 1): s.cone(P[i], P[i+1], R[i], R[i+1], k, m)

    def desloca(s, fn, banda):
        """soma um relevo ao campo só perto da superfície"""
        w = np.abs(s.d) < banda; i = np.nonzero(w)
        p = np.stack([s.ax[k][i[k]] for k in range(3)], 1); s.d[w] -= fn(p).astype(np.float32)

    def malha(s, suave=2, tudo=False):
        g = vdb.FloatGrid(); g.background = 9.; g.copyFromArray(s.d); P, T, Q = g.convertToPolygons(isovalue=0., adaptivity=0.)
        P = P.astype(np.float32); Q = Q.astype(np.int64)
        if not tudo: P, Q = maior_parte(P, Q)
        m = s.m[tuple(np.clip(np.rint(P).astype(int), 0, s.n - 1).T)]
        P = P*s.vox + s.lo.astype(np.float32); a = P[Q[:, 0]]; vol = np.einsum('ij,ij->i', a, np.cross(P[Q[:, 1]] - a, P[Q[:, 2]] - a)).sum()
        if vol < 0: Q = Q[:, ::-1]
        e = arestas(Q)
        for k in range(suave): P = alisa(P, Q, .5, e); P = alisa(P, Q, -.52, e)
        return P, Q, m


def arestas(Q):
    a = np.concatenate([Q[:, i] for i in range(Q.shape[1])]).astype(np.int64); b = np.concatenate([Q[:, (i+1) % Q.shape[1]] for i in range(Q.shape[1])]).astype(np.int64)
    k = np.minimum(a, b)*(1 << 32) + np.maximum(a, b); k.sort(); k = k[np.concatenate([[True], k[1:] != k[:-1]])]
    return np.stack([k >> 32, k & 0xffffffff], 1)


def maior_parte(P, Q):
    """fica só com o maior pedaço conectado"""
    e = arestas(Q); lab = np.arange(len(P))
    while True:
        a, b = lab[e[:, 0]], lab[e[:, 1]]; w = a != b
        if not w.any(): break
        np.minimum.at(lab, np.maximum(a, b)[w], np.minimum(a, b)[w])  # liga raiz com raiz
        while True:
            n = lab[lab]
            if (n == lab).all(): break
            lab = n
    ok = lab == np.bincount(lab).argmax(); idx = np.cumsum(ok) - 1
    return P[ok], idx[Q[ok[Q[:, 0]]]]


def media(P, Q, e=None):
    e = arestas(Q) if e is None else e; n = len(P); c = np.bincount(e.ravel(), minlength=n)[:, None]
    P = P.reshape(n, -1); s = np.stack([np.bincount(e[:, 0], P[e[:, 1], k], n) + np.bincount(e[:, 1], P[e[:, 0], k], n) for k in range(P.shape[1])], 1)
    return s/np.maximum(1, c)


def alisa(P, Q, f, e=None): return (P + f*(media(P, Q, e) - P)).astype(np.float32)


def normais(P, Q):
    a, b, c, d = (P[Q[:, i]] for i in ((0, 1, 2, 3) if Q.shape[1] == 4 else (0, 1, 2, 2))); f = np.cross(c - a, d - b) if Q.shape[1] == 4 else np.cross(b - a, c - a)
    n = np.stack([sum(np.bincount(Q[:, k], f[:, j], len(P)) for k in range(Q.shape[1])) for j in range(3)], 1)
    return (n/np.maximum(1e-12, np.linalg.norm(n, axis=1, keepdims=True))).astype(np.float32)


def objeto(nome, P, Q):
    me = bpy.data.meshes.new(nome); k = Q.shape[1]
    me.vertices.add(len(P)); me.vertices.foreach_set('co', P.astype(np.float32).ravel())
    me.loops.add(Q.size); me.loops.foreach_set('vertex_index', Q.astype(np.int32).ravel())
    me.polygons.add(len(Q)); me.polygons.foreach_set('loop_start', np.arange(0, Q.size, k, dtype=np.int32))
    me.update(calc_edges=True); me.shade_smooth()
    o = bpy.data.objects.new(nome, me); bpy.context.scene.collection.objects.link(o); return o


def gpu():
    s = bpy.context.scene; s.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences
    for t in ('CUDA', 'OPTIX'):  # OptiX compila um núcleo extra para o nó de oclusão (minutos na primeira vez)
        try:
            p.compute_device_type = t; p.get_devices(); ds = [d for d in p.devices if d.type == t]
            for d in p.devices: d.use = d.type == t
            if ds: s.cycles.device = 'GPU'; return t
        except Exception: pass
    s.cycles.device = 'CPU'; return 'CPU'


def assa(o, dist=.7, esp=.6, amostras=12):
    """por vértice: céu visível (1 = aberto) e finura da peça (1 = fina, deixa passar luz)"""
    m = bpy.data.materials.new('assar'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N = t.nodes.new
    a = N('ShaderNodeAmbientOcclusion'); a.samples = 8; a.inputs['Distance'].default_value = dist
    b = N('ShaderNodeAmbientOcclusion'); b.samples = 8; b.inside = True; b.inputs['Distance'].default_value = esp
    c = N('ShaderNodeCombineColor'); e = N('ShaderNodeEmission'); s = N('ShaderNodeOutputMaterial')
    t.links.new(a.outputs['AO'], c.inputs[0]); t.links.new(b.outputs['AO'], c.inputs[1]); t.links.new(c.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], s.inputs[0])
    o.data.materials.clear(); o.data.materials.append(m); me = o.data
    at = me.color_attributes.new('assado', 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = at
    sc = bpy.context.scene; sc.cycles.samples = amostras; sc.cycles.use_denoising = False
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type='EMIT', target='VERTEX_COLORS')
    v = np.empty(len(me.vertices)*4, np.float32); me.color_attributes['assado'].data.foreach_get('color', v); v = v.reshape(-1, 4)
    return v[:, 0].copy(), 1 - v[:, 1]


def reduz(P, Q, alvo):
    """decimação por colapso de arestas até ~alvo triângulos"""
    o = objeto('red', P, Q); m = o.modifiers.new('t', 'TRIANGULATE'); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = min(1, alvo/(len(Q)*(Q.shape[1] - 2)))
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh(); me.calc_loop_triangles()
    p = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get('co', p)
    f = np.empty(len(me.loop_triangles)*3, np.int32); me.loop_triangles.foreach_get('vertices', f)
    ev.to_mesh_clear(); bpy.data.objects.remove(o); return p.reshape(-1, 3), f.reshape(-1, 3).astype(np.int64)


def perto(P, X):
    k = KDTree(len(P))
    for i, p in enumerate(P): k.insert(p, i)
    k.balance(); return np.array([k.find(x)[1] for x in X])


def finaliza(saida, nome, P, Q, m, alvos, relevo=None, dist=.7, esp=.6, m1=None, m2=None):
    """relevo fino, assado, curvatura, níveis de detalhe e gravação; m1 e m2 pintam os dois canais de cor a partir de posição e normal"""
    t = time.time(); N = normais(P, Q)
    if relevo is not None: P = (P + N*relevo(P, N)[:, None]).astype(np.float32); N = normais(P, Q)
    o = objeto(nome, P, Q); ao, es = assa(o, dist, esp); e = arestas(Q)
    for _ in range(2): ao = .5*ao + .5*media(ao, Q, e)[:, 0]; es = .5*es + .5*media(es, Q, e)[:, 0]
    L = media(P, Q, e) - P; cv = np.einsum('ij,ij->i', L, N)  # >0 em sulcos, <0 em cristas
    for _ in range(2): cv = media(cv, Q, e)[:, 0]
    cv = np.clip(.5 - cv/(np.percentile(np.abs(cv), 97) + 1e-9)*.5, 0, 1)  # 1 = crista, 0 = sulco
    if m1 is not None: m = m1(P, N).astype(np.float32)
    for _ in range(2): m = .5*m + .5*media(m, Q, e)[:, 0]
    out = {}
    for i, a in enumerate(alvos):
        p, f = reduz(P, Q, a); j = perto(P, p)
        A = [ao[j], es[j], cv[j], m[j]] + ([np.clip(m2(p, N[j]), 0, 1)] if m2 else [])
        out.update({f'P{i}':p, f'N{i}':N[j], f'F{i}':f, f'A{i}':np.stack(A, 1).astype(np.float32)})
    np.savez_compressed(f'{saida}/{nome}.npz', **out); bpy.data.objects.remove(o)
    print(f'  {nome}: {len(P)} vertices -> ' + ', '.join(str(len(out[f"F{i}"])) for i in range(len(alvos))) + f' triangulos | ao {ao.mean():.2f} esp {es.mean():.2f} | {time.time()-t:.1f} s', flush=True)
