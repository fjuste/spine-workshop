// Panel core: data decoding, filters kept in the URL hash, formats, themes, cards, blocks,
// tables, charts and the tab registry. A tab file only calls the global Vivalar. The page filters, sums and
// divides the columns of gold; it defines no indicator.
window.addEventListener('error', event => {
  document.body.dataset.erro = event.message;
});
window.addEventListener('unhandledrejection', event => {
  document.body.dataset.erro = String(event.reason);
});

const Vivalar = (() => {
  'use strict';

  // Key of a data row that holds the names of its columns in integer cents.
  const MONEY = Symbol('money');
  // Filters in screen order, with their hash keys and the label of the filter note.
  const FILTERS = [
    { id: 'periodo', keys: ['de', 'ate'], label: 'Período' },
    { id: 'uf', keys: ['uf'], label: 'Estado do cliente' },
    { id: 'status', keys: ['status'], label: 'Status' },
    { id: 'categoria', keys: ['categoria'], label: 'Categoria' },
    { id: 'uf_vendedor', keys: ['uf_vendedor'], label: 'Estado do vendedor' },
  ];
  const LABELS = {
    status: {
      delivered: 'Entregue', shipped: 'Enviado', canceled: 'Cancelado',
      unavailable: 'Indisponível', invoiced: 'Faturado', processing: 'Em processamento',
      created: 'Criado', approved: 'Aprovado',
    },
    payment: {
      credit_card: 'Cartão de crédito', boleto: 'Boleto', voucher: 'Vale',
      debit_card: 'Cartão de débito', not_defined: 'Não definido',
    },
    delay: {
      adiantado: 'Adiantado', no_prazo: 'No prazo', ate_3_dias: 'Até 3 dias',
      '4_a_7_dias': '4 a 7 dias', mais_de_7_dias: 'Mais de 7 dias', sem_entrega: 'Sem entrega',
    },
  };
  const MONTH_NAMES = 'jan fev mar abr mai jun jul ago set out nov dez'.split(' ');
  const ONE_DECIMAL = { minimumFractionDigits: 1, maximumFractionDigits: 1 };
  const NUMERIC = new Set(['money', 'int', 'decimal', 'percent', 'days']);
  // Tokens of the series and slices, in order.
  const PALETTE = ['principal', 'tom-2', 'tom-3', 'tom-4', 'apoio'];
  // Ends of mainland Brazil, in degrees: what a map shows when it opens.
  const BRAZIL = { west: -73.99, south: -33.75, east: -34.79, north: 5.27 };
  // Value axis of each format; the full Brazilian value is in the hover.
  const AXES = {
    money: { tickprefix: 'R$ ', tickformat: ',.0f' },
    int: { tickformat: ',.0f' },
    decimal: { tickformat: ',.1f' },
    percent: { tickformat: ',.0%' },
    days: { tickformat: ',.0f' },
  };

  const tabs = [];
  const tables = {};
  // Every calendar month of the sales, and the values each filter control offers.
  let allMonths = [];
  const options = {};
  let state = { de: '', ate: '', uf: '', status: '', categoria: '', uf_vendedor: '' };
  let current = null;
  // Elements Plotly drew into, to release before the next render.
  let plots = [];
  // Whether the browser can draw the maps.
  let webgl = null;

  const byId = id => document.getElementById(id);
  const controls = () => document.querySelectorAll('select[data-filtro]');

  function el(tag, attrs = {}, ...children) {
    const node = document.createElement(tag);
    for (const [name, value] of Object.entries(attrs)) {
      if (value !== null && value !== undefined && value !== false) node.setAttribute(name, value);
    }
    node.append(...children.flat().filter(c => c !== null && c !== undefined && c !== false));
    return node;
  }

  function svg(tag, attrs) {
    const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for (const [name, value] of Object.entries(attrs)) node.setAttribute(name, value);
    return node;
  }

  // ---- data ----

  function decode() {
    const data = JSON.parse(byId('dados').textContent);
    for (const [name, table] of Object.entries(data)) {
      const money = new Set(table.dinheiro);
      const columns = Object.entries(table.colunas).map(([column, values]) =>
        [column, Array.isArray(values) ? values : values.i.map(index => values.d[index])]);
      tables[name] = Array.from({ length: table.linhas }, (_, number) => {
        const row = money.size ? { [MONEY]: money } : {};
        for (const [column, values] of columns) row[column] = values[number];
        return row;
      });
    }
  }

  const isMoney = (row, column) => row[MONEY]?.has(column) ?? false;

  // A cell of a data or grouped row, money in reais.
  const read = (row, column) => {
    const value = row[column] ?? null;
    return value !== null && isMoney(row, column) ? value / 100 : value;
  };

  function sum(rows, column) {
    let total = 0;
    let money = false;
    for (const row of rows) {
      total += row[column] ?? 0;
      money ||= isMoney(row, column);
    }
    return money ? total / 100 : total;
  }

  function compare(first, second, keys) {
    for (const key of keys) {
      if (first[key] < second[key]) return -1;
      if (first[key] > second[key]) return 1;
    }
    return 0;
  }

  function group(rows, keys, columns) {
    const groups = new Map();
    for (const row of rows) {
      const id = JSON.stringify(keys.map(key => row[key]));
      if (!groups.has(id)) groups.set(id, []);
      groups.get(id).push(row);
    }
    return [...groups.values()]
      .map(members => Object.fromEntries([
        ...keys.map(key => [key, members[0][key]]),
        ...columns.map(column => [column, sum(members, column)]),
      ]))
      .sort((first, second) => compare(first, second, keys));
  }

  const series = (rows, months, column) =>
    months.map(month => sum(rows.filter(row => row.ano_mes === month), column));

  const distinct = (rows, keys) =>
    new Set(rows.map(row => JSON.stringify(keys.map(key => row[key])))).size;

  const ratio = (dividend, divisor) =>
    dividend === null || !divisor ? null : dividend / divisor;

  const months = ({ de, ate } = state) =>
    allMonths.filter(month => (!de || month >= de) && (!ate || month <= ate));

  // Condition of one declared filter, or nothing when it keeps every row.
  function condition(id, chosen, column) {
    if (id === 'periodo') {
      const { de, ate } = chosen;
      const key = column ?? 'ano_mes';
      return (de || ate) && (row => (!de || row[key] >= de) && (!ate || row[key] <= ate));
    }
    // By default, the sales that silver marked as valid.
    if (id === 'status' && !chosen.status) return row => row.venda_valida;
    const value = chosen[id];
    const key = column ?? id;
    return value && (row => row[key] === value);
  }

  function rows(table, { filters = [], state: chosen = state, columns = {} } = {}) {
    const conditions = filters.map(id => condition(id, chosen, columns[id])).filter(Boolean);
    return tables[table].filter(row => conditions.every(test => test(row)));
  }

  const loadedAt = () => tables.gold_qualidade_dados.reduce(
    (latest, row) => (row.executado_em > latest ? row.executado_em : latest), '');

  // ---- formats and theme ----

  const number = (value, settings) => new Intl.NumberFormat('pt-BR', settings).format(value);

  function format(value, kind = 'text', { short = false } = {}) {
    if (value === null || value === undefined) return '—';
    const compact = short && Math.abs(value) >= 10000 && { notation: 'compact', ...ONE_DECIMAL };
    switch (kind) {
      case 'money':
        return number(value, { style: 'currency', currency: 'BRL', ...compact });
      case 'int':
        return number(value, { maximumFractionDigits: 0, ...compact });
      case 'decimal':
        return number(value, { minimumFractionDigits: 2, maximumFractionDigits: 2, ...compact });
      case 'percent':
        return number(value, { style: 'percent', ...ONE_DECIMAL });
      case 'days':
        return `${number(value, ONE_DECIMAL)} dias`;
      case 'month':
        return `${MONTH_NAMES[Number(value.slice(5, 7)) - 1]}/${value.slice(0, 4)}`;
      case 'category': {
        if (value === 'nao_informado') return 'Não informado';
        const words = value.replaceAll('_', ' ');
        return words.charAt(0).toUpperCase() + words.slice(1);
      }
      case 'city':
        return value.replace(/(^|[\s-])(\p{L})/gu, (_, gap, letter) => gap + letter.toUpperCase());
      default:
        return LABELS[kind]?.[value] ?? String(value);
    }
  }

  const color = token =>
    getComputedStyle(document.documentElement).getPropertyValue(`--${token}`).trim();

  function setTheme(theme) {
    document.documentElement.dataset.tema = theme;
    byId('tema').textContent = theme === 'escuro' ? 'Tema claro' : 'Tema escuro';
  }

  function initialTheme() {
    let stored = null;
    try {
      stored = localStorage.getItem('vivalar-tema');
    } catch {
      // Storage blocked by the browser: the system preference decides.
    }
    return stored ?? (matchMedia('(prefers-color-scheme: dark)').matches ? 'escuro' : 'claro');
  }

  function toggleTheme() {
    const theme = document.documentElement.dataset.tema === 'escuro' ? 'claro' : 'escuro';
    try {
      localStorage.setItem('vivalar-tema', theme);
    } catch {
      // Storage blocked by the browser: the choice lasts until the page closes.
    }
    setTheme(theme);
    render();
  }

  // ---- filters in the URL hash ----

  // Drop unknown values, put the period in order and omit the defaults.
  function normalize(values) {
    const chosen = {};
    for (const key of Object.keys(state)) {
      chosen[key] = options[key].includes(values[key]) ? values[key] : '';
    }
    if (chosen.de && chosen.ate && chosen.de > chosen.ate) {
      [chosen.de, chosen.ate] = [chosen.ate, chosen.de];
    }
    if (chosen.de === allMonths[0]) chosen.de = '';
    if (chosen.ate === allMonths.at(-1)) chosen.ate = '';
    return chosen;
  }

  function hashFor(id, chosen) {
    const params = new URLSearchParams({ aba: id });
    for (const [key, value] of Object.entries(chosen)) {
      if (value) params.set(key, value);
    }
    return `#${params}`;
  }

  function monthRange(first, last) {
    const index = month => Number(month.slice(0, 4)) * 12 + Number(month.slice(5, 7)) - 1;
    return Array.from({ length: index(last) - index(first) + 1 }, (_, offset) => {
      const position = index(first) + offset;
      const monthNumber = String((position % 12) + 1).padStart(2, '0');
      return `${Math.floor(position / 12)}-${monthNumber}`;
    });
  }

  function buildControls() {
    const values = (table, column) => [...new Set(tables[table].map(row => row[column]))].sort();
    const sales = values('gold_vendas', 'ano_mes');
    allMonths = monthRange(sales[0], sales.at(-1));
    options.de = allMonths;
    options.ate = allMonths;
    options.uf = values('gold_vendas', 'uf');
    options.status = values('gold_vendas', 'status');
    options.categoria = values('gold_receita_categoria_mes', 'categoria');
    options.uf_vendedor = values('gold_receita_categoria_mes', 'uf_vendedor');

    const defaults = {
      uf: 'Todos', status: 'Vendas válidas', categoria: 'Todas', uf_vendedor: 'Todos',
    };
    const kinds = { de: 'month', ate: 'month', status: 'status', categoria: 'category' };
    for (const select of controls()) {
      const key = select.dataset.filtro;
      if (key in defaults) select.append(el('option', { value: '' }, defaults[key]));
      for (const value of options[key]) {
        select.append(el('option', { value }, format(value, kinds[key])));
      }
      select.addEventListener('change', () => {
        location.hash = hashFor(current.id, normalize({ ...state, [key]: select.value }));
      });
    }
  }

  function showControls(tab) {
    const shown = { ...state, de: state.de || allMonths[0], ate: state.ate || allMonths.at(-1) };
    for (const select of controls()) {
      const key = select.dataset.filtro;
      const filter = FILTERS.find(item => item.keys.includes(key));
      select.value = shown[key];
      select.dataset.value = state[key];
      select.closest('label').hidden = !tab.filters.includes(filter.id);
    }
    document.querySelector('.filtros').hidden = tab.filters.length === 0;
  }

  function filterNote(tabFilters, declared) {
    const ignored = FILTERS.filter(filter => tabFilters.includes(filter.id)
      && !declared.includes(filter.id) && filter.keys.some(key => state[key]));
    if (!ignored.length) return null;
    const labels = ignored.map(filter => filter.label).join(', ');
    return el('p', { class: 'nota-filtro' }, `Não responde ao filtro: ${labels}.`);
  }

  // ---- cards and blocks ----

  function sparkline(values) {
    const known = values.filter(value => value !== null);
    const low = Math.min(0, ...known);
    const high = Math.max(0, ...known);
    let path = '';
    let pen = 'M';
    values.forEach((value, position) => {
      if (value === null) {
        pen = 'M';
        return;
      }
      const x = (position * 100) / (values.length - 1);
      const y = 30 - ((value - low) / (high - low || 1)) * 28;
      path += `${pen}${x.toFixed(2)} ${y.toFixed(2)}`;
      pen = 'L';
    });
    const chart = svg('svg', {
      class: 'sparkline', viewBox: '0 0 100 32', preserveAspectRatio: 'none',
      'aria-hidden': 'true', 'data-points': JSON.stringify(values),
    });
    chart.append(svg('path', { d: path, 'vector-effect': 'non-scaling-stroke' }));
    return chart;
  }

  // The same number of months right before the period, only when it starts inside the data.
  function previousState(period) {
    const start = allMonths.indexOf(period[0]);
    if (start < period.length) return null;
    return { ...state, de: allMonths[start - period.length], ate: allMonths[start - 1] };
  }

  function variationOf(value, previous, inPoints) {
    if (value === null || previous === null || (!inPoints && previous === 0)) {
      return { text: 'sem base para comparar' };
    }
    const change = inPoints ? value - previous : value / previous - 1;
    const size = inPoints
      ? `${number(Math.abs(change) * 100, ONE_DECIMAL)} p.p.`
      : format(Math.abs(change), 'percent');
    return { change, text: `${change >= 0 ? '▲' : '▼'} ${size} vs. período anterior` };
  }

  function buildCard(tab, spec) {
    const { metric, label, format: kind, filters = [], columns = {}, note = '' } = spec;
    const valueAt = chosen =>
      spec.value(table => rows(table, { filters, state: chosen, columns }));
    const value = valueAt(state);
    const card = el('article', {
      class: 'card', 'data-metric': metric, 'data-value': value ?? '', 'data-variation': '',
    },
    el('h2', {}, label),
    el('p', { class: 'valor', title: format(value, kind) }, format(value, kind, { short: true })));
    if (filters.includes('periodo')) {
      const period = months();
      const before = previousState(period);
      const variation = before
        ? variationOf(value, valueAt(before), kind === 'percent')
        : { text: 'sem período anterior' };
      card.dataset.variation = variation.change ?? '';
      card.append(el('p', { class: 'card-variation' }, variation.text));
      if (period.length >= 2) {
        card.append(sparkline(period.map(month => valueAt({ ...state, de: month, ate: month }))));
      }
    }
    if (note) card.append(el('p', { class: 'nota' }, note));
    const ignored = filterNote(tab.filters, filters);
    if (ignored) card.append(ignored);
    return card;
  }

  function buildBlock(tab, spec) {
    const { id, title, subtitle, width = 'full', filters = [], columns = {} } = spec;
    const body = el('div', { class: 'corpo' });
    document.querySelector('.grade').append(el('section', {
      class: `bloco bloco-${width}`, 'data-block': id,
    },
    el('h2', {}, title),
    subtitle && el('p', { class: 'subtitulo' }, subtitle),
    filterNote(tab.filters, filters),
    body));
    return { body, state: { ...state }, rows: table => rows(table, { filters, columns }) };
  }

  // ---- tables ----

  const emptyMessage = () => el('p', { class: 'sem-dados' }, 'Sem dados para este filtro.');

  function cell(row, column, scale) {
    const value = read(row, column.key);
    const text = format(value, column.format);
    const content = [];
    if (column.bar) {
      const width = scale > 0 && value > 0 ? (value / scale) * 100 : 0;
      content.push(el('span', { class: 'barra', style: `width: ${width.toFixed(1)}%` }));
    }
    if (column.tag) {
      const alert = column.tag(value) === 'alert' && 'etiqueta-alerta';
      content.push(el('span', { class: ['etiqueta', alert].filter(Boolean).join(' ') }, text));
    } else {
      content.push(el('span', { class: 'celula' }, text));
    }
    const classes = [NUMERIC.has(column.format) && 'num', column.bar && 'com-barra'];
    return el('td', {
      class: classes.filter(Boolean).join(' ') || null,
      'data-col': column.key, 'data-value': value ?? '', 'data-label': column.label,
    }, content);
  }

  function table(parent, { name, rows: data, columns, highlight }) {
    if (!data.length) {
      parent.append(emptyMessage());
      return;
    }
    const scales = Object.fromEntries(columns.filter(column => column.bar).map(column =>
      [column.key, Math.max(0, ...data.map(row => read(row, column.key) ?? 0))]));
    const head = el('tr', {}, columns.map(column => el('th', {
      class: NUMERIC.has(column.format) && 'num', scope: 'col',
    }, column.label)));
    const body = data.map(row => {
      const marked = highlight?.(row);
      return el('tr', { class: marked && 'destaque', 'data-destaque': marked && '1' },
        columns.map(column => cell(row, column, scales[column.key])));
    });
    parent.append(el('div', { class: 'rolagem' },
      el('table', { 'data-table': name }, el('thead', {}, head), el('tbody', {}, body))));
  }

  // ---- charts ----

  const shortMonth = month => `${MONTH_NAMES[Number(month.slice(5, 7)) - 1]}/${month.slice(2, 4)}`;

  // The element of one chart, with what it hands to Plotly; the empty message when told so.
  function chartBox(parent, name, data, drawable) {
    const box = el('div', {
      class: 'grafico', 'data-chart-name': name, 'data-chart': JSON.stringify(data),
    });
    parent.append(box);
    if (!drawable) box.append(emptyMessage());
    return box;
  }

  function draw(box, traces, layout, config = {}) {
    plots.push(box);
    return Plotly.newPlot(box, traces, {
      separators: ',.',
      paper_bgcolor: 'transparent',
      plot_bgcolor: 'transparent',
      font: { family: getComputedStyle(document.body).fontFamily, size: 14, color: color('texto') },
      margin: { l: 8, r: 8, t: 8, b: 8 },
      showlegend: false,
      hoverlabel: {
        bgcolor: color('bloco'), bordercolor: color('borda'), font: { color: color('texto') },
      },
      ...layout,
    }, { displayModeBar: false, responsive: true, ...config });
  }

  function axis(extra) {
    return {
      gridcolor: color('borda'), linecolor: color('borda'), zerolinecolor: color('borda'),
      tickfont: { color: color('apoio') }, automargin: true, fixedrange: true, ...extra,
    };
  }

  function line(parent, { name, x, series: lines, format: kind, hover, colors = PALETTE }) {
    const data = { type: 'line', x: x.map(shortMonth), series: lines };
    const drawable = lines.some(item => item.values.some(value => value !== null));
    const box = chartBox(parent, name, data, drawable);
    if (!drawable) return data;
    const labelled = lines.length > 1;
    const traces = lines.map((item, position) => ({
      type: 'scatter',
      mode: 'lines+markers',
      name: item.name,
      x: data.x,
      y: item.values,
      line: { color: color(colors[position % colors.length]), width: 2 },
      marker: { size: 6 },
      customdata: item.values.map((value, index) => [format(value, kind), hover?.[index] ?? '']),
      hovertemplate: `%{x}<br>%{customdata[0]}${hover ? '<br>%{customdata[1]}' : ''}`
        + `<extra>${labelled ? item.name : ''}</extra>`,
    }));
    // Each line is named at its end, instead of a legend.
    const annotations = labelled ? lines.flatMap(item => {
      const last = item.values.findLastIndex(value => value !== null);
      return last < 0 ? [] : [{
        x: data.x[last], y: item.values[last], text: item.name,
        showarrow: false, xanchor: 'left', xshift: 8,
      }];
    }) : [];
    draw(box, traces, {
      height: 240,
      annotations,
      margin: { l: 8, r: labelled ? 96 : 8, t: 8, b: 8 },
      xaxis: axis({ type: 'category', showgrid: false }),
      yaxis: axis({ rangemode: 'tozero', ...AXES[kind] }),
    });
    return data;
  }

  function donut(parent, spec) {
    const { name, labels, values, format: kind, labelFormat, center, colors = PALETTE } = spec;
    const data = {
      type: 'donut',
      x: labels.map(label => format(label, labelFormat)),
      series: [{ name, values }],
    };
    const total = values.reduce((all, value) => all + (value ?? 0), 0);
    const box = chartBox(parent, name, data, total > 0);
    if (!(total > 0)) return data;
    draw(box, [{
      type: 'pie',
      labels: data.x,
      values,
      hole: 0.65,
      sort: false,
      direction: 'clockwise',
      marker: { colors: colors.map(color), line: { color: color('bloco'), width: 2 } },
      // Only the slices that matter are labelled; the others are in the hover.
      text: values.map((value, index) =>
        (value / total >= 0.05 ? `${data.x[index]}<br>${format(value / total, 'percent')}` : '')),
      textinfo: 'text',
      textposition: 'outside',
      automargin: true,
      customdata: values.map(value => format(value, kind)),
      hovertemplate: '%{label}<br>%{customdata}<extra></extra>',
    }], {
      height: 240,
      margin: { l: 24, r: 24, t: 24, b: 24 },
      annotations: center ? [{ text: center, showarrow: false, font: { size: 28 } }] : [],
    });
    return data;
  }

  function bars(parent, spec) {
    const {
      name, labels, values, format: kind, labelFormat, horizontal = true, hover,
      colors = ['principal'],
    } = spec;
    const data = {
      type: 'bars',
      x: labels.map(label => format(label, labelFormat)),
      series: [{ name, values }],
    };
    const drawable = values.some(value => value);
    const box = chartBox(parent, name, data, drawable);
    if (!drawable) return data;
    const categories = axis({ type: 'category', showgrid: false });
    const amounts = axis({ rangemode: 'tozero', ...AXES[kind] });
    // Plotly drops the label of a bar under 1 px: 1% of the largest is the shortest drawn.
    const floor = Math.max(...values) / 100;
    const lengths = values.map(value => value && Math.max(value, floor));
    draw(box, [{
      type: 'bar',
      orientation: horizontal ? 'h' : 'v',
      x: horizontal ? lengths : data.x,
      y: horizontal ? data.x : lengths,
      marker: { color: values.map((_, index) => color(colors[index % colors.length])) },
      text: values.map(value => format(value, kind, { short: true })),
      textposition: 'auto',
      customdata: values.map((value, index) => [format(value, kind), hover?.[index] ?? '']),
      hovertemplate: `%{${horizontal ? 'y' : 'x'}}<br>%{customdata[0]}`
        + `${hover ? '<br>%{customdata[1]}' : ''}<extra></extra>`,
    }], {
      height: horizontal ? Math.max(160, 32 * values.length + 40) : 240,
      // The first label is the first bar from the top.
      xaxis: horizontal ? amounts : categories,
      yaxis: horizontal ? { ...categories, autorange: 'reversed' } : amounts,
    });
    return data;
  }

  const unavailableMap = () =>
    el('p', { class: 'sem-dados' }, 'Mapa indisponível neste navegador.');

  // The center and zoom that hold the whole country in a map of this size.
  function countryView(width, height) {
    const mercator = lat => Math.log(Math.tan(Math.PI / 4 + (lat * Math.PI) / 360));
    const bottom = mercator(BRAZIL.south);
    const top = mercator(BRAZIL.north);
    // Pixels of the whole globe; at zoom 0 it is 512 px wide. 16% is left as margin, which
    // keeps the south above the attribution of the base map.
    const world = 0.84 * Math.min(
      (width * 360) / (BRAZIL.east - BRAZIL.west), (height * 2 * Math.PI) / (top - bottom));
    return {
      width,
      height,
      lon: (BRAZIL.west + BRAZIL.east) / 2,
      lat: (Math.atan(Math.sinh((bottom + top) / 2)) * 180) / Math.PI,
      zoom: Math.log2(world / 512),
    };
  }

  function map(parent, { name, points, format: kind }) {
    // Points without coordinates are not drawn; their value is reported apart.
    const plotted = points.filter(point => point.lat !== null && point.lon !== null);
    const amount = list => list.reduce((all, point) => all + point.value, 0);
    const data = {
      type: 'map',
      points: plotted.length,
      total: amount(plotted),
      missing: amount(points) - amount(plotted),
    };
    const box = chartBox(parent, name, data, plotted.length > 0);
    if (!plotted.length) return data;
    const view = countryView(box.clientWidth, 400);
    box.dataset.view = JSON.stringify(view);
    webgl ??= Boolean(document.createElement('canvas').getContext('webgl2'));
    if (!webgl) {
      box.append(unavailableMap());
      return data;
    }
    const largest = plotted.reduce((most, point) => Math.max(most, point.value), 0);
    const dark = document.documentElement.dataset.tema === 'escuro';
    draw(box, [{
      type: 'scattermap',
      mode: 'markers',
      lat: plotted.map(point => point.lat),
      lon: plotted.map(point => point.lon),
      // The area of a marker follows the value.
      marker: {
        size: plotted.map(point => point.value),
        sizemode: 'area',
        sizeref: (2 * largest) / 24 ** 2,
        sizemin: 3,
        color: color('principal'),
        opacity: 0.7,
      },
      text: plotted.map(point => point.label),
      customdata: plotted.map(point => format(point.value, kind)),
      hovertemplate: '%{text}<br>%{customdata}<extra></extra>',
    }], {
      height: view.height,
      margin: { l: 0, r: 0, t: 0, b: 0 },
      map: {
        style: dark ? 'carto-darkmatter' : 'carto-positron',
        center: { lat: view.lat, lon: view.lon },
        zoom: view.zoom,
      },
    }, { scrollZoom: true }).catch(() => {
      // The base map comes from the network.
      Plotly.purge(box);
      box.replaceChildren(unavailableMap());
    });
    return data;
  }

  // ---- tabs and rendering ----

  function registerTab(tab) {
    tabs.push(tab);
    tabs.sort((first, second) => first.order - second.order);
  }

  function buildMenu() {
    document.querySelector('.menu').replaceChildren(...tabs.map(tab => {
      const icon = svg('svg', { viewBox: '0 0 24 24', 'aria-hidden': 'true' });
      icon.innerHTML = tab.icon;
      return el('a', {
        href: hashFor(tab.id, state), 'aria-current': tab === current && 'page',
      }, icon, el('span', {}, tab.title));
    }));
  }

  function render() {
    plots.forEach(plot => Plotly.purge(plot));
    plots = [];
    const params = new URLSearchParams(location.hash.slice(1));
    state = normalize(Object.fromEntries(params));
    current = tabs.find(tab => tab.id === params.get('aba')) ?? tabs[0];
    const cards = document.querySelector('.cartoes');
    cards.replaceChildren();
    document.querySelector('.grade').replaceChildren();
    document.body.dataset.aba = current.id;
    document.title = `${current.title} · Vivalar`;
    byId('titulo').textContent = current.title;
    buildMenu();
    showControls(current);
    const tab = current;
    tab.render({
      state: { ...state },
      card: spec => cards.append(buildCard(tab, spec)),
      block: spec => buildBlock(tab, spec),
    });
    document.body.dataset.pronto = '1';
  }

  function showLoadDate() {
    const stamp = loadedAt();
    const day = `${stamp.slice(8, 10)}/${stamp.slice(5, 7)}/${stamp.slice(0, 4)}`;
    byId('carga').dataset.value = stamp;
    byId('carga').textContent = `Carga de ${day} ${stamp.slice(11, 16)} UTC`;
  }

  function start() {
    setTheme(initialTheme());
    decode();
    buildControls();
    showLoadDate();
    byId('tema').addEventListener('click', toggleTheme);
    byId('limpar').addEventListener('click', () => {
      location.hash = hashFor(current.id, {});
    });
    window.addEventListener('hashchange', render);
    render();
  }

  return {
    registerTab, start, rows, sum, group, series, distinct, ratio, months, format, color, el,
    table,
    chart: { line, bars, donut, map },
    get loadedAt() {
      return loadedAt();
    },
  };
})();
