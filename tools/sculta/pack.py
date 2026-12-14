# lê os GLB do Sculta e gera um bloco JS compacto: posições em Int16 e índices em Uint16, em base64
import json, struct, base64, sys
import numpy as np

KEYS = ['c0','c1','c2','c3','e0','e1','senE','senF','core','nk','cart','col','hep','adi']
NORM = {'col', 'hep', 'adi'}  # células saudáveis: caixa normalizada em [-1,1] (o jogo escala por instância)

def read_glb(path):
    b = open(path, 'rb').read()
    assert b[:4] == b'glTF'
    jl = struct.unpack_from('<I', b, 12)[0]; js = json.loads(b[20:20+jl])
    bo = 20 + jl; bl = struct.unpack_from('<I', b, bo)[0]; binc = b[bo+8:bo+8+bl]
    P, I, base = [], [], 0
    for mesh in js['meshes']:
        for pr in mesh['primitives']:
            def acc(i, dt, n):
                a = js['accessors'][i]; v = js['bufferViews'][a['bufferView']]
                off = v.get('byteOffset', 0) + a.get('byteOffset', 0)
                return np.frombuffer(binc, dtype=dt, count=a['count']*n, offset=off).reshape(-1, n) if n > 1 else np.frombuffer(binc, dtype=dt, count=a['count'], offset=off)
            p = acc(pr['attributes']['POSITION'], np.float32, 3)
            ia = js['accessors'][pr['indices']]; dt = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32}[ia['componentType']]
            idx = acc(pr['indices'], dt, 1).astype(np.int64)
            P.append(p); I.append(idx + base); base += len(p)
    assert len(js.get('nodes', [])) <= 1 or all('matrix' not in n and 'translation' not in n for n in js['nodes'])
    return np.concatenate(P), np.concatenate(I)

out = ['// modelos esculpidos no Sculta (scripts em tools/sculta): posições Int16 na caixa [lo,hi], índices Uint16']
tot = 0
for k in KEYS:
    p, idx = read_glb(f'{k}.glb')
    # solda vértices duplicados (o GLB separa por normal) para o jogo suavizar as normais
    q = np.round(p, 5); uq, inv = np.unique(q, axis=0, return_inverse=True); p = uq.astype(np.float32); idx = inv.reshape(-1)[idx]
    if k in NORM:
        lo, hi = p.min(0), p.max(0); p = (p - (lo+hi)/2) / ((hi-lo)/2)
    lo, hi = p.min(0), p.max(0)
    qn = np.round((p - lo) / (hi - lo) * 65535 - 32768).astype(np.int16)
    assert len(p) < 65536
    pos = base64.b64encode(qn.tobytes()).decode(); ind = base64.b64encode(idx.astype(np.uint16).tobytes()).decode()
    tot += len(pos) + len(ind)
    out.append(f"  {k}:[[{','.join(f'{v:.4f}' for v in lo)}],[{','.join(f'{v:.4f}' for v in hi)}],'{pos}','{ind}'],")
    print(k, 'v', len(p), 'tri', len(idx)//3, 'kb', round((len(pos)+len(ind))/1024, 1))
js = 'const SCULPT = {\n' + '\n'.join(out[1:]) + '\n};'
open('sculpt_models.js', 'w', encoding='utf-8').write(out[0] + '\n' + js + '\n')
print('total KB', round(tot/1024, 1))
