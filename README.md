# Patrulha Imune

Jogo educativo 3D de navegador sobre oncologia e imunologia. Você controla uma célula T citotóxica com tentáculos e defende o corpo de um paciente contra um câncer colorretal que evolui sozinho, usando quimioterapia, radioterapia, anti-PD-1, células NK e CAR-T.

Cada mutação do tumor e cada tratamento abre um cartão com a biologia e as referências científicas (DOI) por trás.

## Fases

Cada fase começa com o que a anterior ensinou e acrescenta conceitos novos:

- **Fase 1 · Tutorial:** tumor no cólon. Rastejar, se pendurar e atacar com os tentáculos, quimio e radio; KRAS, perda de p53 e senescência induzida por oncogene.
- **Fase 2 · Escape imune:** imunoedição. Surgem clones PD-L1+ e sem MHC-I, que liberam o anti-PD-1 e as células NK.
- **Fase 3 · Invasão:** transição epitélio-mesênquima. Clones migratórios correm para os vasos, viajam no sangue e semeiam outros órgãos; angiogênese.
- **Fase 4 · Resistência:** quimio e radio selecionam sobreviventes (resistência a drogas, hipóxia, autofagia, senescência induzida por terapia, com estados E e F). Chegam a CAR-T, e com ela a perda do antígeno-alvo, e o senolítico.
- **Fase 5 · Recidiva:** tudo junto. O câncer volta no cólon e no fígado, já resistente, evoluindo mais rápido e com senescentes multinucleadas que brotam filhas. Depois da primeira missão, cada massa solta gotas laranja que te perseguem: duas te cobrem com o manto da célula Tc17, e o seu golpe passa a dividir o clone em vez de matar, até você pegar IL-12 ou encostar na dendrítica madura.
- **Extra · Placa de cultura:** o tumor retirado na cirurgia foi cultivado numa placa. Sete ondas de células tumorais te cercam e drenam sua viabilidade; elimine todas.
- **Multiverso · Manto laranja:** fora da história principal. Num tumor cheio de TGF-β e IL-6, a sua célula T vira uma Tc17, que produz IL-17 e não mata. O manto também mente: enquanto ele te cobre no começo, as cores e o painel estão trocados e uma voz diz quem atacar. Quando a IL-12 arranca o primeiro pedaço, você descobre quem eram os alvos e precisa salvar Helena. Coberta, você fica mais rápida e pula mais alto, mas cada golpe faz o clone se dividir. As gotas laranja que saem da massa cobrem você de novo.

Cada fase abre com um trecho da história de Helena, a paciente, e de Dendra, a célula dendrítica que encontrou você. A abertura é um curta animado, e cada vitória termina com outro; dá para pular os dois. Depois vem uma janela mostrando quem é o câncer (cada cor de célula) e como eliminá-lo. Cada fase tem três desafios, que valem estrelas no menu.

Os clones se dividem por mitose, mostrada em etapas (prófase, metáfase, anáfase, telófase e citocinese), com os cromossomos em azul e o fuso em verde; um golpe no meio da divisão elimina as duas metades. As multinucleadas se dividem de forma assimétrica: um dos núcleos vai até a borda e sai com a filha. Na placa de cultura, os clones fusiformes migram cerca de duas vezes mais rápido que os comuns.

Os clones rastejam pelo tecido, e os que passam pela transição epitélio-mesênquima (EMT) ficam alongados e correm até os vasos. Lá eles atravessam a parede e seguem a corrente junto com as hemácias: a maioria se desfaz no caminho, cerca de 1 em 4 chega a outro órgão, e dá para pegá-los com o tentáculo enquanto passam. Quanto mais formas de escape um clone acumula, mais deformado ele fica. Há senescência, induzida pelo KRAS enquanto o p53 funciona ou pela quimio e radio, com secreção que acelera os vizinhos. As senescentes nascem no estado E (com extensões) e passam para o estado F (achatadas, crescendo), como descrito em glioblastoma por da Rosa e colegas (2026); a partir da fase 4 há um senolítico que elimina sobretudo as E. Cada dose de quimio ou radio aumenta a fração de sobreviventes que entram em senescência. A partir da fase 4, parte das senescentes é multinucleada: igual por fora (formas E e F, mesma cor, SASP), mas com vários núcleos, e além de acelerar os vizinhos solta filhas por brotamento.

A massa tumoral é feita de lobos. Segurando o clique (ou Atacar), a célula T se prende a ela e injeta grânulos de perforina e granzimas: o lobo incha, estoura em corpos apoptóticos e deixa uma cratera. Os golpes se somam, como descrito por Weigelin e colegas (2021), e o lobo se recupera se ficar sozinho. Quimio, radio e CAR-T também arrancam pedaços.

Os grânulos têm carga, de 0 a 3. As moléculas laranja de IL-2 no tecido sobem um nível cada (menos no Multiverso), e com a carga cheia a massa cai cerca de duas vezes mais rápido. A carga cai um nível a cada 30 s.

Da fase 2 em diante, e no Multiverso, uma célula dendrítica come os restos dos clones mortos. Com quatro restos ela amadurece e vem até você: encoste nela para encher a carga e soltar uma onda de interferon-γ, que devolve o MHC-I a cerca de 70% dos clones translúcidos por perto e deixa parte deles PD-L1+.

Em todas as fases surgem nas fibras sinais azuis de quimiocina (CXCL9 e CXCL10, que guiam células T pelo receptor CXCR3). Cada sinal dá 12 s de quimiotaxia: você rasteja mais rápido e um feixe azul marca o clone vivo mais próximo.

Cada órgão tem as suas células: criptas e células caliciformes no cólon, hepatócitos poligonais (muitos binucleados) entre sinusoides no fígado, alvéolos no pulmão, mesotélio achatado e adipócitos no peritônio. A placa de cultura tem fundo de plástico, sem tecido. Cada tecido abre um cartão na primeira visita. As células mortas por quimio e radio morrem por apoptose: encolhem, formam bolhas na membrana e se partem em corpos apoptóticos. Também há autofagia, que protege os clones da quimio e da radio.

**Jogar:** https://hquaiato.github.io/Patrulha-Imune/

Funciona no computador (teclado e mouse) e no celular (controles de toque). Usa Three.js r159 via cdnjs, então precisa de internet para carregar.

Na pausa (Esc, ou o botão Pausa no celular) dá para ajustar volume, música e ambiente, brilho e velocidade da câmera, recomeçar a fase ou ir para outra.

A qualidade gráfica (alta, média, baixa ou mínima) é escolhida no menu. Em "Automática", o jogo escolhe o nível pela placa de vídeo do aparelho e ajusta a resolução durante a partida; se ainda assim não acompanhar, desce um nível na fase seguinte. Se o aparelho reiniciar a placa de vídeo no meio da partida, a fase recomeça sozinha num nível mais leve.

Os sons são todos sintetizados pelo próprio jogo, sem arquivos de áudio: cada ação tem o seu, com direção e distância, e a música muda conforme a fase e o perigo.

## Arquivos

- `index.html`: regras, telas e textos do jogo.
- `visual.js`: motor gráfico (materiais das células, luz, sombras, névoa, foco e níveis de qualidade).
- `som.js`: efeitos, ambiente e música, sintetizados no navegador.
- `assets/`: modelos, chãos, panoramas, retratos e capa, gerados pelos scripts abaixo. Não edite à mão. As versões `-leve` atendem celulares e objetos distantes.
- `tools/blender/`: scripts que geram tudo em `assets/`.

## Modelos 3D

Células, tecidos, fibras, chão, panoramas, retratos e capa são modelados no [Blender](https://www.blender.org/) 5.2 por scripts em Python. Cada forma é um campo de distância em numpy que vira malha pelo OpenVDB; o Cycles assa em cada vértice a oclusão e a espessura, usada na luz que atravessa a célula. Só os tentáculos do jogador são calculados pelo próprio jogo, porque mudam a cada quadro.

Para gerar de novo, com `PASTA` sendo uma pasta de trabalho qualquer:

```
cd tools/blender
blender -b --factory-startup --python celulas.py -- PASTA
blender -b --factory-startup --python tecidos.py -- PASTA
blender -b --factory-startup --python chao.py -- PASTA colon        # e figado, pulmao, peritonio
blender -b --factory-startup --python fundos.py -- PASTA colon      # e figado, pulmao, peritonio, placa
blender -b --factory-startup --python retratos.py -- PASTA          # depois com "corpo" e com "capa"
python detalhe.py ../../assets
python empacota.py PASTA ../../assets
```

Os dois últimos usam o Python do sistema com numpy, Pillow e scipy.

## Rodar localmente

Abra `index.html` no Chrome, Edge ou Firefox, ou sirva a pasta:

```
python -m http.server 8765
```

e acesse http://localhost:8765.
