#!/usr/bin/env python3
"""Validace fotek v článcích. Spouštět z kořene public_html: python3 .claude/validace-fotek.py

Kontroluje u každého článku, který obsahuje .article-figure:
  - přesně 3× <figure class="article-figure">
  - 6 unikátních zdrojů (3 fotky × 600/1200), všechny soubory existují
  - type v <source> odpovídá příponě
  - <img> má width/height, neprázdný alt, loading="lazy", decoding="async"
  - figcaption obsahuje .fig-credit
  - všechny JSON-LD bloky jsou validní JSON
  - první JSON-LD blok má "image" jako pole se 4 položkami (og:image + 3 fotky)
  - width/height v HTML sedí na skutečné rozměry souboru
  - žádná fotka není na výšku
  - ve fotobance (assets/img/clanky, assets/img/plemena) není nepoužitý soubor
"""
import re, json, os, glob, subprocess, sys

TYPE_BY_EXT = {'webp': 'image/webp', 'jpg': 'image/jpeg', 'jpeg': 'image/jpeg', 'png': 'image/png'}


def main():
    files = [f for f in glob.glob('*.html') + glob.glob('blog/*.html')
             if 'article-figure' in open(f, encoding='utf-8').read()]
    used, problems = set(), []

    for f in sorted(files):
        h = open(f, encoding='utf-8').read()
        figs = re.findall(r'<figure class="article-figure">.*?</figure>', h, re.S)
        if len(figs) != 3:
            problems.append(f'{f}: {len(figs)}× figure (čekáno 3)')

        srcs = set()
        for fg in figs:
            for src in re.findall(r'(?:srcset|src)="(/assets/img/[^"]+)"', fg):
                srcs.add(src)
                used.add('.' + src)
                if not os.path.exists('.' + src):
                    problems.append(f'{f}: chybí soubor {src}')
            for src, typ in re.findall(r'<source (?:media="[^"]*" )?srcset="([^"]+)" type="([^"]+)"', fg):
                ext = src.rsplit('.', 1)[1].lower()
                if typ != TYPE_BY_EXT[ext]:
                    problems.append(f'{f}: type {typ} ≠ přípona .{ext} ({src})')
            img = re.search(r'<img [^>]*>', fg).group(0)
            if not (re.search(r'width="\d+"', img) and re.search(r'height="\d+"', img)):
                problems.append(f'{f}: img bez width/height')
            alt = re.search(r'alt="([^"]*)"', img)
            if not alt or not alt.group(1).strip():
                problems.append(f'{f}: prázdný alt')
            if 'loading="lazy"' not in img or 'decoding="async"' not in img:
                problems.append(f'{f}: chybí loading/decoding')
            if 'fig-credit' not in fg:
                problems.append(f'{f}: chybí fig-credit')
        if figs and len(srcs) != 6:
            problems.append(f'{f}: {len(srcs)} unikátních zdrojů (čekáno 6)')

        blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', h, re.S)
        for i, b in enumerate(blocks):
            try:
                d = json.loads(b)
            except Exception as e:
                problems.append(f'{f}: nevalidní JSON-LD blok {i}: {e}')
                continue
            if i == 0:
                im = d.get('image')
                if not isinstance(im, list) or len(im) != 4:
                    problems.append(f'{f}: schema image {im!r} (čekáno pole se 4 položkami)')
                else:
                    for u in im[1:]:
                        lp = '.' + u.split('darekpropsa.cz')[1]
                        if not os.path.exists(lp):
                            problems.append(f'{f}: schema odkazuje na neexistující {lp}')

        for m in re.finditer(r'<img src="(/assets/img/[^"]+)" width="(\d+)" height="(\d+)"', h):
            out = subprocess.run(['sips', '-g', 'pixelWidth', '-g', 'pixelHeight', '.' + m.group(1)],
                                 capture_output=True, text=True).stdout
            w = re.search(r'pixelWidth: (\d+)', out).group(1)
            hh = re.search(r'pixelHeight: (\d+)', out).group(1)
            if (w, hh) != (m.group(2), m.group(3)):
                problems.append(f'{f}: {m.group(1)} HTML {m.group(2)}×{m.group(3)} ≠ soubor {w}×{hh}')
            if int(hh) > int(w):
                problems.append(f'{f}: {m.group(1)} je na výšku')

    allimg = set(glob.glob('./assets/img/clanky/*') + glob.glob('./assets/img/plemena/*'))
    unused = sorted(allimg - used)

    print(f'Článků s fotkami: {len(files)}')
    print(f'Nepoužité soubory ve fotobance: {len(unused)}')
    for u in unused:
        print('   -', u)
    print(f'PROBLÉMY: {len(problems)}')
    for x in problems:
        print('   -', x)
    return 1 if (problems or unused) else 0


if __name__ == '__main__':
    sys.exit(main())
