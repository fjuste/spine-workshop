# Roteiro da demo SPINE

28 de dez. de 2026 · @Filipi Ribeiro

A apresentação tem 26 slides, em 50 minutos de conversa e 10 de perguntas. Você sai dos slides quatro vezes, por 11 minutos no total, sempre em um slide verde-escuro marcado “AO VIVO”.

## Mapa da apresentação

A demo é disparada no minuto 21 e conferida no minuto 42. Os minutos são os mesmos das notas do apresentador, onde está a fala completa.

| Minutos | Slides | O que acontece |
| --- | --- | --- |
| 0 a 1 | 1 | Abertura |
| 1 a 7 | 2 a 5 | A Vivalar, a reunião com a votação no chat (slide 3), o pedido e os quatro atos |
| 7 a 14 | 6 a 8 | A diferença entre os números, os cinco sistemas e o PRD |
| 14 a 20 | 9 a 11 | As três falhas do agente, quem faz o quê e o ciclo do SPINE |
| 20 a 21 | 12 | O pedido novo da Vivalar: a coluna “Participação” |
| 21 a 22 | 13 | **AO VIVO 1:** disparar a demo |
| 22 a 26 | 14 | **AO VIVO 2:** repositório, decisão da receita e “Onde estamos?” |
| 26 a 28 | 15 | O caminho de um número, da pergunta ao painel |
| 28 a 34 | 16 a 18 | O dia da construção, as camadas de dados e o peso das definições |
| 34 a 37 | 19 | **AO VIVO 3:** o painel no navegador |
| 37 a 42 | 20 e 21 | A volta à reunião e o que deu errado |
| 42 a 45 | 22 | **AO VIVO 4:** conferir a demo |
| 45 a 46 | 23 | O resultado: São Paulo com 38% da receita |
| 46 a 50 | 24 | O caderno de atividades |
| 50 a 60 | 25 e 26 | Perguntas e encerramento |

## Na véspera

A demo usa três pastas. A `spine-workshop` é o projeto pronto, a `spine-demo` fica com o plano aprovado e sem executar, e a `spine-demo-pronta` é a reserva, já executada no ensaio.

### 1. Projeto e cópia da demo

Onde: terminal Git Bash. Antes do terceiro comando, coloque os 9 CSVs da Olist em `~/Workspace/spine-workshop/data/raw`, porque a pasta `data` não vai para o Git.

```bash
git clone -b develop https://github.com/fjuste/spine-workshop.git ~/Workspace/spine-workshop
mkdir -p ~/Workspace/spine-workshop/data/raw ~/Workspace/demo
cd ~/Workspace/spine-workshop && uv sync && uv run python run.py

git clone -b develop ~/Workspace/spine-workshop ~/Workspace/demo/spine-demo
mkdir -p ~/Workspace/demo/spine-demo/data
cp -r ~/Workspace/spine-workshop/data/raw ~/Workspace/demo/spine-demo/data/
cd ~/Workspace/demo/spine-demo && uv sync
```

A cópia da demo aponta para a pasta local, e não para o GitHub. Nada do que rodar nela chega ao repositório do Fernando.

### 2. Plano da coluna “Participação”

Onde: VS Code aberto na pasta `spine-demo`, no chat do Claude Code.

```text
/spine-plan skip discovery. Na aba Vendas, no bloco "Estados: receita e receita média por pedido", acrescente a coluna "Participação": receita de itens do estado dividida pela receita de itens do filtro, em percentual. Mude só pipeline/painel_assets/tab_vendas.js e tests/test_painel.py. No ciclo de teste rode só tests/test_painel.py; a suíte completa roda uma vez, no fim, com os arquivos de teste em paralelo.
```

Leia o plano, aprove e salve no terminal. Sem esse commit, a execução é bloqueada.

```bash
git add -A
git commit -m "docs: plano da coluna Participação"
```

### 3. Ensaio na cópia de reserva

```bash
cd ~/Workspace/demo && cp -r spine-demo spine-demo-pronta
cd spine-demo-pronta && rm -rf .venv && uv sync
```

Abra a pasta `spine-demo-pronta` no VS Code e rode no chat, com o cronômetro ligado:

```text
/spine-execute @docs/memory/active_tasks/<tarefa>.md
```

Quando terminar, rode `uv run python run.py` no terminal e confira a coluna na aba Vendas: SP 38,3%, RJ 13,4%, MG 11,7%, RS 5,5% e PR 5,0%.

- [ ] Tempo da execução anotado
- [ ] Pasta `spine-demo` continua sem executar
- [ ] Apresentação lida em voz alta uma vez, com cronômetro

⚠️ Entre o disparo e a conferência há 21 minutos no plano. Se o ensaio passar de 20, conte com a cópia de reserva.

## 15 minutos antes

- [ ] PowerPoint no modo apresentador, com as notas visíveis só para você
- [ ] VS Code 1 na pasta `spine-demo`, com o arquivo da tarefa aberto e o Claude Code pronto
- [ ] VS Code 2 na pasta `spine-workshop`, com uma sessão nova do Claude Code, ainda sem mensagem
- [ ] VS Code 3 na pasta `spine-demo-pronta`, minimizado
- [ ] Navegador com o `painel/index.html` da pasta `spine-workshop`, sem filtros
- [ ] Permissões do Claude Code já aceitas na `spine-demo`
- [ ] Fonte do editor e do terminal aumentada, e notificações desligadas
- [ ] Compartilhamento da tela inteira, para a troca de janela aparecer na gravação
- [ ] Acesso ao caderno de atividades liberado para os participantes

## Os quatro momentos ao vivo

### AO VIVO 1: disparar a demo (slide 13, minuto 21)

Onde: VS Code 1, pasta `spine-demo`. Fique 1 minuto.

1. Mostre o plano em `docs/memory/active_tasks/`, só os critérios de aceite.
2. No chat do Claude Code, dispare a execução:

```text
/spine-execute @docs/memory/active_tasks/<tarefa>.md
```

3. Quando começar, deixe a janela aberta e volte aos slides.

Mensagem para o público: cada critério do plano vira um teste, e ninguém precisa responder pergunta agora.

### AO VIVO 2: o repositório (slide 14, minuto 22)

Onde: VS Code 2, pasta `spine-workshop`. Fique 4 minutos.

1. Abra uma tarefa concluída: `docs/memory/completed_tasks/fj-007-silver-facts.md`.
2. Abra a decisão da receita: `docs/memory/ledger/decisions/2026-12-28-official-revenue-item-price.md`. Leia o motivo e o que foi descartado.
3. Na sessão nova do Claude Code, digite:

```text
Onde estamos?
```

Mensagem para o público: a sessão não tem histórico, e mesmo assim responde o que foi entregue, o motivo e o próximo passo.

### AO VIVO 3: o painel (slide 19, minuto 34)

Onde: navegador, `painel/index.html` da pasta `spine-workshop`. Fique 3 minutos.

1. Na aba Vendas, sem filtros, mostre a receita de R$ 13,4 milhões.
2. Filtre o estado SP: a receita vai a R$ 5,2 milhões. Depois limpe o filtro.
3. Abra a aba Confiabilidade e mostre a conciliação entre itens, frete e valor pago.

Mensagem para o público: qualquer área que abrir o painel vê o mesmo número e consegue saber de onde ele saiu.

### AO VIVO 4: conferir a demo (slide 22, minuto 42)

Onde: VS Code 1, pasta `spine-demo`. Fique 3 minutos.

1. Mostre o status no arquivo da tarefa.
2. No terminal, mostre o teste novo:

```bash
git diff tests/test_painel.py
```

3. Gere o painel de novo:

```bash
uv run python run.py
```

4. Abra o `painel/index.html` desta pasta, na aba Vendas, e mostre a coluna “Participação”. São Paulo aparece com 38,3%.

Mensagem para o público: a coluna não existia no começo da apresentação e entrou com plano, teste e registro.

## Se algo sair do plano

| Se acontecer | Faça |
| --- | --- |
| Execução bloqueada por mudanças não salvas | Faça o commit do plano na `spine-demo` e dispare de novo |
| “Onde estamos?” travou | Rode `python3 .spine/scripts/spine.py brief` no terminal (no Windows, `py -3` no lugar de `python3`) |
| A demo ainda está rodando no slide 22 | Abra a `spine-demo-pronta` e avise que é a cópia do ensaio, feita com o mesmo plano |
| A demo falhou | Mostre em que ponto o SPINE parou e siga com a `spine-demo-pronta` |
| Mapas do painel sem fundo | É falta de internet; as outras abas funcionam sem rede |
| Você está adiantado | Abra 5 minutos de perguntas depois do slide 18, o que também dá tempo para a demo terminar |
| Você está atrasado | Pule o slide 18 e, se precisar, o 17 |

## Perguntas e fechamento

O Fernando responde às perguntas sobre os temas abaixo. Eles aparecem nos slides, mas não entram na sua fala.

- Regra, skill, comando, script e subagente: slide 10
- Os quatro passos do harvest e a divisão entre Opus e Sonnet: slide 11
- Os 30 subagentes, 15 para planejar e 15 para executar: slide 16

No slide 24, envie no chat os três links: [Caderno de atividades Vivalar](https://claude.ai/artifact/7tEFwRCWjs24RKbtwraEpX), [projeto de referência](https://github.com/fjuste/spine-workshop) e [SPINE](https://github.com/fjuste/spine).
