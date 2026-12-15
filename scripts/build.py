"""Build the static portfolio without a frontend framework."""
from pathlib import Path
import shutil
import json
import html
import re
import sys
import markdown
import subprocess
from trading_figures import regret_chart, simulation_plot
from pixel_comparison import comparison
from study_comparisons import flips, directions, cluster_plot

ROOT=Path(__file__).resolve().parents[1]
SITE=ROOT/'site'
OUT=ROOT/'dist'
OUT.mkdir(exist_ok=True)
for path in SITE.iterdir():
    if path.is_file() and path.suffix!='.html': shutil.copyfile(path,OUT/path.name)
shutil.copytree(SITE/'assets',OUT/'assets',dirs_exist_ok=True)
maps=comparison(ROOT/'data', OUT/'assets/study-data.json')
(OUT/'assets/brightness-pixels.json').write_text(json.dumps(maps,separators=(',',':'),allow_nan=False),encoding='utf-8')
shutil.copytree(SITE/'vendor',OUT/'vendor',dirs_exist_ok=True)
shutil.copytree(ROOT/'data',OUT/'data',dirs_exist_ok=True)
(OUT/'scripts').mkdir(exist_ok=True)
for script in ('brightness_summary.py', 'shortcut_test.py', 'trading_costs.py'):
    shutil.copyfile(ROOT/'scripts'/script,OUT/'scripts'/script)
for name in ['DEVELOPMENT.md','PROVENANCE.md']:
    shutil.copyfile(ROOT/name,OUT/name)
preview=(ROOT/'README.md').read_text(encoding='utf-8').replace('](site/assets/','](assets/')
(OUT/'README.md').write_text(preview,encoding='utf-8')
titles={'index.html':'Modeling and Inference · LacrimaeAware','hidden-rates.html':'Biological mechanisms · Modeling and Inference',
        'gene-networks.html':'Gene-network recovery · Modeling and Inference','image-representations.html':'Image representations · Modeling and Inference',
        'trading-costs.html':'Trading costs · Modeling and Inference',
        'methods.html':'Methods & data · Modeling and Inference','readme.html':'GitHub README · Modeling and Inference'}

def typeset(content):
    pattern=r'<(div|span) class="(math-block|math-inline)" data-tex="([^"]+)"></\1>'
    matches=list(re.finditer(pattern,content))
    if not matches: return content
    expressions=[{'tex':html.unescape(m[3]),'display':m[1]=='div'} for m in matches]
    rendered=json.loads(subprocess.run(['node',str(ROOT/'scripts/render-math.cjs')],
        input=json.dumps(expressions),text=True,encoding='utf-8',capture_output=True,check=True).stdout)
    for match,body in reversed(list(zip(matches,rendered))):
        content=content[:match.start()]+f'<{match[1]} class="{match[2]}">{body}</{match[1]}>'+content[match.end():]
    return content

def wrap(content,title,base):
    cost_style = ''
    if '<!--trading-chart-->' in content or '<!--trading-preview-->' in content:
        cost_style = f'<link rel="stylesheet" href="{base}trading.css">'
        if '<!--trading-preview-->' in content:
            content = content.replace('<!--trading-preview-->',regret_chart(preview=True))
        else:
            content = content.replace('<!--trading-chart-->',regret_chart())
            content = content.replace('<!--trading-pairs-->',simulation_plot())
    description = ("How estimation errors change the choice between a fixed trading rule and randomization. Explore a Gaussian calculation and 960 paired simulations."
                   if 'id="cost-points"' in content else "Experiments with biological models, gene networks and image representations, with interactive figures and results.")
    content=typeset(content)
    pixel_style = '<link rel="stylesheet" href="../pixels.css">' if 'id="pixel-report"' in content else ''
    # Headline line breaks are hidden on phones; keep the words separated.
    content=re.sub(r'<br>(?=\S)', '<br> ', content)
    # Scientific figures can be opened at their original size on narrow screens.
    if re.search(r'<main class="[^\"]*\bnote\b',content):
        content=re.sub(r'(<figure>)(<img src="([^"]+)"[^>]*>)',r'\1<a href="\3" title="Open full-size figure">\2</a>',content)
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="{description}">
<meta name="color-scheme" content="light"><title>{html.escape(title)}</title><link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 40 40'%3E%3Crect width='40' height='40' rx='20' fill='%23252e30'/%3E%3Ctext x='20' y='28' text-anchor='middle' font-family='Georgia' font-size='29' fill='%23f5f3ec'%3Em%3C/text%3E%3C/svg%3E">
<link rel="stylesheet" href="{base}vendor/katex/katex.min.css"><link rel="stylesheet" href="{base}style.css"><link rel="stylesheet" href="{base}journal.css">{pixel_style}{cost_style}<script type="module" src="{base}app.js"></script><script type="module" src="{base}journal.js"></script></head>
<body data-base="{base}"><a class="skip" href="#main">Skip to content</a>
<header class="mast"><div class="mast-inner wrap"><a class="brand" href="{base}index.html"><svg width="28" height="30" viewBox="0 0 28 30" fill="none" stroke="currentColor" aria-hidden="true"><path d="M2 7 14 2l12 5-12 5zM2 14l12 5 12-5M2 21l12 5 12-5" stroke-width="1.7"/></svg>Modeling &amp; Inference</a><nav aria-label="Main navigation"><a href="{base}index.html#experiments">Experiments</a><a href="{base}methods.html">Methods & data</a></nav></div></header>
{content}
<footer class="footer"><div class="footer-inner wrap"><strong>LacrimaeAware</strong><div class="footer-right"><a href="https://github.com/LacrimaeAware/modeling-and-inference">GitHub repository</a></div></div></footer>
</body></html>'''

for path in SITE.glob('*.html'):
    if path.name=='readme.html': continue
    content=path.read_text(encoding='utf-8')
    (OUT/path.name).write_text(wrap(content,titles[path.name],'./'),encoding='utf-8')
(OUT/'studies').mkdir(exist_ok=True)
# Keep the overview and the detailed feedback study on the same input comparison.
overview=(SITE/'index.html').read_text(encoding='utf-8')
pulse=overview.split('<div class="experiment pulse-experiment">',1)[1].split('</section>',1)[0].strip()
pulse='<div class="experiment pulse-experiment">'+pulse.replace('src="assets/', 'src="../assets/')
for path in (SITE/'studies').glob('*.html'):
    content=path.read_text(encoding='utf-8')
    if path.name != 'trading-costs.html':
        content=content.replace('</main>', '<p class="source-note"><a href="../methods.html#ai-assistance">Project credits</a></p>\n</main>')
    content=content.replace('<!--shortcut-comparison-->',flips())
    content=content.replace('<!--direction-comparison-->',directions())
    content=content.replace('<!--cluster-plot-->',cluster_plot())
    content=content.replace('<!--pulse-comparison-->',pulse)
    (OUT/'studies'/path.name).write_text(wrap(content,titles[path.name],'../'),encoding='utf-8')
for source,target,title in [('README.md','readme.html','GitHub README'),('PROVENANCE.md','provenance.html','Data sources'),('DEVELOPMENT.md','development.html','Build the portfolio')]:
    body=markdown.markdown((ROOT/source).read_text(encoding='utf-8-sig'),extensions=['tables','fenced_code'])
    body=body.replace('src="site/assets/','src="assets/')
    body=re.sub(r'href="https://lacrimaeaware.github.io/modeling-and-inference/([^"]*)"',lambda m:'href="'+(m[1] or 'index.html')+'"',body)
    for md,page in [('README.md','readme.html'),('PROVENANCE.md','provenance.html'),('DEVELOPMENT.md','development.html')]:
        body=body.replace(f'href="{md}"',f'href="{page}"')
    body=body.replace('<table>','<div class="table-scroll"><table>').replace('</table>','</table></div>')
    (OUT/target).write_text(wrap('<main class="note readme-content" id="main"><a class="back" href="index.html">← Portfolio overview</a>'+body+'</main>',title+' · Modeling and Inference','./'),encoding='utf-8')
(OUT/'.nojekyll').touch()
if '--pages' in sys.argv:
    target=ROOT/'docs'
    if target.is_symlink() or (target.exists() and not (target/'.nojekyll').is_file()):
        raise RuntimeError('Pages target must be a generated docs directory.')
    shutil.copytree(OUT,target,dirs_exist_ok=True)
print(f'Built {len(list(OUT.rglob("*.html")))} pages in dist.')
