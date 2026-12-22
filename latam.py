"""Ligas latinoamericanas: resultados, córners, tiros y calendario de ESPN (API pública no documentada) + cuotas de cierre de football-data (ARG, BRA, MEX)."""
import csv, json, os, subprocess, sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from modelo import *
LAT = {'arg.1': 'Argentina', 'bra.1': 'Brasil', 'mex.1': 'México', 'col.1': 'Colombia', 'per.1': 'Perú', 'chi.1': 'Chile', 'ecu.1': 'Ecuador', 'uru.1': 'Uruguay', 'par.1': 'Paraguay', 'bol.1': 'Bolivia', 'ven.1': 'Venezuela'}
CUOTAS = {'arg.1': 'ARG', 'bra.1': 'BRA', 'mex.1': 'MEX'}
CAB = 'id,fecha,estado,h,a,hn,an,hg,ag,hst,ast,hc,ac'.split(',')

def mes(l, ym):
    u = f'https://site.api.espn.com/apis/site/v2/sports/soccer/{l}/scoreboard?dates={ym}&limit=500'
    t = subprocess.run(['curl', '-fsS', '--compressed', '--retry', '3', '-m', '40', u], capture_output=True, text=True, check=True).stdout
    filas = []
    for e in json.loads(t)['events']:
        c = e['competitions'][0]; eq = {x['homeAway']: x for x in c['competitors']}; h, a = eq['home'], eq['away']
        s = [{z['name']: z.get('displayValue') for z in x.get('statistics', [])} for x in (h, a)]
        cs, ts = [x.get('wonCorners', '') for x in s], [x.get('shotsOnTarget', '') for x in s]
        if all(v in ('', '0') for v in ts + cs): cs = ts = ['', '']  # sin estadísticas
        filas.append([e['id'], e['date'], e['status']['type']['name'], h['team']['id'], a['team']['id'], h['team']['displayName'], a['team']['displayName'], h.get('score', ''), a.get('score', ''), *ts, *cs])
    return filas

def descargar():
    os.makedirs('datos', exist_ok=True); h = date.today(); m0 = h.year * 12 + h.month - 1
    J = []
    for l in LAT:
        for m in range(2024 * 12, m0 + 7):
            ym = f'{m // 12}{m % 12 + 1:02d}'; f = f'datos/es-{l}-{ym}.csv'
            if m >= m0 - 1 or not os.path.exists(f): J.append((l, ym, f))
    def una(j):
        r = mes(j[0], j[1])
        with open(j[2] + '.tmp', 'w', newline='') as o: csv.writer(o).writerows([CAB] + r)
        os.replace(j[2] + '.tmp', j[2])
    with ThreadPoolExecutor(6) as p: list(p.map(una, J))
    for c in CUOTAS.values():
        subprocess.run(['curl', '-fsSL', '--retry', '3', '-m', '40', '-o', f'datos/{c}.tmp', f'https://www.football-data.co.uk/new/{c}.csv'], check=True)
        assert 'AvgCH' in open(f'datos/{c}.tmp', encoding='utf-8-sig').readline(); os.replace(f'datos/{c}.tmp', f'datos/{c}.csv')

def cargar_lat(l):
    """-> partidos jugados, pendientes, nombres por id"""
    ms, pend, nom, ids = [], [], {}, set()
    for f in sorted(x for x in os.listdir('datos') if x.startswith(f'es-{l}-') and x.endswith('.csv')):
        for x in csv.DictReader(open('datos/' + f)):
            if x['id'] in ids: continue
            ids.add(x['id']); t = datetime.strptime(x['fecha'], '%Y-%m-%dT%H:%MZ')
            if x['estado'] == 'STATUS_SCHEDULED': pend.append((t, x['h'], x['a'], x['hn'], x['an'])); continue
            if x['estado'] not in ('STATUS_FULL_TIME', 'STATUS_FINAL_PEN'): continue  # sin prórrogas, aplazados ni suspendidos
            nom[x['h']], nom[x['a']] = x['hn'], x['an']; g = lambda k: fl(x[k])
            ms.append(dict(d=(t - timedelta(hours=5)).date(), h=x['h'], a=x['a'], hg=int(x['hg']), ag=int(x['ag']), hst=g('hst'), ast=g('ast'), hc=g('hc'), ac=g('ac'), hx=np.nan, ax=np.nan, o=[np.nan] * 3, ou=[np.nan] * 2, cq=[np.nan] * 5))
    ms.sort(key=lambda m: m['d'])
    for m in ms: m['s'] = str(m['d'].year)
    if l in CUOTAS:
        F = [x for x in csv.DictReader(open(f'datos/{CUOTAS[l]}.csv', encoding='utf-8-sig')) if x.get('HG') and x.get('AvgCH') and int(x['Date'][-4:]) >= 2024]
        for x in F: x['d'] = (datetime.strptime(x['Date'] + (x['Time'] or '12:00'), '%d/%m/%Y%H:%M') - timedelta(hours=5)).date()
        # empareja nombres por coincidencia de fecha y marcador, sin listas manuales
        por = {}; [por.setdefault((m['d'] + timedelta(k), m['hg'], m['ag']), []).append(m) for m in ms for k in (-1, 0, 1)]
        C = Counter()
        for x in F:
            for m in por.get((x['d'], int(x['HG']), int(x['AG'])), []): C[x['Home'].strip(), m['h']] += 1; C[x['Away'].strip(), m['a']] += 1
        al = {}; us = set()
        for (n, i), k in C.most_common():
            if n not in al and i not in us and k >= 4: al[n] = i; us.add(i)
        cl = {}
        for x in F: cl.setdefault((al.get(x['Home'].strip()), al.get(x['Away'].strip()), int(x['HG']), int(x['AG'])), []).append(x)
        for m in ms:
            for x in cl.get((m['h'], m['a'], m['hg'], m['ag']), []):
                if abs((x['d'] - m['d']).days) <= 1: m['o'] = [fl(x[k]) for k in ('AvgCH', 'AvgCD', 'AvgCA')]
        goles_1x2(ms)
    return ms, sorted(pend), nom

def goles_1x2(ms):
    """Goles implícitos solo con 1X2 (no hay cuota de más/menos): se fija el total medio de la liga y se busca la diferencia."""
    T = np.mean([m['hg'] + m['ag'] for m in ms]); G = np.linspace(-3, 3, 601)
    P = np.array([p1x2(matriz(T / (1 + np.exp(-g)), T / (1 + np.exp(g)))) for g in G])
    for m in ms:
        if np.isnan(m['o']).any(): m['mh'] = m['ma'] = np.nan; continue
        q = 1 / np.array(m['o']); q /= q.sum(); g = G[np.argmin(((P - q)[:, [0, 2]] ** 2).sum(1))]; m['mh'], m['ma'] = T / (1 + np.exp(-g)), T / (1 + np.exp(g))
if __name__ == '__main__':
    if '--descargar' in sys.argv: descargar()
    for l in LAT:
        ms, p, nom = cargar_lat(l); print(l, len(ms), Counter(m['s'] for m in ms), 'cuotas', sum(m['o'][0] == m['o'][0] for m in ms), 'córners', sum(m['hc'] == m['hc'] for m in ms), 'pend', len(p), 'equipos', len(nom), ms[-1]['d'], round(np.mean([m['hg'] for m in ms]), 2), round(np.mean([m['ag'] for m in ms]), 2))
