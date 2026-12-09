import {compareEconomies, continentCodes, continentName, economies, economyHref, economyName, incomeName} from './catalog.js?v=20261203-development-depth';
import {fillContinentSelect} from '../world-economy-ui.js?v=20261209-visual';

function normalizedText(value) {
  return String(value || '').trim().toLocaleLowerCase();
}

export function mountWorldDirectory(root, onContinentChange) {
  const search = root.querySelector('#economy-search');
  const continentFilter = root.querySelector('#continent-filter');
  const incomeFilter = root.querySelector('#income-filter');
  const directory = root.querySelector('[data-economy-list]');
  const directorySummary = root.querySelector('[data-directory-summary]');

  function renderCountryList() {
    const query = normalizedText(search.value);
    const continent = continentFilter.value;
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
    directorySummary.textContent = '顯示 ' + filtered.length + ' / ' + economies.length + ' 個經濟體';
  }

  function fillDirectoryFilters() {
    fillContinentSelect(continentFilter);
    const incomes = [...new Set(economies.map(country => country.income).filter(Boolean))].sort();
    incomeFilter.replaceChildren();
    incomeFilter.add(new Option('全部收入組別', 'all'));
    for (const code of incomes) incomeFilter.add(new Option(incomeName(code), code));
  }

  function fillContinentButtons() {
    const buttons = root.querySelector('[data-continent-links]');
    const all = [['all', '全部經濟體'], ...continentCodes.map(code => [code, continentName(code)])];
    for (const [code, label] of all) {
      const count = code === 'all' ? economies.length : economies.filter(country => country.continent === code).length;
      const button = document.createElement('button');
      button.type = 'button';
      button.dataset.continent = code;
      button.setAttribute('aria-pressed', code === 'all' ? 'true' : 'false');
      button.textContent = label + ' · ' + count;
      buttons.append(button);
    }
    buttons.addEventListener('click', event => {
      const code = event.target.closest('button[data-continent]')?.dataset.continent;
      if (!code) return;
      continentFilter.value = code;
      for (const button of buttons.querySelectorAll('button')) {
        button.setAttribute('aria-pressed', String(button.dataset.continent === code));
      }
      renderCountryList();
      onContinentChange(code);
      const behavior = matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth';
      root.querySelector('#countries').scrollIntoView({behavior, block: 'start'});
    });
  }

  function populateMap() {
    const viewport = root.querySelector('[data-world-map]');
    const status = root.querySelector('[data-map-status]');
    const tooltip = document.createElement('span');
    tooltip.className = 'world-map-tooltip';
    tooltip.setAttribute('aria-hidden', 'true');
    tooltip.hidden = true;

    function showMapName(link, x, y) {
      const bounds = viewport.getBoundingClientRect();
      tooltip.textContent = link.dataset.mapName;
      tooltip.hidden = false;
      tooltip.style.left = `${Math.max(8, Math.min(x - bounds.left + 12, bounds.width - tooltip.offsetWidth - 8))}px`;
      tooltip.style.top = `${Math.max(8, y - bounds.top - tooltip.offsetHeight - 10)}px`;
    }

    viewport.addEventListener('pointermove', event => {
      if (event.pointerType === 'touch') return;
      const link = event.target.closest('.world-country');
      if (link) showMapName(link, event.clientX, event.clientY);
      else tooltip.hidden = true;
    });
    viewport.addEventListener('pointerleave', () => { tooltip.hidden = true; });
    viewport.addEventListener('focusin', event => {
      const link = event.target.closest('.world-country');
      if (!link) return;
      const bounds = link.getBoundingClientRect();
      showMapName(link, bounds.left + bounds.width / 2, bounds.top + bounds.height / 2);
    });
    viewport.addEventListener('focusout', () => { tooltip.hidden = true; });
    fetch('./world-map.svg?v=20261127')
      .then(response => {
        if (!response.ok) throw new Error('Map unavailable');
        return response.text();
      })
      .then(source => {
        const parsed = new DOMParser().parseFromString(source, 'image/svg+xml');
        const svg = document.importNode(parsed.documentElement, true);
        if (svg.localName !== 'svg') throw new Error('Invalid Natural Earth map');
        const paths = [...svg.querySelectorAll('[data-map-code]')];
        const mapCodes = {XKX: 'KOS', PSE: 'PSX', SSD: 'SDS'};
        for (const country of economies) {
          const mapCode = mapCodes[country.code] || country.code;
          const shape = paths.find(path => path.dataset.mapCode === mapCode);
          if (!shape) continue;
          const link = document.createElementNS('http://www.w3.org/2000/svg', 'a');
          link.setAttribute('href', economyHref(country.code));
          link.setAttribute('aria-label', '查看' + economyName(country.code) + '經濟體數據');
          link.dataset.mapName = economyName(country.code);
          link.classList.add('world-country');
          link.dataset.continent = country.continent;
          shape.removeAttribute('aria-hidden');
          shape.before(link);
          link.append(shape);
        }
        viewport.replaceChildren(svg, tooltip);
        viewport.hidden = false;
        status.hidden = true;
      })
      .catch(() => {
        status.textContent = '地圖暫時未能載入，請使用搜尋和七大洲目錄。';
      });
  }

  fillDirectoryFilters();
  fillContinentButtons();
  search.addEventListener('input', renderCountryList);
  continentFilter.addEventListener('change', renderCountryList);
  incomeFilter.addEventListener('change', renderCountryList);
  renderCountryList();
  populateMap();
}
