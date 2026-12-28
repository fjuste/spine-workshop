// Reliability tab (PRD 5): what each number means and whether the load can be trusted. Its
// blocks answer no filter: they read every row of gold and only filter, sum, divide and list.
const all = table => Vivalar.rows(table);
const block = (tab, id, title, subtitle, width = 'full') =>
  tab.block({ id, title, subtitle, width, filters: [] });
// A sum of two money values, back to whole cents.
const cents = value => Math.round(value * 100) / 100;
const element = (tag, id, value, ...children) =>
  Vivalar.el(tag, { 'data-indicador': id, 'data-value': value ?? '' }, ...children);

// The text of docs/definicoes.md in short form: name, text and, when it has one, the value
// as [data-indicador, value, format].
function definitions() {
  const valid = all('gold_vendas').filter(row => row.venda_valida);
  const delivery = all('gold_entrega_promessa');
  const reviews = all('gold_satisfacao_atraso');
  const places = all('gold_mapa');
  const sales = column => Vivalar.sum(valid, column);
  const delivered = Vivalar.sum(delivery, 'pedidos_entregues');
  const perDelivered = column => Vivalar.ratio(Vivalar.sum(delivery, column), delivered);
  const reviewed = Vivalar.sum(reviews, 'pedidos_avaliados');
  const located = type => Vivalar.sum(places.filter(row => row.tipo === type), 'quantidade');
  const months = Vivalar.months({}).map(month => Vivalar.format(month, 'month'));
  return [
    ['Período de análise',
      `Compras de ${months[0]} a ${months.at(-1)}. O mês é sempre o da compra.`],
    ['Receita de itens', 'A receita oficial: a soma do preço dos itens, sem frete.',
      ['receita_itens', sales('receita_itens'), 'money']],
    ['Receita de frete', 'A soma do frete dos itens, mostrada à parte da receita.',
      ['receita_frete', sales('receita_frete'), 'money']],
    ['Pedidos', 'Todos os pedidos, menos os cancelados e os indisponíveis.',
      ['pedidos', sales('pedidos'), 'int']],
    ['Ticket médio', 'Receita de itens dividida pelo número de pedidos que contam como venda.',
      ['ticket_medio', Vivalar.ratio(sales('receita_itens'), sales('pedidos')), 'money']],
    ['Valor pago', 'O valor registrado no pagamento. Serve só para conferência: não é receita '
      + 'nem se divide entre categorias.'],
    ['Pedidos entregues', 'Pedidos com situação entregue e data de entrega.',
      ['pedidos_entregues', delivered, 'int']],
    ['Entrega no prazo', 'Entregue até a data prometida ao comprador, comparando datas, sem a '
      + 'hora: no próprio dia prometido está no prazo.',
      ['taxa_no_prazo', perDelivered('entregues_no_prazo'), 'percent']],
    ['Atraso', 'Entrega depois da data prometida, em dias corridos. Faixas: adiantado, no '
      + 'prazo, até 3 dias, de 4 a 7 dias e mais de 7 dias.'],
    ['Prazo prometido', 'Média de dias da compra até a data prometida, nos pedidos entregues.',
      ['prazo_prometido', perDelivered('soma_prazo_prometido'), 'days']],
    ['Prazo real', 'Média de dias da compra até a entrega, nos pedidos entregues.',
      ['prazo_real', perDelivered('soma_prazo_real'), 'days']],
    ['Pedidos avaliados', 'Pedidos com avaliação, em qualquer situação. Vale a resposta mais '
      + 'recente do comprador.', ['pedidos_avaliados', reviewed, 'int']],
    ['Nota média', 'Média da nota válida dos pedidos avaliados. Atraso e nota andam juntos: é '
      + 'associação, e não causa.',
      ['nota_media', Vivalar.ratio(Vivalar.sum(reviews, 'soma_nota'), reviewed), 'decimal']],
    ['Clientes', 'Pessoas, e não o código criado a cada pedido, com ao menos uma venda válida '
      + 'no período. O endereço é o da última compra; cada pedido mantém o seu.',
      ['clientes', located('cliente'), 'int']],
    ['Vendedores', 'Vendedores com ao menos uma venda válida no período.',
      ['vendedores', located('vendedor'), 'int']],
  ];
}

function definitionBlock(tab) {
  const { body } = block(tab, 'definicoes', 'O que cada número conta',
    'Valores do período de análise inteiro; não mudam com os filtros.');
  const entries = definitions().flatMap(([name, text, figure]) => {
    const [id, value, kind] = figure ?? [];
    const shown = figure && [' ', element('span', id, value, Vivalar.format(value, kind))];
    return [Vivalar.el('dt', {}, name), Vivalar.el('dd', {}, text, ...(shown ?? []))];
  });
  body.append(Vivalar.el('div', { class: 'texto' },
    Vivalar.el('p', {}, 'Definições decididas pelo responsável do projeto, ainda não '
      + 'confirmadas pelas áreas comercial e de operações.'),
    Vivalar.el('dl', {}, ...entries)));
}

function reconciliationBlock(tab) {
  const { body } = block(tab, 'conciliacao', 'Por que os totais diferem',
    'Base inteira, todos os meses e status: difere dos cartões de Vendas de propósito. '
      + 'Não muda com os filtros.', 'half');
  const rows = all('gold_conciliacao');
  const total = column => Vivalar.sum(rows, column);
  const items = total('receita_itens');
  Vivalar.table(body, {
    name: 'conciliacao_totais',
    rows: [
      ['Preço dos itens, só pedidos entregues',
        Vivalar.sum(rows.filter(row => row.status === 'delivered'), 'receita_itens')],
      ['Preço dos itens, todos os pedidos', items],
      ['Preço dos itens mais frete', cents(items + total('receita_frete'))],
      ['Valor pago no gateway', total('valor_pago')],
    ].map(([conta, value]) => ({ conta, total: value })),
    columns: [
      { key: 'conta', label: 'Como a conta é feita' },
      { key: 'total', label: 'Total', format: 'money' },
    ],
  });
  Vivalar.table(body, {
    name: 'conciliacao_divergencias',
    rows: [
      ['Valor pago difere de itens mais frete em mais de um centavo', 'pedidos_divergentes'],
      ['Pedidos sem nenhum item', 'pedidos_sem_item'],
      ['Pedidos sem pagamento', 'pedidos_sem_pagamento'],
    ].map(([caso, column]) => ({ caso, pedidos: total(column) })),
    columns: [
      { key: 'caso', label: 'Caso' },
      { key: 'pedidos', label: 'Pedidos', format: 'int' },
    ],
  });
  const difference = total('diferenca');
  body.append(Vivalar.el('p', { class: 'nota' }, 'Valor pago menos itens mais frete: ',
    element('span', 'diferenca', difference, Vivalar.format(difference, 'money'))));
}

function bridgeBlock(tab) {
  const { body } = block(tab, 'ponte', 'Da base inteira à receita oficial',
    'Preço dos itens, sem frete. Não muda com os filtros.', 'half');
  const rows = all('gold_conciliacao');
  // The analysis window: the months of the sales tables.
  const window = new Set(all('gold_vendas').map(row => row.ano_mes));
  const items = test => Vivalar.sum(rows.filter(test), 'receita_itens');
  Vivalar.table(body, {
    name: 'conciliacao_ponte',
    rows: [
      ['Preço de todos os itens da base', items(() => true)],
      ['Menos cancelados e indisponíveis do período',
        0 - items(row => window.has(row.ano_mes) && !row.venda_valida)],
      ['Menos todos os pedidos fora do período', 0 - items(row => !window.has(row.ano_mes))],
      ['Receita de itens oficial', items(row => window.has(row.ano_mes) && row.venda_valida)],
    ].map(([passo, valor]) => ({ passo, valor })),
    columns: [
      { key: 'passo', label: 'Passo' },
      { key: 'valor', label: 'Valor', format: 'money' },
    ],
  });
}

function checkBlock(tab) {
  const order = ['falha', 'alerta', 'ok'];
  // The sort is stable, so each result keeps the order of gold.
  const rows = [...all('gold_qualidade_dados')]
    .sort((first, second) => order.indexOf(first.resultado) - order.indexOf(second.resultado));
  const count = result => rows.filter(row => row.resultado === result).length;
  const { body } = block(tab, 'verificacoes', 'Verificações de qualidade',
    `${rows.length} verificações na última carga: ${count('ok')} ok, ${count('alerta')} em `
      + `alerta, ${count('falha')} com falha.`);
  Vivalar.table(body, { name: 'verificacoes', rows, columns: [
    { key: 'camada', label: 'Camada' },
    { key: 'tabela', label: 'Tabela' },
    { key: 'verificacao', label: 'Verificação' },
    { key: 'registros_afetados', label: 'Registros afetados', format: 'int' },
    { key: 'resultado', label: 'Resultado', tag: v => v === 'falha' ? 'alert' : 'neutral' },
  ] });
}

function profileBlock(tab) {
  const { body } = block(tab, 'perfil', 'Perfil das tabelas de origem',
    'Os arquivos como chegaram (bronze), antes de qualquer regra.');
  const rows = all('gold_perfil');
  // Rows and duplicated keys repeat on each column of a table: one row per table, never a sum.
  const tables = new Map();
  for (const { tabela, linhas, duplicadas_na_chave } of rows) {
    const colunas = (tables.get(tabela)?.colunas ?? 0) + 1;
    tables.set(tabela, { tabela, linhas, colunas, duplicadas_na_chave });
  }
  Vivalar.table(body, { name: 'perfil_tabelas', rows: [...tables.values()], columns: [
    { key: 'tabela', label: 'Tabela' },
    { key: 'linhas', label: 'Linhas', format: 'int' },
    { key: 'colunas', label: 'Colunas', format: 'int' },
    { key: 'duplicadas_na_chave', label: 'Linhas a mais na chave', format: 'int' },
  ] });
  Vivalar.table(body, {
    name: 'perfil_colunas',
    rows: rows.map(row => ({ ...row, pct_nulos: row.pct_nulos / 100 })),
    columns: [
      { key: 'tabela', label: 'Tabela' },
      { key: 'coluna', label: 'Coluna' },
      { key: 'nulos', label: 'Nulos', format: 'int' },
      { key: 'pct_nulos', label: '% de nulos', format: 'percent' },
      { key: 'distintos', label: 'Valores distintos', format: 'int' },
    ],
  });
}

function loadBlock(tab) {
  const { body } = block(tab, 'carga', 'Data da carga',
    'Quando os dados desta página foram verificados.');
  const stamp = Vivalar.loadedAt;
  const day = `${stamp.slice(8, 10)}/${stamp.slice(5, 7)}/${stamp.slice(0, 4)}`;
  body.append(element('p', 'carga', stamp, `Carga de ${day} ${stamp.slice(11, 16)} UTC`));
}

Vivalar.registerTab({
  id: 'confiabilidade',
  title: 'Confiabilidade',
  icon: '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
  order: 50,
  filters: [],
  render(tab) {
    [definitionBlock, reconciliationBlock, bridgeBlock, checkBlock, profileBlock, loadBlock]
      .forEach(build => build(tab));
  },
});
