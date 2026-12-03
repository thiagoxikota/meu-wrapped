# Meu Wrapped

A retrospectiva do seu ano em carrossel animado, no estilo dos "wrapped" que todo mundo posta em dezembro, só que com os seus números de verdade. É uma skill do Claude Code mais um motor em Python: o Claude te entrevista, confere a fonte de cada número, escreve a copy, e o motor renderiza um MP4 e um PNG por slide.

![Grade com os nove slides do exemplo fictício](docs/exemplo-grade.jpg)

O exemplo acima é de uma pessoa inventada, com números inventados. Ele vem no repositório para você rodar e ver funcionando.

## Como rodar em 3 passos

```bash
# 1. baixar e preparar (confere Python e ffmpeg, baixa a fonte)
git clone https://github.com/thiagoxikota/meu-wrapped && cd meu-wrapped && ./setup.sh

# 2. testar com o exemplo
python3 -m engine render exemplo/wrapped.json

# 3. fazer o seu: abra o Claude Code na pasta e peça
claude "faz o meu wrapped"
```

O passo 2 gera, em `exemplo/saida/`, a pasta `png/` (um PNG por slide), a pasta `mp4/` (um vídeo de 6 segundos por slide, 1080x1350) e `grade.jpg` (todos os slides lado a lado). Cada vídeo leva perto de um minuto para renderizar; para ver só as imagens, acrescente `--sem-mp4`.

No passo 3 a skill conduz tudo: entrevista, levantamento dos números, roteiro, JSON, render, conferência e legenda. O seu material fica em `meu/`, que o Git ignora.

Não usa Claude Code? O arquivo [PROMPT.md](PROMPT.md) tem um prompt pronto para colar no Claude do chat. E dá para fazer na mão: copie `exemplo/wrapped.json`, edite e rode o render. O formato está em [.claude/skills/meu-wrapped/formato.md](.claude/skills/meu-wrapped/formato.md).

## Requisitos

- `python3` (3.9 ou mais novo)
- `pillow` e `numpy` (`pip install -r requirements.txt`)
- `ffmpeg` para os MP4 (`brew install ffmpeg` no macOS, `sudo apt install ffmpeg` no Linux). Sem ele, os PNG saem do mesmo jeito.

Testado em macOS. Em Linux o motor usa a Noto Color Emoji para os stickers de emoji (o `setup.sh` baixa se o sistema não tiver). Windows não foi testado; use o WSL.

## O que tem aqui

| Caminho | Para que serve |
|---|---|
| `engine/` | o motor: lê o JSON e desenha fundo, texto animado, stickers e foto |
| `exemplo/wrapped.json` | exemplo fictício completo, com 9 slides |
| `.claude/skills/meu-wrapped/SKILL.md` | a skill que guia o Claude Code do começo ao fim |
| `.claude/skills/meu-wrapped/formato.md` | referência de todos os campos do JSON |
| `PROMPT.md` | prompts prontos para o Claude Code e para o Claude do chat |
| `setup.sh` | confere as dependências e baixa as fontes |

## A regra da casa: número real, com fonte

A graça de uma retrospectiva é ser verdade. A skill só põe na arte número que tem fonte (currículo, agenda, insights das redes, histórico do Claude Code, commits do Git). O que não fecha é marcado `[VERIFICAR]`, e o motor se recusa a renderizar a versão final enquanto houver um `[VERIFICAR]` no texto.

## Fontes e emojis

O texto usa a [Inter Display](https://github.com/rsms/inter), de Rasmus Andersson, sob a SIL Open Font License 1.1. Ela não vem no repositório: o `setup.sh` baixa da página oficial para `engine/fonts/`. Sem ela, o motor cai numa fonte do sistema e avisa.

Os stickers de emoji são desenhados com a fonte de emoji da sua máquina (Apple Color Emoji no macOS, Noto Color Emoji no Linux). Sem nenhuma, viram um brilho desenhado e o render segue.

Foto, avatar e logos são os que você colocar. O repositório não traz nenhum.

## Créditos e avisos

Feito por [@thiagoxikota](https://www.instagram.com/thiagoxikota).

Este projeto não é afiliado, patrocinado nem endossado pelo Spotify nem pela Anthropic. "Wrapped" é marca do Spotify e "Claude" é marca da Anthropic; os nomes aparecem aqui só para descrever o formato e a ferramenta. Ao mostrar logos de eventos, empresas ou produtos na sua arte, o uso é por sua conta.

Licença do código: [MIT](LICENSE).

## English

**Meu Wrapped** ("My Wrapped") turns your real numbers of the year into an animated, Wrapped-style carousel: one 1080x1350 MP4 and one PNG per slide. It is a Claude Code skill plus a small Python engine (Pillow, numpy, ffmpeg).

```bash
git clone https://github.com/thiagoxikota/meu-wrapped && cd meu-wrapped && ./setup.sh
python3 -m engine render exemplo/wrapped.json     # renders the fictional example
claude "faz o meu wrapped"                        # the skill interviews you and builds yours
```

The skill and the prompts are written in Brazilian Portuguese; Claude will follow them and can talk to you in your language if you ask. Slides are plain JSON (see `exemplo/wrapped.json`). Every number must have a source; anything unverified is tagged `[VERIFICAR]` and blocked from the final render.

Made by [@thiagoxikota](https://www.instagram.com/thiagoxikota). Not affiliated with Spotify or Anthropic. MIT licensed. Fonts (Inter, SIL OFL 1.1) are downloaded by `setup.sh`, not bundled.
