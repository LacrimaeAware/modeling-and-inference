"""Render paired results directly from the archived counts at build time."""
import csv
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
