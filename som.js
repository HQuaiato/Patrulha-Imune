'use strict';
// Sons do Patrulha Imune: tudo é calculado aqui, sem nenhum arquivo de áudio.
// Cada efeito é desenhado uma vez numa "fita" (OfflineAudioContext, fora do fio principal) e depois só tocado, o que quase não usa processador.
const SOM = (() => {
const SR = 24000, CAUDA = .5; // CAUDA: espaço para o eco de cada efeito terminar
let sem = 7; const al = (a, b) => { sem = sem*16807 % 2147483647; return a + (b - a)*(sem - 1)/2147483646; }; // sorteio fixo: a fita sai sempre igual
let CH = null; // chiado branco usado por todos os efeitos

// ---------- peças ----------
function env(c, o, t, d, g, a){ const n = c.createGain(); n.gain.setValueAtTime(0, t); n.gain.linearRampToValueAtTime(g, t + a); n.gain.exponentialRampToValueAtTime(g*.001, t + Math.max(d, a + .01)); n.connect(o); return n; }
function tom(c, o, t, f0, f1, d, g, tipo, a){ if (Math.max(f0, f1) > SR*.46) return; const s = c.createOscillator(); s.type = tipo || 'sine'; s.frequency.setValueAtTime(f0, t); s.frequency.exponentialRampToValueAtTime(f1, t + d); let e = env(c, o, t, d, g, a || .004); if (tipo && tipo !== 'sine'){ const f = c.createBiquadFilter(); f.frequency.value = Math.min(2600, Math.max(f0, f1)*4); f.connect(e); e = f; } s.connect(e); s.start(t); s.stop(t + d + .02); }
function chia(c, o, t, d, g, tipo, f0, f1, q, a){ const s = c.createBufferSource(), f = c.createBiquadFilter(); s.buffer = CH; s.loop = true; f.type = tipo; f.Q.value = q || .8; f.frequency.setValueAtTime(f0, t); f.frequency.exponentialRampToValueAtTime(f1, t + d); s.connect(f); f.connect(env(c, o, t, d, g, a || .004)); s.start(t, al(0, 1.5)); s.stop(t + d + .02); }
const bolha = (c, o, t, f, d, g) => tom(c, o, t, f, f*1.9, d, g, 'sine', .003); // bolha: o tom sobe enquanto ela some
const bolhas = (c, o, t, n, d, f0, f1, g) => { for (let i=0;i<n;i++) bolha(c, o, t + al(0, d), al(f0, f1), al(.04, .11), g*al(.4, 1)); };
const sino = (c, o, t, f, d, g) => { tom(c, o, t, f, f, d, g); tom(c, o, t, f*2.01, f*2.01, d*.6, g*.32); tom(c, o, t, f*3.93, f*3.93, d*.25, g*.13); };
const arp = (c, o, t, fs, p, d, g) => fs.forEach((f, i) => sino(c, o, t + i*p, f, d, g));
function voz(c, o, t, n, f0, passo, form, g, tipo){ // murmúrio sem palavras: um tom rico passando por duas ressonâncias, como numa boca
  for (let i=0;i<n;i++){ const u = t + i*passo, d = passo*al(.75, 1.05), f = f0*al(.88, 1.16); for (const [k, q] of [[form[0]*al(.8, 1.25), 1], [form[1]*al(.85, 1.2), .5]]){ const b = c.createBiquadFilter(); b.type = 'bandpass'; b.frequency.value = k; b.Q.value = 5; b.connect(o); const s = c.createOscillator(); s.type = tipo; s.frequency.setValueAtTime(f, u); s.frequency.linearRampToValueAtTime(f*al(.85, 1.12), u + d); s.connect(env(c, b, u, d, g*q, d*.25)); s.start(u); s.stop(u + d + .02); } }
}

// ---------- efeitos: [duração, volume, intervalo mínimo entre dois iguais, desenho] ----------
const FX = {
  // telas
  ui:[.08, .3, .03, (c,o,t) => { tom(c,o,t,900,1250,.05,.5); tom(c,o,t,1800,2300,.03,.2); }],
  cartao:[.75, .5, .2, (c,o,t) => { chia(c,o,t,.2,.3,'bandpass',900,3200,1,.05); sino(c,o,t+.03,587,.55,.3); sino(c,o,t+.1,880,.6,.28); }],
  missao:[1.05, .8, .3, (c,o,t) => arp(c,o,t,[523,659,784,1047],.09,.7,.3)],
  estrela:[.95, .7, .3, (c,o,t) => { arp(c,o,t,[1047,1319,1568,2093],.06,.7,.22); chia(c,o,t,.6,.05,'highpass',4000,7000,.7,.2); }],
  libera:[.95, .75, .3, (c,o,t) => { tom(c,o,t,220,660,.35,.25,'triangle',.05); arp(c,o,t+.25,[587,880],.1,.6,.3); }],
  alerta:[.5, .55, .5, (c,o,t) => { tom(c,o,t,392,370,.17,.35,'triangle',.01); tom(c,o,t+.18,311,294,.28,.35,'triangle',.01); }],
  viagem:[1.2, .8, .5, (c,o,t) => { chia(c,o,t,1.1,.5,'bandpass',180,1000,.9,.5); bolhas(c,o,t+.2,14,.8,220,700,.16); tom(c,o,t,90,170,1.1,.3,'sine',.4); }],
  vitoria:[3.2, .95, 1, (c,o,t) => { arp(c,o,t,[392,523,659,784],.14,1.8,.22); arp(c,o,t+.75,[523,659,784,1047,1319],.03,2.3,.17); tom(c,o,t+.75,131,131,2.3,.3,'triangle',.1); }],
  derrota:[2.7, .85, 1, (c,o,t) => { [[220,208],[175,165],[131,117]].forEach(([a,b],i) => tom(c,o,t+i*.45,a,b,1.6,.3,'triangle',.08)); tom(c,o,t+.9,65,49,1.7,.45,'sine',.2); }],
  // você
  passo:[.09, .13, .07, (c,o,t) => { chia(c,o,t,.07,.6,'bandpass',520,220,3); bolha(c,o,t+.01,230,.06,.3); }],
  pulo:[.28, .45, .12, (c,o,t) => { chia(c,o,t,.24,.4,'bandpass',300,1500,1.2,.06); tom(c,o,t,150,360,.2,.4,'sine',.02); }],
  pouso:[.26, .5, .15, (c,o,t) => { tom(c,o,t,115,46,.22,.8); chia(c,o,t,.15,.4,'lowpass',700,140,.7); bolha(c,o,t+.05,190,.09,.25); }],
  lanca:[.18, .45, .08, (c,o,t) => { chia(c,o,t,.15,.5,'bandpass',650,2700,2,.03); tom(c,o,t,230,620,.13,.3,'triangle'); }],
  gruda:[.16, .5, .08, (c,o,t) => { chia(c,o,t,.08,.6,'bandpass',950,280,4); tom(c,o,t,430,150,.1,.5); bolha(c,o,t+.04,480,.07,.3); }],
  golpe:[.4, .8, .06, (c,o,t) => { chia(c,o,t,.03,.35,'highpass',3000,3500,.7); chia(c,o,t,.14,.7,'lowpass',2600,280,.8); tom(c,o,t,200,58,.22,.7,'triangle'); bolhas(c,o,t+.05,6,.26,300,900,.28); }],
  nada:[.24, .5, .3, (c,o,t) => { tom(c,o,t,175,95,.2,.7); chia(c,o,t,.08,.4,'lowpass',420,200,.7); }],
  exausta:[.95, .7, .5, (c,o,t) => { tom(c,o,t,262,98,.85,.4,'triangle',.02); tom(c,o,t,247,92,.85,.3,'triangle',.02); chia(c,o,t,.7,.25,'lowpass',900,120,.7,.05); }],
  dano:[.22, .5, .25, (c,o,t) => { tom(c,o,t,155,78,.19,.7,'triangle'); chia(c,o,t,.11,.35,'bandpass',620,300,1.2); }],
  inj:[.3, .55, .08, (c,o,t) => { for (let i=0;i<3;i++){ tom(c,o,t+i*.065,170+i*45,320+i*50,.08,.5); bolha(c,o,t+.02+i*.065,620+i*170,.05,.22); } }],
  carga:[.95, .65, .2, (c,o,t) => { tom(c,o,t,220,880,.5,.3,'triangle',.05); bolhas(c,o,t+.05,8,.4,500,1200,.14); sino(c,o,t+.42,1175,.5,.24); }],
  il2:[.6, .6, .1, (c,o,t) => { [500,750,1000].forEach((f,i) => bolha(c,o,t+i*.06,f,.08,.35)); sino(c,o,t+.17,1175,.42,.22); }],
  qx:[.7, .55, .1, (c,o,t) => { arp(c,o,t,[1319,1760,2349],.055,.5,.24); chia(c,o,t,.35,.06,'highpass',4200,7500,.7,.12); }],
  il12:[.75, .6, .1, (c,o,t) => arp(c,o,t,[880,1109,1319,1760],.045,.55,.24)],
  ativa:[1.2, .75, .3, (c,o,t) => { tom(c,o,t,110,220,.7,.4,'sine',.1); arp(c,o,t+.1,[392,587,880,1175],.1,.75,.24); }],
  coracao:[.46, .7, .2, (c,o,t) => { tom(c,o,t,68,42,.17,1); tom(c,o,t+.2,58,38,.2,.75); chia(c,o,t,.06,.12,'lowpass',240,120,.7); }],
  // células
  apop:[.9, .4, .09, (c,o,t) => { for (let i=0;i<11;i++) bolha(c,o,t+i*.065+al(0,.03),1100-i*70,.07,.3*al(.5,1)); chia(c,o,t,.6,.08,'highpass',2600,1500,.7,.1); }],
  mitose:[1.1, .3, .3, (c,o,t) => { chia(c,o,t,1,.4,'bandpass',240,720,7,.4); tom(c,o,t,125,205,1,.35,'sine',.35); }],
  separa:[.24, .4, .1, (c,o,t) => { tom(c,o,t,500,170,.08,.5); bolha(c,o,t+.02,330,.09,.45); bolha(c,o,t+.1,520,.08,.35); }],
  brota:[.8, .42, .3, (c,o,t) => { tom(c,o,t,150,410,.55,.5,'sine',.25); chia(c,o,t,.5,.2,'bandpass',300,900,6,.2); bolha(c,o,t+.56,370,.12,.5); }],
  sen:[.85, .45, .4, (c,o,t) => { tom(c,o,t,98,66,.75,.5,'sawtooth',.08); chia(c,o,t,.6,.25,'lowpass',330,140,.7,.1); }],
  mergulho:[.75, .5, .4, (c,o,t) => { chia(c,o,t,.6,.5,'lowpass',950,230,.7,.12); for (let i=0;i<8;i++) bolha(c,o,t+i*.06,620-i*48,.09,.3); }],
  mutacao:[1.05, .65, .4, (c,o,t) => { tom(c,o,t,220,330,.7,.25,'triangle',.05); tom(c,o,t,233,349,.7,.25,'triangle',.05); sino(c,o,t+.35,466,.6,.24); chia(c,o,t,.7,.12,'bandpass',500,2400,2,.3); }],
  onda:[.85, .7, .5, (c,o,t) => { tom(c,o,t,196,190,.3,.45,'triangle',.02); tom(c,o,t+.27,147,141,.5,.5,'triangle',.02); chia(c,o,t,.7,.3,'lowpass',260,600,.8,.3); }],
  lobo:[.75, .85, .1, (c,o,t) => { chia(c,o,t,.36,.7,'lowpass',3000,190,.8); tom(c,o,t,135,40,.42,.8); bolhas(c,o,t+.04,13,.5,220,850,.26); }],
  massa:[1.9, 1, .5, (c,o,t) => { tom(c,o,t,92,27,1.3,1); tom(c,o,t+.18,70,25,1.3,.7); chia(c,o,t,1.1,.7,'lowpass',1900,70,.8); bolhas(c,o,t+.1,26,1.3,160,800,.24); }],
  // tratamentos
  quimio:[1.7, .75, .4, (c,o,t) => { chia(c,o,t,1.3,.4,'bandpass',450,1900,.8,.4); bolhas(c,o,t,30,1.4,500,1700,.16); tom(c,o,t,110,165,1.4,.35,'sine',.3); }],
  mira:[.32, .4, .2, (c,o,t) => [0,.11,.2].forEach(d => tom(c,o,t+d,880,880,.06,.5))],
  radio:[1.3, .8, .2, (c,o,t) => { tom(c,o,t,1300,85,.75,.3,'sawtooth'); tom(c,o,t,62,55,1.1,.6,'sine',.02); chia(c,o,t,.5,.3,'bandpass',2800,500,1); for (let i=0;i<16;i++) chia(c,o,t+al(.05,1.1),.012,.5,'highpass',3500,3600,.7,.001); }],
  pd1:[.95, .7, .3, (c,o,t) => { chia(c,o,t,.025,.6,'highpass',2500,2600,.7); tom(c,o,t,300,210,.05,.5,'triangle'); chia(c,o,t+.12,.025,.6,'highpass',3000,3100,.7); arp(c,o,t+.14,[784,1175],.09,.65,.28); }],
  nk:[.75, .7, .3, (c,o,t) => { tom(c,o,t,88,145,.45,.5,'sawtooth',.04); chia(c,o,t,.35,.3,'bandpass',700,1200,2,.05); [.1,.22,.34].forEach(d => tom(c,o,t+d,240,110,.1,.4)); }],
  cart:[1.2, .7, .3, (c,o,t) => { tom(c,o,t,110,440,.65,.3,'sawtooth',.1); chia(c,o,t,.6,.2,'bandpass',500,3000,1.4,.3); arp(c,o,t+.55,[440,660,880],.06,.55,.24); }],
  seno:[1.15, .65, .3, (c,o,t) => { arp(c,o,t,[1568,1319,1047,784],.09,.6,.22); chia(c,o,t,.9,.12,'highpass',1800,5200,.7,.3); }],
  mordida:[.13, .4, .08, (c,o,t) => { chia(c,o,t,.07,.6,'lowpass',1900,380,.8); tom(c,o,t,270,105,.1,.5); }],
  // Dendra
  engole:[.42, .5, .2, (c,o,t) => { tom(c,o,t,240,88,.17,.7); bolha(c,o,t+.12,170,.12,.45); bolha(c,o,t+.24,135,.13,.4); }],
  matura:[1.4, .75, .3, (c,o,t) => { arp(c,o,t,[392,494,587,784],.035,1.15,.2); tom(c,o,t,196,196,1.2,.3,'triangle',.2); }],
  ifn:[1.4, .75, .3, (c,o,t) => { chia(c,o,t,1.1,.4,'bandpass',280,3400,1,.3); arp(c,o,t+.1,[587,880,1175,1760],.1,.8,.18); }],
  falaD:[.62, .33, .5, (c,o,t) => voz(c,o,t,4,390,.13,[720,1900],.8,'triangle')],
  // o manto
  gota:[.4, .6, .2, (c,o,t) => { chia(c,o,t,.26,.6,'lowpass',750,180,1); tom(c,o,t,170,66,.32,.6); bolha(c,o,t+.12,115,.14,.4); }],
  coberta:[1.6, .85, .5, (c,o,t) => { tom(c,o,t,55,82,1.4,.5,'sawtooth',.35); tom(c,o,t,78,116,1.4,.35,'sawtooth',.4); chia(c,o,t,1.3,.4,'lowpass',240,900,1,.5); }],
  rasga:[.6, .75, .1, (c,o,t) => { for (let i=0;i<7;i++) chia(c,o,t+i*.05,.06,.5*al(.5,1),'bandpass',2100-i*200,900,1.4,.002); tom(c,o,t,210,85,.45,.5,'triangle'); }],
  alimenta:[.6, .6, .1, (c,o,t) => { tom(c,o,t,145,310,.32,.5,'sine',.05); bolhas(c,o,t+.05,6,.3,220,520,.3); sino(c,o,t+.2,440,.35,.14); sino(c,o,t+.2,466,.35,.14); }],
  quebra:[1.9, .95, .5, (c,o,t) => { for (let i=0;i<20;i++) sino(c,o,t+al(0,.42),al(1300,4600),al(.12,.5),.13); chia(c,o,t,.55,.4,'highpass',2400,5200,.7); tom(c,o,t,330,36,1.6,.7); }],
  suga:[.32, .5, .15, (c,o,t) => { chia(c,o,t,.28,.6,'bandpass',330,950,5,.1); bolha(c,o,t+.18,150,.1,.4); }],
  falaM:[.95, .45, .5, (c,o,t) => { voz(c,o,t,4,84,.21,[420,1050],.9,'sawtooth'); for (let i=0;i<4;i++) chia(c,o,t+i*.21,.17,.12,'bandpass',al(900,1500),al(700,1700),3,.05); }],
  // laboratório
  pipeta:[.6, .4, .3, (c,o,t) => { chia(c,o,t,.4,.35,'bandpass',1500,700,2.5,.1); tom(c,o,t,310,210,.35,.2,'triangle',.05); chia(c,o,t+.42,.02,.5,'highpass',2400,2500,.7); }],
  splash:[.65, .6, .1, (c,o,t) => { chia(c,o,t,.3,.5,'lowpass',2200,320,.7); bolhas(c,o,t+.02,10,.4,380,1300,.32); tom(c,o,t,190,75,.2,.5); }],
  // notas da música
  pad:[6, .3, 0, (c,o,t) => { const f = c.createBiquadFilter(); f.frequency.setValueAtTime(300, t); f.frequency.linearRampToValueAtTime(950, t + 2.4); f.frequency.linearRampToValueAtTime(320, t + 5.8); const g = c.createGain(); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(.3, t + 1.7); g.gain.setValueAtTime(.3, t + 3.4); g.gain.linearRampToValueAtTime(0, t + 5.9); f.connect(g); g.connect(o); [-7,0,6].forEach(q => { const s = c.createOscillator(); s.type = 'sawtooth'; s.frequency.value = 220; s.detune.value = q; s.connect(f); s.start(t); s.stop(t + 6); }); }],
  dedo:[1.5, .4, 0, (c,o,t) => { tom(c,o,t,440,440,1.4,.5); tom(c,o,t,880,880,.5,.14); tom(c,o,t,1760,1760,.12,.09); chia(c,o,t,.02,.08,'bandpass',1800,1500,1); }],
  bip:[.5, .3, 0, (c,o,t) => { tom(c,o,t,440,440,.4,.35,'triangle'); tom(c,o,t,880,880,.18,.12,'square'); }],
  baixo:[3, .4, 0, (c,o,t) => { tom(c,o,t,110,110,2.8,.6,'triangle',.06); tom(c,o,t,55,55,2.8,.4,'sine',.06); }],
  tum:[.4, .5, 0, (c,o,t) => tom(c,o,t,96,40,.34,.9)],
};
// fundos contínuos: [duração, volume, emenda, desenho]
const LACO = {
  leito:[8, .16, 1.5, (c,o,t) => { longo(c,o,t,9.6,'lowpass',210,.7,.5,.27,.12); for (let i=0;i<9;i++) bolha(c,o,t+al(.2,9),al(110,260),al(.12,.25),.05); }], // o interior de um tecido: grave, abafado, com pulso lento
  fluxo:[5, .22, 1, (c,o,t) => longo(c,o,t,6.1,'bandpass',420,1.1,.7,1.2,.4)], // sangue correndo no vaso
  lab:[6, .12, 1, (c,o,t) => { longo(c,o,t,7.1,'lowpass',480,.6,.35,.1,.03); const s = c.createOscillator(), g = c.createGain(); s.frequency.value = 100; g.gain.value = .05; s.connect(g); g.connect(o); s.start(t); s.stop(t + 7.1); }],
};
function longo(c, o, t, d, tipo, f, q, g, taxa, onda){ const s = c.createBufferSource(), b = c.createBiquadFilter(), n = c.createGain(), l = c.createOscillator(), k = c.createGain(); s.buffer = CH; s.loop = true; b.type = tipo; b.frequency.value = f; b.Q.value = q; n.gain.value = g; l.frequency.value = taxa; k.gain.value = onda; l.connect(k); k.connect(n.gain); s.connect(b); b.connect(n); n.connect(o); s.start(t); l.start(t); s.stop(t + d); l.stop(t + d); }

// ---------- gravação: cada som é sintetizado uma vez só, em lotes pequenos, e depois apenas tocado ----------
let pronta = null; const F = {}, L = {};
function prepara(){
  return pronta || (pronta = (async () => {
    const OC = window.OfflineAudioContext || window.webkitOfflineAudioContext; if (!OC) return;
    const IR = new Float32Array(Math.floor(SR*CAUDA*.9)); let y = 0; for (let i=0;i<IR.length;i++){ const u = i/IR.length; y += (al(-1, 1) - y)*(.5 - .38*u); IR[i] = y*(1 - u)**3; } // eco curto e escuro, de dentro do corpo
    const grava = async l => { // l: [nome, duração, receita, sem eco]; devolve a fita e onde cada um começa
      let n = .05; const em = l.map(x => { const e = n; n += x[1] + .03; return e; }), c = new OC(1, Math.ceil(n*SR), SR);
      if (!CH){ CH = c.createBuffer(1, SR*2, SR); const d = CH.getChannelData(0); for (let i=0;i<d.length;i++) d[i] = al(-1, 1); }
      const eco = c.createConvolver(), ir = c.createBuffer(1, IR.length, SR), seco = c.createGain(), molhado = c.createGain(); ir.getChannelData(0).set(IR); eco.buffer = ir; molhado.gain.value = .3; seco.connect(c.destination); seco.connect(eco); eco.connect(molhado); molhado.connect(c.destination);
      l.forEach((x, i) => x[2](c, x[3] ? c.destination : seco, em[i]));
      return [await new Promise((ok, no) => { c.oncomplete = e => ok(e.renderedBuffer); const p = c.startRendering(); if (p && p.catch) p.catch(no); }), em];
    };
    const J = Math.floor(SR*.06), mede = (x, a, b) => { let m = 0, p = 0; for (let i=a;i<b;i+=J){ let s = 0, w = 0; for (let j=i;j<Math.min(b, i+J);j++){ s += x[j]*x[j]; w++; p = Math.max(p, Math.abs(x[j])); } m = Math.max(m, Math.sqrt(s/Math.max(1, w))); } return [m, p]; };
    const fx = Object.keys(FX), LOTE = 5;
    for (let i=0;i<fx.length;i+=LOTE){
      const ks = fx.slice(i, i+LOTE), [fita, em] = await grava(ks.map(k => [k, FX[k][0] + CAUDA, FX[k][3]])), x = fita.getChannelData(0);
      ks.forEach((k, j) => { const d = FX[k][0] + CAUDA, a = Math.floor(em[j]*SR); for (let q=0;q<48;q++) x[a+q] *= q/48; const [m, p] = mede(x, a, Math.floor((em[j] + d)*SR)); F[k] = {fita, em:em[j], d, m, p, g:Math.min(FX[k][1]*.17/(m || 1), .85/(p || 1)), min:FX[k][2], u:-9}; }); // entrada suave e volumes igualados: nada estala, estoura ou some
    }
    for (const k in LACO){ const [dur, v, x0, f] = LACO[k], [fita, em] = await grava([[k, dur + x0 + .1, f, 1]]), x = fita.getChannelData(0), a = Math.floor(em[0]*SR), N = Math.floor(dur*SR), X = Math.floor(x0*SR), b = new Float32Array(N); for (let i=0;i<N;i++){ const w = i < X ? i/X : 1; b[i] = x[a+i]*Math.sqrt(w) + (i < X ? x[a+N+i]*Math.sqrt(1 - w) : 0); } let s = 0; for (const q of b) s += q*q; L[k] = {b, g:v*.17/(Math.sqrt(s/N) || 1)}; } // emenda o fim no começo, sem estalo
    CH = null;
  })().catch(e => console.warn('som: ' + e.message)));
}

// ---------- reprodução ----------
let ac = null, geral = null, bFx = null, bMus = null, bFun = null, vFx = 1, vMus = 1, vozes = 0; const ouv = {x:0, y:0, z:0, c:1, s:0}, laco = {};
function volume(a, b){ vFx = a; vMus = b; if (!ac) return; const t = ac.currentTime; geral.gain.setTargetAtTime(a, t, .05); bMus.gain.setTargetAtTime(b, t, .1); bFun.gain.setTargetAtTime(b, t, .1); if (a > 0 && !escondida) ac.resume(); else if (!a) setTimeout(() => { if (!vFx) ac.suspend(); }, 300); }
let escondida = false; document.addEventListener('visibilitychange', () => { escondida = document.hidden; if (ac) escondida || !vFx ? ac.suspend() : ac.resume(); });
function liga(){ // precisa de um toque ou clique
  if (ac){ if (ac.state !== 'running' && vFx && !escondida) ac.resume(); return; }
  try { ac = new (window.AudioContext || window.webkitAudioContext)({latencyHint:'interactive'}); } catch(e){ return; }
  const lim = ac.createDynamicsCompressor(); lim.threshold.value = -14; lim.knee.value = 10; lim.ratio.value = 6; lim.attack.value = .003; lim.release.value = .2; lim.connect(ac.destination);
  geral = ac.createGain(); geral.connect(lim); [bFx, bMus, bFun] = [0,0,0].map(() => { const g = ac.createGain(); g.connect(geral); return g; }); volume(vFx, vMus);
  setInterval(relogio, 400); prepara().then(() => { for (const k in L){ const b = ac.createBuffer(1, L[k].b.length, SR); b.getChannelData(0).set(L[k].b); L[k].b = null; const s = ac.createBufferSource(), g = ac.createGain(); s.buffer = b; s.loop = true; g.gain.value = 0; s.connect(g); g.connect(bFun); s.start(); laco[k] = g; } });
}
function nota(k, t, v, r, onde, pan){ // toca um pedaço da fita
  const f = F[k]; if (!f) return; const s = ac.createBufferSource(), g = ac.createGain(); s.buffer = f.fita; s.playbackRate.value = r; g.gain.value = f.g*v; s.connect(g); let o = g; if (pan && ac.createStereoPanner){ o = ac.createStereoPanner(); o.pan.value = pan; g.connect(o); } o.connect(onde); vozes++; s.onended = () => { vozes--; o.disconnect(); g.disconnect(); }; s.start(t, f.em, f.d); return s;
}
function toca(k, v = 1, pan = 0, r = 1){
  if (!FX[k]){ console.warn('som desconhecido: ' + k); return; } contagem[k] = (contagem[k] || 0) + 1; const f = F[k]; if (!f || !ac || ac.state !== 'running' || !vFx) return; const t = ac.currentTime; if (t - f.u < f.min || vozes > 26) return; f.u = t; nota(k, t, v, r*(.94 + Math.random()*.12), bFx, pan);
}
const contagem = {}; // quantas vezes cada som foi pedido (para os testes)
function em(k, p, v = 1){ // som num ponto do cenário: longe fica baixo, e vem do lado certo
  const x = p.x - ouv.x, y = p.y - ouv.y, z = p.z - ouv.z, d = Math.hypot(x, y, z); if (d > 48) return; toca(k, v/(1 + (Math.max(0, d - 9)/11)**2), Math.max(-.8, Math.min(.8, (x*ouv.c - z*ouv.s)/(d + 3))));
}
function ouvinte(cam){ const e = cam.matrixWorld.elements; ouv.x = cam.position.x; ouv.y = cam.position.y; ouv.z = cam.position.z; ouv.c = e[0]; ouv.s = -e[2]; }

// ---------- música: acordes lentos sorteados na hora, conforme o clima ----------
const HUM = { // b: segundos por acorde; a: acordes em semitons a partir do lá; n: notas soltas por acorde; t: timbre; s: afinação torta
  calmo:{b:5.6, n:3, t:'dedo', a:[[0,7,11,16],[-3,4,9,12],[5,12,16,19],[-5,7,14,17]]},
  alerta:{b:5.2, n:4, t:'dedo', a:[[0,7,12,15],[-4,3,8,12],[3,10,15,19],[-2,5,10,14]]},
  pesado:{b:4.8, n:4, t:'dedo', a:[[0,7,12,15],[1,8,13,17],[-4,3,8,15],[-1,5,8,14]]},
  lab:{b:4.4, n:8, t:'bip', a:[[0,7,14,18],[2,9,14,21],[-3,4,11,16],[2,9,16,18]]},
  doce:{b:4.4, n:7, t:'dedo', s:16, a:[[0,7,12,16],[5,12,17,21],[7,14,19,23],[0,7,16,19]]}, // a ilusão: alegre demais e levemente desafinada
  manto:{b:5, n:3, t:'dedo', s:22, a:[[0,6,11,15],[-1,5,11,14],[1,7,12,18],[0,6,13,15]]},
  fim:{b:5.2, n:6, t:'dedo', a:[[0,7,12,16],[5,12,16,21],[-3,4,12,16],[7,14,19,23]]},
};
let hum = null, prox = 0, ia = 0, tensao = 0, batida = 0, lacoT = 0, mudo = 0;
function clima(k){ if (hum !== k){ hum = k; ia = 0; } }
function corta(s){ if (!ac) return; const t = ac.currentTime; bMus.gain.cancelScheduledValues(t); bMus.gain.setTargetAtTime(0, t, .05); bMus.gain.setTargetAtTime(vMus, t + s, .8); prox = Math.max(prox, t + s); mudo = t + s + 2; }
function relogio(){ // marca o próximo acorde um pouco antes da hora
  if (!ac || !F.tum || !hum || !vMus || !vFx || ac.state !== 'running') return; const t = ac.currentTime; if (prox < t) prox = t + .1; if (prox - t > .9) return;
  const h = HUM[hum], ac0 = h.a[ia++ % h.a.length], T0 = prox, n2 = s => 2**(s/12), torto = () => h.s ? 2**((Math.random() - .5)*h.s/600) : 1; prox += h.b;
  ac0.forEach((s, i) => nota('pad', T0 + i*.06, .8 - i*.1, n2(s)*torto(), bMus, (i - 1.5)*.3)); nota('baixo', T0, .8, n2(ac0[0]), bMus, 0);
  const n = Math.round(h.n*(1 + tensao*.6)); for (let i=0;i<n;i++){ if (Math.random() < .25) continue; const s = ac0[Math.floor(Math.random()*ac0.length)] + (Math.random() < .5 ? 12 : 0); nota(h.t, T0 + Math.floor(i*8/n)/8*h.b, .35 + Math.random()*.35, n2(s)*torto(), bMus, Math.random() - .5); }
  if (tensao > .45) for (let i=0;i<4;i++) nota('tum', T0 + i*h.b/4, tensao*(i%2 ? .5 : .8), 1, bMus, 0);
}
function quadro(dt, e){ // e: {tensao 0–1, saude 0–100, vaso 0–1, lab, baixo}. Fundo, coração e tensão da música
  tensao += (e.tensao - tensao)*Math.min(1, dt*.5);
  if (e.saude < 35 && (batida -= dt) <= 0){ batida = .55 + e.saude/35*.6; toca('coracao', 1 - e.saude/60); }
  if ((lacoT -= dt) > 0 || !laco.lab) return; lacoT = .15; const t = ac.currentTime, q = e.baixo ? .35 : 1, p = (k, v) => laco[k].gain.setTargetAtTime(v*L[k].g*q, t, .3); p('leito', e.lab ? 0 : 1); p('lab', e.lab ? 1 : 0); p('fluxo', e.vaso); if (t > mudo) bMus.gain.setTargetAtTime(vMus*(e.baixo ? .5 : 1), t, .4);
}
return {liga, prepara, volume, toca, em, ouvinte, clima, corta, quadro, contagem, FX,
  // para conferir sem ouvir: duração, pico e volume de cada efeito
  medidas:() => Object.fromEntries(Object.entries(F).map(([k, f]) => [k, {d:f.d, pico:+(f.p*f.g).toFixed(3), rms:+(f.m*f.g).toFixed(3), bruto:+f.m.toFixed(4)}])), partes:() => ({F, L}), estado:() => ({ac:ac && ac.state, vozes, hum, tensao, pronta:!!L.lab})};
})();
