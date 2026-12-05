"""amend.py FILE CONCEPT FIELD TEXT: appends TEXT to the last paragraph of a field (CONCEPT '-' for the overview)."""
import sys, yaml
class D(yaml.SafeDumper): pass
D.add_representer(str, lambda d, s: d.represent_scalar('tag:yaml.org,2002:str', s, style='|' if '\n' in s else None))
path, cid, field, text = sys.argv[1:5]
e = yaml.safe_load(open(path))
obj = e if cid == '-' else next(c for c in e['concepts'] if c['id'] == cid)
obj[field] = obj[field].rstrip() + ' ' + text.strip() + '\n'
open(path, 'w').write(yaml.dump(e, Dumper=D, allow_unicode=True, sort_keys=False, width=140))
