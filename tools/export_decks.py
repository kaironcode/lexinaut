#!/usr/bin/env python3
"""Export LexiNaut decks (Word Lexicon levels + Philosophy Lexicon) into an indexed folder."""
import csv, json, re, shutil, subprocess, sys, datetime
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else '/mnt/user-data/outputs/LexiNaut')
if OUT.exists():
    shutil.rmtree(OUT)
OUT.mkdir(parents=True)
today = datetime.date.today().isoformat()

LEVELS = ['beginner', 'intermediate', 'advanced', 'sophisticated', 'esoteric']
POS = {'noun': 'noun', 'verb': 'verb', 'adj': 'adjective', 'adv': 'adverb'}

# ---------- Word Lexicon ----------
wl = OUT / 'Word Lexicon'
(wl / 'Levels').mkdir(parents=True)
counts, inrun = {}, {}
for i, lvl in enumerate(LEVELS, 1):
    d = json.load(open(SITE / f'pack/level-{lvl}.json'))
    rows = []
    for w in d['words']:
        wid, lemma, pos = w[0], w[1], w[2]
        senses = w[9]
        main = w[8] if isinstance(w[8], int) and 0 <= w[8] < len(senses) else 0
        s = senses[main]
        gloss = s[1]
        ex = s[4][0][0] if s[4] else ''
        syn = ', '.join(x[0] for x in s[5][:5])
        in_run = 'yes' if (len(w) < 15 or w[14] is not False) else 'no'
        rows.append((lemma, POS.get(pos, pos), gloss, syn, ex, in_run))
    rows.sort(key=lambda r: (r[0].lower(), r[1]))
    counts[lvl] = len(rows)
    inrun[lvl] = sum(r[5] == 'yes' for r in rows)
    with open(wl / 'Levels' / f'{i} {lvl.capitalize()}.csv', 'w', newline='', encoding='utf-8') as f:
        cw = csv.writer(f)
        cw.writerow(['Word', 'Part of speech', 'Definition', 'Synonyms', 'Example', 'In runs'])
        cw.writerows(rows)

coll = json.load(open(SITE / 'pack/collections.json'))['collections']
with open(wl / 'Collections.csv', 'w', newline='', encoding='utf-8') as f:
    cw = csv.writer(f)
    cw.writerow(['Collection', 'Kind', 'Description', 'Words'])
    for c in sorted(coll, key=lambda c: (c.get('kind', ''), c['title'])):
        cw.writerow([c['title'], c.get('kind', ''), c.get('description', ''),
                     ', '.join(x.split(':')[1] for x in c['wordIds'])])

total = sum(counts.values())
lines = [f'# Word Lexicon', '', f'{total:,} words in five levels, plus {len(coll):,} themed collections. Exported {today}.', '',
         '| # | Level | Words | In runs | File |', '|---|---|---|---|---|']
for i, lvl in enumerate(LEVELS, 1):
    fn = f'{i} {lvl.capitalize()}.csv'
    lines.append(f'| {i} | {lvl.capitalize()} | {counts[lvl]:,} | {inrun[lvl]:,} | [Levels/{fn}](<Levels/{fn}>) |')
lines += ['', f'- [Collections.csv](Collections.csv): themed word collections ({len(coll):,}).', '',
          'Each level file lists, A to Z: the word, its part of speech, the definition the game asks, up to five synonyms, an example sentence, and whether the word is used in runs ("no" = Library only: its definition does not pin the word down well enough to play). Open them in Numbers or Excel.']
(wl / 'INDEX.md').write_text('\n'.join(lines) + '\n')

# ---------- Philosophy Lexicon ----------
mod = SITE / 'assets/philosophers-lc0VBFPh.js'
data = json.loads(subprocess.check_output(['node', '-e',
    f"import('{mod}').then(m=>process.stdout.write(JSON.stringify(m.default)))"]))
phils, concepts = data['philosophers'], {c['id']: c for c in data['concepts']}
GROUPS = {'greek': 'Ancient Greece', 'chinese': 'Ancient China', 'hellenistic': 'Hellenistic and Roman',
          'late-antique': 'Late Antiquity', 'indian': 'India and Japan', 'islamic': 'Islamic philosophy',
          'jewish': 'Jewish philosophy', 'scholastic': 'Medieval scholasticism', 'early-modern': 'Early modern',
          'enlightenment': 'Enlightenment', 'nineteenth': 'Nineteenth century', 'existential': 'Existentialism',
          'pragmatist': 'Pragmatism', 'continental': 'Continental philosophy', 'analytic': 'Analytic philosophy',
          'political': 'Moral and political philosophy'}
pl = OUT / 'Philosophy Lexicon'
(pl / 'Philosophers').mkdir(parents=True)

def life(p):
    return f"{p.get('born','?')}–{p['died']}" if p.get('died') else f"born {p.get('born','?')}"

def paras(x):
    return '\n\n'.join(x) if isinstance(x, list) else (x or '')

def slug(s):
    return re.sub(r'[\\/:*?"<>|]', '', s)

index_rows = []
for n, p in enumerate(phils, 1):
    fn = f'{n:03d} {slug(p["name"])}.md'
    out = [f'# {p.get("fullName") or p["name"]}', '',
           f'**{life(p)}** · {GROUPS.get(p.get("group"), p.get("group",""))}' +
           (f' · {p["tradition"]}' if p.get('tradition') else ''), '']
    out += ['## Overview', '', paras(p.get('overview')), '']
    if p.get('quotes'):
        out += ['## Quotes', ''] + [f'> {q["text"]}  \n> — {q.get("source","")}\n' for q in p['quotes']]
    out += ['## Concepts', '']
    titles = []
    for k, cid in enumerate(p['concepts'], 1):
        c = concepts.get(cid)
        if not c:
            continue
        titles.append(c['title'])
        out += [f'### {k}. {c["title"]}', '', '**The riddle**', '', paras(c.get('prompt')), '']
        st = c.get('statement') or {}
        if st.get('text'):
            out += [f'> {st["text"].strip()}  \n> — {st.get("source","")}', '']
        for label, key in [('Meaning', 'meaning'), ('Interpretations', 'interpretations'),
                           ('Context', 'context'), ('Contrast', 'contrast')]:
            if c.get(key):
                out += [f'**{label}**', '', paras(c[key]), '']
        for l in c.get('links', []):
            out.append(f'- [{l["label"]}]({l["url"]})')
        out.append('')
    links = p.get('links', [])
    if links:
        out += ['## Further reading', ''] + [f'- [{l["label"]}]({l["url"]})' for l in links]
    (pl / 'Philosophers' / fn).write_text('\n'.join(out) + '\n')
    index_rows.append((n, p, fn, titles))

lines = ['# Philosophy Lexicon', '', f'{len(phils)} of 100 philosophers, five concepts each. Exported {today}.', '']
cur = None
for n, p, fn, titles in index_rows:
    g = GROUPS.get(p.get('group'), p.get('group'))
    lines.append(f'{n}. [{p["name"]}](<Philosophers/{fn}>) ({life(p)}, {g}): ' + '; '.join(titles))
(pl / 'INDEX.md').write_text('\n'.join(lines) + '\n')

# ---------- Raw game data ----------
raw = OUT / 'Game data (raw)'
raw.mkdir()
shutil.copytree(SITE / 'pack', raw / 'word-pack')
shutil.copy(mod, raw / 'philosophers.js')
shutil.copytree(SITE / 'philosophers-src', raw / 'philosophers-src')

# ---------- Top index ----------
(OUT / 'INDEX.md').write_text(f'''# LexiNaut

Everything in the game's decks, exported {today}. Play it at https://kaironcode.github.io/lexinaut/

| Folder | What's in it |
|---|---|
| [Word Lexicon](<Word Lexicon/INDEX.md>) | {total:,} words in five level files (CSV), plus {len(coll):,} collections |
| [Philosophy Lexicon](<Philosophy Lexicon/INDEX.md>) | {len(phils)} philosophers, one readable file each with their five concepts |
| Game data (raw) | The exact files the app loads (word pack JSON, philosopher module) and the philosopher YAML sources |

The source of truth is the GitHub repository kaironcode/lexinaut; this folder is a snapshot.
''')
print(total, len(coll), len(phils))
