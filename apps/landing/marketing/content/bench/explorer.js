(() => {
  const root = document.getElementById('explorer');
  const get = key => document.getElementById('find-' + key);
  const input = get('model'), group = get('group'), task = get('task'), order = get('order');
  const result = get('result'), original = get('original'), count = get('count');
  const ja = document.documentElement.lang === 'ja';
  const download = get('download');
  const data = document.getElementById('managerbench-data').textContent;
  download.href = URL.createObjectURL(new Blob([data], {type:'application/json'}));
  download.hidden = false;
  const normalize = value => value.normalize('NFKC').toLowerCase().trim();
  const names = new Intl.Collator(document.documentElement.lang, {numeric:true, sensitivity:'base'});
  const charts = Array.from(document.querySelectorAll('figure[data-bench]'), figure => {
    const category = figure.closest('section').querySelector('h2').textContent;
    const title = figure.querySelector('h3').textContent + ' · ' + figure.previousElementSibling.textContent;
    const rows = Array.from(figure.querySelectorAll('.mbrow'), node =>
      ({node, name:node.querySelector('em').firstChild.textContent}));
    return {figure, category, title, rows, terms:normalize(category + ' ' + title + ' ' + figure.id)};
  });
  const modelNames = new Set(charts.flatMap(c => c.rows.map(row => normalize(row.name).split(/\s+/)[0])));
  for (const label of new Set(charts.map(c => c.category))) group.add(new Option(label,label));

  function render() {
    const previous = task.value;
    const tokens = normalize(input.value).split(/\s+/).filter(Boolean);
    const matches = [];
    for (const chart of charts) {
      if (group.value && chart.category !== group.value) continue;
      const modelTerms = tokens.filter(word => modelNames.has(word) || !chart.terms.includes(word));
      const rows = chart.rows.filter(row => modelTerms.every(word => normalize(row.name).includes(word)));
      if (rows.length) matches.push({chart,rows});
    }
    const active = new Set(matches.map(m => m.chart.figure.id));
    document.querySelectorAll('#task-leaders tr[data-task]').forEach(row => {
      row.hidden = !active.has(row.dataset.task);
    });
    task.replaceChildren(...matches.map(({chart}) => new Option(chart.title,chart.figure.id)));
    if (matches.some(m => m.chart.figure.id === previous)) task.value = previous;
    task.disabled = order.disabled = original.hidden = !matches.length;
    result.replaceChildren();
    const standing = get('standing');
    standing.replaceChildren();
    get('label').textContent = '';
    if (!matches.length) {
      original.removeAttribute('href');
      count.textContent = ja ? '該当する結果はありません。条件を変更してください。' : 'No results. Try another model or category.';
      return;
    }
    const {chart,rows} = matches[task.selectedIndex];
    get('label').textContent = chart.figure.previousElementSibling.textContent;
    const comparison = document.querySelector('#task-leaders tr[data-task="' + chart.figure.id + '"] .comparison');
    standing.replaceChildren(...Array.from(comparison.children, node => node.cloneNode(true)));
    if (order.value === 'name') rows.sort((a,b) => names.compare(a.name,b.name));
    const copy = chart.figure.cloneNode(true);
    copy.removeAttribute('id');
    copy.removeAttribute('data-bench');
    copy.querySelectorAll('.mbrow').forEach(node => node.remove());
    copy.querySelector('figcaption').before(...rows.map(row => row.node.cloneNode(true)));
    result.append(copy);
    original.href = '#' + chart.figure.id;
    count.textContent = ja
      ? matches.length + '課題が一致　この課題の' + chart.rows.length + '件中' + rows.length + '件を表示'
      : matches.length + (matches.length === 1 ? ' task' : ' tasks') + ' · Showing ' + rows.length + ' of ' + chart.rows.length + ' results in this task';
  }
  input.addEventListener('input', render);
  for (const el of [group,task,order]) el.addEventListener('change', render);
  get('reset').addEventListener('click', () => {
    input.value = group.value = task.value = '';
    order.value = 'rank';
    render();
    input.focus();
  });
  render();
  root.hidden = false;
})();
