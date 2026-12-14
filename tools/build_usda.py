"""Build Lift15's offline food database from USDA SR28 (ABBREV.txt + FOOD_DES.txt).

Usage: python3 -I build_usda.py <data_dir> <out.json>
Values are per 100 g, exactly as published; missing values stay null.
"""
import json, re, sys

src, out = sys.argv[1], sys.argv[2]

# ABBREV.txt column positions (SR28 documentation, p. 44)
COLS = {  # key: index
    'kcal': 3, 'p': 4, 'f': 5, 'c': 7, 'fib': 8, 'sug': 9,
    'ca': 10, 'fe': 11, 'k': 14, 'na': 15, 'vc': 20, 'va': 33, 'vd': 41,
    'sat': 44, 'mono': 45, 'poly': 46, 'chol': 47,
}
KEYS = ['kcal', 'p', 'f', 'c', 'fib', 'sug', 'sat', 'mono', 'poly', 'chol', 'na', 'k', 'ca', 'fe', 'va', 'vc', 'vd']
SKIP_GROUPS = {'0300'}  # baby foods

def fields(line):
    return [x.strip('~') for x in line.rstrip('\r\n').split('^')]

def numv(s):
    if s == '':
        return None
    v = float(s)
    return int(v) if v == int(v) else round(v, 3)

des = {}
for line in open(f'{src}/FOOD_DES.txt', encoding='latin-1'):
    p = fields(line)
    des[p[0]] = {'grp': p[1], 'name': p[2], 'com': p[4]}

def clean(s):
    s = re.sub(r'\s+', ' ', s).strip()
    s = re.sub(r'\s+,', ',', s)
    return s

rows = []
for line in open(f'{src}/ABBREV.txt', encoding='latin-1'):
    p = fields(line)
    assert len(p) == 53, p[0]
    ndb = p[0]
    d = des[ndb]
    if d['grp'] in SKIP_GROUPS:
        continue
    vals = [numv(p[COLS[k]]) for k in KEYS]
    portions = []
    for gi, di in ((48, 49), (50, 51)):
        g, desc = numv(p[gi]), clean(p[di])
        if g and desc:
            portions += [g, desc]
    name = clean(d['name'])
    rows.append([int(ndb), name, int(d['grp'][:2]), *vals, portions, clean(d['com'])])

json.dump({
    'src': 'USDA National Nutrient Database for Standard Reference, Release 28 (Agricultural Research Service, 2015)',
    'per': '100 g',
    'keys': KEYS,
    'cols': ['ndb', 'name', 'group', *KEYS, 'portions', 'common'],
    'foods': rows,
}, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(len(rows), 'foods')
