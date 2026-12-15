"""Build the Notion family recipes for HealthOS from usda-sr28.json and the cow list.

Each recipe is its ingredient list from the Notion Recipes database, converted to grams.
Nutrition is then worked out the same way the app does for any recipe: each ingredient's
per-100 g lab values (USDA SR28, or the My Cow entries) times its grams, summed, divided by
servings. Notion's own per-serving estimate is kept alongside for comparison.

Household measures are converted with USDA SR28 household weights (cup, tbsp, medium
vegetable, etc.); where the recipe gives a range, the note says which end was used.
Salt, pepper, dried spices and herbs used by the pinch are left out (under ~5 kcal a serving).

Usage: python3 -I build_recipes.py usda-sr28.json cow.json > recipes.json   (report on stderr)
"""
import json, sys

d = json.load(open(sys.argv[1]))
K = d['keys']
rows = {r[0]: r for r in d['foods']}
cow = {f['id']: f for f in json.load(open(sys.argv[2]))}
NK = ['kcal', 'p', 'f', 'c', 'fib', 'sug', 'sat', 'mono', 'poly', 'trans', 'chol', 'na', 'k', 'ca', 'fe', 'va', 'vc', 'vd']


def fq(x):
    s = f'{x:.2f}'.rstrip('0').rstrip('.')
    return s


def usda(ndb):
    r = rows[ndb]
    v = {k: r[3 + i] for i, k in enumerate(K)}
    v['trans'] = None
    P = r[3 + len(K)] or []
    us = [{'l': f'{P[i + 1]} ({fq(P[i])} g)', 'm': round(P[i] / 100, 6)} for i in range(0, len(P), 2)]
    return {'id': f'u{ndb}', 'n': r[1], 'src': 'usda', 'per': '100g', 'v': v, 'us': us}


sys.path.insert(0, __file__.rsplit('/', 1)[0])
from recipe_foods import A, REF
REFJ = {'x05338': None, 'x05306': None}  # jasmine rice: already in the app's REF_FOODS


def food(fid):
    if isinstance(fid, int):
        return usda(fid)
    if isinstance(fid, str) and fid.startswith('u'):
        return usda(int(fid[1:]))
    if fid in REF:
        r = REF[fid]
        return {'id': fid, 'n': r['n'], 'src': 'ref', 'per': '100g', 'v': r['v'], 'us': r['us'], 'al': r['al'], 'note': r['note']}
    if fid in REFJ:
        return {'id': fid, 'v': JAS[fid]}
    return cow[fid]


JAS = {'x05338': dict(kcal=115, p=2.4, f=0.2, c=25.7, fib=0, sug=0.1, sat=0, mono=0.1, poly=0.1, trans=None, chol=None, na=0, k=10, ca=0, fe=0, va=0, vc=0, vd=0),
       'x05306': dict(kcal=355, p=7.5, f=0.7, c=79.6, fib=0, sug=0.2, sat=0.1, mono=0.2, poly=0.2, trans=None, chol=None, na=1, k=56, ca=0, fe=0, va=0, vc=0, vd=0)}


def parse_dsl(path):
    out, cur = [], None
    for ln, line in enumerate(open(path, encoding='utf-8'), 1):
        line = line.rstrip('\n').strip()
        if not line or line.startswith('//'):
            continue
        if line.startswith('= '):
            f = [x.strip() for x in line[2:].split('|')]
            k, p, c, fat = (float(x) for x in f[3].split())
            cur = dict(key=f[0], n=f[1], ns=float(f[2]), nt=(k, p, c, fat), ing=[], est=len(f) > 4 and f[4] == 'est', note='')
            out.append(cur)
        elif line.startswith('# '):
            cur['note'] = (cur['note'] + ' ' + line[2:]).strip()
        else:
            f = [x.strip() for x in line.split('|')]
            al, g = f[0].split()
            hh = f[1] if len(f) > 1 else ''
            if al in A:
                fid, nm = A[al]
            else:
                fid, nm = (int(al[1:]) if al[0] == 'u' and al[1:].isdigit() else al), None
            if len(f) > 2 and f[2]:
                nm = f[2]
            if nm is None:
                raise SystemExit(f'line {ln}: unknown ingredient {al!r} needs a name')
            cur['ing'].append((nm, fid, float(g), hh))
    return out


# Ingredient: (short name, food id, grams, as written in the recipe)
# Food ids: int = USDA SR28 NDB number, 'cw_*' = My Cow entry.
CHB = 5062      # Chicken breast, skinless boneless, raw
CHT = 5096      # Chicken thigh, meat only (skinless boneless), raw
OIL = 4053      # Olive oil
BUT = 1001      # Butter, salted
RICE_C = 20045  # Long-grain white rice (basmati), cooked
RICE_R = 20044  # Long-grain white rice (basmati), uncooked
BROTH = 6194    # Chicken broth, ready-to-serve
LEM = 9152      # Lemon juice
GAR = 11215     # Garlic
ONI = 11282     # Onion
GRK = 1256      # Greek yogurt, plain, nonfat
LMAYO = 4641    # Mayonnaise, light
SOY = 16123     # Soy sauce (shoyu)
OYS = 6176      # Oyster sauce
GON = 11291     # Green onions
CAR = 11124     # Carrots
RPEP = 11821    # Red bell pepper
GPEP = 11333    # Green bell pepper
VIN = 2053      # Vinegar (rice vinegar)
PARM = 1032     # Parmesan, grated
LCC = 43274     # Cream cheese, light

R = [
    dict(key='pulled', n='Slow Cooker Pulled Chicken', ns=8, nt=(220, 39, 4, 5), ing=[
        ('Chicken breast, raw', CHB, 1361, '3 lb'),
        ('Chicken broth', BROTH, 249, '1 cup'),
        ('Tomato paste', 11546, 49, '3 tbsp'),
        ('Soy sauce', SOY, 32, '2 tbsp'),
        ('Brown sugar', 19334, 27.5, '2 tbsp packed'),
        ('Apple cider vinegar', 2048, 15, '1 tbsp'),
    ], note='Spice rub left out (a few kcal).'),
    dict(key='creamygarlic', n='Ice Karim Creamy Garlic Chicken & Potatoes', ns=4, nt=(380, 37, 25, 14), ing=[
        ('Chicken breast, raw', CHB, 454, '1 lb'),
        ('Olive oil', OIL, 9, '2 tsp'),
        ('Russet potatoes, raw', 11353, 426, '2 medium'),
        ('Cornstarch', 20027, 2.7, '1 tsp'),
        ('Milk, 2%', 1079, 244, '1 cup'),
        ('Light cream cheese', LCC, 45, '3 tbsp'),
        ('Parmesan, grated', PARM, 33, '1/3 cup'),
        ('Mozzarella, part-skim, shredded', 1029, 56, '1/2 cup'),
    ], note='Cooking spray left out.'),
    dict(key='lemonpepper', n='JalalSamFit Lemon Pepper Chicken Bowls', ns=4, nt=(430, 38, 25, 19), ing=[
        ('Chicken thighs, boneless skinless, raw', CHT, 680, '1.5 lb'),
        ('Lemon juice', LEM, 47, '1 lemon'),
        ('Olive oil', OIL, 9, '2 tsp'),
        ('Butter', BUT, 14.2, '1 tbsp'),
        ('Basmati rice, cooked', RICE_C, 316, '2 cups cooked'),
        ('Garlic', GAR, 8.5, '1 tbsp minced'),
        ('Onion', ONI, 110, '1 medium'),
        ('Greek yogurt, nonfat', GRK, 163, '2/3 cup'),
        ('Light mayo', LMAYO, 30, '2 tbsp'),
        ('Dijon mustard', 2046, 5, '1 tsp'),
        ('Tomatoes', 11529, 180, '1 cup chopped'),
        ('Cucumber', 11205, 52, '1/2 cup sliced'),
    ]),
    dict(key='orzo', n='Ice Karim One-Pan Lemon Chicken Orzo', ns=4, nt=(550, 50, 54, 13), ing=[
        ('Chicken breast, raw', CHB, 680, '1.5 lb'),
        ('Olive oil', OIL, 13.5, '1 tbsp'),
        ('Butter', BUT, 14.2, '1 tbsp'),
        ('Orzo, dry', 20120, 300, '1.5 cups dry'),
        ('Garlic', GAR, 6, '2 cloves'),
        ('Chicken broth', BROTH, 600, '2.5 cups (recipe says 2 to 3)'),
        ('Lemon juice', LEM, 47, '1 lemon'),
        ('Fat-free cream (half-and-half)', 1199, 121, '1/2 cup'),
        ('Parmesan, grated', PARM, 17.5, '3.5 tbsp (recipe says 3 to 4)'),
    ], note='Orzo is weighed dry: 1 cup is about 200 g.'),
    dict(key='fajita', n='JalalSamFit Chicken Fajita Rice', ns=4, nt=(500, 43, 58, 8), ing=[
        ('Chicken breast, raw', CHB, 600, '2 breasts, about 300 g each'),
        ('Olive oil', OIL, 9, '2 tsp'),
        ('Basmati rice, uncooked', RICE_R, 278, '1.5 cups uncooked'),
        ('Red onion', ONI, 55, '1/2 medium'),
        ('Red bell pepper', RPEP, 60, '1/2 medium'),
        ('Green bell pepper', GPEP, 60, '1/2 medium'),
        ('Greek yogurt, nonfat', GRK, 184, '3/4 cup'),
        ('Light mayo', LMAYO, 30, '2 tbsp'),
        ('Garlic', GAR, 12, '4 cloves'),
        ('Lemon juice', LEM, 12, '1/4 lemon'),
    ], note='Fajita seasoning and cilantro left out.'),
    dict(key='garlicfried', n='JalalSamFit Crispy Garlic Chicken Fried Rice', ns=5, nt=(480, 37, 28, 24), ing=[
        ('Chicken thighs, boneless skinless, raw', CHT, 907, '2 lb'),
        ('Soy sauce', SOY, 64, '4 tbsp'),
        ('Olive oil', OIL, 9, '2 tsp'),
        ('Butter', BUT, 42.6, '1 tbsp + 2 tbsp'),
        ('Rice, cooked', RICE_C, 395, '2.5 cups cooked'),
        ('Onion', ONI, 110, '1 medium'),
        ('Green onions', GON, 45, '3'),
        ('Carrots', CAR, 122, '2 medium'),
        ('Oyster sauce', OYS, 36, '2 tbsp'),
        ('Light mayo', LMAYO, 80, '1/3 cup'),
        ('Ketchup', 11935, 34, '2 tbsp'),
        ('Sriracha', 6631, 39, '2 tbsp'),
        ('Rice vinegar', VIN, 15, '1 tbsp'),
    ]),
    dict(key='sweetsour', n='JalalSamFit Sweet & Sour Chicken Fried Rice', ns=5, nt=(530, 41, 46, 19), ing=[
        ('Chicken thighs, boneless skinless, raw', CHT, 907, '2 lb'),
        ('Garlic', GAR, 26, '2 tbsp + 3 cloves'),
        ('Ketchup (low-sugar in the recipe)', 11935, 91, '1/3 cup'),
        ('Pineapple juice', 9273, 63, '1/4 cup'),
        ('Rice vinegar', VIN, 15, '1 tbsp'),
        ('Soy sauce', SOY, 80, '3 tbsp + 2 tbsp'),
        ('Pineapple', 9266, 165, '1 cup chunks'),
        ('Red onion', ONI, 55, '1/2 medium'),
        ('Bell peppers', RPEP, 357, '3 medium'),
        ('Honey', 19296, 42, '2 tbsp'),
        ('Rice, cooked', RICE_C, 395, '2.5 cups cooked'),
        ('Butter', BUT, 28.4, '2 tbsp'),
        ('Green onions', GON, 45, '3'),
        ('Carrots', CAR, 122, '2 medium'),
        ('Eggs', 1123, 150, '3 large'),
        ('Oyster sauce', OYS, 36, '2 tbsp'),
    ], note='USDA has no low-sugar ketchup, so this uses regular. With a no-sugar-added ketchup it is about 13 kcal and 3 g carbs less per serving.'),
    dict(key='gyro', n='Greek Sheet Pan Chicken Gyro', ns=5, nt=(580, 44, 46, 24), ing=[
        ('Chicken thighs, boneless skinless, raw', CHT, 907, '2 lb'),
        ('Red onion', ONI, 110, '1 medium'),
        ('Bell peppers', RPEP, 238, '2 medium'),
        ('Olive oil', OIL, 27, '2 tbsp'),
        ('Lemon juice', LEM, 47, '1 lemon'),
        ('Pita, white, large', 18041, 300, '5 pitas, 1 each (recipe says 4 to 6)'),
        ('Cucumber', 11205, 301, '1 cucumber'),
        ('Cherry tomatoes', 11529, 149, '1 cup'),
        ('Feta, crumbled', 1019, 75, '1/2 cup'),
        ('Tzatziki: Greek yogurt, 2%', 1287, 120, 'about 1/2 cup of tzatziki'),
        ('Tzatziki: olive oil', OIL, 7, '1/2 tbsp'),
    ], note="The recipe doesn't say how much tzatziki, so this counts about 1/2 cup made from 2% Greek yogurt and a little olive oil. Store-bought tzatziki varies a lot: if you use one, swap those two lines for its label."),
    dict(key='bulgur', n='One-Pan Chicken Bulgur Pilaf', ns=4, nt=(500, 39, 40, 22), ing=[
        ('Chicken thighs, boneless skinless, raw', CHT, 680, '1.5 lb'),
        ('Olive oil', OIL, 40.5, '3 tbsp'),
        ('Red bell pepper', RPEP, 119, '1 medium'),
        ('Carrot', CAR, 61, '1 medium'),
        ('Green onions', GON, 45, '3'),
        ('Bulgur, fine, dry', 20012, 210, '1.5 cups dry'),
        ('Chicken broth', BROTH, 480, '2 cups'),
        ('Lemon juice', LEM, 47, '1 lemon'),
        ('Parsley', 11297, 15, '1/4 cup chopped'),
    ], note='Optional feta left out (1/2 cup adds about 40 kcal a serving).'),
    dict(key='bbqmac', n='Aussie Fitness Honey BBQ Chicken Mac & Cheese', ns=4, nt=(730, 60, 84, 15), ing=[
        ('Chicken breast, raw', CHB, 680, '1.5 lb'),
        ('Olive oil', OIL, 13.5, '1 tbsp'),
        ('BBQ sauce', 6150, 72, '1/4 cup'),
        ('Honey', 19296, 42, '2 tbsp'),
        ('Elbow pasta, dry', 20120, 340, '12 oz dry'),
        ('Cottage cheese, 1%', 1016, 226, '1 cup'),
        ('Light cream cheese', LCC, 45, '3 tbsp'),
        ('Cheddar, shredded', 1009, 38, '1/3 cup'),
        ('Milk, 1%', 1082, 81, '1/3 cup'),
    ]),
    dict(key='steakbites', n='Garlic Butter Steak Bites & Potatoes', ns=4, nt=(630, 45, 30, 36), ing=[
        ('Striploin from your cow, raw', 'cw_striploin_r', 680, '1.5 lb (recipe says 1.5 to 2)'),
        ('Worcestershire sauce', 6971, 17, '1 tbsp'),
        ('Olive oil', OIL, 40.5, '1 tbsp + 2 tbsp'),
        ('Yellow potatoes, raw', 11352, 680, '1.5 lb'),
        ('Butter', BUT, 56.8, '4 tbsp'),
        ('Garlic', GAR, 12, '4 cloves'),
    ], note='Uses your grass-fed striploin. With 2 lb of steak instead of 1.5 lb, add about 113 kcal and 11 g protein a serving.'),
    dict(key='koreanwraps', n='Korean Ground Beef Lettuce Wraps', ns=4, nt=(440, 32, 8, 29), ing=[
        ('Ground beef from your cow, raw', 'cw_ground_r', 680, '1.5 lb'),
        ('Garlic', GAR, 9, '3 cloves'),
        ('Soy sauce', SOY, 64, '1/4 cup'),
        ('Sesame oil', 4058, 13.6, '1 tbsp'),
        ('Brown sugar', 19334, 27.5, '2 tbsp packed'),
        ('Carrots', CAR, 122, '2 medium'),
        ('Rice vinegar', VIN, 30, '2 tbsp'),
        ('Sugar', 19335, 4.2, '1 tsp'),
        ('Butter lettuce', 11250, 163, '1 head'),
        ('Green onions', GON, 30, '2'),
    ], note='Uses your grass-fed ground beef, counted raw with all its fat. The recipe drains the fat, so the real number is a little lower.'),
    dict(key='tacobowl', n='Beef Taco Bowl Filling', ns=6, nt=(580, 40, 15, 39), ing=[
        ('Ground beef from your cow, raw', 'cw_ground_r', 907, '2 lb'),
        ('Onion', ONI, 110, '1 medium'),
        ('Garlic', GAR, 9, '3 cloves'),
        ('Diced tomatoes, canned', 11531, 400, '1 can (400 ml)'),
        ('Black beans, drained', 16015, 240, '1 can (400 ml), drained'),
        ('Corn, frozen', 11178, 136, '1 cup'),
        ('Lime juice', 9160, 44, '1 lime'),
    ], note="Uses your grass-fed ground beef, counted raw with all its fat (the recipe drains it). Notion's 580 kcal looks like regular 80/20 beef plus toppings; this is the filling alone."),
    dict(key='beefstew', n='Chinese Beef Stew', ns=8, nt=(320, 36, 7, 16), ing=[
        ('Stewing beef (chuck) from your cow, raw', 'cw_stew_r', 1361, '3 lb'),
        ('Vegetable oil', 4582, 28, '2 tbsp'),
        ('Shaoxing wine (USDA rice wine data)', 43479, 60, '1 cup; counted as 60 g, see note'),
        ('Soy sauce, light and dark', SOY, 66, '3 tbsp light + 1 tbsp dark'),
        ('Oyster sauce', OYS, 18, '1 tbsp'),
        ('Sugar', 19335, 12.5, '1 tbsp'),
        ('Daikon radish', 11430, 907, '2 lb'),
        ('Ginger', 11216, 15, '7 slices'),
        ('Scallions', GON, 45, '3'),
        ('Cornstarch (slurry)', 20027, 8, '1 tbsp'),
    ], note="Ingredients from the linked Woks of Life recipe (Notion only had the link). It calls for beef rough flank or well-marbled chuck; this uses your stewing beef. Most of the wine's alcohol cooks off in the long braise, so 1 cup is counted as 60 g."),
]

DSL = parse_dsl(__file__.rsplit('/', 1)[0] + '/notion_recipes.txt')
have = {r['n'] for r in R}
for r in DSL:
    if r['n'] in have:
        raise SystemExit('duplicate recipe ' + r['n'])
    R.append(r)

out_foods, out_rec, seen = [], [], set()
rep = []
for rc in R:
    tot = {k: 0.0 for k in NK}
    miss = {k: False for k in NK}
    has = {k: False for k in NK}
    ing = []
    for nm, fid, g, hh in rc['ing']:
        f = food(fid)
        if (f['id'].startswith('u') or f['id'].startswith('x_')) and f['id'] not in seen:
            seen.add(f['id'])
            out_foods.append(f)
        for k in NK:
            x = f['v'].get(k)
            if x is None:
                miss[k] = True
            else:
                has[k] = True
                tot[k] += x * g / 100
        ing.append({'f': f['id'], 'u': 'g', 'm': 0.01, 'q': g, 'hh': hh, 'nm': nm})
    ns = rc['ns']
    v = {k: (None if miss[k] or not has[k] else round(tot[k] / ns, 3)) for k in NK}
    kc, p, c, fat = rc['nt']
    if rc.get('est'):
        v = {k: None for k in NK}
        v.update(kcal=kc, p=p, c=c, f=fat)
    if rc.get('est'):
        o = {'id': 'nr_' + rc['key'], 'n': rc['n'], 'b': 'Notion estimate', 'src': 'rec', 'per': 'srv', 'v': v,
             'us': [{'l': '1 serving', 'm': 1}], 'ns': ns, 'ing': [], 'nr': 1, 'est': 1,
             'nt': {'kcal': kc, 'p': p, 'c': c, 'f': fat}}
        if rc.get('note'):
            o['note'] = rc['note']
        out_rec.append(o)
        rep.append(f"{rc['n'][:44]:44} {ns:>2.0f} | ESTIMATE ONLY {kc:5.0f} {p:4.0f}P {c:4.0f}C {fat:4.0f}F")
        continue
    o = {'id': 'nr_' + rc['key'], 'n': rc['n'], 'b': 'Notion', 'src': 'rec', 'per': 'srv', 'v': v,
         'us': [{'l': '1 serving', 'm': 1}], 'ns': ns, 'ing': ing, 'nr': 1,
         'nt': {'kcal': kc, 'p': p, 'c': c, 'f': fat}, 'raw': round(sum(i['q'] for i in ing))}
    notes = [rc['note']] if rc.get('note') else []
    if any(i['f'] == f'u{CHT}' for i in ing):
        notes.append("Thighs use USDA's skinless thigh meat with the visible fat trimmed; untrimmed thighs run a few grams of fat higher.")
    if notes:
        o['note'] = ' '.join(notes)
    out_rec.append(o)
    lbl = (4 * v['p'] + 4 * (v['c'] - (v['fib'] or 0)) + 2 * (v['fib'] or 0) + 9 * v['f'])
    rep.append(f"{rc['n'][:44]:44} {ns:>2.0f} | ours {v['kcal']:5.0f} {v['p']:4.0f}P {v['c']:4.0f}C {v['f']:4.0f}F (label-math {lbl:4.0f}) | notion {kc:4.0f} {p:3.0f}P {c:3.0f}C {fat:3.0f}F | dKcal {v['kcal'] - kc:+5.0f}")

json.dump({'foods': out_foods, 'recipes': out_rec}, sys.stdout, ensure_ascii=False, separators=(',', ':'))
print('\n'.join(rep), file=sys.stderr)
print(f'{len(out_foods)} USDA ingredient foods', file=sys.stderr)
