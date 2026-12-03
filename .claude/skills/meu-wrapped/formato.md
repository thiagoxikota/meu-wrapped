# Formato do wrapped.json

Um arquivo, duas chaves: `config` e `slides`. Tela de 1080 x 1350 px (4:5). O ponto (0, 0) fica no canto de cima à esquerda; `x` cresce para a direita e `y` para baixo. Caminhos de arquivo são relativos à pasta do JSON.

## config

| Chave | O que é | Padrão |
|---|---|---|
| `handle` | o @ que aparece no topo, à esquerda | vazio |
| `titulo` | texto do topo, à direita (ex.: "Wrapped 2026") | vazio |
| `avatar` | imagem quadrada que vira bolinha ao lado do @ | sem avatar |
| `bpm` | ritmo do pulso dos stickers e do fundo; combine com a música | 115 |
| `milhar` | separador de milhar nas contagens | "." |
| `crf` | qualidade do MP4 (menor = arquivo maior); 17 a 23 | 17 |

## slide

| Chave | O que é | Padrão |
|---|---|---|
| `blocos` | lista de blocos de texto, de cima para baixo (obrigatório) | |
| `paleta` | cores das curvas do fundo: `lilas`, `lima`, `rosa`, `azul` ou lista de cores | `lilas` |
| `area` | `[y_topo, y_base]` onde o texto é centralizado na vertical | `[150, 1290]` |
| `alinhar` | `"esq"` alinha o texto à esquerda (bom para Top 5) | centro |
| `stickers` | lista de stickers | nenhum |
| `foto` | foto recortada da pessoa, presa na base do slide | sem foto |
| `ilus` | ilustrações animadas (ver abaixo) | nenhuma |
| `dur` | duração do vídeo, em segundos | 6.0 |
| `t_ini` | instante em que o vídeo começa (1.2 faz a capa já abrir com texto na tela) | 0 |
| `t0`, `passo` | quando entra o primeiro bloco e o intervalo entre blocos | 0.25 e 0.42 |
| `centros` | quatro pontos `[x, y]` de 0 a 1 que puxam as curvas do fundo | sorteado |
| `baixo_ate` | até que `y` vai a faixa livre abaixo do texto, usada pelas ilustrações | 1290 |
| `t_png` | instante do PNG do slide | perto do fim |
| `fonte` | de onde veio o número do slide. Não aparece na arte; é o seu lastro | |

## bloco de texto

```json
{"texto": "Você subiu em", "peso": "xb", "tam": 64, "cor": "lima", "antes": 0}
```

| Chave | O que é |
|---|---|
| `texto` | o texto. `\n` quebra a linha. Trecho entre `**asteriscos**` sai no peso mais forte |
| `peso` | `black`, `xb`, `semi` ou `med` |
| `tam` | tamanho em px. Título de slide: 84 a 130. Número gigante: 200 a 360. Apoio: 40 a 64 |
| `cor` | `lilas`, `lima`, `rosa`, `salmao`, `azul`, `amarelo`, `branco`, `tinta`, `preto`, `"#RRGGBB"` ou `[r, g, b]` |
| `antes` | espaço em px antes do bloco (pode ser negativo para colar no anterior) |
| `contar` | `[de, ate]`: o `{n}` do texto conta de um número ao outro. Ex.: `"texto": "{n} palcos", "contar": [0, 12]` |
| `contar_dur`, `contar_atraso` | duração e atraso da contagem, em segundos |
| `cru` | `true` tira o separador de milhar (use em anos: 2026, 2027) |
| `efeito` | `carimbo` (bate na tela, levemente torto), `letras` (cai letra por letra), `digitar` (máquina de escrever; `cps` = letras por segundo) |

Texto com 140 px ou mais entra com efeito de mola sozinho. Linha que não cabe na largura é encolhida e gera aviso.

## sticker

Três tipos. Todos ganham borda branca de adesivo, sombra e um balanço leve. No tipo `emoji`, o campo `emoji` leva o próprio caractere (um microfone, um foguete); prefira emoji simples a bandeiras e combinações.

```json
{"tipo": "emoji", "emoji": "<um emoji>", "tam": 130, "x": 150, "y": 330, "ang": -14, "t0": 2.6, "fase": 1}
{"tipo": "rotulo", "texto": "1 era karaokê", "fundo": "azul", "cor": "branco", "tam": 40, "x": 900, "y": 520}
{"tipo": "imagem", "arquivo": "assets/logo.png", "tam": 190, "fundo": "branco", "circulo": false, "x": 830, "y": 820}
```

| Chave | O que é |
|---|---|
| `x`, `y` | centro do sticker |
| `ancora` | no lugar de `x` e `y`: trecho de uma linha do slide. O sticker gruda no fim dessa linha (`dx`, `dy` ajustam) |
| `tam` | emoji e imagem: lado maior em px. Rótulo: tamanho da letra |
| `ang` | inclinação em graus. Entre -14 e 14 fica natural |
| `t0` | segundo em que o sticker entra. Escalone de 0.3 em 0.3 para entrarem um a um |
| `fase` | número qualquer, diferente por sticker, para não balançarem juntos |
| `fundo` | na imagem: cartão arredondado atrás do logo (bom para logo sem fundo). No rótulo: cor da etiqueta |
| `circulo` | recorta a imagem em círculo |
| `borda` | espessura da borda branca (padrão 14) |
| `atras` | `true` desenha o sticker atrás do texto e da foto |

## foto

```json
{"arquivo": "assets/foto.png", "altura": 600, "x": 540, "ang": 0, "espelho": false}
```

PNG com fundo transparente (a pessoa já recortada). A foto sobe da base do slide e fica cortada embaixo. Com `altura` 600, o topo dela fica em y = 780: deixe a `area` do texto terminar antes disso.

## ilustrações

Nome simples ou objeto com parâmetros:

```json
"ilus": ["confete", {"tipo": "faiscas", "trecho": "prêmio", "t0": 2.2}]
```

| Nome | O que faz | Parâmetros |
|---|---|---|
| `confete` | explosão de confete saindo do meio | |
| `holofotes` | dois fachos de luz balançando do topo | |
| `pessoas` | grade de 150 pontinhos que acendem junto com a contagem do slide | exige um bloco com `contar` |
| `grafico` | linha de crescimento na faixa abaixo do texto | |
| `faiscas` | brilhos piscando dos dois lados de uma linha | `trecho`, `t0` |
| `equalizer` | barrinhas de som ao lado de uma linha | `trecho` |
| `aviao` | rota pontilhada com aviãozinho abaixo do texto | `de`, `para` (nomes das pontas) |
| `globo` | globo de arame girando abaixo do texto | `pinos`: lista de `[longitude, latitude]` |
| `coracoes` | corações subindo pela tela | |

`pessoas`, `grafico`, `aviao` e `globo` usam a faixa entre o fim do texto e `baixo_ate`. Deixe pelo menos 200 px livres ali e não ponha sticker em cima.

## Mapa rápido da tela

- y de 0 a 130: assinatura (@ e título). Não ponha nada aí.
- y de 150 em diante: texto, dentro da `area`.
- Cantos e faixa de baixo: stickers. Margem segura: x de 100 a 980, y de 200 a 1260.
- Com foto: ela ocupa o centro da base. Stickers vão para os lados dela.

## Comandos

```bash
python3 -m engine validar meu/wrapped.json              # confere sem renderizar
python3 -m engine render meu/wrapped.json --sem-mp4     # só PNG e grade (rápido)
python3 -m engine quadro meu/wrapped.json --slide 2 --t 1.5 -o /tmp/q.png   # um quadro no meio da animação
python3 -m engine render meu/wrapped.json               # tudo: PNG, grade e MP4
python3 -m engine render meu/wrapped.json --mp4 1,2     # PNG de todos, MP4 só de alguns
python3 -m engine render meu/wrapped.json --rascunho    # aceita [VERIFICAR] para ver a prévia
```

Saída em `saida/` ao lado do JSON: `png/slide-01.png`, `mp4/slide-01.mp4`, `grade.jpg`.
