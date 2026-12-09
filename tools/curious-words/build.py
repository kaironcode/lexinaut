#!/usr/bin/env python3
"""Add curated 'curious words' (apricity, petrichor, ultracrepidarian, ...) to the pack.

Inputs (this folder):
  include.txt          curated words missing from the pack (Wiktionary spelling)
  kaikki_source.json   their Wiktextract entries (kaikki.org per-word jsonl, en only)
  overrides.json       {word: {"pos":..., "gloss":..., "sense": n}} game-sense fixes
  present.txt          curious words already in the pack: put in runs + collection
Idempotent: re-running removes the words it added before and rebuilds them.
Usage: python3 tools/curious-words/build.py [--dry]
"""
import json, re, sys, hashlib, os
from wordfreq import zipf_frequency

HERE = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.join(HERE, '..', '..', 'pack')
LEVELS = ['beginner', 'intermediate', 'advanced', 'sophisticated', 'esoteric']
DRY = '--dry' in sys.argv
COLL_ID = 'c:topic-curious'
REG_OK = {'ergative', 'figuratively', 'transitive', 'poetic', 'countable', 'intransitive', 'formal',
          'literary', 'informal', 'colloquial', 'humorous', 'uncountable', 'archaic', 'obsolete',
          'rare', 'dialectal', 'slang', 'neologism', 'nonstandard'}
BAD_TAGS = {'form-of', 'alt-of', 'plural-only', 'vulgar', 'offensive', 'misspelling', 'abbreviation',
            'no-gloss'}
BAD_GLOSS = re.compile(r'^(Alternative|Obsolete (spelling|form)|Archaic (spelling|form)|Misspelling|'
                       r'plural of|present participle|past participle|simple past|third-person|'
                       r'Ellipsis of|Initialism|Abbreviation|Nonstandard (spelling|form)|'
                       r'Eye dialect|Pronunciation spelling|US standard form)', re.I)

def load(p): return json.load(open(p, encoding='utf-8'))
def dump(o, p):
    if DRY: return
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(o, f, ensure_ascii=False, separators=(',', ':'))

src = load(os.path.join(HERE, 'kaikki_source.json'))
include = open(os.path.join(HERE, 'include.txt')).read().split()
over = load(os.path.join(HERE, 'overrides.json'))
present = [l.split('#')[0].strip() for l in open(os.path.join(HERE, 'present.txt'))]
present = [p for p in present if p]
added_log = os.path.join(HERE, 'added_ids.json')
prev_added = set(load(added_log)) if os.path.exists(added_log) else set()

packs = {L: load(os.path.join(PACK, f'level-{L}.json')) for L in LEVELS}
search = load(os.path.join(PACK, 'search.json'))
colls = load(os.path.join(PACK, 'collections.json'))
meta = load(os.path.join(PACK, 'meta.json'))

# drop what a previous run added
for L in LEVELS:
    p = packs[L]
    p['words'] = [w for w in p['words'] if w[0] not in prev_added]
    p['families'] = [f for f in p['families'] if not (set(f[3]) & prev_added)]
search['rows'] = [r for r in search['rows'] if r[0] not in prev_added]
colls['collections'] = [c for c in colls['collections'] if c['id'] != COLL_ID]

by_lemma = {}
for L in LEVELS:
    for w in packs[L]['words']:
        by_lemma.setdefault(w[1].lower(), []).append((w[0], w[2], L))
langs = set()
for L in LEVELS:
    for w in packs[L]['words']:
        if w[12]: langs.update(w[12][1])
lang_re = re.compile(r'\b(' + '|'.join(sorted(map(re.escape, langs), key=len, reverse=True)) + r')\b')
level_zipfs = {L: sorted(w[4] for w in packs[L]['words']) for L in LEVELS}

def tidy(g):
    g = re.sub(r'^\((obsolete|archaic|rare)\)\s*', '', g.strip())
    g = re.sub(r'^Synonym of ', '', g)
    g = g.rstrip(' .')
    return g[:1].upper() + g[1:]
def sid(wid, gloss): return 's:' + hashlib.sha1((wid + '|' + gloss).encode()).hexdigest()[:12]
def last_gloss(s):
    g = s.get('glosses') or s.get('raw_glosses') or []
    return g[-1].strip() if g else ''
def highlight(text, lemma):
    m = re.search(r'(?<![^\W\d_])' + re.escape(lemma[:max(4, len(lemma) - 3)]) + r'[^\W\d_\s-]*', text, re.I)
    if not m and '-' in lemma:
        m = re.search(re.escape(lemma), text, re.I)
    return [m.start(), m.end()] if m else None
def target(term, pos):
    c = by_lemma.get(term.lower(), [])
    for wid, p, _ in c:
        if p == pos: return wid
    return None
def regs(tags):
    out = []
    for t in tags or []:
        if t in REG_OK and t not in out: out.append(t)
    return out

new_rows, report, added = {L: [] for L in LEVELS}, [], []
for word in include:
    ents = src[word]
    o = over.get(word, {})
    pos = o.get('pos') or next((e['pos'] for e in ents
                                if any(not (set(s.get('tags', [])) & BAD_TAGS) and not BAD_GLOSS.match(last_gloss(s))
                                       and last_gloss(s) for s in e['senses'])), ents[0]['pos'])
    pe = [e for e in ents if e['pos'] == pos]
    senses, seen = [], set()
    for e in pe:
        for s in e['senses']:
            g = last_gloss(s)
            if not g or g in seen or set(s.get('tags', [])) & BAD_TAGS or BAD_GLOSS.match(g):
                continue
            seen.add(g); senses.append((e, s, g))
    if not senses and not o.get('gloss'):
        report.append(f'SKIP {word}: no usable sense'); continue
    gi = o.get('sense', 0)
    if o.get('match'):
        gi = next((i for i, (_, _, g) in enumerate(senses) if o['match'] in g), None)
        if gi is None: sys.exit(f'no sense matching {o["match"]!r} for {word}: {[g for *_, g in senses]}')
        if gi >= 6: senses.insert(0, senses.pop(gi)); gi = 0
    senses = senses[:6]
    wid = f'w:{word}:{pos}'
    sense_rows = []
    for i, (e, s, g) in enumerate(senses or [(pe[0], {}, o['gloss'])]):
        gloss = o['gloss'] if (i == gi and o.get('gloss')) else tidy(g)
        exs = []
        for x in s.get('examples', []):
            t = (x.get('text') or '').strip()
            if not t or len(t) > 320: continue
            h = highlight(t, word)
            if h is None: continue
            kind = 'usage' if x.get('type') == 'example' else 'quotation'
            exs.append([t, kind, x.get('ref'), h])
            if len(exs) >= 3: break
        syn_src = list(s.get('synonyms', []))
        if i == gi:
            syn_src += [y for y in (e.get('synonyms') or []) if not y.get('sense')]
        syns, sseen = [], set()
        for y in syn_src:
            t = (y.get('word') or '').strip()
            if not t or t.lower() == word.lower() or t.lower() in sseen or 'vulgar' in (y.get('tags') or []): continue
            sseen.add(t.lower())
            syns.append([t, target(t, pos), ' ' not in t, True, round(zipf_frequency(t, 'en'), 2)])
            if len(syns) >= 8: break
        ants = []
        for y in s.get('antonyms', []):
            t = (y.get('word') or '').strip()
            if t: ants.append([t, target(t, pos), ' ' not in t, True, round(zipf_frequency(t, 'en'), 2)])
        sense_rows.append([sid(wid, gloss), gloss, regs(s.get('tags')), None, exs, syns, ants[:6]])
    if gi >= len(sense_rows): gi = 0
    # forms
    forms, fseen = [], {word}
    for e in pe:
        for f in e.get('forms') or []:
            t, tags = f.get('form', ''), f.get('tags', [])
            if not t or t in fseen or set(tags) & {'table-tags', 'inflection-template', 'canonical', 'romanization', 'class'}: continue
            if not re.fullmatch(r"[\w' -]+", t): continue
            fseen.add(t); forms.append([t, [x for x in tags if x != 'error-unknown-tag']])
    forms = forms[:8]
    et = next((e.get('etymology_text') for e in pe if e.get('etymology_text')), None)
    ety = None
    if et:
        ol = []
        for m in lang_re.finditer(et):
            if m.group(1) not in ol: ol.append(m.group(1))
        ety = [et.strip(), ol[:4]]
    prons, pseen = [], set()
    for e in pe:
        for snd in e.get('sounds') or []:
            ipa = snd.get('ipa')
            if not ipa or ipa in pseen: continue
            tg = set(snd.get('tags', []))
            reg = 'uk' if tg & {'UK', 'Received-Pronunciation'} else 'us' if tg & {'US', 'General-American'} else 'general'
            pseen.add(ipa); prons.append([ipa, reg])
    prons = prons[:4]
    z = round(zipf_frequency(word, 'en'), 2)
    level = o.get('level') or ('esoteric' if z < 2.8 else 'sophisticated')
    zs = level_zipfs[level]
    diff = round(sum(1 for v in zs if v >= z) / len(zs), 4)
    has_proper = any(y[2] for y in sense_rows[gi][5])
    row = [wid, word, pos, diff, z, word[0].isupper(), has_proper, f'f:{word}', gi, sense_rows,
           [], forms, ety, prons, True]
    new_rows[level].append(row)
    added.append(wid)
    gl = sense_rows[gi][1]
    flag = ' !!NAMES-WORD' if re.search(re.escape(word[:max(4, len(word) - 3)]), gl, re.I) else ''
    report.append(f'{level[:4]} {word} [{pos}] {gl}{flag}')

# write levels, families, search
srows = search['rows']
for L in LEVELS:
    p = packs[L]
    for row in new_rows[L]:
        p['words'].append(row)
        p['families'].append([row[7], row[1], [row[1]], [row[0]]])
        g = row[9][row[8]][1]
        srows.append([row[0], row[1], [], row[2], L, row[3], row[12][1] if row[12] else [], g,
                      [f[0] for f in row[11]]])
    p['words'].sort(key=lambda w: w[0]); p['families'].sort(key=lambda f: f[0])
    dump(p, os.path.join(PACK, f'level-{L}.json'))
srows.sort(key=lambda r: r[0])
dump(search, os.path.join(PACK, 'search.json'))
meta['wordCounts'] = {L: len(packs[L]['words']) for L in LEVELS}
dump(meta, os.path.join(PACK, 'meta.json'))

# present curious words: in runs
level_of, pres_ids, missing = {}, [], []
for L in LEVELS:
    for w in packs[L]['words']: level_of[w[0]] = L
for pid in present:
    if pid not in level_of: missing.append(pid); continue
    pres_ids.append(pid)
    for w in packs[level_of[pid]]['words']:
        if w[0] != pid: continue
        if w[14] is False:
            w[14] = True
            report.append(f'RUN-ON {pid}')
        g = over.get(pid, {}).get('gloss')
        if g and w[9][w[8]][1] != g:
            w[9][w[8]][1] = g
            for r in srows:
                if r[0] == pid: r[7] = g
            report.append(f'GLOSS {pid}: {g}')
for L in LEVELS: dump(packs[L], os.path.join(PACK, f'level-{L}.json'))
dump(search, os.path.join(PACK, 'search.json'))

ids = sorted(set(added) | set(pres_ids))
colls['collections'].append({
    'description': 'Rare, evocative and delightful words worth knowing, from apricity to zemblanity.',
    'id': COLL_ID, 'kind': 'topic',
    'levels': [L for L in LEVELS if any(level_of.get(i) == L for i in ids)],
    'title': 'Curious words', 'wordIds': ids})
dump(colls, os.path.join(PACK, 'collections.json'))
if not DRY: json.dump(sorted(added), open(added_log, 'w'), indent=0)
open(os.path.join(HERE, 'report.txt'), 'w').write('\n'.join(report) + '\n')
print(f'added {len(added)}, present {len(pres_ids)}, collection {len(ids)}, missing present ids: {missing}')
print({L: len(new_rows[L]) for L in LEVELS})
