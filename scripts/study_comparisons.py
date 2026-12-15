"""Render paired results directly from the archived counts at build time."""
import csv
import json
from pathlib import Path
from statistics import mean

DATA = Path(__file__).resolve().parents[1] / "data"


def rows(path):
    with (DATA / path).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def cluster_plot():
    row, = rows("cluster-agreement.csv")
    parts = ['<figure class="agreement-plot"><figcaption>Mean adjusted Rand index on the same split</figcaption>']
    for title, key in (("Original responses", "repro_raw_mean"), ("Shared signal removed", "repro_res_mean")):
        value = float(row[key])
        parts.append(f'<div><span>{title}</span><span class="agreement-track" aria-hidden="true">'
                     f'<i style="width:{value:.4%}"></i></span><b>{value:.3f}</b></div>')
    parts.append('<small>Bars run from 0 (chance agreement) to 1 (identical groupings).</small></figure>')
    return "".join(parts)


def comparison(a, b, names, pairs):
    """Values and the plot use a common 0 to 100% scale."""
    out = [f'<table class="pair-chart"><thead><tr><th scope="col">{names}</th>'
           f'<th scope="col"><span class="pair-first">{a}</span></th>'
           f'<th scope="col"><span class="pair-last">{b}</span></th></tr></thead><tbody>']
    for label, x, y in pairs:
        low, high = sorted([x, y])
        style = (f'--start:{low:.4%};--end:{high:.4%};'
                 f'--first:{x:.4%};--last:{y:.4%}')
        plot = f'<span aria-hidden="true" class="pair-track" style="{style}"><i></i></span>'
        out.append(f'<tr><th scope="row"><div>{label}{plot}</div></th>'
                   f'<td>{x:.1%}</td><td>{y:.1%}</td></tr>')
    return ''.join(out) + '</tbody></table>'


def flips():
    tests = rows("shortcut-flips.csv")
    pairs = []
    for strength, label in [(3, 'Strong'), (2, 'Equal'), (1, 'Weak')]:
        group = [r for r in tests if int(r['class_strength']) == strength]
        rates = [mean(int(r[k])/int(r["eligible"]) for r in group)
                 for k in ("class_flips", "shortcut_flips")]
        pairs.append((label, *rates))
    return comparison('Class edit', 'Shortcut', 'Class signal', pairs)


def directions():
    scores = rows("benchmark-time-direction.csv")
    series = []
    for name, selection, label in [
        ('DREAM4', 'all_adjacent', 'DREAM4'),
        ('BoolODE', 'all_adjacent', 'BoolODE, all pairs'),
        ('BoolODE', 'strictly_increasing', 'BoolODE, ties excluded'),
    ]:
        group = [r for r in scores if r['dataset'] == name and r['pair_selection'] == selection]
        pairs = []
        for structure in dict.fromkeys(r['structure'] for r in group):
            subset = [r for r in group if r['structure'] == structure]
            rates = [mean(int(r[f"{side}_one_way_correct"])/int(r['one_way_pairs']) for r in subset)
                     for side in ('forward', 'reverse')]
            pairs.append((f'Net {structure}' if name == 'DREAM4' else structure.removeprefix('dyn-'), *rates))
        series.append(f'<section class="direction-panel"><h3>{label}</h3>' +
                      comparison('Forward', 'Reverse', 'Network', pairs) + '</section>')
    return ''.join(series)


def trial_counts():
    """One dot per simulated trial, grouped by outcome rather than trial order."""
    data = json.loads((DATA / "input-design.json").read_text(encoding="utf-8"))
    plots = []
    for key, label, identifier in [
        ("constant", "Constant input", "constant-count"),
        ("three_pulses", "Three pulses", "pulse-count"),
    ]:
        trials = {r["truth"]: r["correct"] for r in data["summary"]
                  if r["protocol"] == key and r["n"] == 100}
        curve = "M4 24H196" if key == "constant" else "M4 8H36V40H68V8H100V40H132V8H164V40H196"
        plots.append(f'<div class="trial-column" data-mrna="{trials["M2"]}" data-protein="{trials["M3"]}">'
                     f'<strong>{label}</strong><svg class="input-profile" viewBox="0 0 200 48" aria-hidden="true">'
                     '<path d="M4 40H196" stroke="#b8ceda" stroke-dasharray="3 4"/>'
                     f'<path class="signal" pathLength="1" d="{curve}" fill="none" stroke="currentColor" stroke-width="3"/></svg>')
        cells = []
        for i in range(100):
            state = "hit" if i < trials["M3"] else "miss"
            x, y = 10 + 20 * (i % 10), 10 + 20 * (i // 10)
            cells.append(f'<circle class="{state}" cx="{x}" cy="{y}" r="6.9"/>')
        plots.append('<svg aria-hidden="true" viewBox="0 0 200 200">' + ''.join(cells) + '</svg>'
                     f'<span id="{identifier}">{trials["M3"]} <small>/ 100</small></span></div>')
    return ''.join(plots)
