// Keep the South Korea overview short while preserving every existing section and anchor.
function mountKoreaFocus() {
  const main = document.querySelector('body[data-economy-code="KOR"] #main');
  const highlights = main?.querySelector('#highlights');
  const topics = main?.querySelector('#country-topics');
  const chapters = main?.querySelector('#country-chapters');
  if (!highlights || !chapters || !topics?.querySelector('details.world-topic-details')) return;

  const sections = ['geography-development', 'major-events', 'industry-profile', 'culture-development']
    .map(id => main.querySelector('#' + id)).filter(Boolean);
  const disclosure = document.createElement('details');
  disclosure.className = 'korea-focus';
  const summary = document.createElement('summary');
  summary.textContent = '查看更多南韓發展與統計';
  const content = document.createElement('div');
  content.className = 'korea-focus-content';
  disclosure.append(summary, content);
  highlights.after(disclosure);
  content.append(...sections, topics);

  function openForTarget(target) {
    if (!target || !content.contains(target)) return false;
    disclosure.open = true;
    for (let node = target; node && node !== disclosure; node = node.parentElement) {
      if (node instanceof HTMLDetailsElement) node.open = true;
    }
    return true;
  }

  function revealHash() {
    const target = document.getElementById(location.hash.slice(1));
    if (!openForTarget(target)) return;
    requestAnimationFrame(() => target.scrollIntoView({block: 'start'}));
  }

  main.addEventListener('click', event => {
    const link = event.target.closest('a[href^="#"]');
    const target = link && document.getElementById(link.hash.slice(1));
    if (openForTarget(target) && location.hash === link.hash) {
      requestAnimationFrame(() => target.scrollIntoView({block: 'start'}));
    }
  });
  window.addEventListener('hashchange', revealHash);
  revealHash();

  let printOpenStates;
  window.addEventListener('beforeprint', () => {
    if (printOpenStates) return;
    printOpenStates = [disclosure, ...content.querySelectorAll('details')]
      .map(details => [details, details.open]);
    for (const [details] of printOpenStates) details.open = true;
  });
  window.addEventListener('afterprint', () => {
    for (const [details, wasOpen] of (printOpenStates || []).reverse()) details.open = wasOpen;
    printOpenStates = null;
  });
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', mountKoreaFocus, {once: true});
} else {
  mountKoreaFocus();
}
