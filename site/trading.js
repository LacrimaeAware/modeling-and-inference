// All 251 points are precomputed from the two closed-form Gaussian expectations.
const figure = document.querySelector('.cost-lab');
const curves = JSON.parse(document.getElementById('cost-points').textContent);
const plot = figure.querySelector('.cost-plane');
const slider = document.getElementById('cost-sd');
const numbers = figure.querySelectorAll('dd');
const buttons = figure.querySelectorAll('[data-sd]');
const output = figure.querySelector('output');
const sentence = figure.querySelector('.cost-difference');

function update() {
  const i = Math.round(slider.valueAsNumber * 1000);
  const [fixed, randomized] = curves[i];
  const difference = randomized - fixed;
  plot.style.setProperty('--at', i * 100 / (curves.length - 1) + '%');
  plot.style.setProperty('--fixed', (0.2 - fixed) * 100 / 0.12 + '%');
  plot.style.setProperty('--random', (0.2 - randomized) * 100 / 0.12 + '%');
  output.value = slider.valueAsNumber.toFixed(3);
  numbers[0].textContent = fixed.toFixed(4);
  numbers[1].textContent = randomized.toFixed(4);
  const action = difference > 0 ? 'raises' : 'lowers';
  sentence.textContent = Math.abs(difference) < 0.00005
    ? 'The expected regrets are within 0.00005 of each other.'
    : 'Randomization ' + action + ' expected regret by ' + Math.abs(difference).toFixed(4) + '.';
  buttons.forEach((el) => el.setAttribute('aria-pressed', Number(el.dataset.sd) === slider.valueAsNumber));
}

slider.addEventListener('input', update);
buttons.forEach((el) => el.addEventListener('click', () => {
  slider.value = el.dataset.sd;
  update();
}));

function selectPoint(event) {
  const { left, width } = plot.getBoundingClientRect();
  slider.valueAsNumber = Math.round((event.clientX - left) / width * (curves.length - 1)) / 1000;
  update();
}
plot.addEventListener('pointerdown', (event) => {
  if (!event.isPrimary || event.button !== 0) return;
  plot.setPointerCapture(event.pointerId);
  selectPoint(event);
});
plot.addEventListener('pointermove', (event) => {
  if (plot.hasPointerCapture(event.pointerId)) selectPoint(event);
});
figure.querySelector('.cost-range').hidden = false;
update();
