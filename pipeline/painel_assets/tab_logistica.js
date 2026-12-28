// Logistics tab (PRD 5): how much of the delivery promise is kept. It only filters, sums,
// divides and lists the columns of gold.
const BASE = ['periodo', 'uf', 'status'];
const DELIVERY = 'gold_entrega_promessa';
const DELIVERED_ONLY = 'Só pedidos entregues com data de entrega.';

const total = (rows, column) => Vivalar.sum(rows, column);
// A column of the delivery table per delivered order.
const perDelivered = (rows, column) =>
  Vivalar.ratio(total(rows, column), total(rows, 'pedidos_entregues'));
// One raw figure of the screen, shown in its format.
const figure = (tag, id, value, kind, css) => Vivalar.el(tag, {
  'data-indicador': id, 'data-value': value ?? '', class: css,
}, Vivalar.format(value, kind));
const sentence = (before, id, value) =>
  Vivalar.el('p', { class: 'nota' }, before, figure('span', id, value, 'days'), '.');

function cards(tab) {
  for (const [metric, label, format, value] of [
    ['pedidos_entregues', 'Pedidos entregues', 'int', rows => total(rows, 'pedidos_entregues')],
    ['taxa_no_prazo', 'Taxa no prazo', 'percent',
      rows => perDelivered(rows, 'entregues_no_prazo')],
    ['prazo_real', 'Prazo real médio', 'days', rows => perDelivered(rows, 'soma_prazo_real')],
    ['prazo_prometido', 'Prazo prometido médio', 'days',
      rows => perDelivered(rows, 'soma_prazo_prometido')],
  ]) {
    tab.card({
      metric, label, format, filters: BASE, note: DELIVERED_ONLY,
      value: get => value(get(DELIVERY)),
    });
  }
}

// Months of the chart, none when the filter has no delivery.
const axisOf = (tab, rows) =>
  total(rows, 'pedidos_entregues') ? Vivalar.months(tab.state) : [];

function monthlyDelay(tab) {
  const block = tab.block({
    id: 'atraso_mensal', title: 'Taxa de atraso por mês', width: 'wide', filters: BASE,
    subtitle: `Atrasados sobre entregues, por mês de compra. ${DELIVERED_ONLY}`,
  });
  const rows = block.rows(DELIVERY);
  const axis = axisOf(tab, rows);
  const delivered = Vivalar.series(rows, axis, 'pedidos_entregues');
  const onTime = Vivalar.series(rows, axis, 'entregues_no_prazo');
  Vivalar.chart.line(block.body, {
    name: 'atraso_mensal', x: axis, format: 'percent',
    series: [{
      name: 'Taxa de atraso',
      values: delivered.map((count, index) => Vivalar.ratio(count - onTime[index], count)),
    }],
    hover: delivered.map(count => `Pedidos entregues: ${Vivalar.format(count, 'int')}`),
  });
}

function onTimeRing(tab) {
  const block = tab.block({
    id: 'no_prazo', title: 'No prazo contra atrasado', width: 'narrow', filters: BASE,
    subtitle: DELIVERED_ONLY,
  });
  const rows = block.rows(DELIVERY);
  const delivered = total(rows, 'pedidos_entregues');
  const onTime = total(rows, 'entregues_no_prazo');
  Vivalar.chart.donut(block.body, {
    name: 'no_prazo', format: 'int', colors: ['principal', 'alerta'],
    labels: delivered ? ['No prazo', 'Atrasado'] : [],
    values: delivered ? [onTime, delivered - onTime] : [],
    center: Vivalar.format(Vivalar.ratio(onTime, delivered), 'percent'),
  });
  block.body.append(sentence('Atraso médio dos pedidos atrasados: ', 'atraso_medio',
    Vivalar.ratio(total(rows, 'soma_dias_atraso'), delivered - onTime)));
}

function stateRanking(tab) {
  const block = tab.block({
    id: 'atraso_estados', title: 'Atraso por estado', width: 'half', filters: BASE,
    subtitle: `Da maior para a menor taxa. ${DELIVERED_ONLY}`,
  });
  // The sort is stable and the groups come by state, so ties stay in that order.
  const states = Vivalar.group(block.rows(DELIVERY), ['uf'],
    ['pedidos_entregues', 'entregues_no_prazo'])
    .filter(row => row.pedidos_entregues)
    .map(row => {
      const atrasados = row.pedidos_entregues - row.entregues_no_prazo;
      return { ...row, atrasados, taxa_atraso: Vivalar.ratio(atrasados, row.pedidos_entregues) };
    })
    .sort((first, second) => second.taxa_atraso - first.taxa_atraso);
  Vivalar.table(block.body, { name: 'atraso_estados', rows: states, columns: [
    { key: 'uf', label: 'Estado' },
    { key: 'taxa_atraso', label: 'Taxa de atraso', format: 'percent', bar: true },
    { key: 'atrasados', label: 'Atrasados', format: 'int' },
    { key: 'pedidos_entregues', label: 'Pedidos entregues', format: 'int' },
  ] });
}

function deadlines(tab) {
  const block = tab.block({
    id: 'prazos_mensal', title: 'Prazo prometido contra real', width: 'half', filters: BASE,
    subtitle: `Dias desde a compra, em média. ${DELIVERED_ONLY}`,
  });
  const rows = block.rows(DELIVERY);
  const axis = axisOf(tab, rows);
  const delivered = Vivalar.series(rows, axis, 'pedidos_entregues');
  const monthly = column => Vivalar.series(rows, axis, column)
    .map((days, index) => Vivalar.ratio(days, delivered[index]));
  Vivalar.chart.line(block.body, {
    name: 'prazos_mensal', x: axis, format: 'days',
    series: [
      { name: 'Prometido', values: monthly('soma_prazo_prometido') },
      { name: 'Real', values: monthly('soma_prazo_real') },
    ],
  });
  block.body.append(sentence('Folga média: ', 'folga', Vivalar.ratio(
    total(rows, 'soma_prazo_prometido') - total(rows, 'soma_prazo_real'),
    total(rows, 'pedidos_entregues'))));
}

function ordersByStatus(tab) {
  const block = tab.block({
    id: 'pedidos_status', title: 'Pedidos por status', width: 'half',
    filters: ['periodo', 'uf'],
    subtitle: 'Todos os status, inclusive cancelados e indisponíveis.',
  });
  const counts = Vivalar.group(block.rows('gold_vendas'), ['status'], ['pedidos'])
    .sort((first, second) => second.pedidos - first.pedidos);
  Vivalar.chart.bars(block.body, {
    name: 'pedidos_status', format: 'int', labelFormat: 'status',
    labels: counts.map(row => row.status), values: counts.map(row => row.pedidos),
  });
}

function coverage(tab) {
  const block = tab.block({
    id: 'cobertura', title: 'Cidades e estados atendidos', width: 'half', filters: BASE,
    subtitle: 'Com ao menos um pedido no filtro escolhido.',
  });
  const rows = block.rows('gold_vendas_cidade');
  for (const [id, label, keys] of [
    ['cidades', 'Cidades atendidas', ['uf', 'cidade']],
    ['estados', 'Estados atendidos', ['uf']],
  ]) {
    block.body.append(Vivalar.el('p', { class: 'nota' }, label),
      figure('p', id, Vivalar.distinct(rows, keys), 'int', 'valor'));
  }
}

Vivalar.registerTab({
  id: 'logistica',
  title: 'Logística',
  icon: '<path d="M3 6h11v10H3zM14 10h4l3 3v3h-7"/>'
    + '<circle cx="7" cy="17" r="2"/><circle cx="17" cy="17" r="2"/>',
  order: 30,
  filters: BASE,
  render(tab) {
    [cards, monthlyDelay, onTimeRing, stateRanking, deadlines, ordersByStatus, coverage]
      .forEach(build => build(tab));
  },
});
