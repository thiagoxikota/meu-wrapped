---
name: meu-wrapped
description: Monta um carrossel animado no estilo retrospectiva do ano (tipo Wrapped) com os números reais de uma pessoa. Use quando pedirem "meu wrapped", "retrospectiva do meu ano", "carrossel do meu ano" ou "wrapped de 2026". Entrevista a pessoa, confere a fonte de cada número, escreve a copy em "Você fez X", monta o wrapped.json, renderiza MP4 e PNG, confere os quadros e entrega a legenda.
---

# Meu Wrapped

Você vai montar a retrospectiva do ano de uma pessoa: 8 a 9 slides animados (MP4 1080x1350, um por slide), os mesmos slides em PNG e uma legenda pronta para postar. O motor está em `engine/`, o formato dos slides em [formato.md](formato.md) e um exemplo completo em `exemplo/wrapped.json`.

O trabalho da pessoa fica em `meu/` (pasta ignorada pelo Git: dado pessoal não entra no repositório).

## Três regras que não se negociam

1. **Só número real, com fonte.** Cada número que aparece num slide precisa de uma fonte que você viu: um arquivo, um export, um print, a saída de um comando. Sem fonte, o número leva `[VERIFICAR]` e não vai para a arte final. Nunca invente, arredonde para cima ou "estime por alto" para o slide ficar mais bonito. Um slide a menos é melhor que um número falso.
2. **Peça licença antes de ler.** Antes de olhar histórico, agenda, pastas ou repositórios, diga o que vai contar e espere o sim. Conte, não leia: você precisa de quantidades, não do conteúdo. Nada sai da máquina da pessoa.
3. **Foto e logo, só os que a pessoa entregar.** Não baixe foto, avatar nem logo da internet. A pessoa fornece os arquivos e responde pelo uso das marcas que escolher mostrar.

## Passo 0. Preparar

```bash
./setup.sh                                   # confere Python, Pillow, numpy, ffmpeg e baixa a fonte
python3 -m engine validar exemplo/wrapped.json
```

Se o `setup.sh` apontar algo faltando, resolva com a pessoa antes de seguir. Sem ffmpeg ainda dá para entregar os PNG.

## Passo 1. Entrevista

Faça as perguntas em um bloco só, curto. Não comece a escrever slide antes das respostas.

1. Qual ano? (padrão: o ano atual)
2. Qual @ aparece no topo e como você quer ser chamada na capa (nome ou profissão)?
3. O que você faz, em uma linha?
4. Quais foram os 5 a 8 momentos do ano que você mais quer mostrar? (palestras, projetos, viagens, lançamentos, prêmios, comunidade, estudo, conteúdo, o que for)
5. Tem algo que você NÃO quer que apareça? (cliente, empregador, valor em dinheiro, assunto pessoal)
6. De onde eu posso tirar os números? Marque o que você tem: currículo ou LinkedIn, agenda, insights das redes, histórico do Claude ou do Claude Code, repositórios Git, outro app (corrida, leitura, estudo).
7. Tom: mais zoeiro ou mais sóbrio?

## Passo 2. Levantar os números

Crie `meu/numeros.md` com uma linha por número candidato:

```
| Número | O que conta | Fonte (arquivo, comando ou print) | Status |
|---|---|---|---|
| 12 | palestras dadas em 2026 | agenda exportada, eventos com "palestra" no título | CONFIRMADO |
| 321 | membros da comunidade | pessoa disse de cabeça | [VERIFICAR] |
```

Fontes e como contar (troque 2026 pelo ano escolhido):

- **Currículo ou LinkedIn.** Peça o PDF ou o texto colado. Conte itens datados no ano: palestras, publicações, cursos, projetos.
- **Agenda.** Peça o export `.ics` (Google Agenda: Configurações, Importar e exportar). Conte eventos do ano por palavra do título. Mostre a lista contada para a pessoa confirmar o que entra.
- **Redes sociais.** A pessoa cola ou manda print dos insights (Instagram: Painel profissional; LinkedIn: Análises). Use o número exatamente como está na tela e anote o período. Seguidores, views, posts publicados, o post de maior alcance.
- **Claude Code.** Cada arquivo `.jsonl` em `~/.claude/projects` é uma sessão:
  ```bash
  find ~/.claude/projects -name '*.jsonl' -newermt '2026-01-01' ! -newermt '2027-01-01' | wc -l   # sessões
  ls ~/.claude/projects | wc -l                                                                  # projetos
  ```
  O Claude Code apaga sessões antigas sozinho (30 dias por padrão), então esse total é um piso. Escreva "mais de N", nunca um total do ano que você não tem.
- **Claude (chat).** Em Configurações, Privacidade, Exportar dados, a pessoa recebe um `conversations.json`. Conte as conversas com `created_at` no ano.
- **Git.** Em cada repositório que a pessoa indicar:
  ```bash
  git log --since=2026-01-01 --until=2027-01-01 --author="$(git config user.email)" --oneline | wc -l
  ```
  Se ela usa a CLI `gh` logada, o total de contribuições do ano sai de `gh api graphql` com `contributionsCollection`.
- **Outros.** Qualquer app que exporte ou mostre um total (corrida, leitura, estudo, música). Print conta como fonte.

Ao fim, mostre a tabela e pergunte dos `[VERIFICAR]`: "consegue me mandar a fonte desses, ou eu tiro?". O que não fechar sai do roteiro ou vira frase sem número.

## Passo 3. Copy

Formato: segunda pessoa, como se o app estivesse contando para ela. "Você subiu em 12 palcos." "Seu status de relacionamento: você e o prazo. É complicado."

- Uma ideia por slide. Título curto, número gigante, um fecho de humor.
- Humor leve e a favor da pessoa: ri do ano, não de ninguém. Nada de cliente, empregador ou colega como piada.
- O número é a estrela: `tam` de 200 a 360, com `contar`.
- Rótulos (as etiquetas coloridas) carregam o comentário engraçado ou o detalhe: "1 era karaokê", "todo dia".
- Texto mínimo. Se a linha encolheu no aviso do validador, corte palavra em vez de aceitar letra pequena.

Estrutura que funciona (adapte ao que a pessoa tem):

1. Capa: nome ou profissão, "Wrapped", ano (carimbo), foto, confete.
2. O número principal do ano (contagem gigante).
3. Top 5 (alinhado à esquerda, stickers ancorados nas linhas).
4. Uma conquista com lugar ou prêmio (carimbo).
5. "Seu status de relacionamento" ou outra piada de formato.
6. Comunidade ou alcance: "0 → N" com a ilustração `pessoas`.
7. Uma frase ou hábito do ano (efeito `digitar`).
8. Redes: três contagens com `**negrito**` e a ilustração `grafico`.
9. Fecho: "E 2027?", convite para a pessoa que está vendo contar o número dela.

Mostre o roteiro em texto (slide a slide, com o número e a fonte) e espere o ok antes de montar o JSON.

## Passo 4. Foto e logos

Peça à pessoa:

- **Uma a três fotos dela recortadas**: PNG com fundo transparente, da cintura para cima, boa luz. No iPhone, segurar o dedo em cima da pessoa na foto até o contorno brilhar e tocar em Copiar já recorta; qualquer removedor de fundo serve. Foto com fundo gera aviso no validador.
- **Logos** dos eventos, ferramentas e comunidades que ela quer mostrar, em PNG. Logo escuro sobre fundo escuro some: use `"fundo": "branco"` ou `"circulo": true`.
- **Avatar** (opcional), quadrado, para o topo.

Salve tudo em `meu/assets/`. Enquanto a foto não chega, use `exemplo/assets/foto-placeholder.png` para ir ajustando o layout. Sem logo, use rótulo com o nome do evento: fica bom e não depende de arquivo.

## Passo 5. Montar o JSON

```bash
mkdir -p meu/assets && cp exemplo/wrapped.json meu/wrapped.json
```

Reescreva `meu/wrapped.json` com o roteiro aprovado, seguindo [formato.md](formato.md). Em cada slide com número, preencha `"fonte"` com a mesma fonte de `meu/numeros.md`. Parta dos layouts do exemplo: as posições dos stickers ali já respeitam a tela.

## Passo 6. Renderizar e conferir

Sempre nesta ordem, um render por vez (vídeo é pesado; não rode dois ao mesmo tempo):

```bash
python3 -m engine validar meu/wrapped.json
python3 -m engine render meu/wrapped.json --sem-mp4
```

1. Resolva todos os erros e leia cada aviso do validador.
2. Abra `meu/saida/grade.jpg` e depois cada `meu/saida/png/slide-NN.png` em tamanho cheio. Olhe de verdade, slide por slide:
   - algum sticker cobre texto, rosto ou outro sticker?
   - algum texto encosta na borda, na assinatura do topo ou na foto?
   - todo número bate com `meu/numeros.md`?
   - acento, nome próprio e @ estão certos?
   - o logo aparece (não sumiu no fundo escuro)?
3. Confira o meio da animação nos slides com contagem, carimbo ou digitação:
   ```bash
   python3 -m engine quadro meu/wrapped.json --slide 2 --t 1.5 -o meu/saida/quadro.png
   ```
4. Ajustou o JSON? Rode de novo o render sem MP4 e olhe de novo. Só então:
   ```bash
   python3 -m engine render meu/wrapped.json
   ```
   Leva perto de um minuto por slide. Ao fim, confirme que existe um MP4 por slide em `meu/saida/mp4/`.

Não diga que conferiu um quadro que você não abriu.

## Passo 7. Entregar

Escreva `meu/saida/legenda.txt` com:

- 1 linha de gancho ("Meu 2026 em 9 números.");
- 2 a 4 linhas contando o destaque do ano, na voz da pessoa;
- uma pergunta para quem lê ("Qual foi o seu número do ano?");
- até 5 hashtags, se ela usa.

Na resposta final, entregue:

- o caminho de `meu/saida/mp4/`, `meu/saida/png/` e da legenda;
- como postar: carrossel no Instagram no formato 4:5, um MP4 por slide na ordem; a música entra pelo próprio app (algo perto de 115 BPM casa com o pulso da arte; outro ritmo, mude `config.bpm`);
- a lista do que ficou `[VERIFICAR]` e saiu da arte, para ela decidir se busca a fonte.
