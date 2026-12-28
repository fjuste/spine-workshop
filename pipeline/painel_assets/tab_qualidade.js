// Quality tab (PRD 5): how the score of the buyer varies with the delay. It only filters,
// sums, divides and lists the columns of gold.
const FILTERS = ['periodo', 'uf'];
const SCORES = 'gold_satisfacao_atraso';
const BANDS = ['adiantado', 'no_prazo', 'ate_3_dias', '4_a_7_dias', 'mais_de_7_dias',
  'sem_entrega'];
const STARS = [1, 2, 3, 4, 5];
// Display cutoff: a category with fewer reviewed orders under the filter is not ranked.
const MIN_AVALIACOES = 50;

const total = (rows, column) => Vivalar.sum(rows, column);
const meanScore = rows =>
  Vivalar.ratio(total(rows, 'soma_nota'), total(rows, 'pedidos_avaliados'));
// Reviewed orders with one of the scores, over all reviewed orders.
const shareOf = (rows, ...scores) => Vivalar.ratio(
  scores.reduce((all, score) => all + total(rows, `qtd_nota_${score}`), 0),
  total(rows, 'pedidos_avaliados'));

function cards(tab) {
  for (const [metric, label, format, value] of [
    ['nota_media', 'Nota média', 'decimal', meanScore],
    ['avaliacoes', 'Pedidos avaliados', 'int', rows => total(rows, 'pedidos_avaliados')],
    ['notas_1_2', 'Notas 1 e 2', 'percent', rows => shareOf(rows, 1, 2)],
    ['nota_5', 'Nota 5', 'percent', rows => shareOf(rows, 5)],
  ]) {
    tab.card({
      metric, label, format, filters: FILTERS, note: 'Uma nota por pedido, em qualquer status.',
      value: get => value(get(SCORES)),
    });
  }
}

function delayBands(tab) {
  const block = tab.block({
    id: 'nota_por_atraso', title: 'Nota por faixa de atraso', width: 'wide', filters: FILTERS,
    subtitle: 'Associação, e não causa: atraso e nota andam juntos, mas os dados não provam que '
      + 'o atraso derruba a nota.',
  });
  const rows = block.rows(SCORES);
  const bands = BANDS.flatMap(band => {
    const own = rows.filter(row => row.faixa_atraso === band);
    return own.length ? [{
      faixa_atraso: band,
      nota_media: meanScore(own),
      notas_1_2: shareOf(own, 1, 2),
      pedidos_avaliados: total(own, 'pedidos_avaliados'),
    }] : [];
  });
  Vivalar.table(block.body, { name: 'faixas', rows: bands, columns: [
    { key: 'faixa_atraso', label: 'Faixa de atraso', format: 'delay' },
    { key: 'nota_media', label: 'Nota média', format: 'decimal', bar: true },
    { key: 'notas_1_2', label: 'Notas 1 e 2', format: 'percent' },
    { key: 'pedidos_avaliados', label: 'Pedidos avaliados', format: 'int' },
  ] });
}

function distribution(tab) {
  const block = tab.block({
    id: 'distribuicao_notas', title: 'Distribuição das notas', width: 'narrow',
    filters: FILTERS, subtitle: 'Pedidos avaliados em cada nota.',
  });
  const rows = block.rows(SCORES);
  const counts = rows.length ? STARS.map(star => total(rows, `qtd_nota_${star}`)) : [];
  const reviewed = total(rows, 'pedidos_avaliados');
  Vivalar.chart.bars(block.body, {
    name: 'distribuicao', format: 'int', horizontal: false,
    labels: counts.map((_, index) => String(STARS[index])), values: counts,
    hover: counts.map(count =>
      `Participação: ${Vivalar.format(Vivalar.ratio(count, reviewed), 'percent')}`),
  });
}

function monthlyScore(tab) {
  const block = tab.block({
    id: 'nota_mensal', title: 'Nota média por mês', filters: FILTERS,
    subtitle: 'Por mês de compra.',
  });
  const rows = block.rows(SCORES);
  const axis = rows.length ? Vivalar.months(tab.state) : [];
  const sums = Vivalar.series(rows, axis, 'soma_nota');
  const reviewed = Vivalar.series(rows, axis, 'pedidos_avaliados');
  Vivalar.chart.line(block.body, {
    name: 'nota_mensal', x: axis, format: 'decimal',
    series: [{
      name: 'Nota média',
      values: sums.map((sum, index) => Vivalar.ratio(sum, reviewed[index])),
    }],
    hover: reviewed.map(count => `Pedidos avaliados: ${Vivalar.format(count, 'int')}`),
  });
}

// One end of the category ranking: direction -1 puts the highest mean score first.
function categoryRanking(tab, id, title, subtitle, direction) {
  const block = tab.block({ id, title, subtitle, width: 'half', filters: FILTERS });
  // The sort is stable and the groups come by name, so ties stay in that order.
  const categories = Vivalar.group(block.rows('gold_avaliacao_categoria'), ['categoria'],
    ['pedidos_avaliados', 'soma_nota', 'notas_1_2']);
  const enough = categories.filter(row => row.pedidos_avaliados >= MIN_AVALIACOES);
  const ranked = enough
    .map(row => ({
      categoria: row.categoria,
      nota_media: Vivalar.ratio(row.soma_nota, row.pedidos_avaliados),
      notas_1_2: Vivalar.ratio(row.notas_1_2, row.pedidos_avaliados),
      pedidos_avaliados: row.pedidos_avaliados,
    }))
    .sort((first, second) => direction * (first.nota_media - second.nota_media))
    .slice(0, 10);
  const leftOut = categories.length - enough.length;
  block.body.append(Vivalar.el('p', { class: 'nota' },
    `Só categorias com ${MIN_AVALIACOES} ou mais pedidos avaliados no filtro; `,
    Vivalar.el('span', { 'data-indicador': 'categorias_fora', 'data-value': leftOut },
      Vivalar.format(leftOut, 'int')),
    leftOut === 1 ? ' ficou de fora.' : ' ficaram de fora.'));
  Vivalar.table(block.body, { name: id, rows: ranked, columns: [
    { key: 'categoria', label: 'Categoria', format: 'category' },
    { key: 'nota_media', label: 'Nota média', format: 'decimal', bar: true },
    { key: 'notas_1_2', label: 'Notas 1 e 2', format: 'percent' },
    { key: 'pedidos_avaliados', label: 'Pedidos avaliados', format: 'int' },
  ] });
}

function terms(tab) {
  const block = tab.block({
    id: 'termos', title: 'Termos frequentes nas notas 1 e 2', filters: FILTERS,
    subtitle: 'Avaliações com o termo, uma vez cada. Só termos presentes em 50 ou mais '
      + 'avaliações do período de análise inteiro.',
  });
  const frequent = Vivalar.group(block.rows('gold_termos_avaliacao'), ['termo'], ['ocorrencias'])
    .sort((first, second) => second.ocorrencias - first.ocorrencias)
    .slice(0, 20);
  Vivalar.table(block.body, { name: 'termos', rows: frequent, columns: [
    { key: 'termo', label: 'Termo' },
    { key: 'ocorrencias', label: 'Avaliações', format: 'int', bar: true },
  ] });
}

Vivalar.registerTab({
  id: 'qualidade',
  title: 'Qualidade',
  icon: '<path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1-5.4-2.9-5.4 2.9 1-6.1-4.4-4.3 6.1-.9z"/>',
  order: 40,
  filters: FILTERS,
  render(tab) {
    cards(tab);
    delayBands(tab);
    distribution(tab);
    monthlyScore(tab);
    categoryRanking(tab, 'categorias_melhores', 'Categorias mais bem avaliadas',
      'Por nota média, da maior para a menor.', -1);
    categoryRanking(tab, 'categorias_piores', 'Categorias mais mal avaliadas',
      'Por nota média, da menor para a maior.', 1);
    terms(tab);
  },
});
