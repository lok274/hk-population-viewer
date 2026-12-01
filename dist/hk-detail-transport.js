window.HK_DEVELOPMENT = window.HK_DEVELOPMENT || {};
window.HK_DEVELOPMENT.transport = {
  title: '主要公共交通平均每日乘客人次',
  unit: '千人次／日',
  note: '2021–2025 年，按曆日計算。港鐵線路包括高速鐵路；機場快綫、輕鐵和電車分開列出，專營巴士為各營辦商小計。這些項目未涵蓋小巴、渡輪及的士，不是全部公共交通。轉乘會計算多次；數字按運輸署表格四捨五入。',
  source: 'https://www.td.gov.hk/filemanager/en/content_5446/2609_e.pdf#page=11',
  period: '2025', fiscal: false, checkedAt: '2026-12-01', manual: true,
  series: [
    ['港鐵線路', [3897, 3658, 4598, 4718, 4746]],
    ['機場快綫', [6, 8, 30, 36, 36]],
    ['輕鐵', [388, 361, 411, 422, 423]],
    ['電車', [131, 117, 134, 138, 138]],
    ['專營巴士', [3471, 3105, 3667, 3775, 3751]]
  ].map(([label, values]) => ({label, observations: values.map((value, index) => ({year: String(2021 + index), value, status: '表列數字'}))}))
};
