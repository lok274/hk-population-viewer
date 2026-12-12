import {compareEconomies, continentCodes, continentName, economies, economyName, incomeName} from './catalog.js?v=20261211-phase3-format';

export function mountWorldDirectory(root, onContinentChange) {
  /* 目錄唔再有自己嘅經濟體搜尋框：全頁共用頁頂搜尋，
     撳「去目錄」會經 economy-show-directory 事件將目錄篩到嗰個經濟體。 */
  const clearButton = root.querySelector('[data-directory-clear]');
  const incomeFilter = root.querySelector('#income-filter');
  const directory = root.querySelector('[data-economy-list]');
  const directorySummary = root.querySelector('[data-directory-summary]');

  const requestedContinent = new URLSearchParams(location.search).get('continent');
  let activeContinent = continentCodes.includes(requestedContinent) ? requestedContinent : 'all';
  let directoryCode = null;

  function updateTitleForContinent() {
    const global = activeContinent === 'all';
    const heading = global ? '全球 ' + economies.length + ' 個經濟體目錄' : continentName(activeContinent) + '經濟體目錄';
    root.querySelector('#countries-title').textContent = heading;
    root.querySelector('.directory-header .panel-subtitle').textContent = global ? '按洲及收入組別瀏覽' : '按名稱排序';
    document.title = (root.querySelector('#countries').hidden ? '全球' : heading) + '｜各地人口與經濟';
  }

  window.addEventListener('world-tab-change', updateTitleForContinent);

  function renderCountryList() {
    const income = incomeFilter.value;
    const filtered = economies.filter(country => {
      if (activeContinent !== 'all' && country.continent !== activeContinent) return false;
      if (income !== 'all' && country.income !== income) return false;
      return !directoryCode || country.code === directoryCode;
    }).sort(compareEconomies);

    directory.replaceChildren();
    for (const country of filtered) {
      const li = document.createElement('li');
      const card = document.createElement('div');
      card.className = 'world-economy-card';

      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'world-economy-link';
      button.dataset.previewEconomy = country.code;
      button.setAttribute('aria-label', '選取' + economyName(country.code) + '，查看同年數據');
      const name = document.createElement('span');
      name.className = 'world-economy-name';
      name.textContent = economyName(country.code);
      const detail = document.createElement('small');
      detail.textContent = continentName(country.continent) + ' · ' + incomeName(country.income);
      button.append(name, detail);
      card.append(button);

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
      ? `顯示 ${filtered.length} / ${economies.length} 個經濟體`
      : activeContinent !== 'all'
      ? `顯示 ${filtered.length} 個${continentName(activeContinent)}經濟體（共 ${economies.length} 個）`
      : `顯示 ${filtered.length} / ${economies.length} 個經濟體`;
  }

  function fillDirectoryFilters() {
    const incomes = [...new Set(economies.map(country => country.income).filter(Boolean))].sort();
    incomeFilter.replaceChildren();
    incomeFilter.add(new Option('全部收入組別', 'all'));
    for (const code of incomes) incomeFilter.add(new Option(incomeName(code), code));
  }

  fillDirectoryFilters();
  directory.addEventListener('click', event => {
    const button = event.target.closest('[data-preview-economy]');
    if (button) window.dispatchEvent(new CustomEvent('world-preview-economy', {detail: {code: button.dataset.previewEconomy}}));
  });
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
    updateTitleForContinent();
    renderCountryList();
  });
  incomeFilter.addEventListener('change', renderCountryList);
  renderCountryList();
}
