'use strict';

/* Results tabs. Without JavaScript the four panels simply follow one another. */
const results = document.querySelector('#results');
const resultsTabs = document.querySelector('#results-tabs');

if (results && resultsTabs) {
  const tabs = [...resultsTabs.querySelectorAll('[role="tab"]')];
  const panels = tabs.map(tab => document.querySelector(`#${tab.getAttribute('aria-controls')}`));

  if (tabs.length && panels.every(Boolean)) {
    const hashSelection = () => window.location.hash === '#results' ? 0
      : panels.findIndex(panel => [
        `#${panel.id}`, `#${panel.id}-title`,
      ].includes(window.location.hash));

    function select(index, focus = false, updateHash = false) {
      tabs.forEach((tab, current) => {
        const active = current === index;
        tab.setAttribute('aria-selected', String(active));
        tab.tabIndex = active ? 0 : -1;
        panels[current].hidden = !active;
      });
      if (focus) tabs[index].focus();
      if (updateHash) window.history.replaceState(window.history.state, '', `#${panels[index].id}`);
    }

    tabs.forEach((tab, index) => {
      panels[index].setAttribute('role', 'tabpanel');
      panels[index].setAttribute('aria-labelledby', tab.id);
      panels[index].tabIndex = 0;
      tab.addEventListener('click', () => select(index, true, true));
      tab.addEventListener('keydown', event => {
        if (event.altKey || event.ctrlKey || event.metaKey) return;
        let next;
        switch (event.key) {
          case 'ArrowLeft': next = (index + tabs.length - 1) % tabs.length; break;
          case 'ArrowRight': next = (index + 1) % tabs.length; break;
          case 'Home': next = 0; break;
          case 'End': next = tabs.length - 1; break;
          default: return;
        }
        event.preventDefault();
        select(next, true, true);
      });
    });

    select(Math.max(0, hashSelection()));
    results.classList.add('has-tabs');
    resultsTabs.hidden = false;
    window.addEventListener('hashchange', () => {
      const index = hashSelection();
      if (index >= 0) select(index);
    });
  }
}

/* Step-through of one slice. All values come from the JSON block in the page. */
const walkthrough = document.querySelector('#walkthrough');
const stepper = document.querySelector('#stepper');
const stepperData = document.querySelector('#stepper-data');

if (walkthrough && stepper && stepperData) {
  const data = JSON.parse(stepperData.textContent);
  const last = data.levels.length - 1;
  const SVG = 'http://www.w3.org/2000/svg';
  const chart = stepper.querySelector('#stepper-chart');
  const image = stepper.querySelector('#stepper-kspace');
  const imageCaption = stepper.querySelector('#stepper-kspace-caption');
  const recon = stepper.querySelector('#stepper-recon');
  const reconCaption = stepper.querySelector('#stepper-recon-caption');
  const linesOutput = stepper.querySelector('#stepper-lines');
  const fill = stepper.querySelector('#stepper-fill');
  const track = stepper.querySelector('#stepper-track');
  const legend = stepper.querySelector('#stepper-legend');
  const nextButton = stepper.querySelector('#stepper-next');
  const resetButton = stepper.querySelector('#stepper-reset');
  const status = stepper.querySelector('#stepper-status');
  const chartTitle = chart.querySelector('title');

  const two = value => value.toFixed(2);
  const percent = value => `${Math.round(100 * value)}%`;
  const mathR = level => `<math><mi>R</mi><mo>=</mo><mn>${level}</mn></math>`;
  const source = level => `assets/demo/kspace-${data.images[level]}.png`;
  const reconSource = level => `assets/demo/recon-${data.images[level]}.png`;

  // Chart geometry in viewBox units.
  const box = { left: 44, right: 388, top: 14, bottom: 232 };
  const yMax = 5.2;
  const x = index => box.left + 18 + index * (box.right - box.left - 36) / last;
  const y = value => box.bottom - (box.bottom - box.top) * Math.max(value, 0) / yMax;

  function node(name, attributes = {}, text) {
    const element = document.createElementNS(SVG, name);
    Object.entries(attributes).forEach(([key, value]) => element.setAttribute(key, value));
    if (text !== undefined) element.textContent = text;
    return element;
  }

  function drawChart(level) {
    const stopped = level === data.stop;
    const group = node('g');
    [0, 2, 4].forEach(value => {
      group.append(node('line', { class: 'chart-grid', x1: box.left, x2: box.right, y1: y(value), y2: y(value) }));
      group.append(node('text', { class: 'chart-tick', x: box.left - 9, y: y(value) + 4, 'text-anchor': 'end' }, String(value)));
    });
    group.append(node('line', { class: 'chart-axis', x1: box.left, x2: box.left, y1: box.top, y2: box.bottom }));
    group.append(node('line', { class: 'chart-axis', x1: box.left, x2: box.right, y1: box.bottom, y2: box.bottom }));
    data.levels.forEach((label, index) => {
      const tick = node('text', { class: 'chart-tick', x: x(index), y: box.bottom + 19, 'text-anchor': 'middle' }, index === 0 ? `${label}*` : label);
      if (index === level) { tick.setAttribute('font-weight', '500'); tick.setAttribute('fill', '#1f1f1f'); }
      else if (index > level) tick.setAttribute('fill', '#a3a3a3');
      group.append(tick);
    });
    group.append(node('text', { class: 'chart-label', x: (box.left + box.right) / 2, y: box.bottom + 43, 'text-anchor': 'middle' }, 'Acceleration R (more data →)'));
    group.append(node('text', { class: 'chart-label', x: 13, y: (box.top + box.bottom) / 2, 'text-anchor': 'middle', transform: `rotate(-90 13 ${(box.top + box.bottom) / 2})` }, 'Score'));
    group.append(node('line', { class: 'chart-threshold', x1: box.left, x2: box.right, y1: y(data.theta), y2: y(data.theta) }));
    group.append(node('text', { class: 'chart-label', x: box.right, y: y(data.theta) - 8, 'text-anchor': 'end', fill: '#363636' }, `threshold ${two(data.theta)}`));

    const points = index => `${x(index)},${y(data.z[index])}`;
    if (stopped) {
      const skipped = [];
      for (let index = data.stop; index <= last; index += 1) skipped.push(points(index));
      group.append(node('polyline', { class: 'chart-skipped', points: skipped.join(' ') }));
      for (let index = data.stop + 1; index <= last; index += 1) {
        group.append(node('circle', { cx: x(index), cy: y(data.z[index]), r: 4.5, fill: '#fff', stroke: '#9aa3ab', 'stroke-width': 1.6 }));
      }
    }
    if (level >= 1) {
      const acquired = [];
      for (let index = 1; index <= level; index += 1) acquired.push(points(index));
      group.append(node('polyline', { class: 'chart-path', points: acquired.join(' ') }));
      for (let index = 1; index <= level; index += 1) {
        const stopPoint = stopped && index === level;
        group.append(node('circle', { cx: x(index), cy: y(data.z[index]), r: stopPoint ? 8 : 5.5, fill: stopPoint ? '#34734b' : '#b77623' }));
      }
      const anchorX = x(level);
      const anchorY = y(data.z[level]);
      if (stopped) {
        // The label sits above the threshold line, joined to the stopping point by a leader.
        group.append(node('line', { x1: anchorX + 7, y1: anchorY - 8, x2: anchorX + 30, y2: anchorY - 52, stroke: '#34734b', 'stroke-width': 1.3 }));
        group.append(node('text', { class: 'chart-note', x: anchorX + 26, y: anchorY - 58, fill: '#34734b', 'font-size': 16 }, 'Stop'));
      } else {
        group.append(node('text', { class: 'chart-note', x: anchorX + 14, y: anchorY + 4, fill: '#b77623' }, 'continue'));
      }
    } else {
      group.append(node('text', { class: 'chart-label', x: x(0), y: box.top + 14, 'text-anchor': 'middle' }, 'probe'));
      group.append(node('line', { class: 'chart-grid', x1: x(0), x2: x(0), y1: box.top + 22, y2: box.bottom, 'stroke-dasharray': '2 4' }));
    }
    chart.replaceChildren(chartTitle, group);
  }

  function describe(level) {
    if (level === 0) {
      return `The probe acquires ${data.lines[0]} of ${data.totalLines} lines and cannot trigger stopping.`;
    }
    const start = `At ${mathR(data.levels[level])}, the score of ${two(data.z[level])} is`;
    if (level < data.stop) {
      return `${start} above the threshold of ${two(data.theta)}, so <span class="verdict-continue">acquisition continues</span>.`;
    }
    return `${start} below the threshold of ${two(data.theta)}, so <span class="verdict-stop">acquisition stops</span> at ${percent(data.cost[level])} of the lines. The optimized fixed protocol acquires ${percent(data.fixedCost)}.`;
  }

  function render(level) {
    const stopped = level === data.stop;
    stepper.dataset.state = stopped ? 'stopped' : level === 0 ? 'probe' : 'running';
    image.src = source(level);
    image.alt = `k-space of the slice with ${data.lines[level]} of ${data.totalLines} phase-encode lines acquired`;
    imageCaption.innerHTML = `k-space at ${mathR(data.levels[level])}${level === 0 ? ' (probe)' : ''}`;
    recon.src = reconSource(level);
    recon.alt = `Reconstruction of the slice from ${data.lines[level]} of ${data.totalLines} phase-encode lines`;
    reconCaption.innerHTML = `Reconstruction at ${mathR(data.levels[level])}`;
    linesOutput.textContent = `${data.lines[level]} of ${data.totalLines} (${percent(data.cost[level])})`;
    fill.style.width = `${100 * data.cost[level]}%`;
    nextButton.disabled = stopped;
    nextButton.textContent = stopped ? 'Acquisition stopped' : 'Acquire the next increment';
    resetButton.hidden = level === 0;
    status.innerHTML = describe(level);
    drawChart(level);
  }

  // Static parts of the budget bar: one tick per level and the fixed protocol.
  data.cost.slice(0, -1).forEach(cost => {
    const tick = document.createElement('span');
    tick.className = 'budget-tick';
    tick.style.left = `${100 * cost}%`;
    track.append(tick);
  });
  const fixed = document.createElement('span');
  fixed.className = 'budget-fixed';
  fixed.style.left = `${100 * data.fixedCost}%`;
  track.append(fixed);
  const fixedLabel = document.createElement('span');
  fixedLabel.style.left = `${100 * data.fixedCost}%`;
  fixedLabel.textContent = `Optimized fixed protocol, ${percent(data.fixedCost)}`;
  legend.append(fixedLabel);

  data.images.forEach((_, index) => {
    new Image().src = source(index);
    if (index <= data.stop) new Image().src = reconSource(index);
  });

  let level = 0;
  nextButton.addEventListener('click', () => {
    if (level < data.stop) { level += 1; render(level); }
  });
  resetButton.addEventListener('click', () => {
    level = 0;
    render(level);
    nextButton.focus();
  });
  render(level);
  walkthrough.hidden = false;
}

/* Copy button of the BibTeX entry. */
const copyButton = document.querySelector('#copy-citation');
const citation = document.querySelector('#bibtex');
const copyStatus = document.querySelector('#copy-status');

if (copyButton && citation && copyStatus) {
  copyButton.hidden = false;
  let resetStatus;

  copyButton.addEventListener('click', async () => {
    clearTimeout(resetStatus);
    try {
      await navigator.clipboard.writeText(citation.textContent.trim());
      copyStatus.textContent = 'BibTeX copied to clipboard.';
      copyButton.querySelector('span').textContent = 'Copied';
    } catch {
      const selection = window.getSelection();
      const range = document.createRange();
      range.selectNodeContents(citation);
      selection.removeAllRanges();
      selection.addRange(range);
      copyStatus.textContent = 'Citation selected. Press Ctrl+C or ⌘C to copy.';
    }
    resetStatus = setTimeout(() => {
      copyStatus.textContent = '';
      copyButton.querySelector('span').textContent = 'Copy BibTeX';
    }, 4000);
  });
}
