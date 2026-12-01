#!/usr/bin/env python3
"""Add one market visit to data.json (used by Claude after reading a receipt).

Usage:
  python3 tools/add_visit.py --date 2026-12-03 --shop "Walmart" --amount 23.45 \
      --receipt /path/to/blurred.jpg \
      --items '[{"name":"Onion","qty":"3","unit":"lbs"},{"name":"Greek yogurt","qty":"1","unit":"pcs"}]'

Item names that match the Weekly or Monthly list (case-insensitive) get ticked
and linked to the visit; other items are only recorded in the visit report.
"""
import argparse, json, random, string, time, datetime, shutil, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESET_HOUR = 8

def period_key(now):
    m = (now - datetime.timedelta(days=now.weekday())).replace(hour=RESET_HOUR, minute=0, second=0, microsecond=0)
    if m > now: m -= datetime.timedelta(days=7)
    return m.strftime('%Y-%m-%d')

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--date', required=True); ap.add_argument('--shop', required=True)
    ap.add_argument('--amount', required=True); ap.add_argument('--receipt')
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

    items = json.loads(a.items)
    d['visits'].append({'id': vid, 'date': a.date, 'shop': a.shop, 'amount': f'{float(a.amount):.2f}',
                        'receipt': receipt, 'items': items, 't': t})

    weekly = {i['name'].strip().lower(): i for i in d['items']}
    monthly = {i['name'].strip().lower(): i for i in d['mItems']}
    in_week = a.date >= pk
    ticked, extra = [], []
    for it in items:
        k = it['name'].strip().lower()
        if k in weekly and in_week:
            d['checks'][weekly[k]['id']] = {'c': True, 'q': str(it.get('qty', '')), 'v': vid, 't': t}; ticked.append(it['name'])
        elif k in monthly:
            mk = a.date[:7]
            d['mChecks'].setdefault(mk, {})[monthly[k]['id']] = {'c': True, 'q': str(it.get('qty', '')), 'v': vid, 'd': a.date, 't': t}
            ticked.append(it['name'])
        else:
            extra.append(it['name'])

    json.dump(d, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps({'visit': vid, 'receipt': receipt, 'ticked': ticked, 'visit_only': extra}, ensure_ascii=False))

if __name__ == '__main__':
    main()
