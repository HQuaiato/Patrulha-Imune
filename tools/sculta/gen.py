# gera um script Sculta por modelo, exporta GLB e renderiza prévias
import math, random, subprocess, sys, os
random.seed(7)
EXE = os.environ.get('SCULTA', 'sculta')  # caminho do executável do Sculta v0.4.7
R = lambda a, b: random.uniform(a, b)

def sph(r, x, y, z, sd=2):
    return f'icosphere({r:.3f}, subdiv={sd}), at=({x:.3f}, {y:.3f}, {z:.3f})'

def dirs(n, jitter=0.25):
    # direções quase uniformes (espiral de Fibonacci) com ruído
    out = []
    for i in range(n):
        y = 1 - 2*(i+.5)/n; r = math.sqrt(1-y*y); a = i*2.39996
        v = [math.cos(a)*r + R(-jitter, jitter), y + R(-jitter, jitter), math.sin(a)*r + R(-jitter, jitter)]
        L = math.sqrt(sum(c*c for c in v)); out.append([c/L for c in v])
    return out

def finish(vox, tris, col):
    # funde tudo num corpo só, suaviza e reduz para ~tris triângulos
    return f'  | remesh({vox}) | subsurf(1) | decimate(TARGET) | smooth(70)\n  | mat("m", color={col}, roughness=0.45)\n'.replace('TARGET', '{:.4f}'.format(tris))

M = {}
PUR = (0.35, 0.11, 0.48)

# --- clones por perigo (atipia crescente) ---
lob = [sph(R(.3,.42), *[c*.62 for c in d]) for d in dirs(4, .4)]
M['c0'] = ('body = icosphere(0.82, subdiv=3)\n' + ''.join(f'  | add({s})\n' for s in lob), .09, PUR)

lob = [sph(R(.32,.5), *[c*R(.55,.7) for c in d]) for d in dirs(8, .35)]
M['c1'] = ('body = icosphere(0.7, subdiv=3)\n' + ''.join(f'  | add({s})\n' for s in lob), .08, PUR)


def perp(d):
    u = [-d[1], d[0], 0] if abs(d[2]) < .9 else [0, -d[2], d[1]]
    L = math.sqrt(sum(c*c for c in u)); return [c/L for c in u]

def spike(d, r0, L, base=.55, curl=.25, tip=.3, segs=12):
    # espinho/pseudópode contínuo: sweep de um círculo afinando ao longo de uma bezier levemente curva
    u = perp(d); k = R(-curl, curl)
    p0 = [c*base*.5 for c in d]
    p1 = [d[i]*(base + L*.5) + u[i]*k*L for i in range(3)]
    p2 = [d[i]*(base + L) + u[i]*k*L*1.6 for i in range(3)]
    pts = ', '.join(f'({x:.3f}, {y:.3f}, {z:.3f})' for x, y, z in (p0, p1, p2))
    circ = f'[({r0:.3f}*cos(i*pi/{segs//2}), {r0:.3f}*sin(i*pi/{segs//2})) for i in range({segs})]'
    return [f'sweep({circ}, bezier([{pts}], segs=14), scale_end={tip})', sph(r0*1.5, *[c*base for c in d], sd=1)]

def build(body, parts):
    return body + ''.join(f'  | add({p})\n' for p in parts)

M = {}
PUR = (0.35, 0.11, 0.48)
lob = [sph(R(.3,.42), *[c*.62 for c in d]) for d in dirs(4, .4)]
M['c0'] = (build('body = icosphere(0.82, subdiv=3)\n', lob), .08, PUR)
lob = [sph(R(.32,.5), *[c*R(.55,.7) for c in d]) for d in dirs(8, .35)]
M['c1'] = (build('body = icosphere(0.7, subdiv=3)\n', lob), .07, PUR)
parts = [sph(R(.3,.45), *[c*R(.5,.65) for c in d]) for d in dirs(6, .4)]
for d in dirs(5, .5):
    sp = spike(d, .24, .75, tip=.45, curl=0); parts += sp + [sph(.24*.45*1.15, *[c*(.55+.75) for c in d], sd=1)]
M['c2'] = (build('body = icosphere(0.72, subdiv=3)\n', parts), .055, PUR)
parts = [sph(R(.3,.42), *[c*R(.5,.62) for c in d]) for d in dirs(5, .4)]
for d in dirs(16, .3): parts += spike(d, .13, .75, base=.6, tip=.35, curl=.2)
M['c3'] = (build('body = icosphere(0.72, subdiv=3)\n', parts), .04, PUR)

# migratórios (EMT): fusiformes ao longo de x, com lamelipódio na frente e cauda atrás
prof = '[(0.001,-1.85), (0.1,-1.5), (0.3,-0.9), (0.48,-0.2), (0.5,0.2), (0.42,0.8), (0.22,1.4), (0.001,1.8)]'
emt_body = f'body = revolve({prof}, segs=28) | rot(0, 90, 0)\n'
lam = ['icosphere(0.45, subdiv=2) | scale(1.1, 1.6, 0.35), at=(1.55, 0, 0)']
tail = spike([-1, 0, 0], .14, .7, base=1.7, tip=.3, curl=.3)
M['e0'] = (build(emt_body, lam + tail + [sph(.3, .2, .12, .22), sph(.28, -.5, -.1, -.2)]), .05, (0.48, 0.16, 0.6))
parts = lam + tail
for k in range(8):
    a = R(0, 6.28); x = R(-1.0, 1.0); d = [R(-.3,.3), math.cos(a), math.sin(a)]
    L = math.sqrt(sum(c*c for c in d)); d = [c/L for c in d]
    sp = spike(d, .1, .55, base=.42, tip=.35)
    parts += [p.replace('bezier([(', f'bezier([(').replace(')], segs', ')], segs') for p in sp]
    # desloca o espinho ao longo do corpo
    parts[-2] = parts[-2] + f' | move({x:.3f}, 0, 0)'; parts[-1] = parts[-1].replace(f'at=(', f'at=(').rsplit('at=(', 1)[0] + 'at=(' + f'{d[0]*.42 + x:.3f}, {d[1]*.42*(1-abs(x)/1.9):.3f}, {d[2]*.42*(1-abs(x)/1.9):.3f})'
M['e1'] = (build(emt_body, parts), .045, (0.48, 0.16, 0.6))

# senescentes
parts = []
for k in range(5):
    a = k*2*math.pi/5 + R(-.3,.3); L = R(1.5, 2.2)
    parts += spike([math.cos(a), math.sin(a), 0.03], .2, L, base=.5, tip=.18, curl=.3, segs=12)
M['senE'] = (build('body = icosphere(0.75, subdiv=3) | scale(1, 1, 0.5)\n  | add(icosphere(0.34, subdiv=2) | scale(1, 1, 0.75) | move(0, 0, 0.3))\n', parts), .045, (0.85, 0.63, 0.4))
parts = []
for k in range(9):
    a = k*2*math.pi/9 + R(-.2,.2); rr = R(.9, 1.25)
    parts.append(f'icosphere({R(.45,.6):.3f}, subdiv=2) | scale(1, 1, 0.42), at=({math.cos(a)*rr:.3f}, {math.sin(a)*rr:.3f}, 0)')
M['senF'] = (build('body = icosphere(1.2, subdiv=3) | scale(1.35, 1.35, 0.3)\n  | add(icosphere(0.45, subdiv=2) | scale(1, 1, 0.6) | move(0, 0, 0.28))\n', parts), .07, (0.89, 0.81, 0.66))

# massa tumoral: aglomerado de células fundidas
parts = []
for d in dirs(26, .3):
    rr = R(.35, .8); parts.append(sph(R(.28,.42), *[c*rr for c in d]))
for d in dirs(14, .3): parts.append(sph(R(.18,.28), *[c*R(.8,.95) for c in d]))
M['core'] = (build('body = icosphere(0.62, subdiv=3)\n', parts), .055, (0.29, 0.08, 0.4))

# aliados
parts = [sph(.12, *[c*.56 for c in d], sd=1) for d in dirs(14, .2)]
M['nk'] = (build('body = icosphere(0.58, subdiv=3)\n', parts), .045, (0.84, 1.0, 0.35))
parts = []
for d in dirs(18, .15): parts += spike(d, .045, .2, base=.55, tip=1, curl=0, segs=8) + [sph(.09, *[c*.8 for c in d], sd=1)]
M['cart'] = (build('body = icosphere(0.58, subdiv=3)\n', parts), .03, (1.0, 0.82, 0.4))

# células saudáveis (instanciadas aos centos: poucas faces)
M['col'] = ('body = cyl(0.62, 1.3, segs=12) | move(0, 0, -0.3)\n  | add(icosphere(0.62, subdiv=2) | scale(1, 1, 0.55) | move(0, 0, 0.35))\n', .09, (0.91, 0.64, 0.74))
M['hep'] = ('body = cyl(1, 1.1, segs=6) | bevel(top_rim, 0.18, segs=2) | bevel(bottom_rim, 0.12, segs=1)\n  | add(icosphere(0.8, subdiv=2) | scale(1, 1, 0.3) | move(0, 0, 0.5))\n', .1, (0.77, 0.42, 0.39))
M['adi'] = ('body = icosphere(1, subdiv=1) | scale(1, 1, 0.85)\n', .12, (1.0, 0.91, 0.63))
TRI = {'col': 260, 'hep': 300, 'adi': 260, 'c0': 900, 'c1': 1100, 'c2': 1100, 'c3': 1200, 'e0': 1100, 'e1': 1300, 'senE': 1500, 'senF': 1300, 'core': 1600, 'nk': 900, 'cart': 1100}

which = sys.argv[1:] or list(M)
for k in which:
    src, vox, col = M[k]
    # decimate recebe fração: primeiro mede a malha cheia
    open(k + '_full.sculta', 'w').write(src + finish(vox, 1.0, col).replace('decimate(1.0000) | ', ''))
    r = subprocess.run([EXE, 'eval', '--out', k + '_full.glb', k + '_full.sculta'], capture_output=True, text=True)
    F = int(r.stdout.split('F=')[1].split()[0]) if 'F=' in r.stdout else 0
    if not F: print(k, 'ERRO', r.stdout, r.stderr); continue
    frac = min(1.0, TRI[k] / (2*F)) if F else 1  # F conta polígonos (quads): ~2 triângulos cada
    open(k + '.sculta', 'w').write(src + finish(vox, frac, col))
    r = subprocess.run([EXE, 'eval', '--out', k + '.glb', '--render', k + '.png', '--size', '360', '--view', 'iso', k + '.sculta'], capture_output=True, text=True)
    print(k, 'quads', F, '->', r.stdout.split('\n')[1][:90] if r.returncode == 0 else 'ERRO ' + r.stdout + r.stderr)

# segunda passada: o decimate tem um piso por chamada, então reduz de novo até a meta
for k in which:
    if not os.path.exists(k + '.sculta'): continue
    src = open(k + '.sculta').read()
    r = subprocess.run([EXE, 'eval', k + '.sculta'], capture_output=True, text=True)
    F = int(r.stdout.split('F=')[1].split()[0])
    if F > TRI[k]*1.15:
        src = src.replace(' | smooth(70)', f' | decimate({TRI[k]/F:.4f}) | smooth(70)', 1)
        open(k + '.sculta', 'w').write(src)
        r = subprocess.run([EXE, 'eval', '--out', k + '.glb', '--render', k + '.png', '--size', '360', '--view', 'iso', k + '.sculta'], capture_output=True, text=True)
        print(k, 'passada 2:', r.stdout.split('\n')[1][:60])
