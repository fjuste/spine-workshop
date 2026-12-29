# Caderno de atividades Vivalar

28 de dez. de 2026 · @Filipi Ribeiro

Você vai recriar do zero, com o SPINE, o projeto apresentado no workshop. A Vivalar tem cinco respostas para “quanto faturamos”. No fim, ela terá uma só, em um painel com cinco abas.

## Como usar

Faça as atividades na ordem. Cada uma diz onde digitar, o que digitar, o porquê e o que você deve ver.

| Onde | Significa |
| --- | --- |
| **Terminal** | Terminal integrado do VS Code (Git Bash no Windows) |
| **Chat** | Aba do chat do Claude Code |

| Atividade | O que você entrega | Nosso tempo |
| --- | --- | --- |
| 0. Preparar | Projeto criado, com SPINE, PRD e dados | não medido |
| 1 e 2. Contexto e roadmap | Memória do projeto, 3 metas e 3 ideias | 15 min |
| 3. Bronze e perfil | 9 tabelas e o relatório da base | 40 min |
| 4. Silver | 6 definições de negócio, 9 tabelas e testes | 1h |
| 5. Gold e painel | 12 tabelas e 5 abas | 3h20 |
| 6. Tarefa avulsa | Uma coluna nova no painel | não medido |
| 7. Publicar e retomar | Projeto no GitHub | não medido |

Os tempos são do projeto de referência, com pausas incluídas. Não precisa fazer tudo no mesmo dia: o SPINE guarda onde você parou.

O [projeto de referência](https://github.com/fjuste/spine-workshop) serve para comparar no fim de cada atividade. Tente a sua versão antes de olhar. Nomes de arquivos e quantidade de tarefas podem ser diferentes; os números precisam bater.

## Atividade 0. Preparar o projeto

Tenha antes:

- [ ] Python 3.11, uv, Git e Google Chrome
- [ ] VS Code com o Claude Code instalado e login feito
- [ ] Os 9 CSVs da [base da Olist no Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), já descompactados
- [ ] Seu nome no Git: `git config --global user.name "Seu Nome"`. As iniciais viram o código das suas tarefas

**Onde:** Terminal, uma vez no seu computador.

```bash
git clone https://github.com/fjuste/spine.git ~/Workspace/ide/spine
git config --global spine.language pt-BR
```

**Onde:** Terminal, na pasta onde você guarda projetos. No Windows, troque `python3` por `py -3` em todo o caderno.

```bash
mkdir vivalar-medalhao && cd vivalar-medalhao
git init -b main
git commit --allow-empty -m "chore: init"
python3 ~/Workspace/ide/spine/scripts/spine.py install
printf "data/\n.venv/\n__pycache__/\n" >> .gitignore
mkdir -p docs data/raw
curl -fL -o docs/PRD.md https://raw.githubusercontent.com/fjuste/spine-workshop/main/docs/documentation/PRD-varejo-medalhao.md
```

Copie os 9 CSVs para `data/raw`. Depois salve e abra o projeto:

```bash
git add -A
git commit -m "chore: vendor Spine into project"
git checkout -b develop
code .
```

**Por quê:** o SPINE trabalha a partir da branch `develop`. O `.gitignore` impede que os dados subam para o Git.

**Você deve ver:** as pastas `.spine` e `docs/memory`, e os comandos `/spine-` ao digitar barra no chat.

Leia o `docs/PRD.md` antes de seguir. É dele que a IA tira o que construir, e é com ele que você confere os planos.

## Atividade 1. Dar contexto à IA

**Onde:** Chat.

```
/model opus
/spine-bootstrap Use docs/PRD.md como briefing do projeto. Pergunte só o que ele não responde.
```

**Por quê:** a IA grava o contexto em `docs/memory/`, e você não precisa explicar o projeto de novo a cada sessão.

**Você deve ver:** `greenfield: yes`, algumas perguntas, uma por vez, e os arquivos de `docs/memory/global/` preenchidos. Se não souber uma resposta, diga “decide later”.

## Atividade 2. Priorizar o trabalho

**Onde:** Chat.

```
/spine-roadmap
```

Quando ela perguntar as metas, responda:

```
São três metas, nesta ordem, com uma ideia para cada uma:
1. Dado bruto confiável: bronze com os 9 arquivos e perfil que confere os números de referência do PRD.
2. Uma definição por número: as definições em aberto decididas e aplicadas só na silver, com testes.
3. Respostas em um lugar: gold e painel de 5 abas, com o mesmo número na tela e na consulta.
```

**Por quê:** cada ideia ganha um código e uma nota de prioridade. Com uma ideia por meta, cada meta vira um épico.

**Você deve ver:** três ideias em `docs/memory/ledger/roadmap.md`. Este caderno usa I1, I2 e I3; se os seus códigos forem outros, troque nos comandos.

**Onde:** Terminal. Salve antes de seguir:

```bash
git add -A
git commit -m "docs: contexto e roadmap"
```

## Atividade 3. Construir a bronze e o perfil

**1. Planeje.** Onde: Chat.

```
/spine-epic I1 Fase 1 do docs/PRD.md: projeto Python, ingestão dos 9 arquivos e perfil da base, com a conferência dos números de referência. Crie o ambiente com uv init --bare --python 3.11.
```

Antes de aprovar o plano, confira:

- [ ] A bronze não limpa nem filtra nada
- [ ] O perfil compara a base com os totais da seção 2.2 e as medidas do anexo G do PRD
- [ ] Cada tarefa tem critérios de aceite e testes

**2. Salve o plano.** Onde: Terminal. Sem este commit, a execução é bloqueada.

```bash
git add -A
git commit -m "docs: plano da bronze"
```

**3. Execute.** Onde: Chat. Depois do `@`, escolha o arquivo do épico.

```
/spine-execute @docs/memory/epics/<arquivo-do-epico>.md
```

**Por quê:** a IA faz uma tarefa por vez, com o teste antes do código, registra o que aprendeu e junta cada uma na `develop`.

**4. Confira.** Onde: Terminal.

```bash
uv run python run.py
uv run pytest
uv run python -c "import duckdb, glob; [print(f, duckdb.execute(f\"select count(*) from '{f}'\").fetchone()[0]) for f in sorted(glob.glob('data/bronze/*.parquet'))]"
```

| Arquivo na bronze | Linhas esperadas |
| --- | --- |
| orders | 99.441 |
| order\_items | 112.650 |
| order\_payments | 103.886 |
| order\_reviews | 99.224 |
| customers | 99.441 |
| sellers | 3.095 |
| products | 32.951 |
| geolocation | 1.000.163 |
| tradução de categorias | 71 |

Abra também o relatório do perfil. Você vai usá-lo na próxima atividade.

## Atividade 4. Construir a silver

Aqui está a parte que a IA não resolve sozinha: decidir o que cada número significa.

**1. Planeje.** Onde: Chat.

```
/spine-epic I2 Fase 2 do docs/PRD.md, só a silver. Quero decidir as definições de negócio em aberto, uma pergunta por vez, com os números do perfil e a sua recomendação.
```

Pense na sua resposta antes de ver a do projeto de referência:

| Pergunta | O que decidimos | Por quê |
| --- | --- | --- |
| Qual é a receita oficial? | Preço dos itens, sem frete | Soma por produto, categoria e vendedor |
| Que pedidos contam como venda? | Todos, menos cancelados e indisponíveis | Venda a caminho também é venda |
| O que é atraso? | Entrega depois da data prometida, em dias corridos | É o que o comprador percebe |
| Que período entra? | Janeiro de 2017 a agosto de 2018 | As pontas da base são quase vazias |
| Que nota vale por pedido? | A da resposta mais recente | É a opinião final do comprador |
| Qual é o endereço do cliente? | O da última compra; o pedido mantém o seu | Venda antiga não muda de estado |

Para bater com os números deste caderno, use as mesmas decisões. Se decidir diferente, registre o motivo e espere outros totais.

Antes de aprovar o plano, confira:

- [ ] Cada definição é aplicada só na silver e tem um teste
- [ ] Nenhum pedido é apagado; os que não contam ficam marcados
- [ ] Itens e pagamentos são somados por pedido antes de juntar
- [ ] Clientes são contados por `customer_unique_id`

**2. Salve o plano.** Onde: Terminal.

```bash
git add -A
git commit -m "docs: plano da silver"
```

**3. Execute.** Onde: Chat.

```
/spine-execute @docs/memory/epics/<arquivo-do-epico>.md
```

**4. Confira.** Rode `uv run python run.py` e `uv run pytest` no Terminal. Depois, no Chat:

```
Some o preço dos itens, o frete e o valor pago na silver, na base inteira, e compare com a bronze. Não altere nada.
```

**Você deve ver:** R$ 13.591.643,70 em itens, R$ 2.251.909,54 em frete e R$ 16.008.872,12 pagos, iguais nas duas camadas.

## Atividade 5. Construir a gold e o painel

É a atividade mais longa. Se precisar parar, rode depois o mesmo `/spine-execute`: ele pula o que já terminou.

**1. Planeje.** Onde: Chat.

```
/spine-epic I3 Fase 2 do docs/PRD.md, gold e painel: as 12 tabelas do anexo D, as 5 abas da seção 5 e o aceite da seção 9. Inclua gold e painel no run.py e deixe os mapas por último.
```

Antes de aprovar o plano, confira:

- [ ] A gold e o painel não criam nenhuma definição nova
- [ ] Um teste compara o número da tela com o da gold
- [ ] O bloco que não responde a um filtro avisa na tela

**2. Salve o plano.** Onde: Terminal.

```bash
git add -A
git commit -m "docs: plano da gold e do painel"
```

**3. Execute.** Onde: Chat.

```
/spine-execute @docs/memory/epics/<arquivo-do-epico>.md
```

**4. Confira os números.** Onde: Terminal.

```bash
uv run python run.py
uv run pytest
uv run python -c "import duckdb; print(duckdb.sql(\"select sum(pedidos), sum(receita_itens), sum(receita_frete) from 'data/gold/gold_vendas.parquet' where status not in ('canceled', 'unavailable')\").fetchall())"
```

Abra `painel/index.html` no navegador, sem mexer nos filtros. A tela, a consulta e esta tabela precisam concordar:

| Indicador | Valor |
| --- | --- |
| Receita de itens | R$ 13.449.529,68 |
| Receita de frete | R$ 2.234.177,06 |
| Pedidos | 97.910 |
| Ticket médio | R$ 137,37 |
| Pedidos entregues | 96.203 |
| Entregas no prazo | 93,2% |
| Pedidos avaliados | 98.330 |
| Nota média | 4,09 |
| Clientes | 94.707 |
| Vendedores | 3.029 |

**5. Confira a tela.** Teste automático não vê tudo.

- [ ] As cinco abas abrem e os filtros mudam os números
- [ ] O tema claro e o escuro estão legíveis
- [ ] No celular, ou com a janela estreita, a página não rola de lado
- [ ] Os mapas aparecem (precisam de internet)

## Atividade 6. Fazer uma tarefa avulsa

Esta é a rotina do dia a dia: um pedido pequeno, sem épico.

**Onde:** Chat.

```
/spine-plan skip discovery. Na aba Vendas, no bloco de receita por estado, acrescente a coluna "Participação": receita de itens do estado dividida pela receita de itens do filtro, em percentual.
```

Aprove o plano e salve no Terminal com `git add -A` e `git commit -m "docs: plano da coluna Participação"`. Volte ao Chat, um comando de cada vez:

```
/spine-execute @docs/memory/active_tasks/<arquivo-da-tarefa>.md
/spine-harvest @docs/memory/active_tasks/<arquivo-da-tarefa>.md
```

**Por quê:** fora do épico, é você quem chama o `/spine-harvest`. Ele registra a entrega, faz o commit e junta na `develop`.

**Você deve ver:** depois de `uv run python run.py`, SP com 38,3%, RJ com 13,4% e MG com 11,7%, sem filtros.

## Atividade 7. Publicar e retomar

**Onde:** Chat. Atualize metas e notas com o que foi entregue:

```
/spine-roadmap --review
```

**Onde:** Terminal. Crie antes um repositório vazio e privado no GitHub.

```bash
git add -A
git commit -m "docs: revisão do roadmap"
git remote add origin <url-do-repositorio>
git push -u origin main develop
```

**Por quê:** o SPINE não faz push no fim das tarefas. Publicar é decisão sua.

Agora teste a memória. Feche o chat, abra uma sessão nova e pergunte só isto:

```
Onde estamos?
```

**Você deve ver:** o que foi entregue e o próximo passo, sem você explicar nada. No terminal, `python3 .spine/scripts/spine.py brief` mostra o mesmo sem gastar tokens.

## Desafio. Sua vez

Rode `/spine-roadmap --add-ideas`, escolha uma destas ideias da fase 3 do PRD e leve até o painel:

- Desempenho por vendedor. Decida antes a régua e o mínimo de pedidos
- Análise de sentimento dos comentários

## Você aprendeu?

- [ ] Sei dizer para que serve a pasta `docs/memory/`
- [ ] Sei quando usar `/spine-plan` e quando usar `/spine-epic`
- [ ] Li os critérios de aceite antes de aprovar
- [ ] Sei explicar por que a receita oficial não é o valor pago
- [ ] Conferi os números contra a origem
- [ ] Abri uma decisão e um aprendizado em `docs/memory/ledger/`
- [ ] Sei retomar o trabalho em uma sessão nova

## Se travar

| O que aconteceu | O que fazer |
| --- | --- |
| Os comandos `/spine-` não aparecem | Recarregue a janela do VS Code |
| Apareceu `greenfield: no` | Confira se `data/` está no `.gitignore` e se não há `pyproject.toml` |
| `BLOCKED: uncommitted changes` | Salve com `git add -A` e `git commit`, e rode o comando de novo |
| Aviso de que não há `origin` | Confirme para continuar |
| `uv` reclama da versão do Python | Peça para refazer com `uv init --bare --python 3.11` |
| A execução parou ou o limite de uso acabou | Quando puder, rode o mesmo `/spine-execute` |
| Commit recusado pela verificação do SPINE | Corrija o arquivo indicado, faça `git add` e repita |
| Receita perto de R$ 20 milhões | Itens e pagamentos foram juntados sem somar por pedido antes |
| Outro número não bateu | Compare as suas 6 definições com as da atividade 4 |
| A consulta não achou a tabela ou a coluna | Peça no chat a mesma consulta com os nomes do seu projeto |

Se continuar travado, mande a mensagem de erro e o número da atividade para Filipi Ribeiro ou Fernando Juste.
