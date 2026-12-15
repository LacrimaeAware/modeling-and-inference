"""Pre-render the regret charts and accessible text for the two study pages."""
import json
from trading_costs import curves, paired_summary


def regret_chart(preview=False):
    rows = curves()
    sd, fixed, randomized = rows[200]

    def y(v):
        return (0.2 - v) / 0.12 * 100

    def path(index):
        return "M" + " ".join(f"{i * 2},{y(row[index]) * 2.5:.3f}" for i, row in enumerate(rows))

    yticks = "".join(f'<span style="top:{i / 3 * 100:.4f}%">{v:.2f}</span>'
                     for i, v in enumerate([.20, .16, .12, .08]))
    xticks = "".join(f'<span style="left:{i*20}%">{v:.2f}</span>'
                     for i, v in enumerate([0, .05, .1, .15, .2, .25]))
    chart = f'''<div class="cost-chart">
      <div class="cost-title">Expected worst-case regret <span>Lower is better</span></div>
      <div class="cost-key"><span>Fixed rule</span><span>Randomized choice</span></div>
      <div class="cost-plane" role="img" aria-label="The randomized choice starts at 0.090, below the fixed rule at 0.100. Its regret curve crosses above the fixed rule near a noise level of 0.025." style="--at:{sd*400:g}%;--fixed:{y(fixed):.5f}%;--random:{y(randomized):.5f}%">
        <div class="cost-y">{yticks}</div>
        <div class="cost-x">{xticks}</div>
        <svg viewBox="0 0 500 250" preserveAspectRatio="none" aria-hidden="true">
          <path class="cost-single" d="{path(1)}" />
          <path class="cost-draw" d="{path(2)}" />
        </svg>
        <div class="cost-mark"><i></i><i></i></div>
      </div>
      <div class="cost-axis">Standard deviation of the payoff estimate</div>
    </div>'''
    if preview:
        return chart
    points = json.dumps([[round(a, 9), round(b, 9)] for _, a, b in rows], separators=(',', ':'))
    return f'''<div class="cost-lab">
    {chart}
    <div class="cost-controls">
      <div class="cost-range" hidden>
        <label for="cost-sd">Estimation noise <output for="cost-sd">{sd:.3f}</output></label>
        <input type="range" min="0" max="0.25" step="0.001" value="{sd}" id="cost-sd">
        <div class="cost-presets"><button type="button" data-sd="0">None</button><button type="button" data-sd="0.02">Low</button><button type="button" data-sd="0.2" aria-pressed="true">High</button></div>
      </div>
      <noscript>At a noise level of {sd:.3f}</noscript>
      <div aria-live="polite" aria-atomic="true">
        <dl class="cost-values"><div><dt>Fixed rule</dt><dd>{fixed:.4f}</dd></div>
        <div><dt>Randomized choice</dt><dd>{randomized:.4f}</dd></div></dl>
        <p class="cost-difference">Randomization raises expected regret by {randomized-fixed:.4f}.</p>
      </div>
    </div></div>
    <script type="application/json" id="cost-points">{points}</script>'''


def simulation_plot():
    def x(v):
        return (v + 0.25) / 0.75 * 100

    body, table = [], []
    for label, fixed, randomized, diff, low, high in paired_summary():
        color = "blue" if diff > 0 else "rust"
        body.append(f'''<div class="pair-line"><b>{label}</b>
            <div class="pair-scale" aria-hidden="true">
            <span style="left:{x(low):.4f}%;width:{x(high)-x(low):.4f}%;color:var(--{color})"></span></div>
            <strong>{diff:+.3f}</strong></div>''')
        table.append(f'''<tr><th scope="row">{label}</th><td>{fixed:.3f}</td><td>{randomized:.3f}</td>
          <td>{diff:+.3f}</td><td>{low:+.3f} to {high:+.3f}</td></tr>''')
    return f'''<figure class="trading-pairs">
      <div class="cost-title">Change in mean worst-case regret <span>Randomized minus fixed, × 1,000</span></div>
      <div class="pair-labels"><span>Randomized lower</span><span>Fixed lower</span></div>
      {"".join(body)}
      <figcaption>Each dot shows the mean of 240 paired differences. Lines give approximate 95% intervals for simulation noise. With costs linked to the signal, the interval crosses zero.</figcaption>
      </figure>
      <details class="method-details"><summary>Mean scores and paired differences</summary>
      <div class="table-scroll"><table><thead><tr><th>Setting</th><th>Fixed</th><th>Randomized</th><th>Change</th><th>95% interval</th></tr></thead>
      <tbody>{"".join(table)}</tbody></table></div>
      <p>All scores are multiplied by 1,000. The interval is the mean paired difference plus or minus 1.96 times its standard error across runs. It applies to each setting separately.</p>
      </details>'''
