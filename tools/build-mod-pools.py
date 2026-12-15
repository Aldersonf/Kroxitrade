"""Builds data/mod-pools/poe2.json from saved poe2db class pages (CC BY-NC-SA 3.0, poe2db.tw).
Usage: python tools/build-mod-pools.py <dir with t_<Page>.html files> <out.json>"""
import json, re, sys, html, os
ARMOUR = {'Helmets':'helmet','Gloves':'gloves','Boots':'boots','Body_Armours':'body_armour'}
ATTR = ['str','dex','int','str_dex','str_int','dex_int']
JEWELS = ['Jewels']  # mods are in an HTML table, see jewel_mods()
PAGES = {  # poe2db page -> extension category key
 'Bows':'bow','Crossbows':'crossbow','Wands':'wand','Sceptres':'sceptre','Staves':'staff','Quarterstaves':'warstaff',
 'Spears':'spear','Flails':'flail','Talismans':'talisman','Claws':'claw','Daggers':'dagger',
 'One_Hand_Maces':'one_hand_mace','Two_Hand_Maces':'two_hand_mace','One_Hand_Swords':'one_hand_sword',
 'Two_Hand_Swords':'two_hand_sword','One_Hand_Axes':'one_hand_axe','Two_Hand_Axes':'two_hand_axe',
  'Bucklers':'buckler','Foci':'focus','Quivers':'quiver','Rings':'ring','Amulets':'amulet','Belts':'belt'}
def norm(t):
    t = re.sub(r'<br\s*/?>', ' ', t); t = re.sub(r'<[^>]+>', '', t); t = html.unescape(t)
    t = re.sub(r'\(\s*-?[\d.]+\s*\S\s*-?[\d.]+\s*\)|-?\d+(?:\.\d+)?', '#', t)  # ranges and numbers -> #
    t = re.sub(r'\+(?=#)', '', t)
    return re.sub(r'\s+', ' ', t).strip().lower()
ALLC = sorted(set(PAGES.values()) | {'helmet','gloves','boots','body_armour','shield','buckler','focus','quiver','ring','amulet','belt','jewel'})
MART = ['claw','dagger','one_hand_sword','one_hand_axe','one_hand_mace','spear','flail','two_hand_sword','two_hand_axe','two_hand_mace','warstaff','talisman','bow','crossbow']
LABELS = {'armour':['helmet','body_armour','gloves','boots'],'martial weapon':MART,'wand or staff':['wand','staff'],
 'caster weapon':['wand','sceptre','staff'],'weapon':MART+['wand','sceptre','staff'],'all equipment':ALLC,'shields':['shield','buckler'],
 'parrying shields':['buckler'],'sword':['one_hand_sword','two_hand_sword'],'one hand mace or quarterstaff':['one_hand_mace','warstaff'],
 'crossbow, bow or spear':['crossbow','bow','spear'],'quarterstaff or spear':['warstaff','spear'],
 'boots':['boots'],'helmets':['helmet'],'gloves':['gloves'],'body armours':['body_armour']}
def rune_mods(s):
    out = {}; bonded = False
    for kind, body in re.findall(r'<div class="(implicitMod|bondedMod)">(.*?)</div>', s, re.S):
        txt = html.unescape(re.sub(r'<[^>]+>', '', body)).strip()
        if txt == 'Bonded:': bonded = True; continue
        if kind == 'implicitMod': bonded = False
        if ':' not in txt: continue
        label, rest = txt.split(':', 1)
        cls = LABELS.get(label.strip().lower())
        if cls is None: continue  # unknown label: left out, so the extension keeps such entries visible
        key = norm(rest)
        if bonded: key = 'bonded: ' + key
        out.setdefault(key, set()).update(cls)
    return out
def implicit_mods(s):
    return [m for m in re.findall(r'<div class="implicitMod">(.*?)</div>', s, re.S) if 'Grants Skill' not in m and 'implicit hidden' not in m]
def jewel_mods(s):
    i = s.find('id="JewelMods"'); t = s[i:]
    return [m for m in re.findall(r'<tr><td>[^<]*</td><td>\d+</td><td>(?:Prefix|Suffix)</td><td>(.*?)</td></tr>', t, re.S)]
def mods(s):
    out = []
    for key in ('normal', 'desecrated'):
        i = s.find('"%s":[{"Name"' % key)
        if i < 0: continue
        arr, _ = json.JSONDecoder().raw_decode(s[i + len(key) + 3:])
        out += [m['str'] for m in arr if 'str' in m]
    return out
if __name__ == '__main__':
    d, outp = sys.argv[1], sys.argv[2]
    pool = {}; imp = {}
    for page, cat in PAGES.items():
        f = os.path.join(d, 't_%s.html' % page if page != 'Quarterstaves' else 'q.html')
        s = open(f, encoding='utf-8', errors='replace').read()
        ms = mods(s)
        for m in implicit_mods(s): imp.setdefault(norm(m), set()).add(cat)
        print(page, cat, len(ms))
        for m in ms:
            pool.setdefault(norm(m), set()).add(cat)
    extra = [(c, ['%s_%s' % (b, a) for a in ATTR + ['str_dex_int']]) for b, c in ARMOUR.items()]
    extra += [('shield', ['Tower_Shields', 'Targes', 'Crest_Shields']), ('lifeflask', ['Life_Flasks']),
              ('manaflask', ['Mana_Flasks']), ('utilityflask', ['Charms']),
              ('jewel', ['Ruby', 'Emerald', 'Sapphire', 'Diamond'])]
    for cat, pages in extra:
        for pg in pages:
            f = os.path.join(d, 'u_%s.html' % pg)
            if not os.path.exists(f): continue
            raw = open(f, encoding='utf-8', errors='replace').read()
            ms = mods(raw)
            for m in implicit_mods(raw): imp.setdefault(norm(m), set()).add(cat)
            print(pg, cat, len(ms))
            for m in ms: pool.setdefault(norm(m), set()).add(cat)
    jm = jewel_mods(open(os.path.join(d, 't_Jewels.html'), encoding='utf-8', errors='replace').read())
    print('Jewels jewel', len(jm))
    for m in jm:
        pool.setdefault(norm(m), set()).add('jewel')
    aug = rune_mods(open(os.path.join(d, 'x_Runes.html'), encoding='utf-8', errors='replace').read())
    print('augment templates', len(aug))
    json.dump({'source': 'poe2db.tw (CC BY-NC-SA 3.0)', 'aug': {k: ' '.join(sorted(v)) for k, v in sorted(aug.items())}, 'imp': {k: ' '.join(sorted(v)) for k, v in sorted(imp.items())}, 'mods': {k: ' '.join(sorted(v)) for k, v in sorted(pool.items())}}, open(outp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('templates', len(pool))
