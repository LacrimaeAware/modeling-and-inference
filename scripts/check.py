"""Check the built site's local links, source images, and identity boundaries."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
import csv
from collections import defaultdict
from fractions import Fraction
from statistics import mean
from math import isclose, sqrt
import numpy as np
from PIL import Image
import json
import re
import hashlib
from brightness_summary import summarize

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'dist'
class Links(HTMLParser):
    def __init__(self): super().__init__(); self.links=[]; self.ids=set(); self.images=[]
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        if 'id' in d: self.ids.add(d['id'])
        if tag=='a' and 'href' in d:self.links.append(d['href'])
        if tag in ('img','script') and 'src' in d:self.links.append(d['src'])
        if tag=='link' and 'href' in d:self.links.append(d['href'])
        if tag=='img': self.images.append(d)
pages={}
for p in OUT.rglob('*.html'):
    parsed=Links();parsed.feed(p.read_text(encoding='utf-8'));pages[p.resolve()]=parsed
errors=[]
for p,parsed in pages.items():
    for target in parsed.links:
        u=urlsplit(target)
        if u.scheme or u.netloc:continue
        q=(p.parent/unquote(u.path)).resolve() if u.path else p
        if not q.exists():errors.append(f'Missing: {p.name}: {target}')
        if u.fragment and q in pages and u.fragment not in pages[q].ids:errors.append(f'Anchor: {p.name}: {target}')
    for im in parsed.images:
        if 'alt' not in im:errors.append(f'Missing alt: {p.name}')
    raw=p.read_text(encoding='utf-8')
    if re.search(r'C:[/\\]Users|PAPER_LEDGER',raw):errors.append(f'Private identity/context: {p.name}')
data=json.loads((OUT/'assets/study-data.json').read_text())
assert len(data['brightness'])==3 and all(len(s['samples'])==3 for s in data['brightness'])
assert data['benchmarks']['dream4']['count']==5 and data['benchmarks']['boolode']['count']==18
assert len(data['network']['rows'])==288
manifest=json.loads((ROOT/'data/manifest.json').read_text())
assert {r['file'] for r in manifest['files']}=={p.name for p in (ROOT/'data').iterdir() if p.is_file() and p.name!='manifest.json'},'Every included dataset must be recorded in the manifest.'
for row in manifest['files']:
    for folder in [ROOT/'data',OUT/'data']:
        assert hashlib.sha256((folder/row['file']).read_bytes()).hexdigest()==row['sha256'],row['file']
assert len(data['inputDesign']['traces'])==4
assert data['transfer']['trained_affine_group']['max']<.008
preview=re.search(r'!\[[^\]]+\]\(([^)]+)\)',(OUT/'README.md').read_text(encoding='utf-8'))
assert preview and (OUT/preview[1]).is_file(), 'Generated Markdown preview is missing'
script=Path('scripts/brightness_summary.py')
assert (OUT/script).read_bytes()==(ROOT/script).read_bytes(), 'Stale brightness script'
results=summarize(OUT/'data/brightness-transfer.csv')
inside,outside=results['within_training_intensity'],results['outside_training_intensity']
study=(OUT/'studies/image-representations.html').read_text(encoding='utf-8')
section=study.split('Does the edit improve the reconstructed image?</h3>')[1].split('</section>')[0]
assert re.findall(r'<strong>([^<]+)</strong>',section)==[
    f'{outside[2]} of {outside[3]}', f'{inside[0]:.3f}', f'{outside[0]:.3f}',
    f'{inside[1]:.3f}', f'{outside[1]:.3f}'
], 'Brightness study numbers differ from the saved errors'
for group in (results['below_range'], inside, results['above_range']):
    assert f'<td>{group[0]:.3f}</td><td>{group[2]} of {group[3]}</td>' in section

pixels=json.loads((OUT/'assets/brightness-pixels.json').read_text())
assert len(pixels['samples']) == 9 and len(pixels['points']) == 36
for i, expected in enumerate([(9,9),(18,7),(9,7)]):
    group = [p for p in pixels['points'] if p['group']==i]
    assert (len(group),sum(point['delta']>0 for point in group)) == expected

# The gallery uses nine saved examples, separate from the larger transfer test.
for run in data['brightness']:
    with np.load(OUT/'data'/f"brightness-seed-{run['seed']}.npz") as images:
        for i, sample in enumerate(run['samples']):
            scaled = 1.5 * images['ratio_unchanged'][i]
            target = images['ratio_target'][i]
            assert isclose(sample['scaledMse'], np.mean((scaled-target)**2))
            assert isclose(sample['exampleMse'], np.mean((images['ratio_prediction'][i]-target)**2))
            sample_map = pixels['samples'][3*run['seed']+i]
            for field, array in [('pixel',scaled),('code',images['ratio_prediction'][i])]:
                error = np.mean((array-target)**2,axis=2).ravel()
                np.testing.assert_allclose(sample_map[field],error,rtol=1e-6,atol=1e-12)
            expected = np.round(np.clip(scaled, 0, 1) * 255).astype(np.uint8)
            with Image.open(OUT/'assets'/sample['images']['ratio_scaled']) as display:
                assert np.array_equal(expected, np.asarray(display))

def records(name):
    with (OUT/'data'/name).open(encoding='utf-8-sig', newline='') as source:
        return list(csv.DictReader(source))

latent = defaultdict(dict)
for row in records('brightness-transfer.csv'):
    if row['encoder'] == 'trained':
        key = row['seed'], row['source_level'], row['ratio']
        latent[key][row['method']] = float(row['latent_relative_squared_error'])
assert len(latent) == 36 and all(v['affine_group'] < v['shared_shift'] for v in latent.values())

splits = json.loads((OUT/'data/classification.json').read_text())['records']
assert len(splits) == 20
for split in splits:
    ids = [split[key+'_image_ids'] for key in ('train', 'validation', 'test')]
    assert len(set().union(*ids)) == sum(map(len, ids))
    truth = split['test_labels']
    for method, pred in split['test_predictions'].items():
        score = mean(y == t for y,t in zip(pred, truth, strict=True))
        assert isclose(score, split['accuracy'][method])
    change = split['accuracy']['remove subspace'] - split['accuracy']['nearest mean']
    assert (change > 0 if split['regime'] == 'correlated' else change < 0)

direction = defaultdict(list)
for row in records('benchmark-time-direction.csv'):
    direction[row['dataset'], row['pair_selection']].append(row)
network = (OUT/'studies/gene-networks.html').read_text(encoding='utf-8')
for (dataset, selection), rows in direction.items():
    ap = [mean(float(r[f'{side}_directed_ap']) for r in rows) for side in ('forward', 'reverse')]
    # Count orientations using fractions so exact structure-level ties stay ties.
    accuracy = [[Fraction(int(r[f'{side}_one_way_correct']), int(r['one_way_pairs']))
                 for r in rows] for side in ('forward', 'reverse')]
    forward, backward = (float(mean(col)) for col in accuracy)
    assert f'<td>{ap[0]:.3f} → {ap[1]:.3f}</td><td>{forward:.0%} → {backward:.0%}</td>' in network
    if dataset == 'BoolODE':
        structures = defaultdict(list)
        for r, a, b in zip(rows, *accuracy, strict=True):
            structures[r['structure']].append(a-b)
        assert len(structures) == 6 and all(len(g) == 3 for g in structures.values())
        wins = sum(mean(g)>0 for g in structures.values())
        assert wins == (2 if selection == 'all_adjacent' else 6)
        assert f'<strong>{wins} of 6</strong>' in network

# Matched tests take one rate per seed, with both edits on identical cases.
shortcut = records('shortcut-flips.csv')
assert len(shortcut) == 150
for level in ('3', '2', '1'):
    group = [r for r in shortcut if r['class_strength'] == level]
    assert len(group) == 50 and {int(r['seed']) for r in group} == set(range(50))
    assert all(0 < int(r['eligible']) <= 200 for r in group)
    for field in ('class_flips', 'shortcut_flips'):
        assert all(0 <= int(r[field]) <= int(r['eligible']) for r in group)
        rate = mean(int(r[field])/int(r['eligible']) for r in group)
        assert f'<td>{rate:.1%}</td>' in study
assert (OUT/'scripts/shortcut_test.py').read_bytes() == (ROOT/'scripts/shortcut_test.py').read_bytes()
agreement, = records('cluster-agreement.csv')
assert int(agreement['n_genes']) == 651
before, after = (float(agreement[field]) for field in ('repro_raw_mean','repro_res_mean'))
assert f"<strong>{before:.3f} to {after:.3f}</strong>" in network
assert isclose(after - before, float(agreement['repro_gain_mean']))
assert isclose(float(agreement['frac_residual_wins']),5/15) and '5 of 15' in network
assert network.count('class="direction-panel"') == 3
assert network.count('class="pair-track"') == 5 + 6 + 6
print('Verified the 150 shortcut tests, 17 network comparisons and cluster summary.')

rates = (OUT/'studies/hidden-rates.html').read_text(encoding='utf-8')
methods = (OUT/'methods.html').read_text(encoding='utf-8')
selections = json.loads((OUT/'data/input-design.json').read_text())['summary']
traces = data['inputDesign']['traces']
for trace in traces:
    assert sum((end-start)*v for start,end,v in zip(trace['edges'][:-1],trace['edges'][1:],trace['levels'],strict=True)) == trace['dose'] == 300
    gaps = [100*abs(a-b)/trace['reference_peak'] for a,b in zip(trace['protein'],trace['rivalProtein'],strict=True)]
    assert len(gaps) == len(trace['t'])
    expected = {('M2','constant'):1.1, ('M3','constant'):0.8, ('M2','three_pulses'):19.4, ('M3','three_pulses'):7.2}
    assert round(max(gaps),1) == expected[trace['truth'],trace['protocol']]
for row in selections:
    count = f"{row['correct']} / {row['n']}"
    assert count in methods
    if row['n'] == 100:
        assert count in rates
        z = 1.96
        n, probability = row['n'], row['correct'] / row['n']
        denominator = 1 + z*z/n
        center = (probability + z*z/(2*n)) / denominator
        half = z * sqrt(probability * (1-probability)/n + z*z/(4*n*n)) / denominator
        bounds = f'{100*(center-half):.1f}–{100*(center+half):.1f}%'.replace('100.0%', '100%')
        assert f'<td>{count}</td><td>{bounds}</td>' in methods
print('Saved-result checks passed: 9 decoded comparisons, 36 transfer conditions, '
      '20 digit splits, 41 time-order rows and 12 selection counts.')
for p in (ROOT/'data').glob('*.json'):
    assert not re.search(r'C:[/\\]Users',p.read_text()),p.name
assert not errors,'\n'.join(errors)
print(f'{len(pages)} HTML pages: local links, anchors, image descriptions and identity checks passed.')
print(f"{len(manifest['files'])} data files match their recorded fingerprints.")

# Independently integrate the clipped decision on each side of its breakpoints.
from math import exp, pi
from scipy.integrate import quad

trading = (OUT/'studies/trading-costs.html').read_text(encoding='utf-8')
assert (OUT/'scripts/trading_costs.py').read_bytes() == (ROOT/'scripts/trading_costs.py').read_bytes()
points = json.loads(trading.split('id="cost-points">')[1].split('</script>')[0])
assert len(points) == 251
for step, expected in enumerate(points):
    sd = step / 1000
    def integrand(z, random):
        estimate = 0.1 + sd * z
        p = min(1, max(0, estimate)) if random else float(estimate > 0.5)
        return max(0.1*(1-p), 0.9*p) * exp(-z*z/2) / sqrt(2*pi)
    cuts = [u/sd for u in (-0.1, 0, 0.4, 0.9) if sd and abs(u/sd)<12]
    direct = [quad(integrand, -12, 12, args=(random,), points=cuts, epsabs=1e-12)[0]
              for random in (False, True)]
    np.testing.assert_allclose(expected, direct, rtol=0, atol=6e-10)
scores = defaultdict(dict)
for row in records('trading-regret.csv'):
    pair = float(row['fixed']), float(row['randomized'])
    scores[row['scenario']][row['seed']] = pair
assert len(scores)==4 and all(len(v)==240 for v in scores.values())
wins = []
for group, pairs in scores.items():
    fixed, randomized = np.array(list(pairs.values())).T * 1000
    change = randomized - fixed
    if change.mean() < 0:
        wins.append(group)
    half = 1.96*change.std(ddof=1)/sqrt(len(change))
    assert f'<td>{fixed.mean():.3f}</td><td>{randomized.mean():.3f}</td>' in trading
    assert f'<td>{change.mean():+.3f}</td><td>{change.mean()-half:+.3f} to {change.mean()+half:+.3f}</td>' in trading
assert wins == ['independent_cost']
print('Verified 502 Gaussian expectations by integration and 960 paired simulations against their displayed summaries.')
