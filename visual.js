'use strict';
// Motor visual do Patrulha Imune (Three.js r159): modelos do Blender, materiais de célula translúcida, chão em relevo,
// névoa que acompanha o fundo, sombras suaves, oclusão, foco, brilho e resolução adaptativa.
const VIS = (() => {
const T = THREE, V2 = T.Vector2, V3 = T.Vector3, V4 = T.Vector4, C3 = T.Color;
const touch = matchMedia('(pointer: coarse)').matches;

// ---------- qualidade ----------
// alta e média têm sombra real, oclusão e foco; baixa troca por sombra de mancha e modelos leves; mínima ainda tira reflexo do ambiente, brilho e poeira
const NIVEIS = {
  alta:{leve:0, amostras:4, sombra:2048, prof:1, luzP:1, max:1.5, micro:1},
  media:{leve:0, amostras:4, sombra:1024, prof:1, luzP:0, max:1, micro:1},
  baixa:{leve:1, amostras:touch ? 4 : 2, sombra:0, prof:0, luzP:0, max:touch ? 1.5 : 1, micro:0},
  minima:{leve:1, amostras:0, sombra:0, prof:0, luzP:0, max:touch ? 1 : .8, micro:0, min:1},
};
const ORDEM = ['alta', 'media', 'baixa', 'minima'];
const guarda = (k, v) => { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch(e){} return null; };
const sessao = (k, v) => { try { if (v === undefined) return sessionStorage.getItem(k); sessionStorage.setItem(k, v); } catch(e){} return null; }; // some quando a aba fecha
const pedido = guarda('pi-grafico') || 'auto', auto = guarda('pi-auto'); // pi-auto: nível que o jogo escolheu sozinho depois de medir este aparelho
const ren = new T.WebGLRenderer({antialias:false, powerPreference:'high-performance', stencil:false, depth:false});
function palpite(){ // primeira vez neste aparelho: chuta o nível pelo nome da placa, pelos núcleos e pela memória; depois a medição corrige
  const g = ren.getContext(), x = g.getExtension('WEBGL_debug_renderer_info'), n = String(g.getParameter(x ? x.UNMASKED_RENDERER_WEBGL : g.RENDERER)), pouco = (navigator.hardwareConcurrency || 8) <= 2 || (navigator.deviceMemory || 8) <= 2;
  if (/swiftshader|llvmpipe|softpipe|basic render|software/i.test(n)) return 'minima';
  if (touch) return pouco || /Adreno \(TM\) ([2-5]\d\d|6[01]\d)\b|Mali-(4\d\d|T\d|G(31|51|52|57)\b)|PowerVR|SGX|Apple A([789]|10)\b/i.test(n) ? 'minima' : 'baixa';
  if (/Intel.*(GMA|HD Graphics)|Radeon.*\b(HD [2-7]\d{3}|R[2-5]\b)|GeForce (\d{3}M?\b|GT \d|9[1-4]0M|MX1)|Mali|Adreno|PowerVR/i.test(n)) return pouco ? 'minima' : 'baixa';
  return pouco ? 'baixa' : /Intel|Radeon(\(TM\)| )*(RX )?(Vega|Graphics)|GeForce (GTX? [4-7]\d\d\b|9\d0M|MX)/i.test(n) ? 'media' : 'alta';
}
const nivel = NIVEIS[pedido] ? pedido : NIVEIS[auto] ? auto : palpite(), Q = NIVEIS[nivel];
function escolhe(q){ guarda('pi-grafico', q); if (q === 'auto') guarda('pi-auto', ''); }
function desce(){ const i = ORDEM.indexOf(nivel); if (i > 2) return false; guarda('pi-auto', ORDEM[i+1]); if (pedido !== 'auto') guarda('pi-grafico', 'auto'); return true; } // próximo carregamento num nível abaixo
ren.shadowMap.enabled = Q.sombra > 0; ren.shadowMap.type = T.PCFSoftShadowMap;
{ // borda de sombra macia: mesmo filtro interpolado do Three.js, numa grade mais larga que a do mapa
  const c = T.ShaderChunk, k = 'shadowmap_pars_fragment', i = c[k].indexOf('SHADOWMAP_TYPE_PCF_SOFT'), j = c[k].indexOf('SHADOWMAP_TYPE_VSM', i);
  c[k] = c[k].slice(0, i) + c[k].slice(i, j).replace(/shadowMapSize/g, '(shadowMapSize*.55)') + c[k].slice(j);
}
const cena = new T.Scene(), cam = new T.PerspectiveCamera(65, 1, .1, 300);

// ---------- arquivos ----------
const feito = {};
function script(src){ return feito[src] || (feito[src] = new Promise((ok, no) => { const s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = () => { delete feito[src]; no(new Error(src)); }; document.head.append(s); })); }
const b64 = s => { const t = atob(s), a = new Uint8Array(t.length); for (let i=0;i<a.length;i++) a[i] = t.charCodeAt(i); return a; };
const infla = async s => new Uint8Array(await new Response(new Blob([b64(s)]).stream().pipeThrough(new DecompressionStream('deflate'))).arrayBuffer());
const DET = {}, suf = Q.leve ? '-leve' : '', GEO = {}, LEV = {}; // GEO: de perto; LEV: de longe ou em aparelho fraco
async function malha([nv, nf, nk, lo, hi, z]){ // desfaz a codificação de tools/blender/empacota.py
  const b = await infla(z), P = new Float32Array(nv*3), N = new Int8Array(nv*3), A = new Uint8Array(nv*4), M = nk > 4 ? new Uint8Array(nv) : null, I = new Uint16Array(nf*3), n3 = nf*3; let o = 0;
  for (let k=0;k<3;k++){ let v = 0; const e = (hi[k] - lo[k])/65535; for (let i=0;i<nv;i++){ v = (v + (b[o+i] | b[o+nv+i] << 8)) & 65535; P[i*3+k] = lo[k] + v*e; } o += 2*nv; }
  for (let k=0;k<3;k++){ let v = 0; for (let i=0;i<nv;i++){ v = (v + b[o+i]) & 255; N[i*3+k] = v; } o += nv; }
  for (let k=0;k<nk;k++){ let v = 0; for (let i=0;i<nv;i++){ v = (v + b[o+i]) & 255; if (k < 4) A[i*4+k] = v; else M[i] = v; } o += nv; }
  for (let i=0, topo=0;i<n3;i++){ const f = topo - (b[o+i] | b[o+n3+i] << 8); I[i] = f; if (f === topo) topo++; }
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(P, 3)); g.setAttribute('normal', new T.BufferAttribute(N, 3, true)); g.setAttribute('aAss', new T.BufferAttribute(A, 4, true));
  if (M) g.setAttribute('aM2', new T.BufferAttribute(M, 1, true)); g.setIndex(new T.BufferAttribute(I, 1)); return g;
}
async function modelos(aviso){
  const abre = async (arq, D, a, b) => { await script(`assets/${arq}.js`); const M = window.MALHAS, ks = Object.keys(M); delete window.MALHAS; let n = 0; for (const k of ks){ D[k] = await malha(M[k]); aviso(a + (b - a)*++n/ks.length); } };
  if (Q.micro){ await script('assets/detalhe.js'); [DET.cel, DET.tec] = await Promise.all([DETALHE.membrana, DETALHE.mucosa].map(i => figura(i, false, 2))); }
  await abre('modelos-leve', LEV, .12, Q.leve ? 1 : .3); if (Q.leve) Object.assign(GEO, LEV); else await abre('modelos', GEO, .6, 1);
  for (const g of new Set([GEO.e0, GEO.e1, LEV.e0, LEV.e1])) g.translate(0, -.24, 0); // fuso é mais fino que as outras células: desce até encostar no chão
}
// versão de longe: junta os vértices que caem no mesmo cubinho (n cubinhos no lado maior)
function resume(g, n){
  g.computeBoundingBox(); const b = g.boundingBox, tam = Math.max(b.max.x - b.min.x, b.max.y - b.min.y, b.max.z - b.min.z)/n, p = g.attributes.position, N = g.attributes.normal, A = g.attributes.aAss, M = g.attributes.aM2, id = new Map(), de = new Uint16Array(p.count), S = [];
  for (let i=0;i<p.count;i++){ const x = p.getX(i), y = p.getY(i), z = p.getZ(i), k = (Math.floor((x - b.min.x)/tam)*256 + Math.floor((y - b.min.y)/tam))*256 + Math.floor((z - b.min.z)/tam); let c = id.get(k); if (c === undefined){ id.set(k, c = S.length); S.push(new Float64Array(12)); } de[i] = c; const s = S[c]; s[0] += x; s[1] += y; s[2] += z; s[3] += N.getX(i); s[4] += N.getY(i); s[5] += N.getZ(i); for (let q=0;q<4;q++) s[6+q] += A.array[i*4+q]; s[10] += M ? M.array[i] : 0; s[11]++; }
  const m = S.length, P2 = new Float32Array(m*3), N2 = new Float32Array(m*3), A2 = new Uint8Array(m*4), M2 = new Uint8Array(m), I = []; S.forEach((s, i) => { const l = Math.hypot(s[3], s[4], s[5]) || 1; for (let q=0;q<3;q++){ P2[i*3+q] = s[q]/s[11]; N2[i*3+q] = s[3+q]/l; } for (let q=0;q<4;q++) A2[i*4+q] = s[6+q]/s[11]; M2[i] = s[10]/s[11]; });
  const ix = g.index.array; for (let i=0;i<ix.length;i+=3){ const a = de[ix[i]], c = de[ix[i+1]], d = de[ix[i+2]]; if (a !== c && c !== d && a !== d) I.push(a, c, d); }
  const r = new T.BufferGeometry(); r.setAttribute('position', new T.BufferAttribute(P2, 3)); r.setAttribute('normal', new T.BufferAttribute(N2, 3)); r.setAttribute('aAss', new T.BufferAttribute(A2, 4, true)); if (M) r.setAttribute('aM2', new T.BufferAttribute(M2, 1, true)); r.setIndex(I); return r;
}
function figura(src, srgb, rep){ return new Promise((ok, no) => { const i = new Image(); i.onload = () => { const t = new T.Texture(i); t.flipY = rep !== 2; if (srgb) t.colorSpace = T.SRGBColorSpace; t.wrapS = rep ? T.RepeatWrapping : T.ClampToEdgeWrapping; t.wrapT = rep === 2 ? T.RepeatWrapping : T.ClampToEdgeWrapping; t.generateMipmaps = true; t.minFilter = T.LinearMipmapLinearFilter; t.anisotropy = rep === 2 ? Math.min(Q.leve ? 4 : 16, ren.capabilities.getMaxAnisotropy()) : 1; t.needsUpdate = true; ok(t); }; i.onerror = no; i.src = src; }); }
const ORGAO = {}; // texturas prontas por órgão
async function orgao(k){
  if (ORGAO[k]) return ORGAO[k]; const o = {}; await script(`assets/fundo-${k}.js`); o.fundo = await figura(FUNDO[k], true, 1);
  if (k !== 'placa'){ await script(`assets/chao-${k}${suf}.js`); const d = CHAO[k]; [o.cor, o.nor] = await Promise.all([figura(d.cor, true, 2), figura(d.nor, false, 2)]); const h = await infla(d.alt); o.alt = new Float32Array(h.length/2).map((_, i) => d.lo + (h[2*i] | h[2*i+1] << 8)/65535*(d.hi - d.lo)); CHAO[k] = null; }
  FUNDO[k] = null; return ORGAO[k] = o;
}

// ---------- uniformes comuns e névoa ----------
const RAIO = 60;
const U = {uT:{value:0}, uFundo:{value:null}, uNevoa:{value:new V4(.02, 1.6, 5, 1)}, uCeu:{value:new C3(1, 1, 1)}, uSolM:{value:new V3(.4, .8, .3)}, uOnda:{value:new V4(0, 0, 0, 0)}, uOndaC:{value:new C3()}};
// a névoa usa a própria imagem de fundo (bem borrada) na direção do olhar: tudo que está longe se funde sem linha de horizonte
T.ShaderChunk.fog_pars_fragment = `#ifdef USE_FOG
uniform sampler2D uFundo; uniform vec4 uNevoa; uniform vec3 uCeu; varying float vFogDepth;
vec3 ceu(vec3 d, float l){ return textureLod(uFundo, vec2(atan(d.z, d.x)*.15915494 + .5, asin(clamp(d.y, -1., 1.))*.31830989 + .5), l).rgb*uCeu; }
#endif`;
T.ShaderChunk.fog_fragment = `#ifdef USE_FOG
{ vec3 dv = (vec4(-vViewPosition, 0.)*viewMatrix).xyz; float dd = length(dv); gl_FragColor.rgb = mix(gl_FragColor.rgb, ceu(dv/dd, uNevoa.z), 1. - exp(-pow(dd*uNevoa.x, uNevoa.y))); }
#endif`;
cena.fog = new T.Fog(0, 1, 100);

// ruído suave lido de um cubo pronto de 64³ (uma leitura de textura no lugar de oito sorteios por pixel)
const uRu = (() => { const N = 64, d = new Uint8Array(N*N*N); let x = 12345; for (let i=0;i<d.length;i++){ x = (x*1103515245 + 12345) & 0x7fffffff; d[i] = x >> 16 & 255; } const t = new T.Data3DTexture(d, N, N, N); t.format = T.RedFormat; t.wrapS = t.wrapT = t.wrapR = T.RepeatWrapping; t.minFilter = t.magFilter = T.LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true; return {value:t}; })();
U.uRu = uRu;
const RUIDO = `
precision highp sampler3D; uniform sampler3D uRu;
float h31(vec3 p){ p = fract(p*vec3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y)*p.z); }
float ru(vec3 p){ vec3 i = floor(p), f = p - i; return textureLod(uRu, (i + f*f*(3. - 2.*f) + .5)/64., 0.).r; }
float q2(float x){ return x*x; } // pow com base negativa é indefinido e alguns celulares devolvem valor inválido
`;
const VERT = `
#ifdef FIBRA
centroid varying float vPerto; // centroid: na borda do triângulo a distância não pode ser extrapolada
#endif
attribute vec4 aAss; varying vec4 vAss; varying vec3 vOb; uniform float uT; uniform vec3 uSolM;
#if defined(TECIDO) || defined(M2)
attribute float aM2; varying float vM2;
#endif
#ifdef CEL
varying vec3 vOc, vNo; uniform vec4 uMexe;
#endif
#ifdef MITO
uniform vec2 uRd; uniform vec4 uMt; // uRd: quanto a célula arredonda e o raio; uMt: direção e tamanho da ponte com a outra metade
#endif
#ifdef LOBOS
uniform vec4 uLob[24]; uniform float uLobR; varying float vLob; // lobos da massa: centro e estado (acima de zero incha, abaixo vira cratera)
#endif
#ifdef TUBO
float q2(float x){ return x*x; }
uniform vec3 pA, pB, pC; uniform vec4 uTu; uniform vec2 uPu; varying float vBase, vPu, vU; // uPu: grânulos que descem pelo tentáculo (posição, força)
vec3 bez(float u){ float w = 1. - u; vec3 p = w*w*pA + 2.*w*u*pC + u*u*pB; p.y += sin(u*6.28 + uT*5. + uTu.z)*.34*u*w; p.x += sin(u*5. - uT*3.4 + uTu.z*2.)*.22*u*w; return p; }
// base larga que nasce do corpo, haste que afina e ponta em ventosa
float grossura(float u){ float r = mix(uTu.x, uTu.y, pow(u, .75))*(1. + .1*sin(u*34. - uT*6. + uTu.z)*(1. - u)) + uTu.x*.62*(1. - smoothstep(.2, .95, u*uTu.w)) + uTu.y*1.05*exp(-q2((u - .955)/.05)) + .15*uPu.y*exp(-q2((u - uPu.x)/.075)); return r*sqrt(max(0., 1. - q2(clamp((u - .94)/.06, 0., 1.)))); }
#endif
`;
const FRAG = `
#ifdef FIBRA
centroid varying float vPerto;
#endif
varying vec4 vAss; varying vec3 vOb; uniform float uT; uniform vec3 uTrans, uBorda, uM1; uniform vec4 uAj; uniform float uEscD; // uAj: brilho da borda, potência, maciez da luz, micro-relevo
float gOc = 1., gEsp = 1.;
#ifdef TECIDO
uniform vec3 uAr; uniform float uMolha;
#endif
#if defined(TECIDO) || defined(M2)
varying float vM2; uniform vec3 uM2;
#endif
#ifdef CEL
varying vec3 vOc, vNo; uniform vec4 uNuc[7]; uniform int uNn; uniform vec3 uEsc, uNucC, uGrao; uniform float uCar, uMan; uniform vec2 uVer; uniform float uSem; uniform mat3 normalMatrix;
#endif
#ifdef MITO
uniform vec4 uPl, uFu; uniform vec3 uCe; // uPl: eixo da divisão e achatamento do núcleo; uFu: fuso, distância dos polos, cromatina condensada; uCe: centro do fuso
#endif
#if defined(VIDRO) || defined(GEL)
uniform vec2 uAlfa;
#endif
#ifdef TUBO
varying float vBase, vPu, vU;
#endif
#ifdef LOBOS
varying float vLob;
#endif
${RUIDO}
#ifdef MICRO
uniform sampler2D uDet;
// relevo fino projetado pelos três eixos: inclinação (xyz) e altura (w), sem costura e sem cintilar de longe
vec4 detalhe(vec3 p, vec3 n){ vec3 w = n*n; w *= w; w /= w.x + w.y + w.z; vec3 a = texture2D(uDet, p.zy).xyz*2. - 1., b = texture2D(uDet, p.xz).xyz*2. - 1., c = texture2D(uDet, p.xy).xyz*2. - 1.; return vec4(vec3(0., a.y, a.x)*w.x + vec3(b.x, 0., b.y)*w.y + vec3(c.x, c.y, 0.)*w.z, a.z*w.x + b.z*w.y + c.z*w.z); }
#endif
`;
// luz que atravessa a carne: o escuro da célula nunca fica preto e as partes finas acendem contra a luz
const LUZ = `
void RE_Direct_Vivo( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
  RE_Direct_Physical( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
  float nl = dot(geometryNormal, directLight.direction), w = clamp((nl + uAj.z)/(1. + uAj.z), 0., 1.);
  float tr = pow(clamp(dot(geometryViewDir, -normalize(directLight.direction + geometryNormal*.45)), 0., 1.), 2.5)*(1. - .75*gEsp);
  reflectedLight.directDiffuse += directLight.color*RECIPROCAL_PI*(material.diffuseColor*max(0., w*w - max(nl, 0.)) + uTrans*tr);
}
#undef RE_Direct
#define RE_Direct RE_Direct_Vivo
`;
const CORPO = `
{ vec3 cr = diffuseColor.rgb; float dcam = length(vViewPosition);
#ifdef FIBRA
  if (vPerto < 4.4) discard; // some perto da câmera; invisível não pode deixar profundidade para a oclusão e o foco
#endif
  vec4 as = clamp(vAss, 0., 1.); gOc = as.x; gEsp = 1. - as.y; // nas bordas a placa de vídeo extrapola: sem o limite nascem pixels inválidos (pretos)
  float vil = 0.;
#ifdef MICRO
  { float perto = smoothstep(40., 7., dcam);
#ifdef CEL
    vec3 n0 = normalize(vNo), q = vOb*uEscD + uSem;
#else
    vec3 n0 = normalize((vec4(normal, 0.)*viewMatrix).xyz), q = (cameraPosition - (vec4(vViewPosition, 0.)*viewMatrix).xyz)*uEscD;
#endif
    vec4 d1 = detalhe(q, n0), d2 = detalhe(q.zxy*2.7 + .37, n0); vec3 g = (d1.xyz + d2.zxy*.45)*uAj.w*perto; vil = (d1.w + .4*d2.w)*perto; n0 = normalize(n0 - g + dot(g, n0)*n0);
#ifdef CEL
    normal = normalize(normalMatrix*n0); }
#else
    normal = normalize((viewMatrix*vec4(n0, 0.)).xyz); }
#endif
#endif
  float nv = clamp(dot(normal, normalize(vViewPosition)), 0., 1.);
#ifdef CEL
  float gr = ru(vOb*5.1 + uSem); vec3 rd = normalize(vOb - vOc), no = normalize(vNo); rd = normalize(rd - no*.35);
  cr *= mix(.74, 1.1, as.z)*(.88 + .24*gr)*(1. + .16*vil); cr = mix(mix(cr, uTrans, .42), cr*.86, smoothstep(.05, .8, nv)); // borda fina e clara, miolo denso
  cr = mix(cr*cr*1.15, cr, smoothstep(.1, .85, gOc));
  cr = mix(cr, uTrans, (1. - gEsp)*.22);
#ifdef M2
  cr = mix(cr, uM2, clamp(vM2, 0., 1.)*.62);
#endif
  cr = mix(cr, uM1, as.w*.85);
#ifdef LOBOS
  { float ca = smoothstep(.08, .55, -vLob), qu = clamp(vLob, 0., 1.); cr = mix(cr, vec3(.3, .018, .05)*(.55 + .9*ru(vOb*11.)), ca*.88); gOc *= 1. - .4*ca; totalEmissiveRadiance += vec3(1., .32, .05)*qu*(.22 + .62*ru(vOb*7. - uT*1.6)); } // cratera: carne exposta; inchado: granzimas agindo
#endif
#ifdef TUBO
  cr = mix(cr, vec3(.95, .33, .03), min(1., vPu*1.1)); totalEmissiveRadiance += vec3(1., .3, .02)*vPu*.45; // grânulos passando
#endif
  // organelas logo abaixo da membrana (paralaxe) e núcleos por dentro
  cr *= 1. - .2*uVer.x*nv*smoothstep(.58, .8, ru((vOb + rd*.2)*8. + uSem));
  float nu = 0., bn = 0.; vec3 hn = vec3(0.);
  for (int i=0;i<7;i++){ if (i >= uNn) break; vec3 a = (vOb - uNuc[i].xyz)/uEsc, d = rd/uEsc;
#ifdef MITO
    a += uPl.xyz*dot(a, uPl.xyz)*uPl.w; d += uPl.xyz*dot(d, uPl.xyz)*uPl.w; // placa: esfera achatada no eixo da divisão
#endif
    d = normalize(d); float r = uNuc[i].w, b = dot(a, d), h = r*r - dot(a, a) + b*b; if (h <= 0.) continue; float s = sqrt(h), p = max(0., -b - s); float k = smoothstep(0., r*r*.32, h)*exp(-p*uVer.y)*step(b, s); if (k > nu){ nu = k; hn = a + d*(-b - s); bn = h/(r*r); } }
  if (nu > 0.){ vec3 q = normalize(hn*uEsc + 1e-4); float l = .62 + .55*clamp(dot(q, normalize(vec3(.3, .85, .25))), 0., 1.); vec3 cn = uNucC*l*(.84 + .32*ru(hn*9. + uSem)); cn *= 1. - .45*smoothstep(.66, .8, ru(hn*5.2 + uSem*3.)); nu *= uVer.x*smoothstep(.02, .55, nv);
#ifdef MITO
    cn = mix(cn, uNucC*2.6 + .05, (1. - smoothstep(.0, .42, bn))*.75*(1. - uFu.z)); // envelope nuclear: contorno claro
    { float bt = ru(hn*vec3(8., 9., 8.5) + uSem), cs = smoothstep(.13, .05, abs(bt - .5)); cn = mix(cn, mix(vec3(.10, .10, .42), vec3(.5, .74, 1.)*(.75 + .5*ru(hn*23.)), cs), uFu.z); nu *= mix(1., .5 + .5*cs, uFu.z); totalEmissiveRadiance += vec3(.16, .36, .8)*cs*nu*uFu.z*.6; } // cromossomos
#endif
    cr = mix(cr, cn, nu); }
#ifdef MITO
  if (uFu.x > 0.){ // fuso mitótico: feixes entre os dois polos, vistos por dentro da célula
    vec3 o = vOb - uCe, ax = uPl.xyz; float b = dot(rd, ax), q0 = max(0., (b*dot(o, ax) - dot(o, rd))/max(.08, 1. - b*b)); vec3 q = o + rd*q0; float x = dot(q, ax)/uFu.y, y = dot(q, normalize(cross(ax, rd) + 1e-4)), W = .5*sqrt(max(0., 1. - x*x)) + .015, n = y/W;
    float fx = smoothstep(.2, .02, abs(fract(n*5.5) - .5))*step(abs(x), 1.)*smoothstep(1., .8, abs(n)), po = exp(-(q2((abs(x) - 1.)*uFu.y) + y*y)*130.);
    totalEmissiveRadiance += (vec3(.14, .55, .30)*fx*.6 + vec3(.6, 1., .65)*po)*uFu.x*nv*(1. - nu*.8); }
#endif
#ifdef GRAO
  { float b = 0.; for (int k=0;k<3;k++){ vec3 q = (vOb + rd*(.1 + .16*float(k)))*5.2 + float(k)*3.7, i = floor(q), f = fract(q) - .5; float h = h31(i + 7.); f -= (vec3(h31(i + 1.), h31(i + 2.), h31(i + 3.)) - .5)*.5; f -= rd*dot(f, rd); float l = length(f), w = (.05 + .1*fract(h*17.))*(1. + .45*uCar); b += (smoothstep(w, w*.5, l) + .3*smoothstep(w*2.4, 0., l))*step(.6 - .5*uCar, h)*(.75 + .25*sin(uT*(1.6 + 2.*uCar) + h*40.)); }
    totalEmissiveRadiance += uGrao*b*nv*nv*(1. - nu*.6*(1. - .5*uCar))*(.5 + .5*gOc); }
#endif
#ifdef MANTO
  { float w = ru(vOb*2.7 + vec3(0., -uT*.4, uSem)), v = ru(vOb*4.6 + vec3(uT*.22, w*1.7, 0.));
#ifdef TUBO
    float k = smoothstep(-.1, .1, uMan*3. - 1.5 + vU + (w - .5)*.5);
#else
    float k = smoothstep(-.1, .1, uMan*3. - 1.75 - vOb.y + (w - .5)*.7);
#endif
    float ve = smoothstep(.1, 0., abs(v - .5)), bo = k*(1. - k)*4.; vec3 o = mix(vec3(.30, .03, .002), vec3(.86, .19, .012), smoothstep(.2, .75, gOc)*(.45 + .55*as.z)); o = mix(o, vec3(1., .46, .07), ve*.75);
    cr = mix(cr, o, k*.96); totalEmissiveRadiance = mix(totalEmissiveRadiance, vec3(.95, .25, .02)*(.05 + ve*.32), k) + vec3(1., .35, .04)*bo*.55; }
#endif
#ifdef VIDRO
  diffuseColor.a = max(mix(uAlfa.x, uAlfa.y, pow(1. - nv, 1.7)), nu*.6);
#endif
#endif
#ifdef TECIDO
  float m2 = clamp(vM2, 0., 1.); cr = mix(cr*uAr, cr, smoothstep(.1, .85, gOc)); cr *= mix(.86, 1.08, as.z)*(1. + .1*vil); cr = mix(cr, uM1, as.w*.6); cr = mix(cr, uM2, m2*.8); roughnessFactor = mix(roughnessFactor, .2, m2*uMolha);
#endif
#ifdef FIBRA
  cr *= .9 + .1*sin(vOb.y*26.); cr = mix(cr*uTrans, cr, smoothstep(.1, .9, gOc));
#endif
#ifdef GEL
  diffuseColor.a = mix(uAlfa.x, uAlfa.y, pow(1. - nv, 2.));
#endif
  diffuseColor.rgb = cr;
#ifdef USE_FOG
  vec3 vm = (vec4(normalize(-vViewPosition), 0.)*viewMatrix).xyz, nm = (vec4(normal, 0.)*viewMatrix).xyz; // borda recebe a luz do cenário atrás dela
  totalEmissiveRadiance += (uBorda + ceu(normalize(vm - nm*.6), 4.)*.55)*pow(1. - nv, uAj.y)*uAj.x*(.35 + .65*gOc);
#endif
}
`;
function patch(sh){
  const o = this.userData; Object.assign(sh.uniforms, U, o.u); let v = sh.vertexShader, f = sh.fragmentShader;
  v = v.replace('#include <common>', '#include <common>\n' + VERT);
  if (this.defines.TUBO !== undefined) v = v.replace('#include <beginnormal_vertex>', `float u_ = position.x; vec3 T_ = normalize(bez(min(1., u_ + .012)) - bez(max(0., u_ - .012))), B_ = cross(pA - pC, pB - pC); if (dot(B_, B_) < 1e-4) B_ = cross(T_, vec3(.01, 1., .02)); B_ = normalize(B_ - T_*dot(B_, T_)); vec3 N_ = cross(B_, T_);
    vec3 objectNormal = N_*position.y + B_*position.z; vec3 tuP = bez(u_) + objectNormal*grossura(u_); float ua = max(0., u_ - .008), ub = min(1., u_ + .008); objectNormal = normalize(objectNormal - T_*clamp((grossura(ub) - grossura(ua))/max(1e-4, distance(bez(ub), bez(ua))), -8., 8.)); vBase = u_*uTu.w; vU = u_; vPu = uPu.y*exp(-q2((u_ - uPu.x)/.09));`);
  if (this.defines.LOBOS !== undefined) v = v.replace('#include <beginnormal_vertex>', `vec3 objectNormal = normal, lobP = position; vLob = 0.;
  { float r = length(position), kc = 0., ki = 0.; vec3 u = position/r, gc = vec3(0.), gi = vec3(0.); // tudo medido pela direção a partir do centro: a superfície afunda ou incha sem dobrar
    for (int i=0;i<24;i++){ float w = uLob[i].w; if (w == 0.) continue; vec3 c = uLob[i].xyz; float q = 1. - dot(u - c, u - c)/(uLobR*uLobR); if (q <= 0.) continue; float k = abs(w)*q*q*(3. - 2.*q); vec3 g = c - u*dot(u, c); g *= abs(w)*6.*q*(1. - q)*2./(r*uLobR*uLobR); if (w > 0.){ ki += k; gi += g; } else if (k > kc){ kc = k; gc = g; } }
    float rt = .6 + .22*(r - 1.), s = 1. + kc*(rt/r - 1.) + .17*ki; vec3 g = gc*(rt/r - 1.) - kc*position*(rt - .22*r)/(r*r*r) + gi*.17; vLob = ki - kc;
    lobP = position*s; objectNormal = normalize(objectNormal*(s + dot(g, position)) - g*dot(position, objectNormal)); }`);
  if (this.defines.MITO !== undefined) v = v.replace('#include <beginnormal_vertex>', `vec3 objectNormal = normal, mitP = position;
  if (uRd.x > 0.){ vec3 u = normalize(position); mitP = mix(position, u*uRd.y, uRd.x); objectNormal = normalize(mix(normal, u, uRd.x)); } // a célula arredonda para se dividir
  if (uMt.w > 0.){ float s = dot(mitP, uMt.xyz), w = smoothstep(.1, 1., s/uRd.y); mitP = uMt.xyz*(s + uMt.w*w*w) + (mitP - uMt.xyz*s)*(1. - .8*w*min(1., uMt.w*2.5)); objectNormal = normalize(objectNormal - uMt.xyz*dot(objectNormal, uMt.xyz)*w*.8*min(1., uMt.w*2.5)); } // ponte entre as filhas`);
  v = v.replace('#include <begin_vertex>', `vec3 transformed = ${this.defines.TUBO !== undefined ? 'tuP' : this.defines.LOBOS !== undefined ? 'lobP' : this.defines.MITO !== undefined ? 'mitP' : 'position'}; vAss = aAss; vOb = transformed;
#ifdef MITO
  vAss.x = mix(vAss.x, 1., uRd.x*.85);
#endif
#if defined(TECIDO) || defined(M2)
  vM2 = aM2;
#endif
#ifdef CEL
#ifndef TUBO
  transformed += objectNormal*uMexe.x*(sin(dot(position, vec3(1.7, 2.3, 1.9))*uMexe.y + uT*1.7 + uMexe.z) + .6*sin(dot(position, vec3(-2.1, 1.3, 2.6))*uMexe.y - uT*1.15 + uMexe.z*1.7));
#endif
  vNo = objectNormal; vec3 m0 = modelMatrix[0].xyz; vOc = (transpose(mat3(modelMatrix))*(cameraPosition - modelMatrix[3].xyz))/dot(m0, m0);
#endif`);
  v = v.replace('#include <shadowmap_vertex>', `#include <shadowmap_vertex>
#if defined(CEL) && defined(USE_SHADOWMAP) && NUM_DIR_LIGHT_SHADOWS > 0
  vDirectionalShadowCoord[0] = directionalShadowMatrix[0]*(worldPosition + vec4(uSolM*uMexe.w, 0.)); // recebe sombra dos outros, não de si mesma: a luz atravessa
#endif`);
  f = f.replace('#include <common>', '#include <common>\n' + FRAG).replace('#include <lights_physical_pars_fragment>', '#include <lights_physical_pars_fragment>\n' + LUZ).replace('#include <emissivemap_fragment>', CORPO);
  f = f.replace('#include <aomap_fragment>', `{ vec3 oc = pow(vec3(gOc), vec3(.8, 1.1, 1.05)); reflectedLight.indirectDiffuse *= oc; reflectedLight.indirectSpecular *= gOc*gOc; reflectedLight.directDiffuse *= mix(vec3(1.), oc, .5); reflectedLight.directSpecular *= gOc; }`);
  if (this.defines.TUBO !== undefined) f = f.replace('#include <opaque_fragment>', 'gl_FragColor = vec4(outgoingLight, smoothstep(.2, .46, vBase + .1*(fract(52.9829189*fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))) - .5)));');
  if (this.defines.FIBRA !== undefined) f = f.replace('#include <opaque_fragment>', 'gl_FragColor = vec4(outgoingLight, smoothstep(4.2, 6.4, vPerto));'), v = v.replace('#include <project_vertex>', '#include <project_vertex>\n vPerto = length(mvPosition.xyz);');
  if (this.transparent) f = f.replace('#include <opaque_fragment>', 'outgoingLight += (totalSpecular + totalEmissiveRadiance)*(1./max(diffuseColor.a, .2) - 1.)*.6;\n#include <opaque_fragment>');
  sh.vertexShader = v; sh.fragmentShader = f;
}
const cor = c => c instanceof C3 ? c.clone() : new C3(c), sobre = (c, k) => { const a = cor(c), h = {}; a.getHSL(h); return a.setHSL(h.h, Math.min(1, h.s*1.05), Math.min(.9, h.l*k)); };
function mat(def, props, u){
  const m = new T.MeshStandardMaterial(Object.assign({roughness:.42, envMapIntensity:envK}, props)); Object.assign(m.defines, def, Q.micro ? {MICRO:''} : {});
  m.userData = {u:Object.assign({uTrans:{value:cor(props.color || 0xffffff)}, uBorda:{value:new C3(0)}, uM1:{value:cor(0xffffff)}, uAj:{value:new V4(.5, 2.6, .55, .3)}, uEscD:{value:.35}, uDet:{value:def.CEL === undefined ? DET.tec : DET.cel}}, u)}; m.onBeforeCompile = patch; return m;
}
const nuc7 = () => [...Array(7)].map(() => new V4(0, 0, 0, .001));
// célula viva: cor da membrana, luz que atravessa, borda, núcleo por dentro
function cel(o){
  const c = cor(o.cor), n = nuc7(); (o.nucleos || [[0,0,0,.42]]).forEach((a, i) => n[i].fromArray(a));
  return mat(Object.assign({CEL:''}, o.vidro ? {VIDRO:''} : {}, o.tubo ? {TUBO:''} : {}, o.graos ? {GRAO:''} : {}, o.lobos ? {LOBOS:''} : {}, o.manto ? {MANTO:''} : {}, o.mito ? {MITO:''} : {}, o.m2 !== undefined ? {M2:''} : {}), Object.assign({color:c, roughness:o.asp === undefined ? .37 : o.asp}, o.vidro ? {transparent:true} : {}, o.props), {
    uTrans:{value:cor(o.trans || sobre(c, 1.5))}, uBorda:{value:cor(o.borda || sobre(c, 1.35)).multiplyScalar(o.bk === undefined ? .3 : o.bk)}, uM1:{value:cor(o.m1 || 0xffffff)}, uAj:{value:new V4(o.rk || .7, o.rp || 2.6, .6, o.micro === undefined ? .42 : o.micro)}, uEscD:{value:o.det || .5}, uGrao:{value:cor(o.graos || 0)}, uCar:{value:0}, uMan:{value:0}, uM2:{value:cor(o.m2 || 0)},
    uMexe:{value:new V4(o.mexe === undefined ? .022 : o.mexe, o.freq || 1.6, Math.random()*30, o.desl || 2.6)}, uNuc:{value:n}, uNn:{value:(o.nucleos || [0]).length}, uEsc:{value:new V3(...(o.esc || [1,1,1]))}, uNucC:{value:cor(o.nuc || 0x2c1050)}, uVer:{value:new V2(o.ver === undefined ? .7 : o.ver, o.fundo || 1.5)}, uSem:{value:Math.random()*20}, uAlfa:{value:new V2(.16, .8)},
    ...(o.mito ? {uPl:{value:new V4(1, 0, 0, 0)}, uFu:{value:new V4(0, 1, 0, 0)}, uCe:{value:new V3()}, uRd:{value:new V2(o.liso || 0, o.raio || .98)}, uMt:{value:new V4(1, 0, 0, 0)}} : {}), ...(o.tubo ? {pA:{value:new V3()}, pB:{value:new V3()}, pC:{value:new V3()}, uTu:{value:new V4(.3, .1, 0, 1)}, uPu:{value:new V2(0, 0)}} : {}), ...(o.lobos ? {uLob:{value:[...Array(24)].map(() => new V4())}, uLobR:{value:.34}} : {})});
}
const tecido = o => mat({TECIDO:''}, Object.assign({color:cor(o.cor), roughness:o.asp || .5}, o.props), {uTrans:{value:cor(o.trans || sobre(o.cor, 1.3))}, uM1:{value:cor(o.m1 || 0x6a4080)}, uM2:{value:cor(o.m2 || 0xffffff)}, uAr:{value:cor(o.sulco || 0x9a5a60)}, uMolha:{value:o.molha || 0}, uAj:{value:new V4(o.rk || .1, 3, .5, o.micro === undefined ? .34 : o.micro)}, uEscD:{value:o.det || .34}});
const simples = (c, props, u) => mat({}, Object.assign({color:cor(c)}, props), Object.assign({uAj:{value:new V4(.5, 2.6, .55, .12)}}, u));
const colageno = () => mat({FIBRA:''}, {color:cor(0xf0e2d6), roughness:.42, transparent:true}, {uTrans:{value:cor(0xc49a8c)}, uAj:{value:new V4(.55, 2.2, .6, .1)}, uEscD:{value:.7}});
function basico(g){ const n = g.attributes.position.count, a = new Uint8Array(n*4); for (let i=0;i<n;i++) a.set([255, 120, 128, 0], i*4); g.setAttribute('aAss', new T.BufferAttribute(a, 4, true)); return g; }

// ---------- tentáculo: tubo inteiro calculado na placa de vídeo a partir de três pontos ----------
const geoTubo = (() => { const S = Q.leve ? 28 : 56, R = Q.leve ? 9 : 16, P = [], I = []; for (let i=0;i<=S;i++) for (let j=0;j<R;j++){ const a = j/R*Math.PI*2; P.push(Math.pow(i/S, .9), Math.cos(a), Math.sin(a)); if (i < S){ const p = i*R + j, q = i*R + (j+1)%R; I.push(p, q, p+R, q, q+R, p+R); } }
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(new Float32Array(P), 3)); g.setAttribute('normal', new T.BufferAttribute(new Float32Array(P.length), 3)); g.setIndex(I); return basico(g); })();
function tubo(o){
  const m = cel(Object.assign({tubo:1, nucleos:[], mexe:0, desl:2}, o)); m.alphaToCoverage = true; const k = new T.Mesh(geoTubo, m); k.frustumCulled = false; k.visible = false; k.castShadow = k.receiveShadow = Q.sombra > 0;
  const d = new T.MeshDepthMaterial({depthPacking:T.RGBADepthPacking}); d.onBeforeCompile = sh => { Object.assign(sh.uniforms, U, m.userData.u); sh.vertexShader = '#define TUBO\n' + sh.vertexShader.replace('#include <common>', '#include <common>\n' + VERT).replace('#include <begin_vertex>', `float u_ = position.x; vec3 T_ = normalize(bez(min(1., u_ + .012)) - bez(max(0., u_ - .012))), B_ = cross(pA - pC, pB - pC); if (dot(B_, B_) < 1e-4) B_ = cross(T_, vec3(.01, 1., .02)); B_ = normalize(B_ - T_*dot(B_, T_)); vec3 transformed = bez(u_) + (cross(B_, T_)*position.y + B_*position.z)*grossura(u_);`); }; k.customDepthMaterial = d;
  k.poe = (a, b, c, r0, r1, f) => { const u = m.userData.u; k.visible = true; u.pA.value.copy(a); u.pB.value.copy(b); u.pC.value.copy(c); u.uTu.value.set(r0, r1, f, (a.distanceTo(c) + c.distanceTo(b) + a.distanceTo(b))*.5); }; k.pulso = (u, f) => m.userData.u.uPu.value.set(u, f); return k;
}

// ---------- vaso: parede translúcida com células endoteliais ----------
function vaso(lado){
  const m = mat({VASO:''}, {color:cor(0x9c1226), roughness:.3, transparent:true, depthWrite:false, side:lado}, {uTrans:{value:cor(0xe0303c)}, uBorda:{value:cor(0xff5a68).multiplyScalar(.22)}, uAj:{value:new V4(.45, 2.4, .7, 0)}});
  m.onBeforeCompile = function(sh){ patch.call(this, sh); sh.vertexShader = sh.vertexShader.replace('void main() {', 'varying vec2 vUvv;\nvoid main() { vUvv = uv;'); sh.fragmentShader = sh.fragmentShader.replace('void main() {', 'varying vec2 vUvv;\nvoid main() {').replace('float nv = clamp(', `float fl = vUvv.y*9. + floor(vUvv.x*30.)*.5; vec2 ce = vec2(fract(vUvv.x*30.) - .5, fract(fl) - .5); float ne = 1. - smoothstep(.12, .3, length(ce*vec2(.75, 1.)));
  cr = mix(cr, vec3(.2, .02, .09), ne*.45);
  float nv = clamp(`).replace('diffuseColor.rgb = cr;', 'diffuseColor.rgb = cr; diffuseColor.a = (mix(.36, .94, pow(1. - nv, 1.4)) + ne*.1)*smoothstep(.6, 5., dcam);'); };
  m.customProgramCacheKey = () => 'vaso'; return m;
}

// ---------- chão ----------
const geoLad = {};
function ladrilho(alt, n){ // grade n x n com relevo e saia para esconder a emenda entre níveis de detalhe
  const G = 128, L = 32, m = n + 3, P = new Float32Array(m*m*3), I = new Uint16Array((m-1)*(m-1)*6), h = (u, v) => { const x = u*G, y = v*G, i = Math.floor(x), j = Math.floor(y), a = x - i, b = y - j, q = (i, j) => alt[(j % G)*G + i % G]; return (q(i,j)*(1-a) + q(i+1,j)*a)*(1-b) + (q(i,j+1)*(1-a) + q(i+1,j+1)*a)*b; }; let o = 0;
  for (let j=0;j<m;j++) for (let i=0;i<m;i++){ const a = Math.min(n, Math.max(0, i-1))/n, b = Math.min(n, Math.max(0, j-1))/n, s = i === 0 || j === 0 || i === m-1 || j === m-1 ? 1.4 : 0; P.set([(a-.5)*L, h(a, b) - s, (b-.5)*L], (j*m+i)*3); if (i < m-1 && j < m-1){ const k = j*m+i; I.set([k, k+m, k+1, k+1, k+m, k+m+1], o); o += 6; } }
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(P, 3)); g.setAttribute('normal', new T.BufferAttribute(new Float32Array(P.length).map((_, i) => i%3 === 1 ? 1 : 0), 3)); g.setIndex(new T.BufferAttribute(I, 1)); g.boundingSphere = new T.Sphere(new V3(0, 0, 0), 26); return g;
}
const BORDA = `
float borda(vec2 p){ float r = length(p), k = max(0., (r - ${(RAIO+1).toFixed(1)})/44.), a = atan(p.y, p.x); return 27.*pow(k, 1.45)*(1. + .3*sin(a*5. + 1.3) + .17*sin(a*11. + .4)); }
`;
function borda(x, z){ const r = Math.hypot(x, z), k = Math.max(0, (r - RAIO - 1)/44), a = Math.atan2(z, x); return 27*k**1.45*(1 + .3*Math.sin(a*5 + 1.3) + .17*Math.sin(a*11 + .4)); }
const luzM = (fs, c) => new T.ShaderMaterial({transparent:true, depthWrite:false, blending:T.AdditiveBlending, side:T.DoubleSide, uniforms:{uC:{value:cor(c)}, uA:{value:1}, uT:U.uT}, vertexShader:'varying vec3 n, v; varying vec2 q; void main(){ vec4 m = modelViewMatrix*vec4(position, 1.); n = normalMatrix*normal; v = -m.xyz; q = uv; gl_Position = projectionMatrix*m; }', fragmentShader:'uniform vec3 uC; uniform float uA, uT; varying vec3 n, v; varying vec2 q; void main(){ float k; ' + fs + ' gl_FragColor = vec4(uC*uA*k, 1.); }'});
// coluna de luz: cheia no meio, macia na beirada
const feixe = (c, r, h) => new T.Mesh(new T.CylinderGeometry(r, r, h, 48, 1, true).translate(0, h/2, 0), luzM('float w = abs(dot(normalize(n), normalize(v))); k = w*w*(1. - smoothstep(.35, 1., q.y))*(.88 + .12*sin(q.y*70. - uT*14.));', c));
// marca no chão de raio 1: aro mais cortina curta, visível em qualquer relevo
function anel(c){ const g = new T.Group(), m = luzM('k = pow(1. - q.y, 2.5)*1.4;', c), d = luzM('float r = length(q - .5)*2.; k = (smoothstep(.8, .97, r)*(1. - smoothstep(.97, 1., r))*1.6 + .13*r*r)*step(r, 1.);', c); d.uniforms.uA = m.uniforms.uA; const a = new T.Mesh(new T.CylinderGeometry(1, 1, 1.6, 64, 1, true).translate(0, .8, 0), m), b = new T.Mesh(new T.PlaneGeometry(2, 2).rotateX(-Math.PI/2).translate(0, .45, 0), d); g.add(a, b); g.uA = m.uniforms.uA; g.livra = () => [a, b].forEach(x => { x.geometry.dispose(); x.material.dispose(); }); return g; }
let espU = null, espRT = null; const espC = new T.PerspectiveCamera(); // reflexo da placa
function chao(k, macro){ espU = null;
  const o = ORGAO[k], c = CLIMA[k], grupo = new T.Group(), n = Q.leve ? [40, 20, 8] : [128, 48, 12];
  const u = {uCor:{value:o.cor}, uNor:{value:o.nor}, uMac:{value:macro}, uHip:{value:cor(0x9c93cf)}, uOxi:{value:cor(0xfff3ee)}, uChao:{value:new V3(...c.chao)}, uTrans:{value:cor(c.carne)}, uAj:{value:new V4(0, 3, .45, k === 'colon' ? 1 : 0)}, uDet:{value:DET.tec}}; // .w: boca de cripta escurece lisa, sem a textura esticada na parede
  const m = new T.MeshStandardMaterial({roughness:.5, envMapIntensity:envK}); if (Q.micro) m.defines.MICRO = '';
  m.onBeforeCompile = sh => { Object.assign(sh.uniforms, U, u);
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW; varying vec2 vInc;' + BORDA).replace('#include <begin_vertex>', 'vec3 transformed = position; vW = (modelMatrix*vec4(position, 1.)).xyz; float b0 = borda(vW.xz); vInc = vec2(borda(vW.xz + vec2(.5, 0.)) - b0, borda(vW.xz + vec2(0., .5)) - b0)*2.; transformed.y += b0;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vW; varying vec2 vInc; uniform sampler2D uCor, uNor, uMac; uniform vec3 uHip, uOxi, uChao, uTrans; uniform vec4 uAj; float gEsp = .8;\n#ifdef MICRO\nuniform sampler2D uDet;\n#endif').replace('#include <lights_physical_pars_fragment>', '#include <lights_physical_pars_fragment>\n' + LUZ)
      .replace('#include <map_fragment>', 'vec2 uc = vW.xz/32. + .5; vec3 tn = texture2D(uNor, uc).xyz*2. - 1., mc = texture2D(uMac, vW.xz/220. + .5).rgb; float lz = tn.z*.5 + .5, dt = 1., po = uAj.w*smoothstep(-.08, -.42, vW.y); tn.xy *= 1. - po; lz = mix(lz, .16, po);\n#ifdef MICRO\n { vec3 a = texture2D(uDet, vW.xz*.3).xyz*2. - 1., b = texture2D(uDet, vW.zx*.83 + .4).xyz*2. - 1.; float k = smoothstep(34., 5., length(vViewPosition)); tn.xy -= (a.xy + b.yx*.4)*.15*k*(1. - dot(tn.xy, tn.xy)); dt += (a.z + .4*b.z)*.07*k; }\n#endif\n diffuseColor.rgb *= dt* texture2D(uCor, uc).rgb*mix(uHip, uOxi, mc.r)*(.86 + .28*mc.g); diffuseColor.rgb = mix(diffuseColor.rgb, uTrans*.3, po*.9);')
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = mix(uChao.y, uChao.x, lz) + .12*mc.b;').replace('#include <aomap_fragment>', '{ float oc = smoothstep(.12, .8, lz); reflectedLight.indirectDiffuse *= .25 + .75*oc; reflectedLight.indirectSpecular *= oc; reflectedLight.directDiffuse *= .4 + .6*oc; reflectedLight.directSpecular *= oc; }')
      .replace('#include <normal_fragment_maps>', 'float ny = sqrt(max(.05, 1. - dot(tn.xy, tn.xy))); normal = normalize((viewMatrix*vec4(tn.x*uChao.z - vInc.x*ny, ny, tn.y*uChao.z - vInc.y*ny, 0.)).xyz);'); };
  if (geoLad.k !== k){ (geoLad.g || []).forEach(g => g.dispose()); geoLad.k = k; geoLad.g = n.map(a => ladrilho(o.alt, a)); }
  for (let i=-3;i<=3;i++) for (let j=-3;j<=3;j++){ if (Math.hypot(i, j)*32 > 118) continue; const q = new T.Mesh(geoLad.g[2], m); q.position.set(i*32, 0, j*32); q.receiveShadow = Q.sombra > 0; grupo.add(q); }
  grupo.userData.lod = p => { for (const q of grupo.children){ const d = Math.max(Math.abs(q.position.x - p.x), Math.abs(q.position.z - p.z)) - 16; q.geometry = geoLad.g[d < 14 ? 0 : d < 44 ? 1 : 2]; } };
  return grupo;
}
// placa: plástico liso cor do meio de cultura, com reflexo das células e luz dançando de leve
function plastico(){
  const m = new T.MeshStandardMaterial({color:cor(0x9c7792), roughness:.34, metalness:0, envMapIntensity:envK}), u = espU = {uTrans:{value:cor(0xd890b4)}, uAj:{value:new V4(0, 3, .4, 0)}, uEsp:{value:null}, uEspM:{value:new T.Matrix4()}}; if (Q.prof) m.defines.ESPELHO = '';
  m.onBeforeCompile = sh => { Object.assign(sh.uniforms, U, u); delete sh.uniforms.o; sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW;').replace('#include <begin_vertex>', 'vec3 transformed = position; vW = (modelMatrix*vec4(position, 1.)).xyz;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vW; uniform float uT; uniform vec3 uTrans; uniform vec4 uAj; uniform sampler2D uEsp; uniform mat4 uEspM; float gEsp = .7;' + RUIDO).replace('#include <lights_physical_pars_fragment>', '#include <lights_physical_pars_fragment>\n' + LUZ)
      .replace('#include <map_fragment>', 'float r = length(vW.xz), cq = pow(1. - abs(ru(vec3(vW.xz*.22, uT*.11)) - ru(vec3(vW.xz*.22 + 7., uT*.09 + 3.))), 9.); diffuseColor.rgb *= .84 + .3*cq + .14*ru(vec3(vW.xz*.07, 1.)); diffuseColor.rgb *= 1. - .3*(smoothstep(57.2, 57.6, r) - smoothstep(58.2, 58.6, r));')
      .replace('#include <opaque_fragment>', `
#ifdef ESPELHO
  { float nv = clamp(dot(normal, normalize(vViewPosition)), 0., 1.), F = .07 + .7*pow(1. - nv, 3.2); vec4 rp = uEspM*vec4(vW, 1.); vec2 on = vec2(ru(vec3(vW.xz*.9, uT*.25)), ru(vec3(vW.zx*.9 + 9., uT*.22))) - .5; vec3 rf = textureLod(uEsp, rp.xy/rp.w + on*.012, 1.6).rgb; outgoingLight = mix(outgoingLight - reflectedLight.indirectSpecular, min(rf, vec3(6.)), F); }
#endif
#include <opaque_fragment>`); };
  const q = new T.Mesh(new T.CircleGeometry(RAIO + .2, 96).rotateX(-Math.PI/2), m); q.receiveShadow = Q.sombra > 0; u.o = q; return q;
}
const gel = (c, a, b, props) => mat({GEL:''}, Object.assign({color:cor(c), roughness:.08, transparent:true, depthWrite:false}, props), {uTrans:{value:cor(c)}, uBorda:{value:cor(0xffffff).multiplyScalar(.12)}, uAlfa:{value:new V2(a, b)}, uAj:{value:new V4(.35, 2.6, .6, 0)}});

// ---------- céu, luz e clima de cada órgão ----------
const CLIMA = { // ceu: tinta sobre o panorama, que também é a cor da névoa (fundo escuro e frio, chão claro e quente)
  colon:{sol:0xffe6d2, solI:4.1, dir:[.5,.78,.38], ceu:[.36,.21,.36], nevoa:[.0165, 1.7], env:.5, contra:0xc9a0ff, contraI:.8, chao:[.42,.7,.8], carne:0xc8505a, tom:[1.02,.99,1.02], sat:1.02, raio:.05},
  figado:{sol:0xffdcb4, solI:4.2, dir:[-.45,.8,.4], ceu:[.36,.2,.22], nevoa:[.0175, 1.7], env:.5, contra:0xffa088, contraI:.8, chao:[.4,.62,.85], carne:0xb03a2c, tom:[1.02,.99,.99], sat:.98, raio:.05},
  pulmao:{sol:0xfff2e6, solI:3.7, dir:[.35,.85,-.35], ceu:[.36,.42,.6], nevoa:[.018, 1.6], env:.6, contra:0xa8d4ff, contraI:1., chao:[.45,.7,.8], carne:0xe08a90, tom:[1.0,1.0,1.02], sat:1.04, raio:.045},
  peritonio:{sol:0xffeac4, solI:3.7, dir:[-.4,.8,-.42], ceu:[.36,.27,.24], nevoa:[.0165, 1.7], env:.55, contra:0xffc09a, contraI:.8, chao:[.34,.55,.9], carne:0xd8884c, tom:[1.01,1.0,.99], sat:1., raio:.05},
  placa:{sol:0xfff6ee, solI:3.2, dir:[.4,.85,.3], ceu:[.3,.2,.42], nevoa:[.0105, 2.0], env:.7, contra:0x9ab8ff, contraI:1.4, chao:[.2,.2,1], carne:0xf0b8cc, tom:[1.0,1.0,1.01], sat:1.05, raio:0},
};
const ceuM = new T.ShaderMaterial({side:T.BackSide, depthWrite:false, depthTest:false, uniforms:{uFundo:U.uFundo, uCeu:U.uCeu, uL:{value:.6}}, vertexShader:'varying vec3 d; void main(){ d = position; vec4 p = projectionMatrix*vec4(mat3(modelViewMatrix)*position, 1.); gl_Position = p.xyww; }',
  fragmentShader:'uniform sampler2D uFundo; uniform vec3 uCeu; uniform float uL; varying vec3 d; void main(){ vec3 n = normalize(d); gl_FragColor = vec4(textureLod(uFundo, vec2(atan(n.z, n.x)*.15915494 + .5, asin(clamp(n.y, -1., 1.))*.31830989 + .5), uL).rgb*uCeu, 1.); }'});
const ceuObj = new T.Mesh(new T.SphereGeometry(10, 48, 32), ceuM); ceuObj.frustumCulled = false; ceuObj.renderOrder = -10; cena.add(ceuObj);
const sol = new T.DirectionalLight(0xffffff, 2.6), contra = new T.DirectionalLight(0xffffff, 1), hemi = new T.HemisphereLight(0xfff0f0, 0x603040, .12); cena.add(sol, sol.target, contra, hemi);
if (Q.sombra){ sol.castShadow = true; const s = sol.shadow; s.mapSize.set(Q.sombra, Q.sombra); const e = 36; Object.assign(s.camera, {left:-e, right:e, top:e, bottom:-e, near:10, far:150}); s.camera.updateProjectionMatrix(); s.bias = -.001; s.normalBias = .08; }
const luzP = Q.luzP ? new T.PointLight(0x35b8e8, 14, 15, 1.7) : null; if (luzP) cena.add(luzP);
let pmrem = null, envRT = null, clima = CLIMA.colon, envK = .4; // envK: força da luz ambiente do órgão atual
function ambiente(k){ // luz ambiente e reflexos vêm do fundo do órgão mais painéis macios de estúdio
  const c = clima = CLIMA[k], d = new V3(...c.dir).normalize(); U.uFundo.value = ORGAO[k].fundo; U.uNevoa.value.set(c.nevoa[0], c.nevoa[1], 5, 1); U.uCeu.value.setRGB(...c.ceu); U.uSolM.value.copy(d);
  sol.color.set(c.sol); sol.intensity = c.solI; contra.color.set(c.contra); contra.intensity = c.contraI; contra.position.set(-d.x*40, 14, -d.z*40); hemi.groundColor.set(c.carne); hemi.color.set(c.sol);
  const s = new T.Scene(), e = new T.Mesh(ceuObj.geometry, ceuM); e.renderOrder = -10; e.frustumCulled = false; s.add(e); const p = (x, y, z, w, h, q, i) => { const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({color:new C3(q).multiplyScalar(i), side:T.DoubleSide})); m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m); };
  p(d.x*7, d.y*7, d.z*7, 5, 5, c.sol, 9); p(-d.x*7.5, 2.5, -d.z*7.5, 7, 1.6, c.contra, 5); p(-d.z*7, 4, d.x*7, 2, 5, c.sol, 3); p(0, 8, 0, 6, 6, c.sol, 1.6);
  pmrem = pmrem || new T.PMREMGenerator(ren); const a = envRT; envRT = pmrem.fromScene(s, .02, .1, 50); cena.environment = Q.min ? null : envRT.texture; if (Q.min) hemi.intensity = 2.1; const kE = c.env; cena.traverse(o => { const m = o.material; if (m && m.isMeshStandardMaterial) m.envMapIntensity = kE; }); envK = kE; if (a) a.dispose(); s.children.forEach(q => { if (q !== e){ q.geometry.dispose(); q.material.dispose(); } });
  if (luzP) luzP.intensity = k === 'placa' ? 5 : 14;
  const g = CM.uniforms; g.uTom.value.set(...c.tom); g.uSat.value = c.sat; raios.visible = c.raio > 0 && !Q.leve; raM.uniforms.uC.value.set(c.sol).multiplyScalar(c.raio);
}
// raios de luz: lâminas macias alinhadas com o sol, sempre de frente para a câmera
const raM = new T.ShaderMaterial({transparent:true, depthWrite:false, blending:T.AdditiveBlending, side:T.DoubleSide, uniforms:{uC:{value:new C3()}, uS:U.uSolM, uT:U.uT}, vertexShader:'attribute vec4 aR; uniform vec3 uS; varying vec4 q; void main(){ vec3 p = vec3(aR.x, 0., aR.y) + uS*position.y*58., l = normalize(cross(uS, cameraPosition - p)); p += l*position.x*aR.z*(.7 + .6*position.y); vec4 v = viewMatrix*vec4(p, 1.); q = vec4(position.xy, aR.w, -v.z); gl_Position = projectionMatrix*v; }',
  fragmentShader:'uniform vec3 uC; uniform float uT; varying vec4 q; void main(){ float x = q.x, e = 1. - x*x, f = .62 + .2*sin(x*7. + q.z*9. + uT*.13) + .18*sin(x*17. - q.z*5. - uT*.19); gl_FragColor = vec4(uC*e*e*f*smoothstep(0., .12, q.y)*(1. - smoothstep(.55, 1., q.y))*smoothstep(4., 16., q.w)*(.75 + .25*sin(uT*.23 + q.z*20.)), 1.); }'});
const raios = (() => { const P = [], A = [], I = [], n = 11; for (let i=0;i<n;i++){ const a = i/n*6.283 + Math.random()*.5, r = 12 + Math.random()*40, w = 2.5 + Math.random()*5; for (const [x, y] of [[-1,0],[1,0],[-1,1],[1,1]]){ P.push(x, y, 0); A.push(Math.cos(a)*r, Math.sin(a)*r, w, i/n); } I.push(i*4, i*4+1, i*4+2, i*4+1, i*4+3, i*4+2); }
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(new Float32Array(P), 3)); g.setAttribute('aR', new T.BufferAttribute(new Float32Array(A), 4)); g.setIndex(I); const o = new T.Mesh(g, raM); o.frustumCulled = false; o.renderOrder = 5; cena.add(o); return o; })();
// partículas em suspensão: macias, com tamanho real, somem perto da câmera
const NP = Q.min ? 1 : Q.leve ? 140 : 420, poG = new T.BufferGeometry(), poP = new Float32Array(NP*4); for (let i=0;i<NP;i++){ const r = Math.sqrt(Math.random())*70, a = Math.random()*7; poP.set([Math.cos(a)*r, Math.random()*26 + .5, Math.sin(a)*r, .3 + Math.random()**3*1.4], i*4); }
poG.setAttribute('position', new T.BufferAttribute(new Float32Array(NP*3), 3)); poG.setAttribute('aP', new T.BufferAttribute(poP, 4));
const poM = new T.ShaderMaterial({transparent:true, depthWrite:false, blending:T.AdditiveBlending, uniforms:{uT:U.uT, uH:{value:900}, uC:{value:new C3(0xffe6ea)}, uFundo:U.uFundo}, vertexShader:'attribute vec4 aP; uniform float uT, uH; varying float a; varying float s; void main(){ vec3 p = aP.xyz; float f = aP.x*3.1 + aP.z; p += vec3(sin(uT*.13 + f), sin(uT*.21 + f*1.7)*.6, cos(uT*.11 + f*.7))*1.6; vec4 m = viewMatrix*vec4(p, 1.); float d = -m.z; s = aP.w; gl_Position = projectionMatrix*m; gl_PointSize = min(uH*.085*aP.w/d, uH*.05); a = smoothstep(3., 9., d)*(1. - smoothstep(38., 62., d))*(.35 + .65*fract(f*7.)); }',
  fragmentShader:'uniform vec3 uC; varying float a, s; void main(){ float r = length(gl_PointCoord - .5)*2.; float k = s > 1. ? smoothstep(1., .8, r)*(.35 + .65*r*r) : pow(max(0., 1. - r), 2.); gl_FragColor = vec4(uC*k*a*(s > 1. ? .05 : .22), 1.); }'});
const poeira = new T.Points(poG, poM); poeira.frustumCulled = false; cena.add(poeira);

// ---------- pós-processamento ----------
const qC = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1), qS = new T.Scene(), qG = new T.BufferGeometry(); qG.setAttribute('position', new T.BufferAttribute(new Float32Array([-1,-1,0, 3,-1,0, -1,3,0]), 3)); const quad = new T.Mesh(qG); quad.frustumCulled = false; qS.add(quad);
const VS = 'varying vec2 u; void main(){ u = position.xy*.5 + .5; gl_Position = vec4(position.xy, 0., 1.); }';
const passe = (fs, un, def) => new T.ShaderMaterial({vertexShader:VS, fragmentShader:fs, uniforms:un, defines:def || {}, depthTest:false, depthWrite:false});
const aplica = (m, alvo) => { quad.material = m; ren.setRenderTarget(alvo); ren.render(qS, qC); };
const PROJ = 'uniform vec4 uPj; float vz(float d){ return uPj.z*uPj.w/(uPj.w - d*(uPj.w - uPj.z)); }';
const AO = passe(`uniform sampler2D tP; uniform vec2 uPx; uniform vec3 uAo; varying vec2 u; ${PROJ}
vec3 vp(vec2 q){ float z = vz(textureLod(tP, q, 0.).x); return vec3((q*2. - 1.)*uPj.xy*z, -z); }
void main(){ vec3 P = vp(u); float z = -P.z; if (z > 75.){ gl_FragColor = vec4(1., z/300., 0., 1.); return; }
  vec2 dx = vec2(uPx.x, 0.), dy = vec2(0., uPx.y); vec3 l = P - vp(u - dx), r = vp(u + dx) - P, b = P - vp(u - dy), t = vp(u + dy) - P; vec3 n = normalize(cross(abs(l.z) < abs(r.z) ? l : r, abs(b.z) < abs(t.z) ? b : t));
  float R = uAo.x, R2 = R*R, pr = min(uAo.z*R/z, .16), g = fract(52.9829189*fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715))))*6.2832, s = 0.;
  for (int i=0;i<AM;i++){ float a = (float(i) + .5)/float(AM), th = g + a*31.4; vec2 o = vec2(cos(th)*uPj.y/uPj.x, sin(th))*a*pr; vec3 v = vp(u + o) - P; float vv = dot(v, v), f = max(R2 - vv, 0.); s += f*f*f*max((dot(v, n) - .02 - z*.0012)/(vv + .02), 0.); }
  gl_FragColor = vec4(max(0., 1. - s*uAo.y*5./(R2*R2*R2*float(AM))), z/300., 0., 1.); }`, {tP:{value:null}, uPj:{value:new V4()}, uPx:{value:new V2()}, uAo:{value:new V3(1.5, 1.5, 1)}}, {AM:14});
const AB = passe(`uniform sampler2D tA; uniform vec2 uD; varying vec2 u; void main(){ vec2 c = texture2D(tA, u).xy; float s = c.x, w = 1.; for (int i=-4;i<=4;i++){ if (i == 0) continue; vec2 q = texture2D(tA, u + uD*float(i)).xy; float k = exp(-float(i*i)*.09)*max(0., 1. - abs(q.y - c.y)*300./(.18 + c.y*9.)); s += q.x*k; w += k; } gl_FragColor = vec4(s/w, c.y, 0., 1.); }`, {tA:{value:null}, uD:{value:new V2()}});
const BD = passe(`uniform sampler2D tA; uniform vec2 uPx; varying vec2 u; vec3 s(float x, float y){ vec3 c = texture2D(tA, u + uPx*vec2(x, y)).rgb; return dot(c, c) >= 0. ? min(c, vec3(24.)) : vec3(0.); } void main(){ vec3 a = s(-1.,-1.) + s(1.,-1.) + s(-1.,1.) + s(1.,1.); vec3 b = s(-2.,-2.) + s(2.,-2.) + s(-2.,2.) + s(2.,2.), c = s(0.,-2.) + s(0.,2.) + s(-2.,0.) + s(2.,0.); gl_FragColor = vec4(a*.125 + b*.03125 + c*.0625 + s(0.,0.)*.125, 1.); }`, {tA:{value:null}, uPx:{value:new V2()}});
const BU = passe(`uniform sampler2D tA, tB; uniform vec2 uPx; uniform float uK; varying vec2 u; vec3 s(float x, float y){ return texture2D(tA, u + uPx*vec2(x, y)).rgb; } void main(){ vec3 c = (s(-1.,-1.) + s(1.,-1.) + s(-1.,1.) + s(1.,1.) + 2.*(s(0.,-1.) + s(0.,1.) + s(-1.,0.) + s(1.,0.)) + 4.*s(0.,0.))/16.; gl_FragColor = vec4(mix(texture2D(tB, u).rgb, c, uK), 1.); }`, {tA:{value:null}, tB:{value:null}, uPx:{value:new V2()}, uK:{value:.6}});
const CM = passe(`uniform sampler2D tC, tB, tP, tA, tD; uniform vec3 uTom, uOndaC, uCam, uDir, uCima, uFrente; uniform vec4 uOnda, uFoco; uniform vec2 uPx; uniform float uSat, uExp, uBri, uT, uNit; varying vec2 u; ${PROJ}
vec3 agxc(vec3 x){ vec3 x2 = x*x, x4 = x2*x2; return 15.5*x4*x2 - 40.14*x4*x + 31.96*x4 - 6.868*x2*x + .4298*x2 + .1191*x - .00232; }
vec3 agx(vec3 c){ // curva AgX (Troy Sobotka): realces somem macios, sem estourar
  c = mat3(.6274, .0691, .0164, .3293, .9195, .0880, .0433, .0113, .8956)*c; c = mat3(.856627153315983, .137318972929847, .11189821299995, .0951212405381588, .761241990602591, .0767994186031903, .0482516061458583, .101439036467562, .811302368396859)*c;
  c = clamp((log2(max(c, 1e-10)) + 12.47393)/(4.026069 + 12.47393), 0., 1.); c = agxc(c);
  float l = dot(c, vec3(.2126, .7152, .0722)); c = pow(max(c*uTom, 0.), vec3(1.22)); l = dot(c, vec3(.2126, .7152, .0722)); c = max(l + (c - l)*uSat*1.24, 0.);
  c = mat3(1.1271005818144368, -.1413297634984383, -.14132976349843826, -.11060664309660323, 1.157823702216272, -.11060664309660294, -.016493938717834573, -.016493938717834257, 1.2519364065950405)*c; c = pow(max(c, 0.), vec3(2.2));
  return clamp(mat3(1.6605, -.1246, -.0182, -.5876, 1.1329, -.1006, -.0728, -.0083, 1.1187)*c, 0., 1.); }
void main(){ vec3 c = texture2D(tC, u).rgb;
#ifdef NITIDO
  vec3 vz4 = (texture2D(tC, u + vec2(uPx.x, 0.)).rgb + texture2D(tC, u - vec2(uPx.x, 0.)).rgb + texture2D(tC, u + vec2(0., uPx.y)).rgb + texture2D(tC, u - vec2(0., uPx.y)).rgb)*.25; vec3 dl = c - vz4; c = max(c + dl*uNit/(1. + 6.*abs(dl)), 0.);
#endif
#ifdef PROF
  float z = vz(textureLod(tP, u, 0.).x), ao = mix(1., texture2D(tA, u).r, exp(-z*.022)*smoothstep(4., 6.6, z)); c *= mix(vec3(1.), pow(vec3(ao), vec3(.85, 1.12, 1.06)), .95);
  float cf = smoothstep(uFoco.x, uFoco.y, z)*uFoco.z + (1. - smoothstep(1.2, 3.4, z))*.9; c = mix(c, texture2D(tD, u).rgb, clamp(cf, 0., 1.));
  if (uOnda.w > 0.){ vec3 W = uCam + (uDir*(u.x*2. - 1.)*uPj.x + uCima*(u.y*2. - 1.)*uPj.y + uFrente)*z; float e = distance(W, uOnda.xyz) - uOnda.w, a = exp(-e*e*.5)*1.3 + exp(-max(0., -e)*.12)*step(e, 0.)*.32; c += uOndaC*a*smoothstep(70., 25., uOnda.w); }
#endif
  c = mix(c, texture2D(tB, u).rgb, uBri); vec2 q = u - .5; c *= 1. - .34*smoothstep(.18, .78, dot(q, q)*1.9); c = agx(c*uExp); c = mix(1.055*pow(c, vec3(1./2.4)) - .055, c*12.92, step(c, vec3(.0031308)));
  float g = fract(sin(dot(gl_FragCoord.xy + fract(uT)*61., vec2(12.9898, 78.233)))*43758.5453) - .5; gl_FragColor = vec4(c + g*.011, 1.); }`,
  {tC:{value:null}, tB:{value:null}, tP:{value:null}, tA:{value:null}, tD:{value:null}, uPj:{value:new V4()}, uPx:{value:new V2()}, uTom:{value:new V3(1,1,1)}, uSat:{value:1.05}, uExp:{value:1.1}, uBri:{value:.085}, uNit:{value:.5}, uFoco:{value:new V4(26, 80, .85, 0)}, uT:U.uT, uOnda:U.uOnda, uOndaC:U.uOndaC, uCam:{value:new V3()}, uDir:{value:new V3()}, uCima:{value:new V3()}, uFrente:{value:new V3()}}, Object.assign({}, Q.prof ? {PROF:''} : {}, Q.min ? {} : {NITIDO:''}));

let W = 1, H = 1, base = 1, esc = 1, teto = 9, A = null, ao1 = null, ao2 = null, pir = [], sub = [];
const alvo = (w, h) => new T.WebGLRenderTarget(Math.max(2, w|0), Math.max(2, h|0), {type:T.HalfFloatType, depthBuffer:false, minFilter:T.LinearFilter, magFilter:T.LinearFilter});
function monta(){ // recria só as imagens internas; a tela fica na resolução cheia
  [A, ao1, ao2, ...pir, ...sub].forEach(r => { if (r){ if (r.depthTexture) r.depthTexture.dispose(); r.dispose(); } }); const w = Math.round(W*base*esc), h = Math.round(H*base*esc);
  A = new T.WebGLRenderTarget(w, h, {type:T.HalfFloatType, samples:Q.amostras, minFilter:T.LinearFilter, magFilter:T.LinearFilter}); if (Q.prof){ A.depthTexture = new T.DepthTexture(w, h, T.UnsignedIntType); ao1 = alvo(w/2, h/2); ao2 = alvo(w/2, h/2); }
  if (espRT) espRT.dispose(); espRT = Q.prof ? new T.WebGLRenderTarget(w >> 1, h >> 1, {type:T.HalfFloatType, generateMipmaps:true, minFilter:T.LinearMipmapLinearFilter, magFilter:T.LinearFilter}) : null;
  pir = []; sub = []; for (let i=1, a=w/2, b=h/2;i<=(Q.min ? 2 : 6) && b > 6;i++, a/=2, b/=2){ pir.push(alvo(a, b)); if (i < 6) sub.push(alvo(a, b)); } sub.length = pir.length - 1; poM.uniforms.uH.value = h;
}
function tamanho(){ W = innerWidth; H = innerHeight; base = Math.min(devicePixelRatio || 1, 2); ren.setPixelRatio(base); ren.setSize(W, H); cam.aspect = W/H; cam.fov = cam.aspect < 1 ? 85 : 65; cam.updateProjectionMatrix(); if (!A) esc = Q.min ? Math.min(1, Q.max/base) : touch ? Math.min(1, 1.35/base) : 1; monta(); }
// compila todos os programas da placa de vídeo antes do primeiro quadro, em paralelo e sem travar a página
async function compila(aviso){
  ren.setRenderTarget(A); ren.compile(cena, cam); for (const m of [BD, BU, CM, ...(Q.prof ? [AO, AB] : [])]){ quad.material = m; ren.setRenderTarget(m === CM ? null : A); ren.compile(qS, qC); } ren.setRenderTarget(null);
  const ps = ren.info.programs, n = ps.length; for (let f = n; f;){ await new Promise(r => setTimeout(r, 25)); f = ps.filter(p => !p.isReady()).length; aviso(1 - f/n); }
}
const lx = new V3(), ly = new V3();
function espelho(){ // vê a placa por baixo do plástico, com a câmera refletida no chão
  const m = cam.matrixWorld.elements, p = cam.position; espC.position.set(p.x, -p.y, p.z); espC.up.set(m[4], -m[5], m[6]); espC.lookAt(p.x - m[8], -p.y + m[9], p.z - m[10]); espC.near = cam.near; espC.far = cam.far; espC.projectionMatrix.copy(cam.projectionMatrix); espC.projectionMatrixInverse.copy(cam.projectionMatrixInverse); espC.updateMatrixWorld();
  espU.uEspM.value.set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(espC.projectionMatrix).multiply(espC.matrixWorldInverse); espU.uEsp.value = null;
  const o = espU.o, s = ren.shadowMap.autoUpdate; o.visible = poeira.visible = false; ren.shadowMap.autoUpdate = false; ceuObj.position.copy(espC.position); ren.setRenderTarget(espRT); ren.render(cena, espC); ren.shadowMap.autoUpdate = s; o.visible = poeira.visible = true; ceuObj.position.copy(cam.position); espU.uEsp.value = espRT.texture;
}
function desenha(foco){
  const d = U.uSolM.value; sol.target.position.set(foco.x, 0, foco.z);
  if (Q.sombra){ const e = 72/Q.sombra, p = sol.target.position; lx.set(d.z, 0, -d.x).normalize(); ly.crossVectors(d, lx); const a = p.dot(lx), b = p.dot(ly); p.addScaledVector(lx, Math.round(a/e)*e - a).addScaledVector(ly, Math.round(b/e)*e - b); } // anda de pixel em pixel do mapa: a sombra não treme
  sol.position.copy(sol.target.position).addScaledVector(d, 80); if (luzP) luzP.position.set(foco.x, foco.y + 3.2, foco.z); ceuObj.position.copy(cam.position); cam.updateMatrixWorld(); if (motor.antes) motor.antes();
  if (espU && espRT) espelho();
  ren.setRenderTarget(A); ren.render(cena, cam); const ty = Math.tan(cam.fov*Math.PI/360), tx = ty*cam.aspect, g = CM.uniforms;
  if (Q.prof){ AO.uniforms.tP.value = A.depthTexture; AO.uniforms.uPj.value.set(tx, ty, cam.near, cam.far); AO.uniforms.uPx.value.set(1/A.width, 1/A.height); AO.uniforms.uAo.value.z = .5/ty; aplica(AO, ao1); AB.uniforms.tA.value = ao1.texture; AB.uniforms.uD.value.set(1/ao1.width, 0); aplica(AB, ao2); AB.uniforms.tA.value = ao2.texture; AB.uniforms.uD.value.set(0, 1/ao1.height); aplica(AB, ao1); g.tP.value = A.depthTexture; g.tA.value = ao1.texture; g.uPj.value.set(tx, ty, cam.near, cam.far); const m = cam.matrixWorld.elements; g.uCam.value.copy(cam.position); g.uDir.value.set(m[0], m[1], m[2]); g.uCima.value.set(m[4], m[5], m[6]); g.uFrente.value.set(-m[8], -m[9], -m[10]); }
  let s = A; for (const p of pir){ BD.uniforms.tA.value = s.texture; BD.uniforms.uPx.value.set(1/s.width, 1/s.height); aplica(BD, p); s = p; }
  for (let i=sub.length-1;i>=0;i--){ BU.uniforms.tA.value = s.texture; BU.uniforms.tB.value = pir[i].texture; BU.uniforms.uPx.value.set(1/s.width, 1/s.height); BU.uniforms.uK.value = i === 0 ? .75 : .6; aplica(BU, sub[i]); s = sub[i]; }
  g.tC.value = A.texture; g.tB.value = s.texture; g.tD.value = (sub[0] ? pir[1] || pir[0] : pir[0]).texture; g.uPx.value.set(1/A.width, 1/A.height); aplica(CM, null);
}
// resolução adaptativa: desce rápido se pesar, sobe devagar se sobrar, e lembra até onde deu para subir
let mT = 0, mN = 0, bons = 0, ruins = 0, pesado = false, prova = null, limite = 99;
function mede(dt){
  if (document.visibilityState !== 'visible' || !document.hasFocus()){ mT = mN = 0; return; } // janela de lado: o navegador segura os quadros, não é aparelho fraco
  if (!(dt > 0 && dt < 2)) return; mT += dt; mN++; if (mT < (mN < 12 ? .9 : 1.6)) return; const q = mN/mT; mT = mN = 0; const min = Q.min ? .34 : touch ? .4 : .5, ant = esc; // menos de 13 quadros por segundo: reage logo
  if (prova){ const p = prova; prova = null; if (q > 24 && q < p.q*1.08){ limite = q; esc = p.esc; monta(); return; } } // baixar a resolução não ajudou: é o aparelho que segura os quadros (economia de bateria), então volta à imagem melhor
  if (q < Math.min(touch ? 40 : 48, limite*.85) && esc > min){ prova = {q, esc}; teto = Math.min(teto, esc); esc = Math.max(min, esc*(q < 18 ? .6 : q < 28 ? .75 : .87)); bons = 0; }
  else if (q > 57 && ++bons >= 3 && base*esc < Q.max*Math.max(1, touch ? 1 : base) && esc*1.13 < teto - .001){ esc = Math.min(esc*1.13, Q.max*(touch ? 1/base*1.35 : 1)); bons = 0; }
  ruins = esc <= min && q < 27 ? ruins + 1 : 0;
  if (pedido === 'auto' && ruins === 3) pesado = desce(); // vale na próxima fase, ou já, se ainda estiver no menu
  if (Math.abs(ant - esc) > .01) monta();
}
let on = null; function onda(p, c){ U.uOnda.value.set(p.x, p.y, p.z, .5); U.uOndaC.value.set(c).multiplyScalar(.9); on = 1; }
function tempo(dt, t){ U.uT.value = t % 1000; if (on){ const w = U.uOnda.value; w.w += dt*46; if (w.w > 72){ w.w = 0; on = null; } } }
const motor = {T, Q, nivel, desce, pesado:() => pesado, pedido, escolhe, guarda, sessao, brilho:k => { CM.uniforms.uExp.value = 1.1*k; }, ren, cena, cam, touch, U, GEO, RAIO, CLIMA, sol, luzP, poeira, modelos, orgao, resume, cel, tecido, simples, colageno, vaso, gel, tubo, feixe, anel, borda, LEV, chao, compila, plastico, ambiente, basico, tamanho, desenha, mede, tempo, onda, cor,
  estado:() => ({nivel, w:A && A.width, h:A && A.height, esc:+esc.toFixed(2), base})};
return motor;
})();
