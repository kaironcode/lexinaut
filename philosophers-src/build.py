"""Adds the philosopher entries in philosophers-src/*.yaml to the site's built philosopher data
(assets/philosophers-*.js), checking word minimums and giveaways the way the original pipeline did."""
import glob, json, re, subprocess, sys, urllib.parse, yaml, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = glob.glob(f'{ROOT}/assets/philosophers-*.js')[0]
MIN = dict(overview=220, prompt=110, meaning=170, interpretations=120, context=85, contrast=85)
def paras(t): return [re.sub(r'\s+', ' ', p).strip() for p in t.strip().split('\n\n') if p.strip()]
def words(t): return len(t.split())
def wiki(t): return 'https://en.wikipedia.org/wiki/' + urllib.parse.quote(t.replace(' ', '_'))
data = json.loads(subprocess.check_output(['node', '-e', f"import('{MOD}').then(m=>process.stdout.write(JSON.stringify(m.default)))"]))
done = {p['id'] for p in data['philosophers']}
errors, added = [], []
for path in sorted(glob.glob(f'{ROOT}/philosophers-src/[0-9]*.yaml')):
    e = yaml.safe_load(open(path))
    pid = e['id']
    if words(e['overview']) < MIN['overview']: errors.append(f"{pid} overview {words(e['overview'])}")
    gives = [g.lower() for g in e.get('giveaways', [])]
    cids = []
    for c in e['concepts']:
        for f in ('prompt', 'meaning', 'interpretations', 'context', 'contrast'):
            if words(c[f]) < MIN[f]: errors.append(f"{pid}/{c['id']} {f} {words(c[f])}<{MIN[f]}")
        low = c['prompt'].lower() + ' ' + c['title'].lower()
        for g in gives:
            if re.search(r'\b' + re.escape(g) + r'\b', low): errors.append(f"{pid}/{c['id']} prompt gives away '{g}'")
        if len(c['distractors']) != 3: errors.append(f"{pid}/{c['id']} needs 3 distractors")
        cids.append(f"{pid}--{c['id']}")
    if pid in done: continue
    links = [{'label': f"More about {e['name']}", 'url': wiki(e['wiki'])}]
    if e.get('sep'): links.append({'label': f"More about {e['name']}", 'site': 'Stanford Encyclopedia of Philosophy', 'url': f"https://plato.stanford.edu/entries/{e['sep']}/"})
    data['philosophers'].append({'id': pid, 'name': e['name'], 'fullName': e['fullName'], 'born': str(e['born']), 'died': str(e['died']) if e.get('died') else None,
        'lived': re.sub(r'\s+', ' ', e['lived']).strip(), 'group': e['group'], 'tradition': e['tradition'], 'overview': paras(e['overview']),
        'concepts': cids, 'quotes': e['quotes'], 'links': links, 'portrait': None})
    for c in e['concepts']:
        data['concepts'].append({'id': f"{pid}--{c['id']}", 'philosopher': pid, 'title': c['title'], 'prompt': paras(c['prompt']),
            'statement': {'text': re.sub(r'\s+', ' ', c['statement']['text']).strip(), 'source': c['statement']['source']},
            'meaning': paras(c['meaning']), 'interpretations': paras(c['interpretations']), 'context': paras(c['context']), 'contrast': paras(c['contrast']),
            'quotes': c['quotes'], 'distractors': c['distractors'], 'links': [{'label': f"More about {c['linkName']}", 'url': wiki(c['wiki'])}]})
    added.append(pid)
if errors:
    print('\n'.join(errors)); sys.exit(1)
if '--write' in sys.argv and added:
    open(MOD, 'w').write('var e=' + json.dumps(data, ensure_ascii=False) + ';export{e as default};')
print(f"{len(data['philosophers'])} philosophers ({', '.join(added) or 'none new'})", 'written' if '--write' in sys.argv else 'checked')
