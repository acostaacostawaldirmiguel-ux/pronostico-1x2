"""Fichas de cada partido (equipos y jugadores) de ESPN. Se guardan en jugadores/<liga>.jsonl y solo se bajan los partidos que faltan."""
import json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
EUR = dict(SP1='esp.1', E0='eng.1', I1='ita.1', D1='ger.1', F1='fra.1')
LATF = ['arg.1', 'bra.1', 'mex.1', 'col.1', 'per.1', 'chi.1', 'ecu.1', 'par.1', 'bol.1']  # Uruguay y Venezuela no tienen estadísticas
B = 'https://site.api.espn.com/apis/site/v2/sports/soccer/'
CAMPOS = ['totalShots', 'shotsOnTarget', 'totalGoals', 'goalAssists', 'foulsCommitted', 'yellowCards', 'redCards']

def pide(u):
    return json.loads(subprocess.run(['curl', '-fsS', '--compressed', '--retry', '4', '--retry-all-errors', '--retry-delay', '2', '-m', '40', u], capture_output=True, check=True).stdout)

def lee(l):
    f = f'jugadores/{l}.jsonl'
    return [json.loads(x) for x in open(f, encoding='utf-8')] if os.path.exists(f) else []

def ficha(l, i):
    """-> dict con equipos y jugadores, o con x=1 si ESPN no tiene estadísticas de ese partido"""
    r = pide(f'{B}{l}/summary?event={i}'); c = r['header']['competitions'][0]; o = dict(i=i, d=c['date'][:16])
    eq = {x['homeAway']: x for x in c['competitors']}; bs = {t['team']['id']: {s['name']: s['displayValue'] for s in t.get('statistics', [])} for t in r.get('boxscore', {}).get('teams', [])}
    for k, s in (('h', 'home'), ('a', 'away')):
        t = eq[s]['team']; b = bs.get(t['id'], {}); n = lambda q: int(float(b[q])) if b.get(q) not in (None, '') else None
        o[k] = dict(id=t['id'], n=t['displayName'], g=int(eq[s].get('score') or 0), r=n('totalShots'), p=n('shotsOnTarget'), c=n('wonCorners'), am=n('yellowCards'), ro=n('redCards'), j=[])
        for q in next((z.get('roster', []) for z in r.get('rosters', []) if z['team']['id'] == t['id']), []):
            if not (q.get('starter') or q.get('subbedIn')): continue
            st = {z['name']: z.get('value') or 0 for z in q.get('stats', [])}
            # id, nombre, posición, 2=titular 90', 1=titular cambiado, 0=suplente, y las estadísticas
            o[k]['j'].append([q['athlete']['id'], q['athlete'].get('displayName', ''), q.get('position', {}).get('abbreviation', ''), 0 if not q.get('starter') else 1 if q.get('subbedOut') else 2] + [int(st.get(z, 0)) for z in CAMPOS])
    if not (o['h']['r'] or 0) + (o['a']['r'] or 0) or len(o['h']['j']) < 11: return dict(i=i, d=o['d'], x=1)
    return o

def bajar(ligas, desde, tope=400):
    """Liga a liga: un corte de red en una no pierde las demás."""
    t0 = time.time()
    for l in ligas:
        try: bajar_liga([l], desde, tope - (time.time() - t0))
        except Exception as e: print('AVISO: fichas sin actualizar', l, repr(e)[:120])

def bajar_liga(ligas, desde, tope):
    """desde = {liga: 'AAAAMM'}; tope = segundos como máximo (lo que falte se baja en la siguiente ejecución)"""
    t0 = time.time(); os.makedirs('jugadores', exist_ok=True); h = date.today(); J = []
    for l in ligas:
        ya = {x['i'] for x in lee(l)}; y, m = int(desde[l][:4]), int(desde[l][4:]); ms = []
        while (y, m) <= (h.year, h.month): ms.append(f'{y}{m:02d}'); y, m = (y, m + 1) if m < 12 else (y + 1, 1)
        if ya: ms = ms[-2:] if os.environ.get('COMPLETO') is None else ms
        with ThreadPoolExecutor(6) as p: S = list(p.map(lambda q: pide(f'{B}{l}/scoreboard?dates={q}&limit=500')['events'], ms))
        J += sorted({(l, e['id']) for s in S for e in s if e['status']['type']['name'] in ('STATUS_FULL_TIME', 'STATUS_FINAL_PEN') and e['id'] not in ya})
    N = {l: [] for l in ligas}; mal = 0
    def una(j):
        if time.time() - t0 > tope: return None
        try: return j[0], ficha(*j)
        except Exception as e: return j[0], repr(e)[:80]
    with ThreadPoolExecutor(8) as p:
        for r in p.map(una, J):
            if r is None or isinstance(r[1], str): mal += 1
            else: N[r[0]].append(r[1])
    for l, v in N.items():
        if not v: continue
        T = sorted(lee(l) + v, key=lambda x: (x['d'], x['i']))
        with open(f'jugadores/{l}.tmp', 'w', encoding='utf-8') as o: o.writelines(json.dumps(x, ensure_ascii=False, separators=(',', ':')) + '\n' for x in T)
        os.replace(f'jugadores/{l}.tmp', f'jugadores/{l}.jsonl')
    print(ligas[0], 'fichas nuevas', sum(map(len, N.values())), 'sin bajar', mal, f'{time.time() - t0:.0f}s')
DESDE = {**{l: '202508' for l in EUR.values()}, **{l: '202601' for l in LATF}}
if __name__ == '__main__': bajar(sys.argv[1:] or list(DESDE), DESDE)
