#!/usr/bin/env python3
"""Add one market visit to data.json (used by Claude after reading a receipt).

Usage:
  python3 tools/add_visit.py --date 2026-12-03 --shop "Walmart" --total 23.45 \
      --paid nahin --receipt /path/to/blurred.jpg \
      --items '[{"name":"Onion","qty":"3","unit":"lbs","price":2.97},{"name":"Greek yogurt","qty":"1","unit":"pcs","price":4.99}]'

Rules (agreed with the owner):
- Item names must be the English names used on the Weekly / Monthly lists.
- Items on a list get ticked and linked to the visit.
- --paid is who paid: nahin, amin or split (50-50). Ask the owner if not told.
- Items NOT on either list are someone else's (friends pay back later): they are left
  out of the visit and their price (plus any tax given as "tax") is subtracted from the total.
- Item with "by":"amin" or "by":"nahin" is that person's own: excluded from the shared amount,
  and the page adds it to what they owe whoever paid.
- Item with "shared":true but not on a list is counted in the shared amount without ticking anything.
"""
import argparse, json, random, string, time, datetime, shutil, os, sys, unicodedata
N = lambda x: unicodedata.normalize('NFC', x).strip().lower()   # Bengali letters can be typed two ways

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESET_HOUR = 8

def period_key(now):
    m = (now - datetime.timedelta(days=now.weekday())).replace(hour=RESET_HOUR, minute=0, second=0, microsecond=0)
    if m > now: m -= datetime.timedelta(days=7)
    return m.strftime('%Y-%m-%d')

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--date', required=True); ap.add_argument('--shop', required=True)
    ap.add_argument('--total', required=True, help='receipt total')
    ap.add_argument('--paid', required=True, choices=['nahin','amin','split'], help='who paid'); ap.add_argument('--receipt')
    ap.add_argument('--items', default='[]'); ap.add_argument('--now', help='local time override, ISO')
    a = ap.parse_args()
    now = datetime.datetime.fromisoformat(a.now) if a.now else datetime.datetime.now()
    t = int(time.time() * 1000)
    path = os.path.join(ROOT, 'data.json')
    d = json.load(open(path, encoding='utf-8'))

    # same Monday 8 AM rollover the phone does
    pk = period_key(now)
    if d.get('period') != pk:
        if d['items'] and all(d['checks'].get(i['id'], {}).get('c') for i in d['items']):
            d['done'][d['period']] = True
        d['checks'], d['period'] = {}, pk

    vid = ''.join(random.choices(string.ascii_lowercase + string.digits, k=7))
    receipt = ''
    if a.receipt:
        os.makedirs(os.path.join(ROOT, 'receipts'), exist_ok=True)
        receipt = f'receipts/{a.date}-{vid}.jpg'
        shutil.copy(a.receipt, os.path.join(ROOT, receipt))

    weekly = {N(i['name']): i for i in d['items']}
    monthly = {N(i['name']): i for i in d['mItems']}
    mine, excluded = [], []
    for it in json.loads(a.items):
        k = N(it['name'])
        if (k in weekly or k in monthly) and not it.get('by'):
            name = (weekly.get(k) or monthly.get(k))['name']          # use the list's spelling
            mine.append({**it, 'name': name})
        elif it.get('shared') and not it.get('by'):                    # shared but not on a list: counted, not ticked
            mine.append({k2: v for k2, v in it.items() if k2 != 'shared'})
        else:
            e = {'name': it['name'], 'price': round(float(it.get('price', 0)) + float(it.get('tax', 0)), 2)}
            if it.get('by') in ('nahin', 'amin'): e['by'] = it['by']   # one person's own item: they owe the payer
            excluded.append(e)
    if any(not e['price'] for e in excluded):
        sys.exit('Excluded item without a price: ' + ', '.join(e['name'] for e in excluded if not e['price']))
    total = float(a.total)
    amount = round(total - sum(e['price'] for e in excluded), 2)

    d['visits'].append({'id': vid, 'date': a.date, 'shop': a.shop, 'amount': f'{amount:.2f}', 'receipt': receipt, 'paidBy': a.paid,
                        'items': mine, 'receiptTotal': f'{total:.2f}', 'excluded': excluded, 't': t})

    in_week = a.date >= pk
    for it in mine:
        k = N(it['name'])
        if k in weekly and in_week:
            d['checks'][weekly[k]['id']] = {'c': True, 'q': str(it.get('qty', '')), 'v': vid, 't': t}
        elif k in monthly:
            d['mChecks'].setdefault(a.date[:7], {})[monthly[k]['id']] = {'c': True, 'q': str(it.get('qty', '')), 'v': vid, 'd': a.date, 't': t}

    json.dump(d, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps({'visit': vid, 'paid_by': a.paid, 'amount': f'{amount:.2f}', 'receipt_total': f'{total:.2f}',
                      'mine': [i['name'] for i in mine], 'excluded': excluded}, ensure_ascii=False))

if __name__ == '__main__':
    main()
