// Customers and sellers tab (PRD 5): who buys, from where and where the sellers are. It only
// filters, sums, counts distinct places and lists the columns of gold.
const PEOPLE = 'gold_mapa';
const CITIES = 'gold_vendas_cidade';
// gold_mapa has no month nor status, and the state of a seller row is the seller's own.
const CUSTOMERS = { kind: 'cliente', filters: ['uf'], columns: {} };
const SELLERS = { kind: 'vendedor', filters: ['uf_vendedor'], columns: { uf_vendedor: 'uf' } };
const COVERAGE = ['periodo', 'uf', 'status'];
const POINTS = 'Um ponto por prefixo de CEP, todo o período, vendas válidas.';

const ofKind = (rows, kind) => rows.filter(row => row.tipo === kind);

function peopleCard(tab, metric, label, group, note) {
  tab.card({
    metric, label, format: 'int', filters: group.filters, columns: group.columns, note,
    value: get => Vivalar.sum(ofKind(get(PEOPLE), group.kind), 'quantidade'),
  });
}

function coverageCard(tab, metric, label, keys, note) {
  tab.card({
    metric, label, format: 'int', filters: COVERAGE, note,
    value: get => Vivalar.distinct(get(CITIES), keys),
  });
}

// A block of people with its rows under its own state filter.
function peopleBlock(tab, group, id, title, subtitle) {
  const block = tab.block({
    id, title, subtitle, width: 'half', filters: group.filters, columns: group.columns,
  });
  return { body: block.body, rows: ofKind(block.rows(PEOPLE), group.kind) };
}

function peopleMap(tab, group, name, title) {
  const { body, rows } = peopleBlock(tab, group, name, title, POINTS);
  const { missing } = Vivalar.chart.map(body, {
    name, format: 'int',
    points: rows.map(row => ({
      lat: row.latitude, lon: row.longitude, value: row.quantidade,
      label: `CEP ${row.prefixo_cep} · ${row.uf}`,
    })),
  });
  if (missing > 0) {
    body.append(Vivalar.el('p', {
      class: 'nota', 'data-indicador': 'fora_do_mapa', 'data-value': missing,
    }, `Sem coordenada, fora do mapa: ${Vivalar.format(missing, 'int')}.`));
  }
}

function stateRanking(tab, group, column, label, title, subtitle) {
  const name = `estados_${column}`;
  const { body, rows } = peopleBlock(tab, group, name, title, subtitle);
  // The sort is stable and the groups come by state, so ties stay in that order.
  const states = Vivalar.group(rows, ['uf'], ['quantidade'])
    .map(row => ({ uf: row.uf, [column]: row.quantidade }))
    .sort((first, second) => second[column] - first[column]);
  Vivalar.table(body, { name, rows: states, columns: [
    { key: 'uf', label: 'Estado' },
    { key: column, label, format: 'int', bar: true },
  ] });
}

Vivalar.registerTab({
  id: 'clientes',
  title: 'Clientes e vendedores',
  icon: '<circle cx="9" cy="8" r="4"/>'
    + '<path d="M2 21c0-4 3-6 7-6s7 2 7 6M16 4a4 4 0 0 1 0 8M18 15c2.5.5 4 2.5 4 6"/>',
  order: 20,
  filters: ['periodo', 'uf', 'status', 'uf_vendedor'],
  render(tab) {
    peopleCard(tab, 'clientes', 'Clientes', CUSTOMERS,
      'Pessoas com venda válida em todo o período de análise.');
    peopleCard(tab, 'vendedores', 'Vendedores', SELLERS,
      'Vendedores com venda válida em todo o período de análise.');
    coverageCard(tab, 'cidades', 'Cidades atendidas', ['uf', 'cidade'],
      'Cidades de entrega dos pedidos do filtro.');
    coverageCard(tab, 'estados', 'Estados atendidos', ['uf'],
      'Estados de entrega dos pedidos do filtro.');

    peopleMap(tab, CUSTOMERS, 'mapa_clientes', 'Onde estão os clientes');
    peopleMap(tab, SELLERS, 'mapa_vendedores', 'Onde estão os vendedores');
    stateRanking(tab, CUSTOMERS, 'clientes', 'Clientes', 'Clientes por estado',
      'Estado do endereço da última compra.');
    stateRanking(tab, SELLERS, 'vendedores', 'Vendedores', 'Vendedores por estado',
      'Estado do cadastro do vendedor.');
  },
});
