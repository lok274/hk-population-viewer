import {compareEconomies, continentCodes, continentName, economies, economyHref, economyName, incomeName} from './catalog.js?v=20261203-development-depth';

function normalizedText(value) {
  return String(value || '').trim().toLocaleLowerCase();
}

export function mountWorldDirectory(root, onContinentChange) {
  const search = root.querySelector('#economy-search');
  const incomeFilter = root.querySelector('#income-filter');
  const directory = root.querySelector('[data-economy-list]');
  const directorySummary = root.querySelector('[data-directory-summary]');
  const requestedContinent = new URLSearchParams(location.search).get('continent');
  const continent = continentCodes.includes(requestedContinent) ? requestedContinent : 'all';
  if (continent !== 'all') {
    root.querySelector('#page-title').textContent = continentName(continent) + '經濟體';
    document.title = continentName(continent) + '經濟體｜各地人口與經濟';
  }

  function renderCountryList() {
    const query = normalizedText(search.value);
    const income = incomeFilter.value;
    const filtered = economies.filter(country => {
      if (continent !== 'all' && country.continent !== continent) return false;
      if (income !== 'all' && country.income !== income) return false;
      const name = economyName(country.code);
      const terms = normalizedText([name, country.name, country.code, country.iso2, country.regionName, country.incomeName].join(' '));
      return !query || terms.includes(query);
    }).sort(compareEconomies);
    directory.replaceChildren();
    for (const country of filtered) {
      const li = document.createElement('li');
      const link = document.createElement('a');
      link.className = 'world-economy-link';
      link.href = economyHref(country.code);
      const name = document.createElement('span');
      name.textContent = economyName(country.code);
      const detail = document.createElement('small');
      detail.textContent = continentName(country.continent) + ' · ' + incomeName(country.income);
      link.append(name, detail);
      li.append(link);
      directory.append(li);
    }
    if (!filtered.length) {
      const empty = document.createElement('li');
      empty.textContent = continent === 'antarctica' ? '南極洲目前沒有世界銀行經濟體資料。' : '找不到符合條件的經濟體。';
      directory.append(empty);
    }
    directorySummary.textContent = '顯示 ' + filtered.length + ' / ' + economies.length + ' 個經濟體';
  }

  function fillDirectoryFilters() {
    const incomes = [...new Set(economies.map(country => country.income).filter(Boolean))].sort();
    incomeFilter.replaceChildren();
    incomeFilter.add(new Option('全部收入組別', 'all'));
    for (const code of incomes) incomeFilter.add(new Option(incomeName(code), code));
  }

  fillDirectoryFilters();
  if (continent !== 'all') onContinentChange(continent);
  search.addEventListener('input', renderCountryList);
  incomeFilter.addEventListener('change', renderCountryList);
  renderCountryList();
}
