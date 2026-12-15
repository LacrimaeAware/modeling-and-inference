import { pixelColor, renderComparison } from './pixels.js';

const root = document.querySelector('main');
const prefersStill = window.matchMedia('(prefers-reduced-motion: reduce)');

// Ordinary anchors keep all chapters readable before JavaScript is available.
// A deep link inside a panel also opens any enclosing disclosure.
function chapters() {
  const home = root.querySelector('.overview-panels');
  const panels = [
    ...root.querySelectorAll('.overview-panels > section, .research-chapter, .method-chapter'),
  ];
  if (!panels.length) return;
  const nav = root.querySelector('.topics, .chapter-nav');
  const links = [...nav.querySelectorAll('a')];
  function activate(move = false) {
    const target = document.getElementById(location.hash.slice(1));
    const owner = panels.find((section) => section.contains(target));
    const selected = owner || panels[0];
    for (const section of panels) {
      section.hidden = section !== selected;
      if (section.hidden) {
        section
          .querySelectorAll('#cycle-images[aria-pressed=true], #play-rates[aria-pressed=true]')
          .forEach((el) => el.click());
      }
    }
    for (const link of links) {
      if (link.hash === '#' + selected.id) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    }
    if (home) {
      const methods = document.querySelector('.mast a[href*="methods.html"]');
      if (methods) methods.hash = selected.id;
    }
    if (owner) {
      for (let el = target; el; el = el.parentElement) {
        if (el.tagName === 'DETAILS') el.open = true;
      }
    }
    if (move && target) {
      const node = owner === target ? (home ? nav : root) : target;
      node.scrollIntoView({ block: 'start' });
      if (owner) {
        const title = owner === target ? owner.querySelector('h1,h2') : target;
        if (title) {
          title.setAttribute('tabindex', '-1');
          title.focus({ preventScroll: true });
        }
      }
    }
  }
  // Print every section, preserving the reader's place afterward.
  let collapsed = [];
  window.addEventListener('beforeprint', () => {
    panels.forEach(panel => panel.hidden = false);
    collapsed = Array.from(root.querySelectorAll('details:not([open])'));
    collapsed.forEach(el => el.open = true);
  });
  window.addEventListener('afterprint', () => {
    collapsed.forEach(el => el.open = false);
    activate();
  });
  activate();
  window.addEventListener('hashchange', () => activate(true));
  links.forEach((link) =>
    link.addEventListener('click', (e) => {
      if (link.hash === location.hash && !e.ctrlKey && !e.metaKey && !e.shiftKey) {
        e.preventDefault();
        activate(true);
      }
    }),
  );
  if (location.hash) window.addEventListener('load', () => activate(true), { once: true });
}

function coverFigure(canvas, samples) {
  const ctx = canvas.getContext('2d'),
    next = document.getElementById('new-example');
  let example = 0,
    frame = 0;
  function redraw() {
    cancelAnimationFrame(frame);
    const s = samples[example],
      start = performance.now();
    const cells = s.code.map((v, i) => ({
      x: 208 + 20 * (i % 32),
      y: 40 + 20 * Math.floor(i / 32),
      color: pixelColor(s.pixel[i] - v, 0.00063),
      dx: Math.cos(i * 23.61) * 205,
      dy: Math.sin(i * 3.93) * 101,
    }));
    function draw(now) {
      const t = prefersStill.matches ? 1 : Math.min(1, Math.max(0, (now - start) / 1120));
      const remaining = Math.pow(1 - t, 3);
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      for (const c of cells) {
        const x = c.x + c.dx * remaining,
          y = c.y + c.dy * remaining;
        const size = 18 - 12 * remaining;
        ctx.fillStyle = c.color;
        ctx.fillRect(x + (20 - size) / 2, y + (20 - size) / 2, size, size);
      }
      if (t < 1) frame = requestAnimationFrame(draw);
    }
    canvas.setAttribute(
      'aria-label',
      'Brightness error map for run ' +
        (1 + Math.floor(example / 3)) +
        ', image ' +
        (1 + (example % 3)) +
        '. Editing the code has ' +
        (100 * (1 - s.c / s.p)).toFixed(1) +
        '% less mean squared error.',
    );
    draw(start);
  }
  next.hidden = false;
  next.addEventListener('click', () => {
    example = (example + 1) % samples.length;
    redraw();
  });
  const panel = canvas.closest('section');
  if (panel) {
    new MutationObserver(() => {
      if (panel.hidden) cancelAnimationFrame(frame);
      else redraw();
    }).observe(panel, {attributes:true, attributeFilter:['hidden']});
  }
  if (!panel?.hidden) redraw();
}

chapters();
const cover = document.getElementById('cover');
const report = document.getElementById('pixel-report');
if (cover || report) {
  fetch(document.body.dataset.base + 'assets/brightness-pixels.json')
    .then((r) => {
      if (!r.ok) throw new Error('Pixel measurements unavailable');
      return r.json();
    })
    .then((data) => {
      if (cover) coverFigure(cover, data.samples);
      if (report) renderComparison(data);
    })
    .catch(() => {
      // Preserve the archived images and numerical tables even if the request fails.
      if (cover) {
        const img = new Image();
        img.alt = 'Errors in brightness prediction for the trained encoders';
        img.src = 'assets/brightness-transfer.svg';
        cover.closest('figure').replaceChildren(img);
      }
      if (report) {
        report.querySelector('#map-fallback').hidden = false;
        report.querySelector('.pixel-experiment').hidden = true;
      }
    });
}
