(() => {
  'use strict';
  const data = window.US_EDUCATION_TECH;
  const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
  const number = value => Number.isFinite(value) ? new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 2}).format(value) : '缺數';
  const link = (url, label) => `<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(label)} ↗</a>`;
  const bars = (rows, unit) => {
    const max = Math.max(0, ...rows.map(r => Number.isFinite(r.value) ? r.value : 0));
    return `<ul class="industry-bars">${rows.map(r => `<li><span>${esc(r.label)}</span><span class="industry-bar-track" aria-hidden="true"><span style="--start:0%;--width:${max && Number.isFinite(r.value) ? r.value/max*100 : 0}%"></span></span><strong class="industry-bar-value">${esc(number(r.value))}${Number.isFinite(r.value) ? ` ${esc(unit)}` : ''}</strong></li>`).join('')}</ul>`;
  };
  const table = (title, columns, rows) => `<div class="education-table" role="region" tabindex="0" aria-label="${esc(title)}"><table><caption>${esc(title)}</caption><thead><tr>${columns.map(c=>`<th scope="col">${esc(c)}</th>`).join('')}</tr></thead><tbody>${rows.map(r=>`<tr>${r.map((c,i)=>i ? `<td>${c}</td>` : `<th scope="row">${c}</th>`).join('')}</tr>`).join('')}</tbody></table></div>`;
  const cases = [
    ['人工智能', '國家人工智能研究所', 'NSF 支持跨機構人工智能研究，包括材料與天文應用。', 'https://www.nsf.gov/funding/opportunities/national-artificial-intelligence-research-institutes'],
    ['機械人', '智能機械研究', 'NSF 介紹機械人在製造、醫療及其他領域的研究和應用。', 'https://www.nsf.gov/science-matters/robotics-engineering-future-intelligent-machines'],
    ['醫療', '醫療人機協作', 'NSF M3X 支持可穿戴康復技術及手術機械人的研究。', 'https://www.nsf.gov/science-matters/nsf-m3x-integrating-human-expertise-ai-transform-health-care'],
    ['金融科技', 'Project Hamilton 數碼貨幣研究', '波士頓聯儲與 MIT 關於假設中的央行數碼貨幣技術的研究於 2022 年完成。', 'https://www.bostonfed.org/news-and-events/news/2022/12/project-hamilton-boston-fed-mit-complete-central-bank-digital-currency-cbdc-project.aspx'],
    ['芯片', '微電子量度技術', 'NIST 的 CHIPS 研發量度計劃研究下一代微電子測量問題。', 'https://www.nist.gov/publications/advancing-measurement-science-microelectronics-chips-rd-metrology-program'],
    ['綠色能源', '鈣鈦礦太陽能電池', '美國能源部支持提高鈣鈦礦太陽能電池的效率和耐用性。', 'https://www.energy.gov/cmei/systems/perovskite-solar-cells'],
    ['智慧交通', '車聯網部署', '美國運輸部支持車輛與道路基建之間通訊的試點與部署。', 'https://www.its.dot.gov/research-areas/V2X-Deployment/deployment/'],
    ['通訊', '6G 通訊研究路線圖', 'NIST 通訊技術實驗室提出未來 6G 研究方向。', 'https://www.nist.gov/publications/communications-technology-laboratorys-6g-communications-roadmap'],
    ['網絡安全', '國家漏洞資料庫', 'NIST 維護軟硬件漏洞資料庫，供漏洞風險管理參考。', 'https://www.nist.gov/itl/nvd'],
    ['太空', '衛星機載人工智能', 'NASA 測試在地球觀測衛星上分析影像，協助選擇觀測目標。', 'https://www.nasa.gov/science-research/earth-science/how-nasa-is-testing-ai-to-make-earth-observing-satellites-smarter/'],
    ['量子科技', '金剛石量子磁場感測', 'NIST 研究利用金剛石中的氮空位中心測量磁場。', 'https://www.nist.gov/noac/technology/magnetic-and-electric-fields/nv-center-magnetometry']
  ];
  document.getElementById('technology-cases').innerHTML = cases.map(c => `<article class="education-case"><h3>${esc(c[0])}：${esc(c[1])}</h3><p>${esc(c[2])}</p>${link(c[3], '官方介紹')}</article>`).join('');
  document.getElementById('snapshot-date').textContent = data?.checkedAt ? `固定快照 · 數據核對日期：${data.checkedAt}` : '數據快照暫時未能載入。';
  function renderSection(id, render) {
    try { render(); }
    catch (error) {
      document.getElementById(id).textContent = '此組數據暫時未能載入，請稍後再試。';
      console.error(`US education and technology section ${id} unavailable:`, error);
    }
  }
  renderSection('school-data', () => {
    if (!data?.schools?.length) throw new Error('School snapshot missing');
    const school = data.schools.at(-1);
    document.getElementById('school-data').innerHTML = `<section class="industry-panel education-chart"><h3>公立中小學</h3><p>${esc(school.period)} 學年；涵蓋 50 州及華盛頓特區。教師人數採全職當量；缺數不以其他年份代替。</p>${bars([{label:'學校',value:school.schools},{label:'學區',value:school.districts}], '所／個')}<p>學生 ${number(school.students)} 人；教師 ${number(school.teachers)}；師生比 ${number(school.ratio)}。</p><details><summary>查看學年數據及來源</summary>${table('公立中小學', ['學年','學校','學生','教師（全職當量）','每名教師學生','來源'], data.schools.map(r=>[esc(r.period),esc(number(r.schools)),esc(number(r.students)),esc(number(r.teachers)),esc(number(r.ratio)),link(r.sourceUrl,'NCES')]))}</details></section>`;
  });
  renderSection('education-finance', () => {
    if (!data?.finance?.length) throw new Error('School finance snapshot missing');
    document.getElementById('education-finance').innerHTML = `<section class="industry-panel education-chart"><h3>公立中小學總開支</h3><p>美國 50 州及華盛頓特區公立中小學系統財年開支，包含經常及資本開支；不代表全部政府教育開支。數字未扣通脹。</p>${bars(data.finance.map(r=>({label:`${r.year} 財年`,value:r.expenditure/1e6})), '十億美元')}<details><summary>查看支出數據及來源</summary>${table('公立中小學財年開支', ['財年','總開支（千美元）','經常開支（千美元）','資本開支（千美元）','來源'], data.finance.map(r=>[esc(r.year),esc(number(r.expenditure)),esc(number(r.current)),esc(number(r.capital)),link(r.sourceUrl,'Census')]))}</details></section>`;
  });
  renderSection('attainment', () => {
    if (!data?.attainment?.length) throw new Error('Attainment snapshot missing');
    const last = data.attainment.at(-1); const labels=['未完成高中','高中畢業或同等學歷','曾讀大專或副學士','學士或以上'];
    document.getElementById('attainment').innerHTML = `<section class="industry-panel education-chart"><h3>成年人已完成學歷</h3><p>${esc(last.period)} 年 ACS 五年期估計；25 歲或以上人口。四組按 Census B15003 分類合計；不是 ${last.year} 年單年數字。</p>${bars(last.categories.map((v,i)=>({label:labels[i],value:v})), '人')}<details><summary>查看完整數據及來源</summary>${table('成年人已完成學歷', ['類別','估計人數','所佔百分比'], last.categories.map((v,i)=>[esc(labels[i]),esc(number(v)),esc(number(v/last.total*100))+'%']))}<p>${link(last.sourceUrl,'Census ACS B15003 官方原始表')}</p></details></section>`;
  });
  renderSection('research-data', () => {
    if (!data?.research?.observations?.length) throw new Error('Research snapshot missing');
    document.getElementById('research-data').innerHTML = `<section class="industry-panel education-chart"><h3>全國研發開支</h3><p>名義十億美元；最新年份可能是估計。使用同一份最新 NCSES 發布中的歷年數字。</p>${bars(data.research.observations.map(r=>({label:r.year,value:r.value})), '十億美元')}<details><summary>查看研發數據及來源</summary>${table('研發開支', ['年度','開支（十億美元）','佔 GDP 百分比','狀態'], data.research.observations.map(r=>[esc(r.year),esc(number(r.value)),esc(number(r.ratio))+'%',esc(r.status)]))}<p>${link(data.research.sourceUrl,'NSF NCSES 官方發布')} · ${link(data.research.downloadUrl,'官方工作簿')}</p></details></section>`;
  });
})();
