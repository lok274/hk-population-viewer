import {readFile, writeFile} from 'node:fs/promises';
import {getAnalysisReadings, readingFingerprint} from '../dist/analysis/readings.js';

const [mode, region, theme] = process.argv.slice(2);
if (!['capture', 'check'].includes(mode) || !['hk', 'us', 'cn', 'jp', 'world'].includes(region)) {
  console.error('Usage: node scripts/analysis_review.mjs capture|check hk|us|cn|jp|world [theme]');
  process.exit(2);
}
const file = new URL(`../dist/analysis/${region}.json`, import.meta.url);
const content = JSON.parse(await readFile(file, 'utf8'));
let changed = false;
for (const [topic, entry] of Object.entries(content.themes)) {
  if (theme && topic !== theme) continue;
  const readings = await getAnalysisReadings(region, topic);
  const current = Object.fromEntries(readings.map(series => [series.id, readingFingerprint(series)]));
  if (mode === 'capture') {
    entry.basis = current;
    changed = true;
  } else if (JSON.stringify(current) !== JSON.stringify(entry.basis)) {
    changed = true;
    console.log(`- 分析待覆核：${region}／${entry.title}（依據觀測或修訂狀態已變；人工解讀不會自動改寫）`);
  }
}
if (mode === 'capture' && changed) await writeFile(file, JSON.stringify(content, null, 2) + '\n');
