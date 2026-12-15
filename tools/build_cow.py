"""Build the "My half cow" cut list for HealthOS from usda-sr28.json.

Values are copied from the USDA rows unchanged (per 100 g). Raw cuts use USDA's
grass-fed rows where USDA has them; everything else uses Select grade, trimmed to
0" fat (1/8" where USDA has nothing at 0"), separable lean and fat.
Usage: python3 -I build_cow.py usda-sr28.json > cow.json
"""
import json, sys

d = json.load(open(sys.argv[1]))
K = d['keys']
rows = {r[0]: r for r in d['foods']}

# key, display name, aliases, raw NDB, cooked NDB, cooked method
CUTS = [
    ('ribeye', 'Grass-fed ribeye steak', 'rib eye steak', 23316, 23229, 'grilled'),
    ('striploin', 'Grass-fed striploin steak', 'strip steak new york top loin', 23305, 13447, 'grilled'),
    ('ground', 'Grass-fed ground beef', 'hamburger mince', 13047, 23570, 'pan-browned'),
    ('shoulder', 'Grass-fed shoulder roast', 'chuck clod pot roast', 23112, 23133, 'braised'),
    ('rump', 'Grass-fed rump roast', 'bottom round', 23317, 13405, 'roasted'),
    ('shortrib', 'Grass-fed English-style short ribs', 'short rib chuck english cut', 23130, 23127, 'braised'),
    ('blade', 'Grass-fed blade steak', 'chuck blade', 13819, 13820, 'braised'),
    ('denver', 'Grass-fed Denver steak', 'chuck under blade center', 23110, 23107, 'grilled'),
    ('flank', 'Grass-fed flank steak', 'flank', 13971, 13949, 'broiled'),
    ('topsirloin', 'Grass-fed top sirloin steak', 'sirloin', 23315, 13453, 'broiled'),
    ('tenderloin', 'Grass-fed tenderloin', 'filet mignon', 23302, 13441, 'grilled'),
    ('stew', 'Grass-fed stewing beef', 'stew chuck cubes', 23094, 23091, 'braised'),
    ('brisket', 'Grass-fed brisket (flat)', 'brisket', 13983, 13950, 'braised'),
    ('crossrib', 'Grass-fed cross rib roast', 'chuck arm pot roast', 13813, 13814, 'braised'),
    ('sirlointip', 'Grass-fed sirloin tip roast', 'tip round', 13488, 13423, 'roasted'),
    ('insideround', 'Grass-fed inside round roast', 'top round', 23318, 23350, 'roasted'),
    ('eyeround', 'Grass-fed eye of round roast', 'eye round', 23332, 13417, 'roasted'),
]

out = []
for key, name, al, raw_id, ck_id, method in CUTS:
    for state, ndb in (('raw', raw_id), ('cooked', ck_id)):
        r = rows[ndb]
        gf = 'grass-fed' in r[1].lower()
        v = {k: r[3 + i] for i, k in enumerate(K)}
        v['trans'] = None
        out.append({
            'id': f'cw_{key}_{state[0]}',
            'n': f"{name}, {'raw' if state == 'raw' else 'cooked (' + method + ')'}",
            'b': 'My half cow · ' + ('grass-fed data' if gf else 'Select-grade data'),
            'src': 'usda', 'per': '100g', 'v': v, 'us': [],
            'al': al + ' grass fed cow half', 'ndb': ndb, 'usda': r[1], 'gf': gf, 'cut': key,
        })
json.dump(out, sys.stdout, ensure_ascii=False, separators=(',', ':'))
