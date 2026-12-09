"""Apply the word review to the pack (idempotent).

Inputs (this folder):
  decisions.jsonl  one JSON object per line: {id, lemma, act, gloss?}
                   act D = keep in Library but leave out of runs
                   act R = new game-sense gloss (field "gloss")
                   act S = strip the game sense's synonym list (bad synonyms)
  auto_ids.json    ids dropped from runs by rule (-ness nouns, "-ly" adverbs,
                   "in a ... manner" glosses) in the beginner/intermediate/advanced levels

Effect on pack/level-*.json (format 2 word rows):
  element 14 of every word row = inRun (true/false); the app reads it (see Vl in
  assets/index-*.js) and keeps inRun=false words out of runs and the daily.
  R and S edit senses[gameSenseIndex]; search.json gets the new glosses too.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.join(HERE, '..', '..', 'pack')
LEVELS = ['beginner', 'intermediate', 'advanced', 'sophisticated', 'esoteric']

drop, regloss, strip = set(json.load(open(os.path.join(HERE, 'auto_ids.json')))), {}, set()
for line in open(os.path.join(HERE, 'decisions.jsonl')):
    d = json.loads(line)
    if d['act'] == 'D': drop.add(d['id'])
    elif d['act'] == 'R': regloss[d['id']] = d['gloss']
    elif d['act'] == 'S': strip.add(d['id'])
drop -= set(regloss)  # a rewritten gloss means the word stays in runs

def dump(obj, path):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))

seen, counts, newgloss = set(), {}, {}
for lv in LEVELS:
    path = os.path.join(PACK, f'level-{lv}.json')
    shard = json.load(open(path, encoding='utf-8'))
    n_in = 0
    for w in shard['words']:
        wid = w[0]; seen.add(wid)
        senses, gsi = w[9], w[8]
        if wid in regloss:
            senses[gsi][1] = regloss[wid]; newgloss[wid] = regloss[wid]
        if wid in strip:
            senses[gsi][5] = []
        in_run = wid not in drop
        n_in += in_run
        if len(w) == 14: w.append(in_run)
        else: w[14] = in_run
    dump(shard, path)
    counts[lv] = (len(shard['words']), n_in)

sp = os.path.join(PACK, 'search.json')
search = json.load(open(sp, encoding='utf-8'))
gi = search['columns'].index('gloss')
for row in search['rows']:
    if row[0] in newgloss: row[gi] = newgloss[row[0]]
dump(search, sp)

missing = (drop | set(regloss) | strip) - seen
for lv, (n, k) in counts.items(): print(f'{lv:14} {n:6} words, {k:6} in runs, {n-k:6} Library only')
print('rewritten glosses:', len(regloss), ' synonym lists stripped:', len(strip), ' unknown ids:', len(missing))
if missing: sys.exit(1)
