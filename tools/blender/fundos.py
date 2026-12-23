# Fundo de cada fase: panorama de dentro de uma cavidade do órgão (dobras do cólon, lóbulos, alvéolos, gordura) ou do laboratório.
# O jogo usa a mesma imagem como horizonte, cor da névoa e luz ambiente. Coordenadas do jogo (y para cima); vira z para cima só no Blender.
# Uso: blender -b --factory-startup --python fundos.py -- PASTA_SAIDA orgao [largura]
import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
from base import ruido, fbm, fib, objeto, gpu, normais
SAIDA, ORG, *r = sys.argv[sys.argv.index('--') + 1:]; W = int(r[0]) if r else 1024 if ORG == 'pulmao' else 768; H = W//2
bpy.ops.wm.read_factory_settings(use_empty=True); print('Cycles', gpu(), flush=True); sc = bpy.context.scene; rs = np.random.RandomState(11)
lin = lambda h: np.array([(lambda c: c/12.92 if c <= .04045 else ((c + .055)/1.055)**2.4)(int(h[i:i+2], 16)/255) for i in (1, 3, 5)], np.float32)
sm = lambda a, b, x: (lambda t: t*t*(3 - 2*t))(np.clip((x - a)/(b - a), 0, 1))
mix = lambda a, b, w: a + (b - a)*np.clip(w, 0, 1)[..., None]
uni = lambda v: np.asarray(v, float)/np.linalg.norm(v)
SOL = {'colon':(.5,.78,.38), 'figado':(-.45,.8,.4), 'pulmao':(.35,.85,-.35), 'peritonio':(-.4,.8,-.42), 'placa':(.4,.85,.3)}[ORG]; SOL = uni(SOL)  # igual ao CLIMA do visual.js


def grade(n=360):  # esfera em latitude e longitude vista por dentro
    a, b = np.meshgrid(np.arange(2*n)/(2*n)*math.tau, (np.arange(n + 1)/n - .5)*math.pi); D = np.stack([np.cos(b)*np.cos(a), np.sin(b), np.cos(b)*np.sin(a)], -1).reshape(-1, 3).astype(np.float32)
    i, j = np.meshgrid(np.arange(2*n), np.arange(n)); k = lambda x, y: (y*2*n + x % (2*n)).ravel(); return D, np.stack([k(i, j), k(i + 1, j), k(i + 1, j + 1), k(i, j + 1)], 1)


def material(asp=.45, trans=.35):
    m = bpy.data.materials.new('m'); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; o = t.nodes['Material Output']; c = t.nodes.new('ShaderNodeAttribute'); c.attribute_name = 'cor'; l = t.nodes.new('ShaderNodeAttribute'); l.attribute_name = 'luz'
    e = t.nodes.new('ShaderNodeEmission'); x = t.nodes.new('ShaderNodeMixShader'); T = t.nodes.new('ShaderNodeBsdfTranslucent'); y = t.nodes.new('ShaderNodeMixShader'); y.inputs[0].default_value = trans
    L = t.links.new; L(c.outputs['Color'], b.inputs['Base Color']); L(c.outputs['Color'], T.inputs[0]); L(b.outputs[0], y.inputs[1]); L(T.outputs[0], y.inputs[2]); L(l.outputs['Color'], e.inputs[0]); L(l.outputs['Alpha'], x.inputs[0]); L(y.outputs[0], x.inputs[1]); L(e.outputs[0], x.inputs[2]); L(x.outputs[0], o.inputs[0]); b.inputs['Roughness'].default_value = asp; return m


def poe(nome, P, Q, cor, luz, mat):
    """luz = cor da bruma ou da carne contra a luz; o alfa diz quanto ela cobre a superfície"""
    o = objeto(nome, np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1), Q)
    for n, v in (('cor', np.concatenate([cor, np.ones((len(P), 1))], 1)), ('luz', luz)): a = o.data.attributes.new(n, 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', v.astype(np.float32).ravel())
    o.data.materials.append(mat); return o


def bruma(P, alcance, cima, baixo, clarao, forca, abre=.5, pot=1.):
    d = P/np.linalg.norm(P, axis=1, keepdims=True); f = 1 - np.exp(-(np.linalg.norm(P, axis=1)/alcance)**pot); c = mix(baixo + 0*P, cima, sm(-.35, .75, d[:, 1])); g = np.exp(-(np.arccos(np.clip(d @ SOL, -1, 1))/abre)**2); return np.concatenate([c + clarao*(g*forca)[:, None], np.clip(f, 0, 1)[:, None]], 1)


def lampada(d, dist, tam, w, cor):
    l = bpy.data.lights.new('l', 'AREA'); l.size = tam; l.energy = w; l.color = cor; o = bpy.data.objects.new('l', l); p = np.array(d)*dist; o.location = (p[0], -p[2], p[1]); from mathutils import Vector; o.rotation_euler = Vector((p[0], -p[2], p[1])).to_track_quat('Z', 'Y').to_euler(); o.visible_camera = False; sc.collection.objects.link(o)

t0 = time.time(); D, Q = grade(); ceu = (.5, .5, .5)
def lobulos(n, jit, k, warp=.0, sem=0):
    """parede contínua de lóbulos: 0 no sulco, 1 no topo de cada um, e um tom sorteado por lóbulo"""
    C = fib(n, rs, jit); q = D + warp*np.stack([fbm(D*3, 3, sem + i) for i in range(3)], 1); q /= np.linalg.norm(q, axis=1, keepdims=True); A = np.arccos(np.clip(q @ C.T, -1, 1)); i = A.argmin(1); g = np.sort(A, 1)[:, :2]; return 1 - np.exp(-(g[:, 1] - g[:, 0])*k), rs.rand(n)[i]


if ORG == 'colon':  # cavidade com pregas semilunares largas
    ex = uni((1, .12, .4)); u = (D @ ex)*8.5 + .9*ruido(D*1.6, 3); prega = np.exp(-(np.abs((u + .5) % 1 - .5)/.17)**2)*(.55 + .45*ruido(D*2.1, 8)); R = 92 - 20*prega + 5*fbm(D*2.4, 3); P = D*R[:, None]*np.array([1, .8, 1])
    v = np.exp(-(np.abs(ruido(D*4.2, 9) + .4*ruido(D*9, 10))/.05)**2); cor = mix(lin('#c08088') + 0*D, lin('#dcaaa8'), .5 + .8*fbm(D*3, 3, 5)); cor = mix(cor, lin('#a84a56'), v*.4)
    poe('luz', P, Q, cor, bruma(P, 120, lin('#cf9ba2'), lin('#9a5c68'), lin('#ffe2d2'), .7, .6, 1.4), material()); amb, lamp = lin('#c99aa0')*.6, ('#ffe8da', 2.6e5)
elif ORG == 'figado':  # parede de lóbulos com vasos na carne
    e, tom = lobulos(110, .1, 9, .12); R = 96 - 17*e + 3*fbm(D*4, 3); P = D*R[:, None]*np.array([1, .8, 1]); v = np.exp(-(np.abs(ruido(D*2.6, 9) + .35*ruido(D*6, 10))/.045)**2)
    cor = mix(lin('#93594c') + 0*D, lin('#bd8068'), .2 + .5*e + .5*(tom - .5)); cor = mix(cor, lin('#7c2c30'), v*.6); poe('casca', P, Q, cor, bruma(P, 115, lin('#b98270'), lin('#7a443c'), lin('#ffd9b4'), .7, .6, 1.3), material(.4, .4)); amb, lamp = lin('#b28272')*.55, ('#ffe0c6', 2.6e5)
elif ORG == 'pulmao':  # paredes de alvéolos: bolhas de ar claras
    C = fib(210, rs, .07); g = np.sort(np.arccos(np.clip(D @ C.T, -1, 1)), 1)[:, :2]; e = (g[:, 1] - g[:, 0])/.14; septo = np.exp(-np.maximum(e, 0)*2.6); P = D*(82 + 15*(1 - septo)**.8)[:, None]*np.array([1, .85, 1]); cap = np.exp(-(np.abs(ruido(D*7, 3))/.07)**2)
    cor = mix(lin('#b98794') + 0*D, lin('#f3dad6'), septo*1.1); cor = mix(cor, lin('#cf6670'), cap*.35); poe('alv', P, Q, cor, bruma(P, 120, lin('#dcc3cd'), lin('#9c7684'), lin('#fff2ea'), .75, .6, 1.4), material(.4, .5)); m = material(.25, .55)
    amb, lamp = lin('#d9c4cf')*.62, ('#fff4ee', 5.2e5)
elif ORG == 'peritonio':  # omento: lóbulos de gordura sob membrana lisa
    e, tom = lobulos(150, .12, 11, .06); R = 96 - 15*e + 2*fbm(D*3, 3); P = D*R[:, None]*np.array([1, .8, 1]); v = np.exp(-(np.abs(ruido(D*2.4, 9) + .35*ruido(D*6, 10))/.035)**2)
    cor = mix(lin('#c79468') + 0*D, lin('#e6c796'), .2 + .6*e + .5*(tom - .5)); cor = mix(cor, lin('#b3604e'), v*.45); poe('casca', P, Q, cor, bruma(P, 120, lin('#dcb892'), lin('#a87a60'), lin('#fff0cf'), .65, .6, 1.3), material(.25, .5)); amb, lamp = lin('#dcbc9a')*.6, ('#fff2da', 2.5e5)
else:  # laboratório claro e fora de foco: luz de janela e bancada
    el = D[:, 1]; az = np.arctan2(D[:, 2], D[:, 0]); L = mix(lin('#d7a3b9') + 0*D, lin('#ddd5e0'), sm(-.16, .34, el)); jan = np.exp(-(np.arccos(np.clip(D @ SOL, -1, 1))/.6)**2); fx = sm(.1, .5, np.sin(az*3 + .6))*np.exp(-((el - .2)/.13)**2); mv = sm(.0, .6, np.sin(az*5 + 2.))*np.exp(-((el - .02)/.09)**2)
    L = mix(L, lin('#efe9f2'), fx*.5); L = mix(L, lin('#b9b2cc'), mv*.35) + lin('#ffffff')*(.4*jan)[:, None]; poe('sala', D*100, Q, lin('#e2d6de') + 0*D, np.concatenate([L, np.full((len(D), 1), .92)], 1), material(.6, .2)); amb, lamp = lin('#efe4ec')*.8, ('#ffffff', 2.4e5)
lampada(SOL, 48, 34, lamp[1], tuple(float(x) for x in lin(lamp[0]))); lampada(uni(-SOL*np.array([1, -.35, 1])), 44, 30, lamp[1]*.3, tuple(float(x) for x in lin(lamp[0])))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (*[float(x) for x in amb], 1)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.type = 'PANO'; cam.data.panorama_type = 'EQUIRECTANGULAR'; cam.rotation_euler = (math.pi/2, 0, 0); cam.location = (0, 0, 2); cam.data.clip_end = 500; sc.collection.objects.link(cam); sc.camera = cam
sc.render.resolution_x = W; sc.render.resolution_y = H; sc.cycles.samples = 16; sc.cycles.max_bounces = 5; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'Raw'; sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'; f = f'{SAIDA}/fundo_{ORG}.exr'; sc.render.filepath = f
t1 = time.time(); bpy.ops.render.render(write_still=True); im = bpy.data.images.load(f); v = np.empty(W*H*4, np.float32); im.pixels.foreach_get(v); v = v.reshape(H, W, 4)[::-1, :, :3]  # 1ª linha = topo
np.savez_compressed(f'{SAIDA}/fundo_{ORG}.npz', v=np.roll(v, -W//4, 1).astype(np.float16)); os.remove(f); print(f'ok {ORG} cena {t1 - t0:.1f} s, render {time.time() - t1:.1f} s, media {v.mean((0, 1)).round(3)}, max {v.max():.2f}', flush=True)
