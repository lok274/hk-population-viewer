import {economyName} from './catalog.js?v=20261210-world-five';

const number = new Intl.NumberFormat('zh-Hant-HK');

function partnerList(heading, rows) {
  const section = document.createElement('section');
  const title = document.createElement('h3');
  title.textContent = heading;
  section.append(title);
  if (!rows?.length) {
    const empty = document.createElement('p');
    empty.textContent = '此經濟體暫無可比較的來源與目的地分項。';
    section.append(empty);
    return section;
  }
  const list = document.createElement('ol');
  list.className = 'world-migration-list';
  const maximum = rows[0][1];
  for (const [code, value] of rows) {
    const item = document.createElement('li');
    const link = document.createElement('a');
    link.href = `world-economy-${code.toLowerCase()}.html#migration-partners`;
    link.textContent = economyName(code);
    const amount = document.createElement('span');
    amount.textContent = `${number.format(value)} 人`;
    const bar = document.createElement('span');
    bar.className = 'world-migration-bar';
    bar.style.setProperty('--partner-share', `${Math.max(2, value / maximum * 100)}%`);
    bar.setAttribute('aria-hidden', 'true');
    item.append(link, amount, bar);
    list.append(item);
  }
  section.append(list);
  return section;
}

export const migrationChapter = {
  id: 'migration-partners',
  label: '移民來源與目的地',
  render(code) {
    const panel = document.createElement('div');
    panel.textContent = '正在載入聯合國移民存量…';
    import('../world-economy-data/development-migrant-partners.js?v=20261210-world-five')
      .then(({worldEconomyTopics: snapshot}) => {
        if (!snapshot?.incoming || !snapshot?.outgoing || !snapshot?.source) throw new Error('Invalid UN DESA migrant snapshot');
        const intro = document.createElement('p');
        intro.textContent = snapshot.description;
        const columns = document.createElement('div');
        columns.className = 'world-migration-columns';
        columns.append(
          partnerList('在本地居住的移民：原居地', snapshot.incoming[code]),
          partnerList('從本地遷出的移民：現居地', snapshot.outgoing[code]),
        );
        const source = document.createElement('p');
        const link = document.createElement('a');
        link.href = snapshot.source;
        link.target = '_blank';
        link.rel = 'noopener noreferrer';
        link.textContent = '聯合國人口司原始資料';
        source.append(`${snapshot.databaseUpdatedAt} 年中估計 · 單位：人 · 核對日期 ${snapshot.checkedAt} · `, link);
        panel.replaceChildren(intro, columns, source);
      })
      .catch(error => {
        panel.textContent = '移民分項暫時未能載入。';
        console.error(error);
      });
    return panel;
  },
};
