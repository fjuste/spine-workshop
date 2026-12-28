# Roteiro do workshop Spine

Uma hora: 50 minutos de conversa e 10 de perguntas. O público são desenvolvedores da Selbetti. O fio é uma pergunta, "qual foi a receita da Vivalar?".

O deck é `workshop/slides.html`, aberto do disco. Teclas: seta para a direita, PageDown ou espaço avançam; seta para a esquerda ou PageUp voltam; Home e End vão ao início e ao fim. O número depois de `#` no endereço abre um slide direto.

## Preparação

### Na véspera

Faça isto depois que a tarefa do workshop estiver integrada na `develop`, para as cópias terem o deck.

São duas cópias do projeto. A primeira fica planejada e não executada: é a demo ao vivo. A segunda fica executada e colhida: é a reserva. Cronometre a segunda, porque ela é o ensaio.

```bash
# na raiz do projeto
git clone -b develop ~/Workspace/infra/selbetti/spine-workshop ~/Workspace/demo/spine-demo
cp -r data ~/Workspace/demo/spine-demo/          # data/ não está no Git
cd ~/Workspace/demo/spine-demo && uv sync
# no Claude Code: rode o prompt da demo, aprove o plano e rode /spine-commit

cd ~/Workspace/demo && cp -r spine-demo spine-demo-pronta
cd spine-demo-pronta && rm -rf .venv && uv sync
# no Claude Code: /spine-execute <arquivo da tarefa>, depois /spine-harvest <arquivo da tarefa>
uv run python run.py
```

As cópias têm o projeto local como `origin`, e nenhum script do Spine faz push. Nada chega ao GitHub.

Confira se o público consegue abrir `github.com/fjuste/spine-workshop`, o endereço do último slide.

### 15 minutos antes

- Fonte do terminal grande o bastante para o fundo da sala.
- Notificações desligadas.
- Permissões do Claude Code já aceitas em `spine-demo`.
- Abertos: o deck em tela cheia, o painel, o editor e três terminais (o da demo, o da cópia pronta e um na raiz do projeto).
- Ponteiro do mouse fora do slide.

## Demo ao vivo

A demo acrescenta uma coluna ao painel: pequena, visível e sem nenhuma definição de negócio nova.

Prompt do planejamento, usado na véspera:

```text
/spine-plan skip discovery. Na aba Vendas, no bloco "Estados: receita e receita média por pedido", acrescente a coluna "Participação": receita de itens do estado dividida pela receita de itens do filtro, em percentual. Mude só pipeline/painel_assets/tab_vendas.js e tests/test_painel.py. No ciclo de teste rode só tests/test_painel.py; a suíte completa roda uma vez, no fim, com os arquivos de teste em paralelo.
```

**Disparo, no minuto 20** (slide `ciclo`), no terminal da demo:

```text
/spine-execute <arquivo da tarefa>
```

**Retorno, no minuto 45** (slide `demo`). Mostre nesta ordem:

1. O status no arquivo da tarefa.
2. O teste novo, com `git diff tests/test_painel.py`.
3. Rode `uv run python run.py` e abra `painel/index.html` da cópia, na aba Vendas, com a coluna nova.

Só a suíte completa leva cerca de 2 min 35 s. Quem decide é o tempo do ensaio: se a execução passar de 20 minutos, mostre `spine-demo-pronta` e deixe a demo rodando.

## Se algo falhar

| Ação ao vivo | Se falhar |
| --- | --- |
| Sessão nova com "onde estamos?" | Use o trecho que está no slide `onde-estamos`. |
| Execução da demo | Mostre o arquivo da tarefa, o teste e o painel de `spine-demo-pronta`. |
| Link do painel no slide | Use a captura que está no slide. |
| Rede | O deck funciona offline. No painel, só os mapas precisam de internet. |

Se atrasar, corte primeiro o slide `meta-epico` e depois o `tempo`.

## capa · 0–1 min

**Na tela:** título "Spine: como um agente entrega sem se perder" e o subtítulo "A história de um número".

**Fala:** Bom dia. Eu quero mostrar como um agente de código entrega um projeto sem se perder no caminho. Um agente é um modelo que lê arquivos, roda comandos e altera código. O Spine é o conjunto de regras, memória e comandos que eu coloco em volta dele. Em vez de uma lista de recursos, vou seguir um número.

**Passagem:** E começo perguntando para vocês.

## votacao · 1–3 min

**Na tela:** a pergunta e quatro valores. A próxima tecla revela o que cada um é.

**Fala:** A Vivalar é o marketplace deste projeto. Qual foi a receita dela? Levantem a mão para A, B, C ou D. *(Espere os votos e avance.)* A é o preço dos itens. B soma o frete. C é o valor pago. D é um erro de junção: cruzar itens com pagamentos repete o pagamento a cada item. A, B e C são contas possíveis sobre a base inteira. Só D está simplesmente errado. E o número oficial não é nenhum dos quatro, porque ele cobre apenas o período de análise.

**Passagem:** Este é o número oficial.

## painel · 3–5 min

**Na tela:** R$ 13.449.529,68, a captura do painel e o botão que abre o painel.

**Fala:** São os itens vendidos de janeiro de 2017 a agosto de 2018, sem frete, sem pedidos cancelados e sem indisponíveis. Ele parte do mesmo preço de itens da opção A, com o recorte aplicado. *(Abra o painel.)* O painel tem cinco abas. Um comando reconstrói tudo, dos arquivos brutos até esta tela. Isso foi construído em cerca de seis horas, quase tudo por agentes.

**Passagem:** Se o agente faz isso sozinho, para que mais alguma coisa?

## problema · 5–7 min

**Na tela:** três lacunas: esquece, decide sem avisar, diz que terminou.

**Fala:** O agente sabe programar. O que falta é outra coisa. Primeiro, ele esquece: cada sessão começa do zero. Segundo, ele decide sem avisar. Na receita, havia três respostas defensáveis. Se ele escolhe calado, alguém descobre na reunião. Terceiro, ele diz que terminou sem provar. Quem já usou um agente por uma semana conhece os três.

**Passagem:** O Spine ataca cada um com uma parte.

## tres-partes · 7–10 min

**Na tela:** regras, memória, comandos e scripts, cada um com o seu caminho.

**Fala:** São três partes. Regra é um texto que o agente carrega em toda sessão: como trabalhar, quando parar, o que nunca fazer. Memória é o que o projeto já sabe, escrito em Markdown no próprio repositório. Comando é um procedimento que eu chamo pelo nome, como `/spine-plan`. Script é um programa comum, que faz sempre a mesma coisa. A divisão é a ideia central. O modelo escreve o texto: o plano, a entrega, o motivo de uma decisão. O script faz a mecânica: numerar, criar a branch, mudar o status, validar. Eu não peço ao modelo para lembrar de um passo que um programa garante.

**Passagem:** Vamos testar a primeira lacuna, a do esquecimento.

## onde-estamos · 10–13 min

**Na tela:** um trecho da saída do `brief`, para o caso de a sessão ao vivo falhar.

**Fala:** Vou abrir uma sessão nova, sem histórico nenhum, na raiz do projeto, e perguntar só isto: onde estamos? *(Digite e espere.)* Reparem no que ele fez. Uma regra manda rodar o `brief`, que é um script. O script lê o repositório e imprime onde o projeto está, o que foi entregue e o próximo passo. O agente não precisou adivinhar nem reler o código.

**Passagem:** De onde o script tirou isso?

## mapa-memoria · 13–16 min

**Na tela:** a árvore de `docs/memory/`.

**Fala:** Desta pasta. Em `global` fica o que muda pouco: escopo, termos do negócio e arquitetura. Em `ledger` fica o que muda a cada entrega: roadmap, decisões, aprendizados e entregas. Em `epics` ficam os épicos, que agrupam tarefas de uma mesma meta. Uma tarefa é um arquivo: aberta, fica em `active_tasks`; colhida, vai para `completed_tasks`. Tudo está no Git, então tem revisão, histórico e merge. E o agente não lê tudo. Ele começa pelo `digest`, um resumo curto gerado por script, e abre um arquivo só quando a tarefa pede.

**Passagem:** O que mais vale nessa pasta são os porquês.

## decisao-aprendizado · 16–20 min

**Na tela:** a decisão sobre a receita e o aprendizado LEARN-003.

**Fala:** À esquerda, uma decisão. Ela registra o que foi decidido, o motivo e o que foi descartado. Receita é o preço dos itens porque ele existe por produto, categoria e vendedor, e por isso soma em qualquer visão. O valor pago não tem categoria. Daqui a seis meses, ninguém precisa discutir isso de novo, nem pessoa nem agente. À direita, um aprendizado, que é um tropeço anotado com causa e prevenção. O painel rolava de lado no celular e o teste passava. A causa: uma caixa de seleção cresce até o tamanho da maior opção, e as categorias do teste tinham nomes curtos. A regra que ficou: a amostra de teste tem o tamanho do dado real. A próxima tarefa de tela já começa sabendo disso.

**Passagem:** Decisão e aprendizado nascem dentro de um ciclo.

## ciclo · 20–23 min

**Na tela:** o ciclo, de `bootstrap` a `harvest`, voltando ao `roadmap`.

**Fala:** Antes de explicar, vou disparar a nossa tarefa. *(Rode o `/spine-execute` na demo.)* Ela acrescenta uma coluna ao painel. Voltamos nela no fim. O ciclo é este. O `bootstrap` roda uma vez e escreve a memória inicial. O `roadmap` define metas e ideias. O `plan` planeja uma tarefa, o `epic` planeja várias. O `execute` implementa. O `harvest`, que quer dizer colher, fecha a entrega e devolve o que se aprendeu.

**Passagem:** Vou descer um caminho desse ciclo, da meta até o código.

## meta-epico · 23–26 min

**Na tela:** G2, I2, o épico fj-E02 e as quatro tarefas.

**Fala:** Meta é um resultado que dá para medir. A G2 era: um número, uma definição, com seis definições decididas e testadas. Ideia é uma aposta para chegar na meta. A I2 era decidir e aplicar essas definições em um só lugar, a camada silver, onde o dado é limpo e modelado. O épico juntou quatro tarefas, com as dependências entre elas: registrar as definições, criar as dimensões, criar os fatos e checar tudo. Cada tarefa é pequena o bastante para ter prova própria.

**Passagem:** Antes de escrever essas tarefas, o agente fez uma coisa importante. Ele perguntou.

## pergunta · 26–29 min

**Na tela:** a pergunta sobre a receita, com as três opções e a escolhida.

**Fala:** Esta é a pergunta como ela apareceu. Vem com os três valores medidos na base, o que há de estranho no valor pago, e uma recomendação. Eu respondi em uns trinta segundos. É esse o trabalho que sobra para a pessoa: decidir, com os números na frente. Foram 34 rodadas de perguntas no planejamento e nas revisões, e nenhuma enquanto um épico executava. Uma ressalva: eu decidi em nome do cliente. Comercial e operações ainda não confirmaram.

**Passagem:** Decidido, a decisão vira teste.

## tarefa · 29–32 min

**Na tela:** vermelho com 11 falhas, verde com 62 testes, e as três partes do arquivo da tarefa.

**Fala:** Esta é a tarefa dos fatos. Primeiro o teste, antes do código: 11 falharam e 12 passaram. Depois o código, até os 62 passarem. O arquivo da tarefa tem três coisas que eu olho. Os critérios de aceite, que são frases verificáveis, cada uma com o seu teste. As notas de execução, onde o agente anota na hora o que saiu do plano; nesta tarefa, ficou registrado que não houve desvio. E a evidência: os comandos rodados e o resultado. Sem as duas últimas, o script não deixa a tarefa ir para revisão.

**Passagem:** Passou. Falta fechar.

## harvest · 32–35 min

**Na tela:** os quatro passos e os dois comandos.

**Fala:** Colher é transformar trabalho pronto em memória. O script `task close` marca a tarefa como feita, move o arquivo e cria o esqueleto da entrega. O modelo preenche: o que mudou, o que deu errado, que decisão ficou. Depois o `task ship` gera os índices, confere a tarefa, faz o commit e integra na `develop`. Código e memória entram no mesmo commit, então um não anda sem o outro. E nenhum script faz push. Publicar continua sendo meu.

**Passagem:** Falei em regra, script e comando. Vale separar as peças.

## regras-skills-scripts · 35–39 min

**Na tela:** a tabela com regra, skill, comando, script e subagente.

**Fala:** A regra está sempre carregada, então eu mantenho poucas. A skill é uma instrução empacotada que só entra quando é chamada; aqui, a de teste primeiro. O comando é uma skill que uma pessoa digita, como o `harvest`. O script é determinístico: mesma entrada, mesma saída, sem gastar modelo. E o subagente é outra sessão do modelo, com contexto novo, que recebe uma tarefa e devolve um relatório. Um jeito de escolher onde colocar algo: se precisa valer sempre, é regra. Se é um procedimento que às vezes se usa, é skill. Se não admite variação, é script.

**Passagem:** O subagente merece um minuto a mais.

## subagentes · 39–42 min

**Na tela:** 15 quadrados para planejar e 15 para executar.

**Fala:** Foram 15 tarefas e 30 subagentes: um planejou e outro executou cada uma. Cada um recebe arquivos, não a conversa. Isso tem um efeito útil. Se o plano só faz sentido para quem acompanhou a conversa, quem executa tropeça, e o problema aparece cedo. E as execuções rodam uma de cada vez, porque há uma só árvore de trabalho e um só escritor da memória. Se uma falha, a fila para.

**Passagem:** Quanto tempo levou isso tudo?

## tempo · 42–45 min

**Na tela:** a barra com 2h41, 2h26 e 0h46, e os modelos de cada fase.

**Fala:** Perto de seis horas, e isto é tempo de relógio, com as minhas pausas dentro. Não é tempo de agente. Planejar levou um pouco mais que executar, contando o bootstrap e o roadmap. O resto foi revisão, commit e intervalo. Eu uso o Opus para pensar: bootstrap, roadmap, épico e plano. E o Sonnet para fazer: executar, colher e commitar.

**Passagem:** Falando em executar, vamos ver a nossa.

## demo · 45–47 min

**Na tela:** três passos: status, teste e painel.

**Fala:** Voltando à demo. *(Mostre o status no arquivo, o teste novo e a coluna.)* Vejam o status, o teste que foi escrito antes e a coluna no painel. Se ainda estiver rodando, eu mostro a cópia que rodou ontem com o mesmo plano.

**Passagem:** Nem tudo saiu liso, e isso também está registrado.

## errado · 47–49 min

**Na tela:** o teste que reescreveu o painel, os mapas e as definições não confirmadas.

**Fala:** Três coisas. Um teste reescrevia o painel versionado, e todos os testes passavam. Virou aprendizado. Os mapas de fundo precisaram de uma pessoa olhando em um navegador comum. E as definições ainda esperam comercial e operações. O processo não elimina erro. Ele faz o erro aparecer e ficar anotado.

**Passagem:** Se quiserem experimentar, o caminho é curto.

## comecar · 49–50 min

**Na tela:** os seis passos, da instalação ao `harvest`.

**Fala:** Você instala a partir de um clone do Spine, em um repositório Git com a branch `develop`. Depois bootstrap, roadmap, plan, execute e harvest. Comece por uma tarefa pequena.

**Passagem:** E agora as perguntas de vocês.

## perguntas · 50–60 min

**Na tela:** três perguntas para abrir a conversa e os dois endereços.

**Fala:** Quem começa? Se ninguém começar, eu começo por vocês. Onde o seu projeto perde contexto entre duas sessões? Qual regra do seu sistema só existe na cabeça de alguém? E que prova você exige antes de aceitar um "terminei"?

**Passagem:** Obrigado. Os dois repositórios estão na tela.
