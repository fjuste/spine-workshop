# PRD, Fonte única de dados em arquitetura medalhão

**Cliente:** Vivalar Marketplace
**Consultoria:** Selbetti Tecnologia
**Projeto:** vivalar-medalhao
**Solicitante no cliente:** diretoria, em nome de operações, comercial e atendimento
**Responsável técnico:** engenharia de dados, Selbetti
**Versão:** 7.4
**Data:** dezembro de 2026

> Este documento é autossuficiente. Dicionário de dados, chaves de join, sujeira conhecida, especificação das tabelas de saída, desenho do painel, glossário e comandos de ambiente estão nos anexos, para não ser preciso consultar nenhuma fonte externa durante o desenvolvimento.

---

## 1. Contexto da demanda

A Vivalar é um marketplace de casa e estilo de vida. O catálogo é puxado por cama, mesa e banho, móveis e decoração, utilidades domésticas, beleza e saúde e esporte e lazer. São cerca de três mil vendedores e cem mil pedidos no período em análise.

A empresa cresceu com os dados espalhados em sistemas que não conversam. Cada área extrai o que precisa e monta a própria versão da verdade. A Vivalar procurou a Selbetti para ter uma fonte unificada e um BI em que todas as equipes confiem.

## 2. Case de negócio

### 2.1. As fontes

| Sistema de origem | O que guarda | Arquivos entregues |
| --- | --- | --- |
| Plataforma de pedidos | Pedidos, itens e prazos | `orders`, `order_items` |
| Gateway de pagamento | Transações e parcelas | `order_payments` |
| Ferramenta de avaliação | Nota e comentário do comprador | `order_reviews` |
| Cadastros | Clientes, vendedores, produtos e categorias | `customers`, `sellers`, `products`, tradução de categorias |
| Base de localização | Coordenadas por prefixo de CEP | `geolocation` |

Cada sistema entrega uma extração em CSV, com chaves, grãos e vícios próprios.

### 2.2. A dor

Na reunião mensal os números não batem. A pergunta "quanto faturamos" tem pelo menos cinco respostas na mesma base:

| Como a conta é feita | Total no período |
| --- | --- |
| Preço dos itens, só pedidos entregues | R$ 13,22 milhões |
| Preço dos itens, todos os pedidos | R$ 13,59 milhões |
| Preço dos itens mais frete | R$ 15,84 milhões |
| Valor pago no gateway | R$ 16,01 milhões |
| Junção direta de itens com pagamentos, somando o valor pago | R$ 20,31 milhões, inflado pela duplicação de linhas |

As quatro primeiras são definições diferentes, nenhuma delas errada por si. A quinta é erro de engenharia. Hoje ninguém sabe qual está em cada planilha.

O mesmo acontece com cliente. Há 99.441 códigos de cliente para 96.096 pessoas, porque o código nasce a cada pedido. Quem conta pelo código conclui que ninguém volta a comprar.

### 2.3. As perguntas do BI

Cada equipe tem a sua pergunta, todas respondidas pela mesma base:

| Equipe | Pergunta | Tabela da gold |
| --- | --- | --- |
| Comercial | Qual a receita e o ticket médio por categoria e por mês | `gold_receita_categoria_mes` |
| Operações | Quanto da promessa de entrega é cumprida, por estado e por mês | `gold_entrega_promessa` |
| Atendimento | Como a nota do comprador varia com o atraso | `gold_satisfacao_atraso` |
| Diretoria | Quem compra, de onde, como paga e onde estão os vendedores | `gold_pagamentos`, `gold_mapa` |

As demais tabelas que alimentam o painel e a especificação de cada uma estão no anexo D e o desenho do painel na seção 5.

### 2.4. Benefício esperado

Uma definição só para cada número, aplicada uma vez e visível para todos. A reunião deixa de discutir qual planilha está certa e passa a discutir o que fazer.

### 2.5. Por que medalhão

A bronze guarda cada fonte como veio, o que permite reconstruir qualquer número questionado. A silver integra as fontes, resolve grão e chaves e aplica as definições acordadas. A gold entrega o indicador pronto para consumo e o painel só exibe.

Quando uma régua mudar, ela muda num ponto só da silver, com registro do porquê, sem reingerir nada.

## 3. Objetivo

Entregar uma pipeline reproduzível que leia os dados brutos, produza as três camadas, disponibilize as tabelas da gold e alimente um painel que responda às perguntas de negócio, com testes de aceite por camada e cada definição registrada com a evidência que a justificou.

## 4. Escopo

Entregas previstas:

1. Ingestão dos 9 arquivos para a camada bronze, em Parquet, sem transformação.
2. Perfil da bronze, com tipos, nulos, cardinalidade, duplicidade e grão real de cada tabela.
3. Camada silver integrando as fontes, com as dimensões e fatos que o painel exige.
4. Camada gold com as agregações do anexo D.
5. Painel completo, com cartões de totais, filtros e cinco abas, gerado a partir da gold.
6. Testes de aceite, um por camada, escritos antes do código.
7. Orquestração em um ponto de entrada único, que roda a pipeline inteira e regenera o painel.
8. Documentação das definições acordadas, em linguagem de negócio.

### Decisão de recorte

A bronze ingere os nove arquivos e a silver modela os nove, porque o painel usa todos. Ficam para o ciclo seguinte:

| Item | Por que fica para depois |
| --- | --- |
| Ranking de desempenho individual de vendedor | Exige acordar régua e corte mínimo com o comercial |
| Análise de sentimento dos comentários | Este ciclo conta apenas termos frequentes |

### Fora de escopo

| Item | Motivo |
| --- | --- |
| dbt | Stack mínima, sem camada extra de ferramenta para a Vivalar manter |
| Docker, orquestrador, servidor | Roda local nesta fase, antes de decidir infraestrutura |
| Carga incremental e atualização automática | Depende de acesso ao sistema transacional da Vivalar |
| Modelo preditivo de atraso | Faz sentido depois da base pronta, não antes |
| Dado pessoal identificável | A fonte já vem anonimizada e assim permanece |

## 5. O painel

Um arquivo HTML único, gerado a partir da gold, com cinco abas e a mesma base para todas as equipes.

**Filtros.** Período, estado do cliente e status do pedido valem para vendas, pagamentos e logística. Categoria e estado do vendedor valem para os blocos de categoria, porque um pedido pode ter itens de mais de uma categoria e de mais de um vendedor. A aba de qualidade filtra por período e estado do cliente. O bloco que não responde a um filtro diz isso na tela.

**Cartões no topo.** No máximo quatro por aba. Vendas: receita de itens, receita de frete, pedidos e ticket médio. Clientes e vendedores: clientes, vendedores, cidades e estados atendidos. Logística: pedidos entregues, taxa no prazo, prazo real e prazo prometido. Qualidade: nota média, avaliações, participação de notas 1 e 2 e de nota 5.

| Aba | O que mostra | Tabelas |
| --- | --- | --- |
| Vendas | Evolução mensal de pedidos e receita, totais por ano, dez maiores e dez menores categorias, ranking de estados e de cidades, receita média por pedido e por estado, formas de pagamento e parcelas | `gold_vendas`, `gold_receita_categoria_mes`, `gold_vendas_cidade`, `gold_pagamentos` |
| Clientes e vendedores | Clientes e cidades atendidas, mapa de clientes, mapa de vendedores e rankings por estado | `gold_vendas_cidade`, `gold_mapa` |
| Logística | Pedidos por status, no prazo contra atrasado, prazo prometido contra real, taxa de atraso por estado e por mês, cidades e estados atendidos | `gold_vendas`, `gold_vendas_cidade`, `gold_entrega_promessa` |
| Qualidade | Nota média, distribuição e evolução das notas, nota por faixa de atraso, categorias mais bem e mais mal avaliadas, termos frequentes nos comentários de nota 1 e 2 | `gold_satisfacao_atraso`, `gold_avaliacao_categoria`, `gold_termos_avaliacao` |
| Confiabilidade | Definição de cada indicador em linguagem de negócio, conciliação entre itens, itens mais frete e valor pago, resultado das verificações de qualidade, perfil de cada tabela (linhas, nulos, valores distintos e duplicidade de chave) e data da carga | `gold_conciliacao`, `gold_qualidade_dados`, `gold_perfil` |

A aba de confiabilidade responde à dor da seção 2.2: qualquer área vê de onde vem o número, por que ele difere de outro e se a carga passou nas verificações.

Regra de construção: o painel não define indicador. Ele filtra, soma as colunas aditivas da gold e divide somas pelas fórmulas declaradas no anexo D. Contagem distinta não se soma entre categorias nem entre meses; quando o filtro não permite o número exato, o painel usa a tabela no grão certo ou avisa que o cartão não responde àquele filtro.

### 5.1. Direção visual

O painel precisa ter cara de produto de mercado. A referência é um dashboard SaaS atual, limpo, com bastante respiro e um número principal fácil de achar.

**Identidade da Vivalar**

Marca própria, com clima de grande loja de casa: cama, mesa, banho e decoração. O nome aparece escrito em letras arredondadas, com um ícone simples de casa, e a assinatura "Tudo para viver bem em casa". Não imita logotipo, cores nem peças de nenhuma rede real.

**Estrutura da tela**

O estilo segue o de um template administrativo atual: barra de marca no topo, menu horizontal logo abaixo e cartões brancos sobre fundo claro, em blocos de tamanhos diferentes.

```text
+-----------------------------------------------------------+
| Vivalar                                    data da carga   |
| Vendas  Clientes e vendedores  Logística  Qualidade  Conf. |
+-----------------------------------------------------------+
| Título da aba                  período | estado | status   |
| [ cartão ] [ cartão ] [ cartão ] [ cartão ]               |
| [ evolução mensal, bloco grande          ] [ anel        ]|
| [ ranking ou tabela, largo          ] [ lista lateral     ]|
| [ rosca ] [ barras por mês e resumo                       ]|
+-----------------------------------------------------------+
```

| Elemento | Orientação |
| --- | --- |
| Topo | Barra em azul petróleo com a marca; abaixo, menu branco com as cinco abas, ícone e nome, troca sem recarregar a página |
| Filtros | Na linha do título da aba, sempre visíveis, com botão para limpar |
| Cartões | Rótulo, valor grande, variação contra o período anterior com seta e uma minilinha de tendência no rodapé, tudo a partir das somas da gold |
| Anéis | Proporções de um número só, como entrega no prazo contra atrasada |
| Tabelas | Linhas espaçadas, cabeçalho discreto e etiquetas discretas de status, também no resultado das verificações de qualidade |
| Blocos | Branco sobre cinza muito claro, borda fina, título e uma linha dizendo o que o gráfico mostra |
| Cores | Minimalista: azul petróleo `#0F4C5C` e tons dele, cinzas, e coral `#E36414` só para alerta; fundo `#F2F2F2`, texto `#1F2933`. Etiquetas de status em cinza, com coral na falha, sempre com o texto do status |
| Tipografia | Fonte do sistema, números com largura fixa (`tabular-nums`) |
| Números | Padrão brasileiro e abreviado nos cartões, como R$ 13,6 mi e 99,4 mil; valor completo ao passar o mouse |
| Telas menores | Cartões e gráficos se reorganizam em uma coluna, sem rolagem horizontal |

Todo conteúdo na tela vem dos dados. Não há saudação, texto de preenchimento, botão sem função nem lista inventada.

**Tema claro e escuro**

Um botão no topo alterna entre os dois temas. A primeira abertura segue a preferência do sistema, e a escolha fica guardada no navegador quando ele permitir. Gráficos, mapas, tabelas e dicas do mouse mudam junto, e o contraste mínimo vale nos dois.

| Cor | Claro | Escuro |
| --- | --- | --- |
| Fundo | `#F2F2F2` | `#0E1417` |
| Blocos | `#FFFFFF` | `#172126` |
| Texto | `#1F2933` | `#E6EDF0` |
| Principal | `#0F4C5C` | `#5FB3C4` |
| Alerta | `#E36414` | `#F28C4B` |

A barra do topo fica em `#0F4C5C` nos dois temas. As cores são definidas uma vez, como variáveis de CSS.

**Regras de interface minimalista**

1. Cada tela responde a uma pergunta, e o número principal é o primeiro que o olho encontra.
2. O que não ajuda a ler o dado sai: gradiente, sombra, borda dupla, ícone decorativo e linha de grade forte.
3. Uma cor de destaque por tela. A cor só muda quando significa algo, e nunca é o único sinal.
4. Espaçamento em múltiplos de 8 px, com margem interna de pelo menos 24 px nos blocos.
5. Três tamanhos de texto: título, valor e apoio, em dois pesos.
6. No máximo três blocos de gráfico visíveis sem rolar; o detalhe vai para baixo ou para a dica do mouse.
7. Rótulo direto no gráfico em vez de legenda, e só nos pontos que importam.
8. Contraste mínimo de 4,5 para 1 no texto, foco visível no teclado e alvos de clique com pelo menos 40 px.
9. Alinhamento pela grade: números à direita nas tabelas, textos à esquerda.

**Gráficos**

Linha ou área para evolução no tempo, barras horizontais ordenadas para rankings, rosca só para formas de pagamento e para proporções de um número, como entrega no prazo, mapa de pontos para clientes e vendedores. Sem 3D, sem eixo duplo, sem arco-íris de cores e sem legenda quando o título já explica. Todo gráfico tem dica ao passar o mouse e uma mensagem clara quando o filtro não devolve dados.

**Construção**

Um arquivo `painel/index.html`, com tema claro e escuro, com os dados e o Plotly embutidos, que abre direto no navegador. O mapa base do Plotly é baixado na hora, então os mapas precisam de internet. O texto de toda a tela é em português.

## 6. Stack

| Componente | Escolha | Motivo |
| --- | --- | --- |
| Linguagem | Python 3.11 | Ecossistema de dados maduro e sem custo de licença |
| Engine de transformação | DuckDB | SQL analítico sobre Parquet, roda embarcado, sem servidor |
| Formato de armazenamento | Parquet | Colunar, comprimido, lido direto pelo DuckDB |
| Painel | HTML estático gerado por Python | Abre no navegador, sem servidor e sem licença, e versiona junto com o código |
| Ambiente e dependências | uv | Um comando recria o ambiente, com versões travadas no `uv.lock` |
| Lint e formatação | Ruff | Um só padrão de código, verificado e aplicado pela mesma ferramenta |
| Testes | pytest | Padrão de mercado para teste em Python |
| Versionamento | Git com GitFlow | Rastreabilidade de mudança de definição ao longo do tempo |

Transformação escrita em SQL, executada via DuckDB de dentro do Python. O Python cuida de orquestração, caminho de arquivo e contrato de função, e não de lógica de dado linha a linha.

A escolha do painel em HTML vale para este ciclo, em que a Vivalar ainda não definiu ferramenta corporativa de BI. Se a empresa já tiver licença de uma ferramenta de mercado, a gold em Parquet alimenta essa ferramenta sem alteração na pipeline, porque o contrato de saída é o mesmo. Ponto em aberto na seção 11.

**Ambiente de desenvolvimento.** Tudo é feito e executado localmente, dentro do VS Code e do terminal integrado. Não usar dbt, Docker, orquestrador, servidor, banco de dados externo nem ferramenta de BI. Nenhuma dependência além das listadas no anexo F sem aprovação prévia.

## 7. Arquitetura

### 7.1. Contrato das camadas

| Camada | Entrada | Transformação | Proibido |
| --- | --- | --- | --- |
| bronze | 9 arquivos de `data/raw` | Um Parquet por arquivo, todas as colunas como texto, mais `_ingested_at` e `_source_file` | Qualquer limpeza, conversão ou filtro |
| silver | Parquets da bronze | Tipagem, nulos, resolução de grão, dimensões e fatos | Ler da própria camada |
| gold | Tabelas da silver, mais o resultado do perfil e das verificações | As agregações de negócio do anexo D | Criar definição nova |
| painel | Tabelas da gold | Exibição, filtro, soma e razão declarada no anexo D | Criar indicador ou regra própria |

Regra geral: nenhuma etapa escreve numa camada lendo dela mesma, e cada etapa expõe uma função `run()`.

### 7.2. Modelo da silver

| Tabela | Tipo | Grão | Origem |
| --- | --- | --- | --- |
| `dim_cliente` | dimensão | um cliente real | `customers`, agrupado pela chave de pessoa |
| `dim_localizacao` | dimensão | um prefixo de CEP | `geolocation`, com a mediana das coordenadas |
| `dim_vendedor` | dimensão | um vendedor | `sellers` |
| `dim_produto` | dimensão | um produto | `products` mais a tradução de categoria |
| `dim_data` | dimensão | um dia | gerada, cobrindo o período da base |
| `fato_pedido` | fato | um pedido | `orders`, com as métricas de prazo derivadas |
| `fato_item_pedido` | fato | um item de um pedido | `order_items` |
| `fato_pagamento` | fato | uma transação de pagamento | `order_payments` |
| `fato_avaliacao` | fato | uma avaliação | `order_reviews` |

As definições de negócio serão fechadas na fase 1, a partir do perfil e do acordo com operações e comercial, e não por suposição prévia. O anexo C lista as hipóteses que o perfil precisa confirmar ou derrubar. Cada definição acordada gera um registro com a evidência que a sustentou, para que qualquer área possa questionar um número depois e receber a resposta do porquê.

### 7.3. Estrutura do projeto

```text
vivalar-medalhao/
  data/
    raw/  bronze/  silver/  gold/
  pipeline/
    ingest.py  profile.py  silver.py  gold.py  painel.py
  tests/
    test_bronze.py  test_silver.py  test_gold.py
  docs/
  painel/
    index.html
  run.py
  pyproject.toml
  uv.lock
```

| Arquivo | Responsabilidade |
| --- | --- |
| `pipeline/ingest.py` | Lê os arquivos de `data/raw` e grava cada um em Parquet na bronze |
| `pipeline/profile.py` | Perfil da bronze que embasa as definições da silver e alimenta a `gold_perfil`, só com contagens, sem valores das linhas |
| `pipeline/silver.py` | Tipagem, resolução de grão e modelagem dimensional |
| `pipeline/gold.py` | As agregações de consumo |
| `pipeline/painel.py` | Gera o HTML a partir da gold, sem calcular indicador |
| `tests/` | Testes de aceite, um arquivo por camada |
| `run.py` | Executa ingestão, silver, gold e painel em sequência |

## 8. Fases

**Fase 1, bronze e perfil.** Ingestão dos 9 arquivos e perfil completo da camada. Saída esperada: Parquets da bronze e um relatório que lista, por tabela e por coluna, o tipo real, a taxa de nulo, os valores distintos dos campos categóricos, a duplicidade por chave candidata e o grão efetivo, mais a reconciliação de receita da seção 2.2 e as medidas do anexo G. É esse relatório que destrava a fase seguinte e que embasa a conversa de definições com o cliente.

**Fase 2, silver, gold e painel.** Definições fechadas com o cliente a partir do perfil, implementação da silver, as agregações da gold e o painel. Cada definição vira registro, com o que foi decidido e por quê.

**Fase 3, ampliação.** Desempenho por vendedor, análise de sentimento e carga incremental a partir do sistema transacional. Fora do escopo atual.

## 9. Critérios de aceite

A pipeline roda do zero com um comando único, em máquina limpa, e reproduz as três camadas e o painel sem intervenção manual. O painel segue a direção visual da seção 5.1, conferida numa tela de notebook e numa de celular. As perguntas de negócio são respondidas pelo painel e por consulta direta à gold, com o mesmo número nos dois. Os testes de aceite das três camadas passam, incluindo o teste de que nenhum valor monetário é duplicado por join. `ruff check` e `ruff format --check` passam sem apontamento. Toda definição aplicada na silver tem registro com a evidência vinda do perfil, e nenhuma definição nova aparece na gold ou no painel.

## 10. Riscos

| Risco | Mitigação |
| --- | --- |
| Duplicação de valor ao juntar itens e pagamentos | Agregar cada lado ao grão de pedido antes de juntar, com teste de soma total |
| Áreas não concordarem com a definição de receita | A gold expõe receita de itens e de frete como medidas separadas, e o valor pago é conferido contra elas na silver |
| Cliente recorrente ser contado errado | O grão de cliente usa a chave de pessoa |
| Definição mudar depois de a base estar em uso | Régua concentrada num ponto da silver, com histórico registrado |
| Painel virar fonte paralela de cálculo | O painel só soma e divide o que a gold declara, verificado no aceite |
| Ferramenta de BI ainda não definida | Gold em Parquet, que qualquer ferramenta lê |
| Painel amplo não caber no ciclo | Ordem de entrega: cartões e vendas, confiabilidade, logística, qualidade, mapas por último |

## 11. Pontos em aberto

A definição oficial de receita precisa ser fechada com o comercial, e a de atraso com operações, entre data prometida ao cliente e data limite de postagem do vendedor. Falta decidir se pedido cancelado entra nas contas. Falta também a Vivalar informar se já tem ferramenta corporativa de BI, o que decide se o painel em HTML é entrega final ou ponte até a ferramenta dela.

---

# Anexo A, inventário dos arquivos

Volumes aproximados, confirmados no perfil da fase 1. Todos os arquivos seguem até a silver.

| Arquivo | Grão | Linhas | Uso | Colunas |
| --- | --- | --- | --- | --- |
| `olist_orders_dataset.csv` | um pedido | 99.441 | silver | order_id, customer_id, order_status, order_purchase_timestamp, order_approved_at, order_delivered_carrier_date, order_delivered_customer_date, order_estimated_delivery_date |
| `olist_order_items_dataset.csv` | um item de um pedido | 112.650 | silver | order_id, order_item_id, product_id, seller_id, shipping_limit_date, price, freight_value |
| `olist_order_reviews_dataset.csv` | uma avaliação | 99.224 | silver | review_id, order_id, review_score, review_comment_title, review_comment_message, review_creation_date, review_answer_timestamp |
| `olist_customers_dataset.csv` | um pedido, não um cliente | 99.441 | silver | customer_id, customer_unique_id, customer_zip_code_prefix, customer_city, customer_state |
| `olist_sellers_dataset.csv` | um vendedor | 3.095 | silver | seller_id, seller_zip_code_prefix, seller_city, seller_state |
| `olist_products_dataset.csv` | um produto | 32.951 | silver | product_id, product_category_name, product_name_lenght, product_description_lenght, product_photos_qty, product_weight_g, product_length_cm, product_height_cm, product_width_cm |
| `product_category_name_translation.csv` | uma categoria | 71 | silver | product_category_name, product_category_name_english |
| `olist_order_payments_dataset.csv` | uma transação de pagamento | 103.886 | silver | order_id, payment_sequential, payment_type, payment_installments, payment_value |
| `olist_geolocation_dataset.csv` | uma coordenada de CEP | 1.000.163 | silver | geolocation_zip_code_prefix, geolocation_lat, geolocation_lng, geolocation_city, geolocation_state |

Perfil do catálogo, por número de produtos distintos, que é o que sustenta o posicionamento do cliente: cama, mesa e banho na frente, seguida de esporte e lazer, móveis e decoração, beleza e saúde, utilidades domésticas, automotivo, informática e acessórios, brinquedos, relógios e presentes e telefonia.

Origem dos dados: extração histórica anonimizada, publicada pela Olist no Kaggle sob o nome "Brazilian E-Commerce Public Dataset by Olist", em https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce. Identificadores foram substituídos por chaves sem significado e os nomes de vendedor por nomes de casas de Game of Thrones. A licença é CC BY-NC-SA 4.0, que permite uso não comercial com atribuição, ponto a confirmar antes de qualquer uso comercial do resultado.

# Anexo B, chaves e relacionamentos

```text
customers (customer_id)
  └── orders (order_id)
        ├── order_items (order_id, order_item_id)
        │     ├── products (product_id) ── translation (product_category_name)
        │     └── sellers (seller_id)
        ├── order_payments (order_id, payment_sequential)
        └── order_reviews (review_id)

geolocation (zip_code_prefix)  ── ligada a customers e sellers pelo prefixo de CEP
```

| Relação | Chave | Cardinalidade |
| --- | --- | --- |
| orders para customers | `customer_id` | um para um |
| order_items para orders | `order_id` | muitos para um |
| order_reviews para orders | `order_id` | muitos para um, na prática quase um para um |
| order_items para products | `product_id` | muitos para um |
| order_items para sellers | `seller_id` | muitos para um |
| products para translation | `product_category_name` | muitos para um |
| order_payments para orders | `order_id` | muitos para um |

A chave de `order_items` é composta por `order_id` e `order_item_id`. A de `order_payments`, por `order_id` e `payment_sequential`. As duas precisam de teste de unicidade na silver.

Duas observações sobre o diagrama oficial da fonte, conferidas contra o inventário acima. Ele rotula a tabela de clientes como `olist_order_customer_dataset`, enquanto o arquivo entregue se chama `olist_customers_dataset.csv`, então o nome do diagrama não serve para localizar o arquivo. E ele não inclui `product_category_name_translation.csv`, que mesmo assim é necessária, porque a categoria do produto vem em português e sem descrição legível para o negócio.

# Anexo C, sujeira conhecida e hipóteses do perfil

Cada item é hipótese a confirmar na fase 1. O que o perfil confirmar vira definição registrada; o que ele derrubar vira registro também.

| Onde | O que se espera encontrar | Decisão que isso exige |
| --- | --- | --- |
| `customers` | 99.441 `customer_id` para 96.096 pessoas em `customer_unique_id` | A dimensão de cliente agrupa pela chave de pessoa, senão todo cliente parece novo |
| Junção de itens com pagamentos | Explosão de linhas, com o valor pago saltando de R$ 16,01 para R$ 20,31 milhões | Agregar cada lado ao grão de pedido antes de juntar |
| Pago contra itens mais frete | 303 pedidos com diferença acima de um centavo (576 contando diferenças de um centavo), 775 pedidos sem item e 1 sem pagamento | Definir a receita oficial e expor a diferença |
| `orders.order_delivered_customer_date` | 2.965 nulos, sendo 8 em pedidos com status entregue | Separar pedido não entregue de pedido entregue sem data, e definir se entra no indicador |
| `orders.order_approved_at` | Cerca de 160 nulos | Decidir o que significa pedido sem aprovação nos indicadores |
| `orders.order_status` | 96.478 entregues, 1.107 enviados, 625 cancelados, 609 indisponíveis, 314 faturados, 301 em processamento, 5 criados e 2 aprovados | Definir quais estados entram em cada indicador, decisão central do projeto |
| Período da base | Setembro de 2016 a outubro de 2018, com 2016 quase vazio | Definir a janela de análise, sugestão de janeiro de 2017 a agosto de 2018 |
| Campos de data | Texto no formato de timestamp | Converter na silver, com a coluna original preservada |
| Prazo prometido contra prazo real | Promessa possivelmente folgada, o que mascara atraso real de operação | Medir os dois e expor a folga, senão o indicador fica bonito e inútil |
| `products.product_category_name` | Cerca de 610 produtos sem categoria | Categoria própria de não informado, nunca descarte silencioso |
| `products`, nomes de coluna | `product_name_lenght` e `product_description_lenght` grafados errado na origem | Padronizar na silver e documentar o de para |
| `products`, dimensões físicas | Dois registros sem peso e medida | Manter nulo, não imputar |
| `product_category_name_translation` | Duas categorias sem tradução, `pc_gamer` e `portateis_cozinha_e_preparadores_de_alimentos`, com 13 produtos | Decidir entre manter em português ou marcar como não mapeada |
| `order_items.freight_value` | Cerca de 383 itens com frete zero | Confirmar se é frete grátis ou ausência de dado |
| `order_reviews`, campos de comentário | Título nulo em cerca de 88 por cento e mensagem em cerca de 59 por cento | Usar só para contar termos das notas 1 e 2; o texto não vai para a gold |
| `geolocation` | Várias coordenadas por prefixo e algumas fora do território brasileiro | Descartar as de fora e usar a mediana por prefixo |
| `order_reviews`, arquivo bruto | Comentários com quebra de linha e vírgula dentro do texto, o que faz a contagem de linhas do arquivo superar a contagem de registros | Leitura com parser de CSV de verdade, nunca por linha |
| `order_reviews.review_id` | 99.224 linhas para 98.410 `review_id` distintos, e 547 pedidos com mais de uma avaliação | Confirmar e definir o grão da avaliação |

# Anexo D, especificação das tabelas da gold

Toda tabela guarda somas e contagens, para o painel filtrar sem criar regra. `ano_mes` é o mês da compra.

| Tabela | Grão | Colunas de medida |
| --- | --- | --- |
| `gold_vendas` | mês, estado do cliente, status | pedidos, itens, receita_itens, receita_frete |
| `gold_receita_categoria_mes` | mês, categoria, estado do cliente, estado do vendedor, status | pedidos, itens, receita_itens, receita_frete |
| `gold_vendas_cidade` | mês, estado, cidade do cliente, status | pedidos, receita_itens |
| `gold_pagamentos` | mês, estado do cliente, status, tipo de pagamento | transacoes, pedidos, valor_pago, soma_parcelas |
| `gold_mapa` | tipo (cliente ou vendedor), prefixo de CEP | uf, latitude, longitude, quantidade |
| `gold_entrega_promessa` | mês, estado do cliente, status | pedidos, pedidos_entregues, entregues_no_prazo, soma_dias_atraso, soma_prazo_prometido, soma_prazo_real |
| `gold_satisfacao_atraso` | mês, estado do cliente, faixa de atraso | pedidos_avaliados, soma_nota, qtd de cada nota de 1 a 5 |
| `gold_avaliacao_categoria` | mês, estado do cliente, categoria | pedidos_avaliados, soma_nota, notas_1_2, notas_4_5 |
| `gold_termos_avaliacao` | mês, estado do cliente, termo | ocorrencias em comentários de nota 1 e 2 |
| `gold_conciliacao` | mês, status | receita_itens, receita_frete, valor_pago, diferenca, pedidos_divergentes, pedidos_sem_item, pedidos_sem_pagamento |
| `gold_qualidade_dados` | verificação por execução | camada, tabela, verificacao, registros_afetados, resultado, executado_em |
| `gold_perfil` | tabela e coluna | camada, linhas, nulos, pct_nulos, distintos, duplicadas_na_chave, executado_em |

### Fórmulas que o painel aplica

| Indicador | Fórmula |
| --- | --- |
| Ticket médio | receita_itens / pedidos |
| Taxa de entrega no prazo | entregues_no_prazo / pedidos_entregues |
| Atraso médio em dias | soma_dias_atraso / (pedidos_entregues menos entregues_no_prazo) |
| Prazo médio prometido e real | soma_prazo / pedidos_entregues |
| Folga média | prazo médio prometido menos prazo médio real |
| Nota média | soma_nota / pedidos_avaliados |
| Participação de notas | qtd da nota / pedidos_avaliados |

### Regras

Atraso é medido contra a data prometida ao comprador, a confirmar com operações. As faixas são adiantado, no prazo, até 3 dias, de 4 a 7 e mais de 7. A relação entre atraso e nota é associação, e não causa, e a documentação para o cliente diz isso.

O valor pago não é rateado por categoria. Ele é conferido contra itens mais frete no grão de pedido, num teste da silver. Pedido com itens de várias categorias conta uma vez em cada uma, então a soma de pedidos entre categorias não é o total de pedidos.

# Anexo E, glossário do domínio

| Termo | Significado |
| --- | --- |
| Pedido | Uma compra, que pode conter vários itens e vários vendedores |
| Item de pedido | Uma linha do pedido, com produto, vendedor, preço e frete próprios |
| Prazo prometido | Data estimada de entrega informada ao comprador no fechamento |
| Data limite de postagem | Prazo que o vendedor tem para entregar o pedido à transportadora |
| Data de entrega | Quando o comprador recebeu |
| Atraso | Dias entre a entrega real e a data prometida, quando positivo |
| Folga | Dias entre a data prometida e a entrega real, quando a entrega vem antes |
| Prefixo de CEP | Primeiros dígitos do CEP, único nível de geografia disponível |
| Avaliação | Nota de 1 a 5 dada pelo comprador após a entrega |
| Vendedor | Lojista do marketplace, com nome anonimizado na origem |
| Cliente | Pessoa real, identificada pela chave única, e não pela chave do pedido |

# Anexo F, preparação do ambiente

```bash
# com o uv já instalado; os comandos valem também no Git Bash
# só na criação do projeto
uv init --bare --python 3.11
uv python pin 3.11
uv add duckdb plotly
uv add --dev pytest ruff

# em qualquer outra máquina, recria o .venv a partir do uv.lock
uv sync

# dados, via navegador com login no Kaggle, ou pela CLI com token configurado
uvx kaggle datasets download -d olistbr/brazilian-ecommerce -p data/raw
unzip data/raw/*.zip -d data/raw

# execução
uv run python run.py         # pipeline completa, da bronze ao painel
uv run pytest                # testes de aceite

# padrão de código
uv run ruff check --fix .
uv run ruff format .
```

A configuração do Ruff fica no `pyproject.toml`:

```toml
[tool.ruff]
line-length = 100
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP"]
```

`data/` fica fora do controle de versão. O `.gitignore` cobre `data/`, `.venv/` e `__pycache__/`.

# Anexo G, medidas do perfil preliminar

Valores de referência para a fase 1 reproduzir. Atraso em dias corridos entre a entrega e a data prometida, uma nota por pedido, a mais recente.

| Medida | Valor |
| --- | --- |
| Pedidos entregues até a data prometida | 93,2 por cento de 96.470 |
| Prazo médio prometido contra real | 24,4 contra 12,5 dias |
| Nota média geral | 4,09 |
| Nota média, pedido no prazo contra atrasado | 4,29 contra 2,27 |
| Participação de nota 1 ou 2, no prazo contra atrasado | 9,3 contra 62,4 por cento |
| Notas 1 ou 2 de pedidos entregues vindas de atraso | 32,5 por cento |
| Estados com maior taxa de atraso | AL 21,4, MA 17,4 e SE 15,2 por cento, contra 4,5 em SP |
| Meses com pico de atraso | Novembro de 2017, fevereiro e março de 2018 |
