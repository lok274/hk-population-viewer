import {geoCentroid, geoGraticule10, geoOrthographic, geoPath} from './vendor/globe-geometry.js';

const initialView = [10, 15];
const zoomLevels = [1, 1.5, 2, 3];
const directions = {left: [-22, 0], right: [22, 0], up: [0, 18], down: [0, -18]};

function geographicShape(path, {x, y, width, height}) {
  // The shared Natural Earth SVG is equirectangular, with clockwise outer rings and opposite winding for holes.
  const polygons = [];
  for (const ring of path.getAttribute('d').split('Z')) {
    const points = [...ring.matchAll(/[ML](-?[\d.]+),(-?[\d.]+)/g)]
      .map(([, px, py]) => [(Number(px) - x) / width * 360 - 180, 90 - (Number(py) - y) / height * 180]);
    if (points.length < 3) continue;
    const area = points.reduce((sum, [lon, lat], index) => {
      const [nextLon, nextLat] = points[(index + 1) % points.length];
      return sum + lon * nextLat - lat * nextLon;
    }, 0);
    if (Math.abs(area) < 1e-8) continue;
    points.push(points[0]);
    if (area < 0 || !polygons.length) polygons.push([points]);
    else polygons.at(-1).push(points);
  }
  return {type: 'MultiPolygon', coordinates: polygons};
}

function outlineWithoutMapSeam(geometry) {
  const lines = [];
  let hasSeam = false;
  for (const ring of geometry.coordinates.flat()) {
    let line = [ring[0]];
    for (let index = 1; index < ring.length; index++) {
      const point = ring[index];
      // The flat map closes split polygons along the antimeridian.
      if (Math.abs(point[0]) === 180 && point[0] === ring[index - 1][0]) {
        hasSeam = true;
        if (line.length > 1) lines.push(line);
        line = [];
      }
      line.push(point);
    }
    if (line.length > 1) lines.push(line);
  }
  return hasSeam ? {type: 'MultiLineString', coordinates: lines} : null;
}

export function enableGlobe(viewport) {
  const content = viewport.querySelector('.world-map-content');
  const svg = content.querySelector('svg');
  const viewBox = svg.viewBox.baseVal;
  const economiesByCode = new Map();
  const shapes = [...svg.querySelectorAll('path.world-land')].map(path => {
    const geometry = geographicShape(path, viewBox);
    const group = path.closest('g[data-map-economy]');
    if (group) economiesByCode.set(group.dataset.mapEconomy, geometry);
    return {path, geometry, group, outline: outlineWithoutMapSeam(geometry)};
  });
  if (!shapes.some(({geometry}) => geometry.coordinates.length)) throw new Error('Globe geometry unavailable');

  const createSvg = (tag, attributes) => {
    const node = document.createElementNS(svg.namespaceURI, tag);
    for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
    return node;
  };
  const gradient = createSvg('radialGradient', {id: 'home-globe-ocean', cx: '34%', cy: '27%', r: '74%'});
  gradient.append(createSvg('stop', {offset: '0%', class: 'globe-ocean-light'}),
    createSvg('stop', {offset: '68%', class: 'globe-ocean-middle'}),
    createSvg('stop', {offset: '100%', class: 'globe-ocean-edge'}));
  const defs = createSvg('defs', {});
  defs.append(gradient);
  const ocean = createSvg('circle', {class: 'globe-ocean', fill: 'url(#home-globe-ocean)', 'aria-hidden': 'true'});
  const grid = createSvg('path', {class: 'globe-grid', 'aria-hidden': 'true'});
  svg.prepend(defs, ocean, grid);
  for (const shape of shapes) {
    if (!shape.outline) continue;
    shape.path.classList.add('globe-split-fill');
    shape.outlinePath = createSvg('path', {class: 'world-land globe-outline', 'aria-hidden': 'true'});
    shape.path.after(shape.outlinePath);
  }

  const projection = geoOrthographic().clipAngle(90).precision(0.8);
  const draw = geoPath(projection).digits(1);
  const graticule = geoGraticule10();
  const controls = document.querySelector('[data-map-controls]');
  const scaleLabel = controls.querySelector('[data-map-scale]');
  let [longitude, latitude] = initialView;
  let scale = zoomLevels[0];
  let frame = 0;
  let drag = null;
  const touches = new Map();
  let pinch = null;
  let suppressClick = false;
  let visibleGroups = [];
  let focusableGroup = null;

  // Keep the map to two tab stops: rotate the globe, then explore visible economies.
  function makeFocusable(group) {
    if (group === focusableGroup) return;
    focusableGroup?.setAttribute('tabindex', '-1');
    group?.setAttribute('tabindex', '0');
    focusableGroup = group;
  }

  function paint() {
    frame = 0;
    const width = viewport.clientWidth;
    const height = viewport.clientHeight;
    if (!width || !height) return;
    const radius = (Math.min(width, height) / 2 - 14) * scale;
    svg.setAttribute('viewBox', `0 0 ${width} ${height}`);
    projection.translate([width / 2, height / 2]).scale(radius).rotate([-longitude, -latitude])
      .clipExtent([[0, 0], [width, height]]);
    ocean.setAttribute('cx', width / 2);
    ocean.setAttribute('cy', height / 2);
    ocean.setAttribute('r', radius);
    grid.setAttribute('d', draw(graticule));
    visibleGroups = [];
    for (const {path, geometry, group, outline, outlinePath} of shapes) {
      const projected = draw(geometry);
      path.setAttribute('d', projected || '');
      if (outlinePath) outlinePath.setAttribute('d', draw(outline) || '');
      if (group) {
        if (projected) visibleGroups.push(group);
        else if (document.activeElement === group) viewport.focus({preventScroll: true});
        group.toggleAttribute('data-globe-hidden', !projected);
      }
    }
    if (!visibleGroups.includes(focusableGroup)) makeFocusable(visibleGroups[0] ?? null);
    svg.style.visibility = 'visible';
  }

  function schedulePaint() {
    if (!frame) frame = requestAnimationFrame(paint);
  }

  function lookAt(lon, lat) {
    longitude = ((lon + 180) % 360 + 360) % 360 - 180;
    latitude = Math.max(-90, Math.min(90, lat));
    schedulePaint();
  }

  function turn(direction) {
    const [dx, dy] = directions[direction];
    lookAt(longitude + dx, latitude + dy);
  }

  function updateZoomControls() {
    scaleLabel.textContent = `${Math.round(scale * 100)}%`;
    controls.querySelector('[data-map-zoom="out"]').disabled = scale === zoomLevels[0];
    controls.querySelector('[data-map-zoom="in"]').disabled = scale === zoomLevels.at(-1);
  }

  function setScale(value) {
    const next = Math.max(zoomLevels[0], Math.min(zoomLevels.at(-1), Math.round(value * 100) / 100));
    if (next === scale) return;
    scale = next;
    updateZoomControls();
    schedulePaint();
  }

  controls.addEventListener('click', event => {
    const zoom = event.target.closest('[data-map-zoom]')?.dataset.mapZoom;
    const direction = event.target.closest('[data-map-pan]')?.dataset.mapPan;
    if (direction) turn(direction);
    if (!zoom) return;
    if (zoom === 'reset') {
      setScale(zoomLevels[0]);
      lookAt(...initialView);
    } else {
      const step = zoom === 'in' ? zoomLevels.find(level => level > scale) : zoomLevels.findLast(level => level < scale);
      if (step !== undefined) setScale(step);
    }
  });

  viewport.addEventListener('keydown', event => {
    if (event.altKey || event.metaKey || event.ctrlKey) return;
    const focusedGroup = event.target.closest('g[data-map-economy]');
    if (focusedGroup) {
      if (event.key === 'Escape') {
        viewport.focus({preventScroll: true});
        return;
      }
      if (!['ArrowLeft', 'ArrowRight'].includes(event.key) || !visibleGroups.length) return;
      event.preventDefault();
      const step = event.key === 'ArrowRight' ? 1 : -1;
      const index = (visibleGroups.indexOf(focusedGroup) + step + visibleGroups.length) % visibleGroups.length;
      visibleGroups[index].focus({preventScroll: true});
      return;
    }
    if (!event.key.startsWith('Arrow') || event.target !== viewport) return;
    const direction = event.key.slice(5).toLowerCase();
    if (!directions[direction]) return;
    event.preventDefault();
    turn(direction);
  });
  viewport.addEventListener('focusin', event => {
    const group = event.target.closest('g[data-map-economy]');
    if (group) makeFocusable(group);
  });

  function startDrag(id, x, y) {
    drag = {id, x, y, longitude, latitude, moved: false};
  }

  function fingerDistance() {
    const [first, second] = touches.values();
    return Math.hypot(second.x - first.x, second.y - first.y);
  }

  viewport.addEventListener('pointerdown', event => {
    if (event.button !== 0) return;
    if (event.pointerType === 'touch') {
      touches.set(event.pointerId, {x: event.clientX, y: event.clientY});
      if (touches.size >= 2) {
        if (touches.size === 2) {
          pinch = {distance: fingerDistance(), scale};
          drag = null;
          viewport.classList.remove('is-rotating');
          suppressClick = true;
          for (const id of touches.keys()) viewport.setPointerCapture(id);
        } else viewport.setPointerCapture(event.pointerId);
        return;
      }
    } else if (!event.isPrimary || touches.size) return;
    suppressClick = false;
    startDrag(event.pointerId, event.clientX, event.clientY);
  });
  viewport.addEventListener('pointermove', event => {
    const finger = touches.get(event.pointerId);
    if (finger) {
      finger.x = event.clientX;
      finger.y = event.clientY;
      if (pinch) {
        const distance = fingerDistance();
        if (pinch.distance > 0) {
          const requested = pinch.scale * distance / pinch.distance;
          setScale(requested);
          if (requested < zoomLevels[0] || requested > zoomLevels.at(-1)) pinch = {distance, scale};
        } else pinch.distance = distance;
        return;
      }
    }
    if (drag?.id !== event.pointerId || (event.pointerType === 'mouse' && !event.buttons)) return;
    const dx = event.clientX - drag.x;
    const dy = event.clientY - drag.y;
    if (!drag.moved) {
      if (Math.hypot(dx, dy) <= 6) return;
      viewport.setPointerCapture(event.pointerId);
      viewport.classList.add('is-rotating');
      drag.moved = true;
      suppressClick = true;
    }
    const degreesPerPixel = 180 / Math.max(160, Math.min(viewport.clientWidth, viewport.clientHeight)) / scale;
    lookAt(drag.longitude - dx * degreesPerPixel, drag.latitude + dy * degreesPerPixel);
  });
  const endDrag = event => {
    // Touch initially captures the child under the finger. Its capture loss bubbles
    // here when the viewport takes over, while the same drag is still in progress.
    if (event.type === 'lostpointercapture' && event.target !== viewport) return;
    if (touches.delete(event.pointerId) && pinch) {
      if (touches.size >= 2) pinch = {distance: fingerDistance(), scale};
      else {
        pinch = null;
        const remaining = touches.entries().next().value;
        if (remaining) startDrag(remaining[0], remaining[1].x, remaining[1].y);
      }
      return;
    }
    if (drag?.id !== event.pointerId) return;
    drag = null;
    viewport.classList.remove('is-rotating');
  };
  for (const event of ['pointerup', 'pointercancel', 'lostpointercapture']) viewport.addEventListener(event, endDrag);
  viewport.addEventListener('click', event => {
    if (!suppressClick || !event.detail) return;
    event.preventDefault();
    event.stopImmediatePropagation();
  }, true);

  viewport.classList.add('is-globe');
  viewport.hidden = false;
  viewport.tabIndex = 0;
  viewport.setAttribute('aria-label', '互動地球，可用方向鍵旋轉');
  svg.setAttribute('aria-label', '可見經濟體：左右方向鍵切換，按 Enter 選取，按 Escape 返回地球');
  document.querySelector('[data-map-hint]').hidden = false;
  controls.hidden = false;
  updateZoomControls();
  paint();
  document.querySelector('[data-map-status]').hidden = true;
  if (typeof ResizeObserver === 'function') new ResizeObserver(schedulePaint).observe(viewport);
  else window.addEventListener('resize', schedulePaint);

  return {
    centerEconomy(code) {
      const geometry = economiesByCode.get(code);
      if (!geometry) return;
      const point = geoCentroid(geometry);
      if (point.every(Number.isFinite)) lookAt(...point);
    }
  };
}
