# Prompts prontos

Dois jeitos de fazer o seu. Copie o bloco inteiro e cole.

## 1. No Claude Code (o caminho completo)

Abra o terminal, entre numa pasta qualquer, rode `claude` e cole:

```text
Clona https://github.com/thiagoxikota/meu-wrapped, entra na pasta e roda a skill meu-wrapped comigo.

Quero o meu Wrapped do ano: um carrossel animado com os meus números de verdade.
Regras: só número real e com fonte (o que não fechar você marca [VERIFICAR] e tira da arte), nada inventado, e você me pede licença antes de ler qualquer pasta ou histórico meu.

Começa pelo ./setup.sh, me faz a entrevista da skill e segue os passos até me entregar os MP4, os PNG e a legenda.
```

Já clonou? Abra o Claude Code dentro da pasta e mande só: `faz o meu wrapped`.

## 2. No Claude do chat (sem Claude Code)

Funciona no app ou no site. Você sai com o roteiro, a legenda e o arquivo `wrapped.json`. Se o seu Claude tiver ambiente de código, ele já renderiza; se não tiver, você roda três comandos no seu computador.

```text
Você vai montar o meu "Wrapped" do ano: uma retrospectiva em carrossel, 8 a 9 slides, no formato "Você fez X", com humor leve e os meus números de verdade.

REGRAS
1. Só entra número real e com fonte: algo que eu colei, anexei ou mostrei em print. Se eu disser um número de cabeça, marque [VERIFICAR] e me peça a fonte. Nunca invente, estime ou arredonde para ficar bonito. Slide sem fonte sai do roteiro.
2. Nada de cliente, empregador ou valor em dinheiro, a não ser que eu peça.
3. Foto e logo, só os que eu te mandar.

PASSO 1. ENTREVISTA (pergunte tudo de uma vez e espere eu responder)
- Qual ano?
- Qual @ vai no topo e como eu apareço na capa (nome ou profissão)?
- O que eu faço, em uma linha?
- Os 5 a 8 momentos do ano que eu mais quero mostrar.
- O que NÃO pode aparecer.
- Que fontes eu tenho para os números: currículo ou LinkedIn, agenda, insights das redes (print), export do Claude, GitHub, apps de corrida, leitura ou estudo.
- Tom: mais zoeiro ou mais sóbrio?

PASSO 2. NÚMEROS
Monte uma tabela: número | o que conta | fonte | CONFIRMADO ou [VERIFICAR]. Me mostre e me cobre as fontes que faltam.

PASSO 3. ROTEIRO
Escreva slide a slide, em segunda pessoa ("Você subiu em 12 palcos."). Uma ideia por slide: título curto, número gigante, um fecho engraçado em etiqueta. Estrutura base: capa; número principal; Top 5; uma conquista; uma piada de formato ("Seu status de relacionamento"); comunidade ou alcance ("0 → N"); a frase do ano; redes; fecho ("E o ano que vem?"). Espere o meu ok.

PASSO 4. ARQUIVO
Tente clonar https://github.com/thiagoxikota/meu-wrapped no seu ambiente de código. Se conseguir, leia .claude/skills/meu-wrapped/formato.md e exemplo/wrapped.json, monte o meu wrapped.json, rode ./setup.sh e python3 -m engine render, abra os PNG para conferir se nenhum sticker cobre texto e me entregue os arquivos.
Se não conseguir clonar ou rodar, me diga isso com clareza, me entregue o wrapped.json completo num bloco de código, seguindo o formato do exemplo do repositório, e me passe os três comandos para eu rodar no meu computador:
  git clone https://github.com/thiagoxikota/meu-wrapped && cd meu-wrapped && ./setup.sh
  mkdir -p meu/assets   (salvo o wrapped.json em meu/ e as minhas fotos e logos em meu/assets/)
  python3 -m engine render meu/wrapped.json
Não diga que renderizou ou conferiu algo que você não rodou.

PASSO 5. LEGENDA
Uma linha de gancho, 2 a 4 linhas com o destaque do ano na minha voz, uma pergunta para quem lê e até 5 hashtags.

No fim, liste o que ficou [VERIFICAR] e saiu da arte.
```

## Dica para a foto

A arte fica muito melhor com uma foto sua recortada (PNG sem fundo). No iPhone: abra a foto, segure o dedo em cima de você até o contorno brilhar e toque em Copiar ou Compartilhar. Em qualquer outro lugar, um removedor de fundo resolve.
