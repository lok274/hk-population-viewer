import {compareEconomies, continentCodes, continentName, economies, economyHref, economyName, incomeName, localDetail} from './catalog.js?v=20261209-redesign';

function normalizedText(value) {
  return String(value || '').trim().toLocaleLowerCase();
}

const browseContinents = ['asia', 'europe', 'north-america', 'south-america', 'africa', 'oceania'];

export function mountWorldDirectory(root, onContinentChange) {
  const search = root.querySelector('#economy-search');
  const incomeFilter = root.querySelector('#income-filter');
  const deepOnlyFilter = root.querySelector('#deep-only-filter');
  const continentBar = root.querySelector('[data-continent-pills]');
  const directory = root.querySelector('[data-economy-list]');
  const directorySummary = root.querySelector('[data-directory-summary]');

  const requestedContinent = new URLSearchParams(location.search).get('continent');
  let activeContinent = continentCodes.includes(requestedContinent) ? requestedContinent : 'all';

  function updateTitleForContinent() {
    const titleEl = root.querySelector('#page-title');
    if (activeContinent !== 'all') {
      titleEl.textContent = continentName(activeContinent) + '經濟體';
      document.title = continentName(activeContinent) + '經濟體｜各地人口與經濟';
    } else {
      titleEl.textContent = '全球經濟體';
      document.title = '全球經濟體｜各地人口與經濟';
    }
  }

  function renderContinentPills() {
    if (!continentBar) return;
    const counts = new Map();
    for (const c of economies) counts.set(c.continent, (counts.get(c.continent) || 0) + 1);
    continentBar.replaceChildren();
    const items = [['all', `全部 (${economies.length})`], ...browseContinents.map(code => [code, `${continentName(code)} (${counts.get(code) || 0})`])];
    for (const [code, label] of items) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'pill-btn';
      btn.dataset.continentPill = code;
      btn.setAttribute('aria-pressed', String(code === activeContinent));
      btn.textContent = label;
      btn.addEventListener('click', () => {
        activeContinent = code;
        continentBar.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.continentPill === activeContinent)));
        const params = new URLSearchParams(location.search);
        if (activeContinent === 'all') params.delete('continent');
        else params.set('continent', activeContinent);
        const queryStr = params.toString();
        history.replaceState(null, '', location.pathname + (queryStr ? '?' + queryStr : '') + '#countries');
        updateTitleForContinent();
        if (onContinentChange) onContinentChange(activeContinent);
        renderCountryList();
      });
      continentBar.append(btn);
    }
  }

  function renderCountryList() {
    const query = normalizedText(search.value);
    const income = incomeFilter.value;
    const deepOnly = Boolean(deepOnlyFilter?.checked);
    const filtered = economies.filter(country => {
      if (activeContinent !== 'all' && country.continent !== activeContinent) return false;
      if (income !== 'all' && country.income !== income) return false;
      if (deepOnly && !localDetail(country.code)) return false;
      const name = economyName(country.code);
      const terms = normalizedText([name, country.name, country.code, country.iso2, country.regionName, country.incomeName, continentName(country.continent)].join(' '));
      return !query || terms.includes(query);
    }).sort(compareEconomies);

    directory.replaceChildren();
    for (const country of filtered) {
      const li = document.createElement('li');
      const card = document.createElement('div');
      card.className = 'world-economy-card';

      const link = document.createElement('a');
      link.className = 'world-economy-link';
      link.href = economyHref(country.code);
      const name = document.createElement('span');
      name.className = 'world-economy-name';
      name.textContent = economyName(country.code);
      const detail = document.createElement('small');
      detail.textContent = continentName(country.continent) + ' · ' + incomeName(country.income);
      link.append(name, detail);
      card.append(link);

      const official = localDetail(country.code);
      if (official) {
        const badge = document.createElement('a');
        badge.className = 'world-deep-badge';
        badge.href = official[0];
        badge.title = '前往' + official[1];
        badge.textContent = '深度專頁 ↗';
        card.append(badge);
      }

      li.append(card);
      directory.append(li);
    }
    if (!filtered.length) {
      const empty = document.createElement('li');
      empty.className = 'world-economy-empty';
      empty.textContent = activeContinent === 'antarctica' ? '南極洲目前沒有世界銀行經濟體資料。' : '找不到符合條件的經濟體，請嘗試放寬篩選條件。';
      directory.append(empty);
    }
    directorySummary.textContent = `顯示 ${filtered.length} / ${economies.length} 個經濟體${activeContinent !== 'all' ? ' · ' + continentName(activeContinent) : ''}${deepOnly ? ' · 含深度專頁' : ''}`;
  }

  function fillDirectoryFilters() {
    const incomes = [...new Set(economies.map(country => country.income).filter(Boolean))].sort();
    incomeFilter.replaceChildren();
    incomeFilter.add(new Option('全部收入組別', 'all'));
    for (const code of incomes) incomeFilter.add(new Option(incomeName(code), code));
  }

  fillDirectoryFilters();
  renderContinentPills();
  updateTitleForContinent();
  if (activeContinent !== 'all' && onContinentChange) onContinentChange(activeContinent);
  search.addEventListener('input', renderCountryList);
  incomeFilter.addEventListener('change', renderCountryList);
  deepOnlyFilter?.addEventListener('change', renderCountryList);
  renderCountryList();
}
