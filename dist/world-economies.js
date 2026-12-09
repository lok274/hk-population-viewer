import {compareEconomies, continentName, dataCheckedAt, economies, economyHref, economyName, localDetail} from './world/catalog.js?v=20261209-redesign';
import {mountWorldDirectory} from './world/directory.js?v=20261209-redesign';
import {mountWorldIndicators} from './world/indicators.js?v=20261209-redesign';

const main = document.querySelector('#main');
const snapshotDate = main.querySelector('#snapshot-date');
snapshotDate.textContent = dataCheckedAt
  ? `快照核對：${dataCheckedAt} · ${economies.length} 個經濟體 · 各指標期間各自不同`
  : '各指標按 WDI 實際發布期間顯示';

/* Hero Quick-Find Economy Autocomplete */
const quickInput = main.querySelector('#hub-quick-economy');
const quickList = main.querySelector('#hub-quick-results');
if (quickInput && quickList) {
  const sortedEconomies = [...economies].sort(compareEconomies);
  let activeIdx = -1;

  function renderQuickSuggestions() {
    const q = quickInput.value.trim().toLocaleLowerCase();
    activeIdx = -1;
    if (!q) {
      quickList.hidden = true;
      quickList.replaceChildren();
      return;
    }
    const matches = sortedEconomies
      .map(c => {
        const zh = economyName(c.code);
        const hay = `${zh} ${c.name} ${c.code} ${c.iso2} ${continentName(c.continent)}`.toLocaleLowerCase();
        if (!hay.includes(q)) return null;
        const score = zh.toLocaleLowerCase().startsWith(q) || c.code.toLocaleLowerCase() === q ? 10 : 1;
        return {c, zh, score};
      })
      .filter(Boolean)
      .sort((a, b) => b.score - a.score)
      .slice(0, 8);

    quickList.replaceChildren();
    if (!matches.length) {
      const li = document.createElement('li');
      li.className = 'quick-jump-empty';
      li.textContent = '找不到相符經濟體';
      quickList.append(li);
      quickList.hidden = false;
      return;
    }
    for (const {c, zh} of matches) {
      const li = document.createElement('li');
      const a = document.createElement('a');
      a.href = economyHref(c.code);
      const title = document.createElement('strong');
      title.textContent = zh;
      const meta = document.createElement('span');
      const detail = localDetail(c.code);
      meta.textContent = `${continentName(c.continent)}${detail ? ' · 含深度專頁' : ''}`;
      a.append(title, meta);
      li.append(a);
      quickList.append(li);
    }
    quickList.hidden = false;
  }

  quickInput.addEventListener('input', renderQuickSuggestions);
  quickInput.addEventListener('focus', () => { if (quickInput.value.trim()) renderQuickSuggestions(); });
  quickInput.addEventListener('keydown', event => {
    const links = [...quickList.querySelectorAll('a')];
    if (!links.length) return;
    if (event.key === 'ArrowDown') {
      event.preventDefault();
      activeIdx = (activeIdx + 1) % links.length;
      links.forEach((a, i) => a.classList.toggle('is-active', i === activeIdx));
    } else if (event.key === 'ArrowUp') {
      event.preventDefault();
      activeIdx = (activeIdx - 1 + links.length) % links.length;
      links.forEach((a, i) => a.classList.toggle('is-active', i === activeIdx));
    } else if (event.key === 'Enter') {
      const target = quickList.querySelector('a.is-active') || links[0];
      if (target) {
        event.preventDefault();
        location.href = target.href;
      }
    } else if (event.key === 'Escape') {
      quickList.hidden = true;
    }
  });
  document.addEventListener('click', event => {
    if (!event.target.closest('.world-quick-jump')) quickList.hidden = true;
  });
}

/* Workspace Tabs Controller synced with URL hash */
const tabButtons = [...main.querySelectorAll('[data-world-tab]')];
const panels = {
  comparison: main.querySelector('#comparison'),
  countries: main.querySelector('#countries'),
  aggregates: main.querySelector('#aggregates')
};

function resolveTabFromUrl() {
  const hash = location.hash;
  if (hash === '#countries' || hash === '#continents') return 'countries';
  if (hash === '#aggregates') return 'aggregates';
  if (hash === '#comparison') return 'comparison';
  const params = new URLSearchParams(location.search);
  if (params.has('indicator')) return 'comparison';
  if (params.has('continent')) return 'countries';
  return 'comparison';
}

function activateTab(tabId, updateHash = false) {
  const valid = Object.hasOwn(panels, tabId) ? tabId : 'comparison';
  for (const btn of tabButtons) {
    btn.setAttribute('aria-selected', String(btn.dataset.worldTab === valid));
  }
  for (const [id, panel] of Object.entries(panels)) {
    panel.hidden = id !== valid;
  }
  if (updateHash && location.hash !== '#' + valid) {
    history.replaceState(null, '', location.pathname + location.search + '#' + valid);
  }
  window.dispatchEvent(new CustomEvent('world-tab-change', {detail: {tab: valid}}));
}

for (const btn of tabButtons) {
  btn.addEventListener('click', () => activateTab(btn.dataset.worldTab, true));
}
window.addEventListener('hashchange', () => activateTab(resolveTabFromUrl(), false));
activateTab(resolveTabFromUrl(), false);

const selectComparisonContinent = mountWorldIndicators(main);
mountWorldDirectory(main, selectComparisonContinent);
