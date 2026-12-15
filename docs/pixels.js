export function pixelColor(v, stop = 0.0009) {
  const c = v > 0 ? [0, 100, 166] : [221, 86, 15];
  const t = Math.min(1, Math.sqrt(Math.abs(v) / stop));
  return 'rgb(' + c.map((n) => Math.round(255 + (n - 255) * t)).join(',') + ')';
}

export function renderComparison({ samples, points }) {
  const $ = (s) => document.getElementById(s);
  $('map-fallback').hidden = true;
  $('map-caption').hidden = false;
  $('dot-caption').hidden = false;
  document.querySelector('#pixel-report .pixel-experiment').hidden = false;
  document.querySelector('#pixel-report .axis').hidden = false;
  let chosen = 0,
    xy = null;
  const tiles = samples.map((row, i) => {
    const el = document.createElement('button'),
      tile = document.createElement('canvas');
    tile.width = tile.height = 192;
    el.type = 'button';
    el.setAttribute('aria-label', 'Model ' + (1 + Math.floor(i / 3)) + ', image ' + ((i % 3) + 1));
    el.appendChild(tile);
    el.onclick = () => {
      chosen = i;
      xy = null;
      draw();
      syncImages();
    };
    $('gallery').appendChild(el);
    if (i % 3 === 2) {
      let label = document.createElement('span');
      label.textContent = 'Run ' + (1 + Math.floor(i / 3));
      $('gallery').appendChild(label);
    }
    return tile;
  });
  function paint(canvas, row, main = false) {
    let ctx = canvas.getContext('2d'),
      w = canvas.width / 32,
      stop = 0.0009 * Math.pow(1.7, 5 - Number($('contrast').value));
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    for (let i = 0; i < 1024; i++) {
      const v = row.pixel[i] - row.code[i];
      ctx.fillStyle = pixelColor(v, stop);
      let m = main ? 1.25 : 0;
      ctx.fillRect((i % 32) * w + m, Math.floor(i / 32) * w + m, w - 2 * m, w - 2 * m);
    }
  }
  function inspect() {
    $('point').hidden = !xy;
    if (!xy) {
      $('readout').textContent = 'Tap, hover or use the arrow keys to inspect one pixel.';
      return;
    }
    let [x, y] = xy,
      p = $('point');
    p.style.left = (100 * x) / 32 + '%';
    p.style.top = (100 * y) / 32 + '%';
    const s = samples[chosen],
      k = y * 32 + x;
    $('readout').innerHTML =
      '<b>Pixel (' +
      (x + 1) +
      ', ' +
      (y + 1) +
      ')</b> &nbsp; Squared error<br><span class="blue">Code ' +
      s.code[k].toFixed(7) +
      '</span> &nbsp; <span class="orange">Pixels ' +
      s.pixel[k].toFixed(7) +
      '</span>';
  }
  function draw() {
    tiles.forEach((t, i) => {
      paint(t, samples[i]);
      t.parentNode.setAttribute('aria-pressed', i === chosen);
    });
    let s = samples[chosen];
    paint($('large'), s, true);
    $('comparison').innerHTML =
      'For this image, editing the code gives <strong class="blue">' +
      (100 * (1 - s.c / s.p)).toFixed(1) +
      '% less error</strong> than editing the pixels.';
    inspect();
  }
  // Match the optional reconstruction viewer to the selected map.
  function syncImages() {
    const seed = $('image-seed');
    seed.value = String(Math.floor(chosen / 3));
    seed.dispatchEvent(new Event('change'));
    document.querySelector('[data-example="' + (chosen % 3) + '"]').click();
  }
  $('original-images').addEventListener('toggle', () => {
    if ($('original-images').open) syncImages();
    else if ($('cycle-images').getAttribute('aria-pressed') === 'true') $('cycle-images').click();
  });
  $('contrast').oninput = draw;
  $('reset').onclick = () => {
    chosen = 0;
    xy = null;
    $('contrast').value = 5;
    draw();
    syncImages();
  };
  let clamp = (x) => Math.min(31, Math.max(0, x));
  function find(e) {
    let r = $('map').getBoundingClientRect();
    xy = [
      clamp(Math.floor((32 * (e.clientX - r.left)) / r.width)),
      clamp(Math.floor((32 * (e.clientY - r.top)) / r.height)),
    ];
    inspect();
  }
  $('map').onpointermove = find;
  $('map').onpointerdown = find;
  $('map').onpointerleave = (e) => {
    if (e.pointerType === 'mouse') {
      xy = null;
      inspect();
    }
  };
  $('map').onkeydown = (e) => {
    let a = { ArrowRight: [1, 0], ArrowLeft: [-1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
    if (a) {
      e.preventDefault();
      let p = xy || [15, 15];
      xy = p.map((n, i) => clamp(n + a[i]));
      inspect();
    }
  };
  draw();
  // Signed square root leaves space around zero, where most of the changes are small.
  const pct = (x) => 28 + Math.sign(x) * Math.sqrt(Math.abs(x)) * 7.65;
  let outside = points.filter((d) => d.group !== 1);
  $('outside').textContent = outside.filter((d) => d.delta > 0).length + ' of ' + outside.length;
  let marks = [];
  function show(b, d) {
    marks.forEach((m) => m.setAttribute('aria-pressed', m === b));
    $('detail').innerHTML =
      '<b>Run ' +
      (d.seed + 1) +
      '</b> &nbsp; ' +
      d.start +
      ' × ' +
      d.ratio +
      ' = ' +
      (d.start * d.ratio).toFixed(2) +
      ' intensity. &nbsp; <span class="blue">Code ' +
      d.c.toFixed(7) +
      '</span> &nbsp; <span class="orange">Pixels ' +
      d.p.toFixed(7) +
      '</span>. &nbsp; ' +
      (d.delta > 0 ? 'Pixel' : 'Code') +
      ' editing wins.';
  }
  ['Below 0.4', '0.4 to 1.0', 'Above 1.0'].forEach((title, i) => {
    let rows = points.filter((d) => d.group === i),
      strip = document.createElement('div'),
      plot = document.createElement('div');
    strip.className = 'strip';
    plot.className = 'plot';
    strip.innerHTML =
      '<span>' +
      title +
      '<small>Pixels win ' +
      rows.filter((d) => d.delta > 0).length +
      ' of ' +
      rows.length +
      '</small></span>';
    for (const t of [-10, -2, 0, 2, 10, 30, 80]) {
      let tick = document.createElement('div');
      tick.className = 'tick' + (t === 0 ? ' zero' : '');
      tick.style.left = pct(t) + '%';
      if (i === 2) tick.innerHTML = '<span>' + t + '%</span>';
      plot.append(tick);
    }
    let occupied = [];
    for (const d of rows.sort((a, b) => a.delta - b.delta)) {
      const btn = document.createElement('button'),
        x = pct(d.delta);
      btn.className = 'dot ' + (d.delta > 0 ? 'orange' : 'blue');
      btn.setAttribute(
        'aria-label',
        'Run ' +
          (d.seed + 1) +
          ', start ' +
          d.start +
          ', multiplier ' +
          d.ratio +
          ', error change ' +
          d.delta.toFixed(2) +
          ' percent',
      );
      btn.style.left = x + '%';
      let layer = 0;
      while (
        occupied.some((t) => t[1] === layer && Math.abs(t[0] - x) < (innerWidth <= 680 ? 6.6 : 4.5))
      )
        layer++;
      occupied.push([x, layer]);
      btn.style.top = 12 + layer * 21 + 'px';
      btn.onfocus = btn.onclick = btn.onmouseenter = () => show(btn, d);
      marks.push(btn);
      plot.append(btn);
    }
    plot.style.height = Math.max(...occupied.map((t) => t[1])) * 21 + 28 + 'px';
    strip.append(plot);
    $('rows').append(strip);
  });
  marks[0].click();
}
