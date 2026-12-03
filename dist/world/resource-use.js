import {resourceUseCases} from './resource-use-cases.js?v=20261203-development-profile';

function energySection(id, label, description, group) {
  return {
    id, label, description, groupMissing: true,
    bundles: [['resource-energy-use', 'UNSD', series => series.resourceGroup === group]]
  };
}

function createCase(code) {
  const example = resourceUseCases[code];
  if (!example) return null;
  const article = document.createElement('article');
  article.className = 'state-card';
  const heading = document.createElement('h3');
  heading.textContent = example.title;
  const steps = document.createElement('ul');
  for (const {label, text, source} of example.steps) {
    const step = document.createElement('li');
    const title = document.createElement('strong');
    title.textContent = label;
    const link = document.createElement('a');
    link.href = source.url;
    link.textContent = source.label + ' ↗';
    step.append(title, '。' + text + ' ', link);
    steps.append(step);
  }
  article.append(heading, steps);
  return article;
}

export const resourceUseChapter = {
  id: 'resources-use',
  label: '資源點樣用',
  description: '儲量說明有多少資源。下列數據追蹤一年內的生產、貿易、加工和本地使用。各項按自己的統計範圍和年份顯示。',
  createCase,
  sections: [
    energySection(
      'resources-use-oil', '原油從哪裏來、如何加工',
      '這組數字只涵蓋常規原油。煉油投入可來自本地生產、進口或庫存，與同年進口量可以不同。',
      'oil-use'
    ),
    energySection(
      'resources-use-gas', '天然氣用於發電、工業和住戶',
      '發電及供熱投入是用來產生電力或熱能的天然氣。工業及住戶是直接使用的用量。',
      'gas-use'
    ),
    energySection(
      'resources-use-electricity', '工業、交通、住戶及商業用電',
      '這組數字是各類用戶的最終用電量。部分經濟體或年份只公布若干用途，數字按各項實際期間顯示。',
      'electricity-use'
    ),
    {
      id: 'resources-use-water', label: '農業、生活及工業取水',
      description: '各項是該用途佔淡水取用總量的比例。生活取水亦涵蓋市政及部分商業用途。原表比例或有缺項和統計差異。',
      groupMissing: true,
      bundles: [['resources', 'WDI', series => series.resourceGroup === 'water-use']]
    }
  ]
};
