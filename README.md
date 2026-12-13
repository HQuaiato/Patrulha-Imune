# Patrulha Imune

Jogo educativo 3D de navegador sobre oncologia e imunologia. Você controla uma célula T citotóxica com tentáculos e defende o corpo de um paciente contra um câncer colorretal que evolui sozinho, usando quimioterapia, radioterapia, anti-PD-1, células NK e CAR-T.

Cada mutação do tumor e cada tratamento abre um cartão com a biologia e as referências científicas (DOI) por trás.

## Fases

- **Fase 1 · Tutorial:** tumor no cólon. Ensina a rastejar com os tentáculos, a sinapse e os tratamentos, um de cada vez.
- **Fase 2 · Recidiva:** o câncer volta no cólon e no fígado, já com KRAS, PD-L1, resistência à quimio e clones migratórios que correm para os vasos, evoluindo mais rápido.
- **Extra · Placa de cultura:** o tumor retirado na cirurgia foi cultivado numa placa. Sete ondas de células tumorais te cercam e drenam sua viabilidade; elimine todas.

Cada fase abre com uma janela mostrando quem é o câncer (cada cor de célula) e como eliminá-lo.

Os clones rastejam pelo tecido, e os que passam pela transição epitélio-mesênquima (EMT) ficam alongados e correm até os vasos para entrar na circulação. Quanto mais formas de escape um clone acumula, mais deformado ele fica. Há senescência, induzida pelo KRAS enquanto o p53 funciona ou pela quimio e radio, com secreção que acelera os vizinhos. Também há autofagia, que protege os clones da quimio e da radio.

**Jogar:** https://hquaiato.github.io/Patrulha-Imune/

Funciona no computador (teclado e mouse) e no celular (controles de toque). É um único arquivo, `index.html`, que usa Three.js r128 via cdnjs, então precisa de internet para carregar.

## Rodar localmente

Abra `index.html` no Chrome, Edge ou Firefox, ou sirva a pasta:

```
python -m http.server 8765
```

e acesse http://localhost:8765.
