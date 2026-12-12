const sheet = document.createElement('link');
sheet.rel = 'stylesheet';
sheet.href = new URL('./chart-reader.css?v=20261212-labels', import.meta.url);
document.head.append(sheet);

function svgNode(svg, tag, className) {
  const node = document.createElementNS(svg.namespaceURI, tag);
  node.setAttribute('class', className);
  return node;
}

// String renderers build cards with innerHTML. DOM renderers keep their SVG nodes.
export function chartReader(svg, readings) {
  if (!readings.length) return svg;
  if (typeof svg === 'string') {
    const encoded = JSON.stringify(readings).replaceAll('&', '&amp;').replaceAll("'", '&#39;')
      .replaceAll('<', '&lt;').replaceAll('>', '&gt;');
    return "<chart-reader data-readings='" + encoded + "'>" + svg + '</chart-reader>';
  }
  const reader = document.createElement('chart-reader');
  reader.readings = readings;
  reader.append(svg);
  return reader;
}

const resized = new ResizeObserver(entries => {
  for (const {target} of entries) target.drawLabels();
});

class ChartReader extends HTMLElement {
  connectedCallback() {
    if (!this.svg) this.initialize();
    if (this.svg) resized.observe(this);
  }

  disconnectedCallback() {
    resized.unobserve(this);
  }

  initialize() {
    const svg = this.querySelector('svg');
    if (!svg) return;
    this.svg = svg;
    this.readings ??= JSON.parse(this.dataset.readings);
    this.removeAttribute('data-readings');
    const last = this.readings.length - 1;
    this.index = last;
    const title = svg.getAttribute('aria-label') || '圖表';
    this.categorical = svg.dataset.readingAxis === '分類';
    const bar = document.createElement('div');
    bar.className = 'chart-reading';
    this.period = document.createElement('strong');
    this.value = document.createElement('span');
    const output = document.createElement('div');
    output.className = 'chart-reading-text';
    output.append(this.period, this.value);
    this.previous = this.stepButton(this.categorical ? '上一項' : '上一期', '‹', -1);
    this.next = this.stepButton(this.categorical ? '下一項' : '下一期', '›', 1);
    bar.append(this.previous, output, this.next);
    this.prepend(bar);

    this.cursor = svgNode(svg, 'line', 'reading-cursor');
    this.markers = svgNode(svg, 'g', 'reading-markers');
    this.labels = svgNode(svg, 'g', 'reading-labels');
    svg.append(this.cursor, this.markers, this.labels);
    svg.removeAttribute('aria-hidden');
    svg.removeAttribute('focusable');
    svg.setAttribute('role', 'slider');
    svg.setAttribute('tabindex', '0');
    svg.setAttribute('aria-label', title + (this.categorical ? '，選擇類別' : '，選擇期間'));
    svg.setAttribute('aria-valuemin', '1');
    svg.setAttribute('aria-valuemax', String(last + 1));

    const pick = event => {
      const matrix = svg.getScreenCTM();
      if (!matrix) return;
      const {x} = new DOMPoint(event.clientX, event.clientY).matrixTransform(matrix.inverse());
      const rows = this.readings;
      let index = 0;
      for (let i = 1; i < rows.length; i++) {
        const boundary = rows[i - 1].endX ?? (rows[i - 1].x + rows[i].x) / 2;
        if (x < boundary) break;
        index = i;
      }
      if (index !== this.index) this.select(index);
    };
    svg.addEventListener('click', pick);
    svg.addEventListener('pointermove', event => {
      if (event.pointerType === 'mouse' && !event.buttons) pick(event);
    });
    svg.addEventListener('keydown', event => {
      const positions = {ArrowLeft: this.index - 1, ArrowRight: this.index + 1,
        ArrowDown: this.index - 1, ArrowUp: this.index + 1, Home: 0, End: last};
      if (!Object.hasOwn(positions, event.key)) return;
      event.preventDefault();
      this.select(positions[event.key]);
    });
    this.select(last, false);
  }

  stepButton(name, glyph, step) {
    const button = document.createElement('button');
    button.type = 'button';
    button.setAttribute('aria-label', name);
    button.textContent = glyph;
    button.addEventListener('click', () => {
      this.select(this.index + step);
      this.svg.focus({preventScroll: true});
    });
    return button;
  }

  select(index, redraw = true) {
    this.index = Math.max(0, Math.min(index, this.readings.length - 1));
    const row = this.readings[this.index];
    this.period.textContent = row.period;
    const values = [].concat(row.value);
    this.value.replaceChildren(...values.map(text => {
      const span = document.createElement('span');
      span.textContent = text;
      return span;
    }));
    this.previous.disabled = this.index === 0;
    this.next.disabled = this.index === this.readings.length - 1;
    this.svg.setAttribute('aria-valuenow', String(this.index + 1));
    this.svg.setAttribute('aria-valuetext', [row.period, ...values].join('，'));
    const cursorX = this.categorical && Number.isFinite(row.endX) ? (row.x + row.endX) / 2 : row.x;
    this.cursor.setAttribute('x1', cursorX);
    this.cursor.setAttribute('x2', cursorX);
    this.cursor.setAttribute('y1', '4%');
    this.cursor.setAttribute('y2', '89%');
    this.markers.replaceChildren(...(row.points ?? [row]).filter(point => Number.isFinite(point.y)).map(point => {
      const dot = svgNode(this.svg, 'circle', 'reading-dot');
      dot.setAttribute('r', '3.6');
      dot.setAttribute('cx', point.x ?? row.x);
      dot.setAttribute('cy', point.y);
      return dot;
    }));
    if (redraw) this.drawLabels();
  }

  drawLabels() {
    this.labels.replaceChildren();
    const chart = this.svg;
    const scale = chart.getScreenCTM()?.a;
    if (!chart.getClientRects().length || !scale) return;
    const box = chart.viewBox.baseVal;
    const shown = this.readings[this.index];
    const candidates = this.readings.length <= 5 && !shown.points ? [shown, ...this.readings.filter(row => row !== shown)] : [shown];
    const points = candidates.flatMap(row => row.points?.map(point => ({x: row.x, ...point})) ?? [row]);
    const occupied = [...chart.querySelectorAll('text')].filter(text => text.getClientRects().length).map(text => text.getBBox());
    for (const row of points) {
      if (!row.label || !Number.isFinite(row.y)) continue;
      const node = svgNode(chart, 'text', 'reading-point-label');
      node.textContent = row.label;
      node.style.fontSize = (13 / scale) + 'px';
      this.labels.append(node);
      const size = node.getBBox();
      const half = size.width / 2;
      const margin = 3 / scale;
      if (size.width + margin * 2 > box.width) { node.remove(); continue; }
      const positions = [
        [row.x, row.y - 9 / scale], [row.x, row.y + size.height + margin],
        [row.x - half - 8 / scale, row.y + size.height / 3],
        [row.x + half + 8 / scale, row.y + size.height / 3]
      ];
      const placed = positions.some(([x, y]) => {
        node.setAttribute('x', Math.max(half + margin, Math.min(x, box.width - half - margin)));
        node.setAttribute('y', y);
        const rect = node.getBBox();
        if (rect.y < 0 || rect.y + rect.height > box.height * .88 ||
            occupied.some(r => rect.x < r.x + r.width + margin && rect.x + rect.width + margin > r.x &&
              rect.y < r.y + r.height + margin && rect.y + rect.height + margin > r.y)) return false;
        occupied.push(rect);
        return true;
      });
      if (!placed) node.remove();
    }
  }
}

if (!customElements.get('chart-reader')) customElements.define('chart-reader', ChartReader);
