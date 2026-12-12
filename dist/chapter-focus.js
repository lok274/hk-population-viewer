const nav = document.querySelector('nav.page-chapters, nav.us-topics');

if (nav) {
  const chapters = [...nav.querySelectorAll('a[href^="#"]')].map(link => {
    const section = document.getElementById(link.hash.slice(1));
    return section?.matches('section.us-topic') ? {link, section} : null;
  }).filter(Boolean).sort((a, b) =>
    a.section.compareDocumentPosition(b.section) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1);

  if (chapters.length >= 5) {
    const sections = chapters.map(({section}) => section);
    const currentHost = document.createElement('div');
    currentHost.className = 'chapter-focus-current';
    const rest = document.createElement('details');
    rest.className = 'chapter-focus-rest';
    const summary = document.createElement('summary');
    summary.textContent = `查看其餘 ${chapters.length - 1} 個主題`;
    const otherChapters = document.createElement('div');
    rest.append(summary, otherChapters);
    sections[0].before(currentHost, rest);

    let active = sections[0];
    let printState;

    function update() {
      if (active.parentElement !== currentHost) {
        currentHost.replaceChildren(active);
        otherChapters.replaceChildren(...sections.filter(section => section !== active));
      }
      for (const {link, section} of chapters) {
        if (!rest.open && section === active) {
          if (link.getAttribute('aria-current') !== 'location') link.setAttribute('aria-current', 'location');
        } else if (link.hasAttribute('aria-current')) link.removeAttribute('aria-current');
      }
      const current = nav.querySelector('.toc-current');
      if (current) {
        const label = `目前：${chapters.find(({section}) => section === active).link.textContent.trim()}`;
        if (current.textContent !== label) current.textContent = label;
        current.hidden = rest.open;
      }
      summary.textContent = `${rest.open ? '收起' : '查看'}其餘 ${chapters.length - 1} 個主題`;
    }

    function sectionFor(target) {
      return chapters.find(({section}) => section === target || section.contains(target))?.section;
    }

    function currentTarget() {
      if (!location.hash) return null;
      try { return document.getElementById(decodeURIComponent(location.hash.slice(1))); }
      catch { return null; }
    }

    function activateTarget(scroll) {
      const target = currentTarget();
      const section = target && sectionFor(target);
      if (!section) {
        if (target) return;
        active = sections[0];
      } else if (section === active && target === section) return;
      else active = section;
      rest.open = false;
      update();
      if (!section) return;
      for (let parent = target.parentElement; parent && parent !== section; parent = parent.parentElement) {
        if (parent instanceof HTMLDetailsElement) parent.open = true;
      }
      if (scroll) requestAnimationFrame(() => target.scrollIntoView({block: 'start'}));
    }

    nav.addEventListener('click', event => {
      const link = event.target.closest('a[href^="#"]');
      const chapter = chapters.find(item => item.link === link);
      if (!chapter) return;
      active = chapter.section;
      rest.open = false;
      update();
      if (location.hash === link.hash) active.scrollIntoView({block: 'start'});
    });
    rest.addEventListener('toggle', update);
    window.addEventListener('hashchange', () => activateTarget(true));
    window.addEventListener('pageshow', event => {
      if (event.persisted) activateTarget(false);
    });
    window.addEventListener('beforeprint', () => {
      printState = {
        restOpen: rest.open,
        disclosures: [...document.querySelectorAll('.study-revenue-details')]
          .map(details => ({details, wasOpen: details.open}))
      };
      rest.open = true;
      for (const {details} of printState.disclosures) details.open = true;
    });
    window.addEventListener('afterprint', () => {
      if (!printState) return;
      rest.open = printState.restOpen;
      for (const {details, wasOpen} of printState.disclosures) details.open = wasOpen;
      printState = null;
      update();
    });
    const tocObserver = new MutationObserver(update);
    tocObserver.observe(nav, {subtree: true, childList: true, attributes: true, attributeFilter: ['aria-current']});
    update();
    activateTarget(Boolean(location.hash));
  }
}
