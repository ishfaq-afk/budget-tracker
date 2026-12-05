#!/usr/bin/env python3
"""Update the Inventory tab in data.json (used by Claude when the owner says what's at home).

  python3 tools/inventory.py --set "Rice=2 bag" --set "Eggs=12 pcs" --remove "Chips"
  python3 tools/inventory.py --set "Trash bags=0 pack@Trash bags & tissue"     # optional @section name
  python3 tools/inventory.py --list
"""
import argparse, json, os, random, string, time, datetime, re, unicodedata
N = lambda x: unicodedata.normalize('NFC', x).strip().lower()   # Bengali letters can be typed two ways

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
path = os.path.join(ROOT, 'data.json')

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--set', action='append', default=[], help='"Name=qty unit[@Section]"')
    ap.add_argument('--remove', action='append', default=[])
    ap.add_argument('--list', action='store_true')
    a = ap.parse_args()
    d = json.load(open(path, encoding='utf-8'))
    inv, secs = d.setdefault('inventory', []), d.get('iSecs', [])
    t, today = int(time.time() * 1000), datetime.date.today().isoformat()
    for spec in a.set:
        m = re.match(r'\s*(.+?)\s*=\s*([\d.]+)\s*([^@]*?)\s*(?:@(.+))?$', spec)
        if not m: raise SystemExit(f'Bad --set: {spec}')
        name, qty, unit, sec = m.group(1), float(m.group(2)), (m.group(3) or 'pcs').strip(), m.group(4)
        sid = next((s['id'] for s in secs if sec and N(s['name']) == N(sec)), None)
        it = next((x for x in inv if N(x['name']) == N(name)), None)
        if not it:
            it = {'id': ''.join(random.choices(string.ascii_lowercase + string.digits, k=7)), 'name': name}; inv.append(it)
        it.update({'qty': qty, 'unit': unit or it.get('unit', 'pcs'), 'upd': today, 't': t})
        if sid: it['sec'] = sid
    for name in a.remove:
        it = next((x for x in inv if N(x['name']) == N(name)), None)
        if it: inv.remove(it); d.setdefault('deleted', []).append(it['id'])
    json.dump(d, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    names = {s['id']: s['name'] for s in secs}
    for x in sorted(inv, key=lambda x: x['name']):
        print(f"{x['name']}: {x['qty']:g} {x['unit']}  [{names.get(x.get('sec'), 'auto')}]  {x.get('upd','')}")

if __name__ == '__main__':
    main()
