import {compareEconomies, continentCodes, continentName, economies, economyHref, economyName, incomeName, localDetail} from './catalog.js?v=20261211-phase3-format';

export function mountWorldDirectory(root, onContinentChange) {
  /* 目錄唔再有自己嘅經濟體搜尋框：全頁共用頁頂搜尋，
     撳「去目錄」會經 economy-show-directory 事件將目錄篩到嗰個經濟體。 */
  const clearButton = root.querySelector('[data-directory-clear]');
  const incomeFilter = root.querySelector('#income-filter');
  const deepOnlyFilter = root.querySelector('#deep-only-filter');
  const directory = root.querySelector('[data-economy-list]');
  const directorySummary = root.querySelector('[data-directory-summary]');

  const requestedContinent = new URLSearchParams(location.search).get('continent');
  let activeContinent = continentCodes.includes(requestedContinent) ? requestedContinent : 'all';
  let directoryCode = null;

  function m49Link(subtitleEl) {
    const existing = subtitleEl.querySelector('a');
    if (existing) return existing;
    const link = document.createElement('a');
    link.href = 'https://unstats.un.org/unsd/methodology/m49/overview/';
    link.textContent = '聯合國 M49';
    return link;
  }

  function updateTitleForContinent() {
    const titleEl = root.querySelector('#page-title');
    const countriesTitleEl = root.querySelector('#countries-title');
    const subtitleEl = root.querySelector('.directory-header .panel-subtitle');
    /* 合併頁的大標題是 #landing-title，沒有舊全球頁的 #page-title；
       這裡不可因找不到標題元素而拋錯，否則目錄清單、搜尋監聽和
       其後掛載的族裔資料覆蓋都不會執行。 */
    if (activeContinent !== 'all') {
      if (titleEl) titleEl.textContent = continentName(activeContinent) + '經濟體';
      document.title = continentName(activeContinent) + '經濟體｜各地人口與經濟';
      if (countriesTitleEl) countriesTitleEl.textContent = continentName(activeContinent) + '經濟體目錄';
      if (subtitleEl) subtitleEl.replaceChildren(`${continentName(activeContinent)}經濟體 · 按經濟體名稱排序 · 按收入組別即時篩選；搵特定經濟體用頁頂搜尋。洲別依`, m49Link(subtitleEl), '。');
    } else {
      if (titleEl) {
        titleEl.textContent = '全球經濟體';
        document.title = '全球經濟體｜各地人口與經濟';
      }
      if (countriesTitleEl) countriesTitleEl.textContent = '全球 217 個經濟體目錄';
      if (subtitleEl) subtitleEl.replaceChildren('按經濟體名稱排序 · 按大洲或收入組別即時篩選；搵特定經濟體用頁頂搜尋。「深度專頁」共 42 個經濟體，包括歐盟 27 個成員國及東南亞 11 國，6 大地區專頁另計。洲別依', m49Link(subtitleEl), '（中美洲及加勒比歸入北美洲）。');
    }
  }

  function renderCountryList() {
    const income = incomeFilter.value;
    const deepOnly = Boolean(deepOnlyFilter?.checked);
    const filtered = economies.filter(country => {
      if (activeContinent !== 'all' && country.continent !== activeContinent) return false;
      if (income !== 'all' && country.income !== income) return false;
      if (deepOnly && !localDetail(country.code)) return false;
      return !directoryCode || country.code === directoryCode;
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
        badge.textContent = (official[1].includes('歐盟成員國') ? '歐盟成員國專頁' : official[1].includes('東南亞') ? '東南亞專頁' : '完整資料專頁') + ' ↗';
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
    if (clearButton) clearButton.hidden = !directoryCode;
    directorySummary.textContent = directoryCode
      ? `顯示 ${filtered.length} / ${economies.length} 個經濟體（由頁頂搜尋篩選）`
      : activeContinent !== 'all'
      ? `顯示 ${filtered.length} 個${continentName(activeContinent)}經濟體（共 ${economies.length} 個）${deepOnly ? ' · 含深度專頁' : ''}`
      : `顯示 ${filtered.length} / ${economies.length} 個經濟體${deepOnly ? ' · 含深度專頁' : ''}`;
  }

  function fillDirectoryFilters() {
    const incomes = [...new Set(economies.map(country => country.income).filter(Boolean))].sort();
    incomeFilter.replaceChildren();
    incomeFilter.add(new Option('全部收入組別', 'all'));
    for (const code of incomes) incomeFilter.add(new Option(incomeName(code), code));
  }

  fillDirectoryFilters();
  updateTitleForContinent();
  if (activeContinent !== 'all' && onContinentChange) onContinentChange(activeContinent);
  clearButton?.addEventListener('click', () => {
    directoryCode = null;
    renderCountryList();
  });
  window.addEventListener('economy-show-directory', event => {
    const code = event.detail?.code;
    if (!economies.some(country => country.code === code)) return;
    directoryCode = code;
    activeContinent = 'all';
    incomeFilter.value = 'all';
    if (deepOnlyFilter) deepOnlyFilter.checked = false;
    updateTitleForContinent();
    if (onContinentChange) onContinentChange('all');
    renderCountryList();
  });
  incomeFilter.addEventListener('change', renderCountryList);
  deepOnlyFilter?.addEventListener('change', renderCountryList);
  renderCountryList();
}
