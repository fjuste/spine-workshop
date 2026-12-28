# Definições oficiais dos números da Vivalar

Este documento diz como cada número é calculado, qual evidência sustenta a regra e o que ela deixa de fora. As mesmas regras valem para todas as tabelas e para o painel.

As 6 definições foram decididas em 28/12/2026 pelo responsável do projeto, em nome da Vivalar. As áreas comercial e de operações ainda não as confirmaram.

A evidência vem do [perfil da base](perfil-bronze.md), que cobre compras de setembro de 2016 a outubro de 2018. Os números marcados com † não estão no perfil: foram calculados em 28/12/2026 direto na mesma base.

## Resumo

| # | Pergunta | Definição |
| --- | --- | --- |
| 1 | Qual é a receita oficial? | Receita de itens: a soma do preço dos itens, sem frete |
| 2 | Quais pedidos contam como venda? | Todos, menos os cancelados e os indisponíveis |
| 3 | O que é atraso? | Entrega depois da data prometida ao comprador, em dias corridos |
| 4 | Qual período os indicadores cobrem? | Compras de janeiro de 2017 a agosto de 2018 |
| 5 | Qual nota vale por pedido? | A da resposta mais recente |
| 6 | Qual é o endereço do cliente? | O da última compra; cada pedido mantém o seu |

## Números oficiais

Compras de janeiro de 2017 a agosto de 2018 †.

| Indicador | Valor |
| --- | --- |
| Pedidos que contam como venda | 97.910 |
| Receita de itens | R$ 13.449.529,68 |
| Receita de frete | R$ 2.234.177,06 |
| Ticket médio | R$ 137,37 |
| Pedidos entregues | 96.203 |
| Entregues no prazo | 89.672 (93,2%) |
| Pedidos avaliados | 98.330 |
| Nota média | 4,09 |

Do total da base à receita oficial †:

| Passo | Valor |
| --- | --- |
| Preço de todos os itens da base | R$ 13.591.643,70 |
| Menos cancelados e indisponíveis do período | R$ 92.183,10 |
| Menos todos os pedidos fora do período | R$ 49.930,92 |
| Receita de itens oficial | R$ 13.449.529,68 |

## 1. Receita oficial

**Regra.** A receita oficial é a receita de itens: a soma do preço dos itens, sem frete. A receita de frete aparece ao lado, como medida separada. O valor pago serve só para conferência, pedido a pedido, e nunca é chamado de receita nem dividido entre categorias. O ticket médio é a receita de itens dividida pelo número de pedidos que contam como venda.

**Evidência.** Na base inteira, o preço dos itens soma R$ 13,59 milhões, os itens com frete somam R$ 15,84 milhões e o valor pago soma R$ 16,01 milhões. O valor pago difere de itens mais frete em mais de um centavo em 303 pedidos. Ele também inclui R$ 0,16 milhão de 775 pedidos sem nenhum item, que não têm produto nem categoria.

**O que fica de fora.** O frete, mostrado à parte, e o valor pago nos pedidos sem item, mostrado na conciliação.

**Alternativas descartadas.**

- Itens mais frete: mistura o preço do produto com o frete cobrado do comprador.
- Valor pago: inclui pedidos sem item e não se divide por categoria sem um rateio inventado.
- Junção direta de itens com pagamentos, R$ 20,31 milhões: é erro de cálculo, porque repete o pagamento a cada item.

## 2. Pedidos que contam como venda

**Regra.** Receita, frete, número de pedidos e ticket médio contam todos os pedidos, menos os cancelados e os indisponíveis. Nenhum pedido é apagado da base: os que não contam ficam marcados.

**Evidência.** São 625 pedidos cancelados, com R$ 0,10 milhão em itens, e 609 indisponíveis, dos quais 603 não têm item. Os entregues são 96.478 dos 99.441 pedidos. Os demais, 1.729, estão a caminho ou em preparação.

**O que fica de fora.** No período oficial, 1.182 pedidos e R$ 92.183,10 em itens †. Os 8 pedidos entregues sem data de entrega contam como venda, mas não entram nos indicadores de entrega.

**Alternativas descartadas.**

- Só pedidos entregues, R$ 13,22 milhões: deixa de contar vendas feitas que ainda não chegaram.
- Todos os pedidos: conta como venda o que foi cancelado ou não pôde ser atendido.

## 3. Atraso

**Regra.** Um pedido atrasa quando é entregue depois da data prometida ao comprador. A conta usa dias corridos e compara datas, sem a hora: entregue no próprio dia prometido está no prazo. Só entram pedidos com situação entregue e data de entrega. As faixas são: adiantado, no prazo, até 3 dias, de 4 a 7 dias e mais de 7 dias.

**Evidência.** Dos 96.470 pedidos entregues com data, 6.534 atrasaram (6,8%). O prazo médio prometido é de 24,4 dias e o real, de 12,5 dias. A promessa é folgada, por isso o painel mostra os dois prazos ao lado da taxa.

**O que fica de fora.** Os 8 pedidos entregues sem data, os 6 cancelados que têm data de entrega e todos os que ainda não chegaram. A data limite de postagem do vendedor não é usada neste ciclo.

**Alternativas descartadas.**

- Data limite de postagem: mede o vendedor, e não o que o comprador percebe. Foram 8.711 pedidos postados depois do limite, mas só 1.814 deles também chegaram atrasados.
- Comparar com a hora: 7.826 pedidos ficariam atrasados. A data prometida não traz hora, então toda entrega feita durante o próprio dia prometido contaria como atraso.

**Atraso e nota.** Na base inteira, a nota média é 4,29 nos pedidos no prazo e 2,27 nos atrasados. As notas 1 ou 2 são 9,3% no prazo e 62,4% com atraso. Isso é associação, e não causa: os dados mostram que as duas coisas andam juntas, mas não provam que o atraso, sozinho, derruba a nota. Só 32,5% das notas 1 ou 2 de pedidos entregues vêm de pedidos atrasados.

## 4. Período de análise

**Regra.** Os indicadores cobrem compras de janeiro de 2017 a agosto de 2018. O mês é sempre o da compra. A conferência contra os dados brutos usa a base inteira.

**Evidência.** O período tem 99.092 dos 99.441 pedidos. Antes dele há 329 pedidos em 3 meses de 2016, sem nenhum em novembro. Depois dele, setembro e outubro de 2018 têm 20 pedidos e nenhuma entrega.

**O que fica de fora.** 349 pedidos e R$ 0,05 milhão em itens. Eles continuam na base, marcados como fora do período.

**Alternativas descartadas.**

- Base inteira: os meses quase vazios das pontas criariam altas e quedas que não existiram.

## 5. Nota por pedido

**Regra.** Cada pedido tem uma nota válida: a da resposta mais recente do comprador. A nota média conta todos os pedidos avaliados do período, em qualquer situação, inclusive os cancelados.

**Evidência.** A base tem 99.224 avaliações para 98.673 pedidos. São 547 pedidos com mais de uma avaliação, e em 202 deles as notas divergem. Outros 789 códigos de avaliação aparecem em mais de um pedido, sempre da mesma pessoa †. A média geral é 4,09 com qualquer das regras testadas; a escolha muda a nota do pedido, e não o total. No período, 1.149 dos pedidos avaliados são cancelados ou indisponíveis e entram na média. Sem eles, a média seria 4,12 †.

**O que fica de fora.** 551 avaliações mais antigas de pedidos avaliados mais de uma vez. Elas continuam na base, marcadas como não válidas. Outros 768 pedidos não têm avaliação e não entram na média.

**Alternativas descartadas.**

- Data de envio da pesquisa mais recente: 156 pedidos têm empate e ficariam sem critério claro.
- Primeira resposta: ignora a opinião final do comprador.
- Todas as avaliações: um pedido com duas respostas pesaria o dobro.
- Só pedidos que contam como venda: deixaria de fora a opinião de quem cancelou ou não recebeu.

## 6. Endereço do cliente

**Regra.** Cliente é a pessoa, e não o código criado a cada pedido. O endereço da pessoa é o da última compra. Cada pedido mantém o endereço com que foi feito, e as vendas por estado e cidade usam o endereço do pedido.

**Evidência.** São 96.096 pessoas para 99.441 códigos de cliente. Entre elas, 250 têm mais de um prefixo de CEP, 122 mais de uma cidade e 39 mais de um estado. Só 43 pedidos saíram de um estado diferente do endereço mais recente da pessoa †.

**O que fica de fora.** Os endereços antigos não aparecem no cadastro da pessoa, só nos pedidos dela.

**Alternativas descartadas.**

- Primeiro endereço: fica velho quando a pessoa se muda.
- Endereço da pessoa também nos pedidos: moveria vendas antigas para o estado atual do cliente.

## Regras de exibição do painel

Estas regras dizem como o painel mostra os números. Nenhuma delas cria ou muda uma definição de negócio.

- **Período.** O painel cobre o período de análise (definição 4). Só a aba Confiabilidade mostra a base inteira (conciliação) e a carga atual (verificações e perfil).
- **Filtros.** O painel abre no período inteiro. O status começa em "Vendas válidas" (definição 2); ao escolher um status, só ele aparece. O bloco ou cartão que não responde a um filtro diz isso na tela.
- **Variação.** Compara com o período imediatamente anterior, de mesma duração, quando ele cabe nos dados; senão, "sem período anterior". Valores e contagens variam em %, percentuais em pontos percentuais. Sem valor para comparar, "sem base para comparar".
- **Estado do cliente.** Nas vendas é o endereço do pedido; nos cartões, mapa e ranking de clientes é o da última compra (definição 6).
- **Clientes e vendedores.** Contam quem tem ao menos uma venda válida em todo o período de análise; não respondem a período nem a status. Cidades e estados atendidos são os de entrega dos pedidos do filtro; cidade é o par estado e nome.
- **Estado do vendedor.** É o do cadastro, e não o indicado pelo prefixo do CEP (diferem em 35 de 3.029 vendedores †).
- **Mapas.** Um ponto por prefixo de CEP; onde há vendedores de mais de um estado de cadastro no mesmo prefixo, um ponto por estado. Quem está em prefixo sem coordenada fica fora do mapa, e a tela diz quantos. O mapa abre mostrando o Brasil inteiro.
- **Categorias em Vendas.** Um pedido conta uma vez em cada categoria que contém, então os pedidos não se somam entre categorias; o ticket da categoria é a receita dela dividida por esses pedidos. O filtro de categoria destaca a escolhida nas listas das 10 maiores e 10 menores, sem recortá-las. O bloco "Categoria mês a mês" mostra a escolhida ou, sem escolha, a de maior receita.
- **Pagamentos.** Mostram o valor pago, que não é receita. As parcelas são a média por transação. Um pedido pode usar mais de uma forma.
- **Logística.** Prazos e atraso usam só pedidos entregues com data; com outro status escolhido, a contagem de entregas é zero e as taxas e médias ficam sem valor. "Pedidos por status" mostra todos os status. O prazo prometido no período de análise é 24,3 dias; os 24,4 da definição 3 são da base inteira.
- **Qualidade.** Usa uma nota por pedido, em qualquer status, e responde só a período e estado do cliente.
- **Categorias mais bem e mais mal avaliadas.** Entram só as com 50 ou mais pedidos avaliados no filtro; a tela diz quantas ficaram de fora.
- **Termos dos comentários.** Contam as avaliações de nota 1 ou 2 com o termo, uma vez cada, sem acentos, com três letras ou mais, sem palavras de ligação nem os nomes fictícios que a fonte usa no lugar de empresas. Só entram termos presentes em 50 ou mais avaliações do período inteiro; a tela mostra os 20 mais frequentes. O texto dos comentários não vai para o painel.
