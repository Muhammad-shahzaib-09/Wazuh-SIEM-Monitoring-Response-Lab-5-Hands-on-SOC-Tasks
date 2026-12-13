#!/usr/bin/env python3
"""Converts every .md file to a styled .html page for GitHub Pages.
Run again after editing any .md:  pip install markdown && python3 build_docs.py"""
import re, glob, os, markdown
CSS = """:root{--bg:#0b1220;--card:#111a2e;--tx:#e6edf7;--mut:#93a4c0;--ac:#38bdf8;--bd:#223252;--code:#0a101d}
:root[data-theme=light]{--bg:#f4f7fb;--card:#fff;--tx:#14213d;--mut:#55678a;--ac:#0369a1;--bd:#d5deec;--code:#f1f5fb}
*{box-sizing:border-box}body{margin:0;font:16px/1.7 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;background:var(--bg);color:var(--tx)}
a{color:var(--ac)}.bar{position:sticky;top:0;display:flex;gap:16px;align-items:center;padding:10px 20px;background:var(--card);border-bottom:1px solid var(--bd);z-index:5}
.bar b{margin-right:auto}.bar a{text-decoration:none}.bar button{background:var(--bg);border:1px solid var(--bd);color:var(--tx);border-radius:8px;padding:3px 10px;cursor:pointer}
article{max-width:880px;margin:auto;padding:20px 20px 70px}h1{font-size:32px;line-height:1.2}h2{margin-top:38px;border-bottom:1px solid var(--bd);padding-bottom:6px}
img{max-width:100%;height:auto;border:1px solid var(--bd);border-radius:10px;display:block;margin:14px 0 4px}
pre{background:var(--code);border:1px solid var(--bd);border-radius:10px;padding:12px 14px;overflow-x:auto;font-size:13px;line-height:1.5}
code{font-family:ui-monospace,Consolas,monospace;font-size:.9em;background:var(--code);padding:1px 6px;border-radius:5px}pre code{background:none;padding:0}
table{display:block;overflow-x:auto;border-collapse:collapse;margin:14px 0}th,td{border:1px solid var(--bd);padding:8px 12px;text-align:left;vertical-align:top}th{background:var(--card)}
blockquote{margin:8px 0 18px;padding:8px 16px;border-left:4px solid #f59e0b;background:var(--card);border-radius:0 8px 8px 0;color:var(--mut)}blockquote p{margin:6px 0}
.sub{display:flex;gap:8px;flex-wrap:wrap;justify-content:center;padding:8px;border-bottom:1px solid var(--bd)}.sub a{padding:3px 12px;border:1px solid var(--bd);border-radius:99px;text-decoration:none;font-size:14px}.sub a.on{background:var(--ac);color:#04121f;border-color:var(--ac)}
@media print{.bar,.sub{display:none}body{background:#fff;color:#000}}
hr{border:0;border-top:1px solid var(--bd);margin:30px 0}"""
TPL = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · Wazuh SIEM Lab</title><link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><text y=%22.9em%22 font-size=%2290%22>🛡️</text></svg>">
<style>{css}</style></head><body><div class="bar"><b>🛡️ Wazuh SIEM Lab</b><a href="{up}index.html">← Home</a><a href="{up}index.html#tasks">Tasks</a><button id="t">🌓</button></div>{sub}
<article>{body}</article><script>var r=document.documentElement;try{var s=localStorage.getItem('theme');if(s)r.dataset.theme=s;else if(matchMedia('(prefers-color-scheme: light)').matches)r.dataset.theme='light'}catch(e){{}}
document.getElementById('t').onclick=function(){{var v=r.dataset.theme==='light'?'dark':'light';r.dataset.theme=v;try{{localStorage.setItem('theme',v)}}catch(e){{}}}}</script></body></html>"""
TPL = TPL.replace('{css}', '@@CSS@@')
for f in glob.glob('*.md') + glob.glob('tasks/*.md') + glob.glob('extras/*.md'):
    src = open(f, encoding='utf-8').read()
    html = markdown.markdown(src, extensions=['tables', 'fenced_code', 'toc', 'md_in_html', 'sane_lists'])
    html = re.sub(r'href="([^"#:]+)\.md(#[^"]*)?"', lambda m: 'href="%s.html%s"' % (m.group(1), m.group(2) or ''), html)
    title = (re.search(r'^#\s+(.+)$', src, re.M) or [0, f])[1] if re.search(r'^#\s+(.+)$', src, re.M) else f
    title = re.sub(r'[`*]|\s*<.*', '', title)
    sub = ''
    if f.startswith('tasks/'):
        sub = '<div class="sub">' + ''.join('<a href="%s"%s>Task %s</a>' % (os.path.basename(g)[:-3] + '.html', ' class="on"' if g == f else '', os.path.basename(g).split('-')[1]) for g in sorted(glob.glob('tasks/*.md'))) + '</div>'
    up = '../' if '/' in f else ''
    out = TPL.replace('{title}', title).replace('{up}', up).replace('{sub}', sub).replace('{body}', html).replace('@@CSS@@', CSS)
    out = out.replace('{{', '{').replace('}}', '}')
    open(f[:-3] + '.html', 'w', encoding='utf-8').write(out)
    print('built', f[:-3] + '.html')
