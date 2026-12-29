// Vendas tab (PRD 5). It only filters, sums and divides the columns of gold.
Vivalar.registerTab({
  id: 'vendas',
  title: 'Vendas',
  icon: '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
  order: 10,
  filters: ['periodo', 'uf', 'status', 'categoria', 'uf_vendedor'],
  render(tab) {
    const base = ['periodo', 'uf', 'status'];
    const total = (get, column) => Vivalar.sum(get('gold_vendas'), column);
    const cards = [
      ['receita_itens', 'Receita de itens', 'money', get => total(get, 'receita_itens')],
      ['receita_frete', 'Receita de frete', 'money', get => total(get, 'receita_frete')],
      ['pedidos', 'Pedidos', 'int', get => total(get, 'pedidos')],
      ['ticket_medio', 'Ticket médio', 'money',
        get => Vivalar.ratio(total(get, 'receita_itens'), total(get, 'pedidos'))],
    ];
    for (const [metric, label, format, value] of cards) {
      tab.card({ metric, label, format, filters: base, value });
    }

    const months = Vivalar.months(tab.state);
    // Revenue, orders and the average ticket of a set of rows.
    const sales = (rows, orders = 'pedidos') => {
      const receita = Vivalar.sum(rows, 'receita_itens');
      const pedidos = Vivalar.sum(rows, orders);
      return { receita_itens: receita, pedidos, ticket_medio: Vivalar.ratio(receita, pedidos) };
    };
    const byRevenue = (first, second) => second.receita_itens - first.receita_itens;
    const revenueColumns = [
      { key: 'receita_itens', label: 'Receita de itens', format: 'money', bar: true },
      { key: 'pedidos', label: 'Pedidos', format: 'int' },
      { key: 'ticket_medio', label: 'Ticket médio', format: 'money' },
    ];
    // Sums of the rows that share the key columns, in the order of the keys.
    const ranked = (rows, keys) => Vivalar.group(rows, keys, ['receita_itens', 'pedidos'])
      .map(row => ({ ...row, ticket_medio: Vivalar.ratio(row.receita_itens, row.pedidos) }));

    const evolution = tab.block({
      id: 'evolucao_mensal', title: 'Evolução mensal', width: 'wide', filters: base,
      subtitle: 'Receita de itens e pedidos por mês de compra.',
    });
    const monthly = evolution.rows('gold_vendas');
    const axis = monthly.length ? months : [];
    const revenue = Vivalar.series(monthly, axis, 'receita_itens');
    const orders = Vivalar.series(monthly, axis, 'pedidos');
    const hover = axis.map((_, index) => `Ticket médio: ${
      Vivalar.format(Vivalar.ratio(revenue[index], orders[index]), 'money')}`);
    for (const [name, label, values, format] of [
      ['receita_mensal', 'Receita de itens', revenue, 'money'],
      ['pedidos_mensais', 'Pedidos', orders, 'int'],
    ]) {
      evolution.body.append(Vivalar.el('p', { class: 'nota' }, label));
      Vivalar.chart.line(evolution.body, {
        name, x: axis, series: [{ name: label, values }], format, hover,
      });
    }

    const payments = tab.block({
      id: 'formas_pagamento', title: 'Formas de pagamento', width: 'narrow', filters: base,
      subtitle: 'Valor pago no gateway, para conferência; não é receita.',
    });
    const types = Vivalar.group(payments.rows('gold_pagamentos'), ['tipo_pagamento'],
      ['valor_pago', 'transacoes', 'pedidos', 'soma_parcelas'])
      .sort((first, second) => second.valor_pago - first.valor_pago)
      .map(row => ({ ...row, parcelas_media: Vivalar.ratio(row.soma_parcelas, row.transacoes) }));
    Vivalar.chart.donut(payments.body, {
      name: 'pagamento_valor', format: 'money', labelFormat: 'payment',
      labels: types.map(row => row.tipo_pagamento), values: types.map(row => row.valor_pago),
    });
    if (types.length) {
      Vivalar.table(payments.body, { name: 'pagamentos', rows: types, columns: [
        { key: 'tipo_pagamento', label: 'Forma', format: 'payment' },
        { key: 'valor_pago', label: 'Valor pago', format: 'money' },
        { key: 'transacoes', label: 'Transações', format: 'int' },
        { key: 'pedidos', label: 'Pedidos', format: 'int' },
        { key: 'parcelas_media', label: 'Parcelas (média)', format: 'decimal' },
      ] });
    }

    const yearly = tab.block({
      id: 'totais_ano', title: 'Totais por ano', filters: base,
      subtitle: 'Somas dos meses do período em cada ano.',
    });
    const yearRows = yearly.rows('gold_vendas');
    const years = yearRows.length ? [...new Set(months.map(month => month.slice(0, 4)))] : [];
    Vivalar.table(yearly.body, {
      name: 'totais_ano',
      rows: years.map(year => {
        const own = yearRows.filter(row => row.ano_mes.startsWith(year));
        return {
          ano: year,
          meses: months.filter(month => month.startsWith(year)).length,
          itens: Vivalar.sum(own, 'itens'),
          receita_frete: Vivalar.sum(own, 'receita_frete'),
          ...sales(own),
        };
      }),
      columns: [
        { key: 'ano', label: 'Ano' },
        { key: 'meses', label: 'Meses', format: 'int' },
        { key: 'pedidos', label: 'Pedidos', format: 'int' },
        { key: 'itens', label: 'Itens', format: 'int' },
        { key: 'receita_itens', label: 'Receita de itens', format: 'money' },
        { key: 'receita_frete', label: 'Receita de frete', format: 'money' },
        { key: 'ticket_medio', label: 'Ticket médio', format: 'money' },
      ],
    });

    // An order counts once over the seller states in pedidos_unicos; pedidos is exact for one.
    const categoryOrders = tab.state.uf_vendedor ? 'pedidos' : 'pedidos_unicos';
    const categories = (id, title, subtitle, order) => {
      const block = tab.block({
        id, title, subtitle, width: 'half', filters: [...base, 'uf_vendedor'],
      });
      const rows = Vivalar.group(block.rows('gold_receita_categoria_mes'), ['categoria'],
        ['receita_itens', categoryOrders])
        .map(row => ({
          categoria: row.categoria,
          receita_itens: row.receita_itens,
          pedidos: row[categoryOrders],
          ticket_medio: Vivalar.ratio(row.receita_itens, row[categoryOrders]),
        }))
        .sort(order)
        .slice(0, 10);
      Vivalar.table(block.body, {
        name: id, rows, highlight: row => row.categoria === tab.state.categoria,
        columns: [{ key: 'categoria', label: 'Categoria', format: 'category' }, ...revenueColumns],
      });
    };
    categories('categorias_maiores', 'Dez maiores categorias', 'Por receita de itens.', byRevenue);
    categories('categorias_menores', 'Dez menores categorias',
      'Por receita de itens, da menor para a maior.', (first, second) => -byRevenue(first, second));

    const every = [...base, 'categoria', 'uf_vendedor'];
    const inFilters = Vivalar.rows('gold_receita_categoria_mes', {
      filters: every, state: tab.state,
    });
    const chosen = tab.state.categoria
      || Vivalar.group(inFilters, ['categoria'], ['receita_itens']).sort(byRevenue)[0]?.categoria;
    const ticketMeaning = 'ticket médio: receita da categoria por pedido que a contém.';
    const category = tab.block({
      id: 'categoria_mensal', title: 'Categoria mês a mês', filters: every,
      subtitle: chosen ? `${Vivalar.format(chosen, 'category')}; ${ticketMeaning}`
        : `Sem categoria; ${ticketMeaning}`,
    });
    const own = category.rows('gold_receita_categoria_mes')
      .filter(row => row.categoria === chosen);
    const ownMonths = own.length ? months : [];
    const ownRevenue = Vivalar.series(own, ownMonths, 'receita_itens');
    const ownOrders = Vivalar.series(own, ownMonths, categoryOrders);
    for (const [name, label, values] of [
      ['categoria_receita', 'Receita de itens', ownRevenue],
      ['categoria_ticket', 'Ticket médio',
        ownRevenue.map((value, index) => Vivalar.ratio(value, ownOrders[index]))],
    ]) {
      category.body.append(Vivalar.el('p', { class: 'nota' }, label));
      Vivalar.chart.line(category.body, {
        name, x: ownMonths, series: [{ name: label, values }], format: 'money',
      });
    }

    const states = tab.block({
      id: 'estados_receita', title: 'Estados: receita e receita média por pedido',
      subtitle: 'Todos os estados de entrega, por receita de itens.', width: 'half', filters: base,
    });
    const stateRows = states.rows('gold_vendas');
    const stateTotal = Vivalar.sum(stateRows, 'receita_itens');
    Vivalar.table(states.body, {
      name: 'estados',
      rows: ranked(stateRows, ['uf']).sort(byRevenue)
        .map(row => ({ ...row, participacao: Vivalar.ratio(row.receita_itens, stateTotal) })),
      columns: [
        { key: 'uf', label: 'Estado' },
        ...revenueColumns,
        { key: 'participacao', label: 'Participação', format: 'percent' },
      ],
    });

    const cities = tab.block({
      id: 'cidades_receita', title: 'Dez maiores cidades',
      subtitle: 'Cidades de entrega, por receita de itens.', width: 'half', filters: base,
    });
    Vivalar.table(cities.body, {
      name: 'cidades',
      rows: ranked(cities.rows('gold_vendas_cidade'), ['cidade', 'uf'])
        .sort(byRevenue).slice(0, 10),
      columns: [
        { key: 'cidade', label: 'Cidade', format: 'city' },
        { key: 'uf', label: 'Estado' },
        ...revenueColumns,
      ],
    });
  },
});
