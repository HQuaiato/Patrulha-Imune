# Patrulha Imune

Jogo educativo 3D de navegador sobre oncologia e imunologia. Você controla uma célula T citotóxica com tentáculos e defende o corpo de um paciente contra um câncer colorretal que evolui sozinho, usando quimioterapia, radioterapia, anti-PD-1, células NK e CAR-T.

Cada mutação do tumor e cada tratamento abre um cartão com a biologia e as referências científicas (DOI) por trás.

## Fases

Cada fase começa com o que a anterior ensinou e acrescenta conceitos novos:

- **Fase 1 · Tutorial:** tumor no cólon. Rastejar com os tentáculos, sinapse, quimio e radio; KRAS, perda de p53 e senescência induzida por oncogene.
- **Fase 2 · Escape imune:** imunoedição. Surgem clones PD-L1+ e sem MHC-I, que liberam o anti-PD-1 e as células NK.
- **Fase 3 · Invasão:** transição epitélio-mesênquima. Clones migratórios correm para os vasos e semeiam outros órgãos; angiogênese.
- **Fase 4 · Resistência:** quimio e radio selecionam sobreviventes (resistência a drogas, hipóxia, autofagia, senescência induzida por terapia, com estados E e F). Chegam a CAR-T, e com ela a perda do antígeno-alvo, e o senolítico.
- **Fase 5 · Recidiva:** tudo junto. O câncer volta no cólon e no fígado, já resistente, evoluindo mais rápido e com senescentes multinucleadas que brotam filhas.
- **Extra · Placa de cultura:** o tumor retirado na cirurgia foi cultivado numa placa. Sete ondas de células tumorais te cercam e drenam sua viabilidade; elimine todas.

Cada fase abre com uma janela mostrando quem é o câncer (cada cor de célula) e como eliminá-lo.

Os clones rastejam pelo tecido, e os que passam pela transição epitélio-mesênquima (EMT) ficam alongados e correm até os vasos para entrar na circulação. Quanto mais formas de escape um clone acumula, mais deformado ele fica. Há senescência, induzida pelo KRAS enquanto o p53 funciona ou pela quimio e radio, com secreção que acelera os vizinhos. As senescentes nascem no estado E (com extensões) e passam para o estado F (achatadas, crescendo), como descrito em glioblastoma por da Rosa e colegas (2026); a partir da fase 4 há um senolítico que elimina sobretudo as E. Cada dose de quimio ou radio aumenta a fração de sobreviventes que entram em senescência. A partir da fase 4, parte das senescentes é multinucleada: igual por fora (formas E e F, mesma cor, SASP), mas com vários núcleos, e além de acelerar os vizinhos solta filhas por brotamento.

Em todas as fases surgem nas fibras sinais azuis de quimiocina (CXCL9 e CXCL10, que guiam células T pelo receptor CXCR3). Cada sinal dá 12 s de quimiotaxia: você rasteja mais rápido e um feixe azul marca o clone vivo mais próximo.

Cada órgão tem as suas células: criptas e células caliciformes no cólon, hepatócitos poligonais (muitos binucleados) entre sinusoides no fígado, alvéolos no pulmão, mesotélio achatado e adipócitos no peritônio. A placa de cultura tem fundo de plástico, sem tecido. Cada tecido abre um cartão na primeira visita. As células mortas por quimio e radio morrem por apoptose: encolhem, formam bolhas na membrana e se partem em corpos apoptóticos. Também há autofagia, que protege os clones da quimio e da radio.

**Jogar:** https://hquaiato.github.io/Patrulha-Imune/

Funciona no computador (teclado e mouse) e no celular (controles de toque). É um único arquivo, `index.html`, que usa Three.js r128 via cdnjs, então precisa de internet para carregar.

## Modelos 3D

As células (clones tumorais, migratórios, senescentes, massa tumoral, NK, CAR-T e as células saudáveis dos órgãos) foram esculpidas no [Sculta](https://github.com/wrong-nebula/sculta) v0.4.7, um motor de modelagem 3D por scripts. Os scripts estão em `tools/sculta`: `gen.py` gera cada modelo e exporta GLB (defina a variável `SCULTA` com o caminho do executável) e `pack.py` converte os GLB num bloco compacto (posições Int16 e índices Uint16 em base64) que fica dentro do `index.html`. A célula T do jogador continua procedural, porque se deforma a cada quadro.

## Rodar localmente

Abra `index.html` no Chrome, Edge ou Firefox, ou sirva a pasta:

```
python -m http.server 8765
```

e acesse http://localhost:8765.
