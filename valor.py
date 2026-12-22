"""Cuotas con valor: próximos partidos donde alguna casa paga más de lo justo. La regla se eligió con 2016-2023 y se comprobó con 2023-2026 (ver estudio/)."""
import csv, io, os, subprocess
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from modelo import *
VL = dict(E0='Premier League', E1='Championship', E2='League One', E3='League Two', SC0='Escocia', SP1='LaLiga', SP2='LaLiga 2', I1='Serie A', I2='Serie B', D1='Bundesliga', D2='2. Bundesliga',
    F1='Ligue 1', F2='Ligue 2', N1='Países Bajos', B1='Bélgica', P1='Portugal', T1='Turquía', G1='Grecia')
CASAS = dict(B365='Bet365', BFD='Betfred', BV='BetVictor', BW='bwin', PP='Paddy Power', SKB='Sky Bet')
# resultados del estudio: n, aciertos y balance por 100 apostados
ESTUDIO = dict(n=15600, acierto=.566, cuota=1.81, roi=.021, media=-.025, rec=dict(n=2510, acierto=.567, roi=.021, err=.018), temp={'2021/22': 2367, '2025/26': 267})

def num(x, *ks):
    for k in ks:
        try:
            v = float(x.get(k) or '')
            if np.isfinite(v): return v
        except ValueError: pass
    return np.nan

def justa(av):
    """Probabilidades sin el margen de la casa (método de la potencia)."""
    I = 1 / np.array(av); lo, hi = 1., 3.
    for _ in range(45):
        k = (lo + hi) / 2
        if (I ** k).sum() > 1: lo = k
        else: hi = k
    P = I ** ((lo + hi) / 2); return P / P.sum()

def elegir(pm, av, mx):
    """pm, av, mx en orden 1, X, 2, más de 2,5, menos de 2,5. Devuelve [(i, p, cuota máxima, media, mínima aceptable)]."""
    if not all(v > 1 for v in av): return []
    q = np.r_[justa(av[:3]), justa(av[3:])]; P = .15 * np.array(pm) + .85 * q
    return [(i, P[i], mx[i], av[i], max(1.6, 1 / P[i])) for i in range(5) if P[i] > .5 and 1.6 <= mx[i] <= 2.05 and P[i] * mx[i] > 1 and mx[i] < av[i] * 1.35]

def baja(u, o, cab):
    subprocess.run(['curl', '-fsSL', '--retry', '3', '-m', '40', '-o', o + '.tmp', u], check=True)
    assert open(o + '.tmp', encoding='utf-8-sig', errors='replace').readline().startswith(cab), o
    os.replace(o + '.tmp', o)

def historia(l):
    ms = []
    for s in TEMP[-2:]:
        for x in csv.DictReader(open(f'datos/fd-{s}-{l}.csv', encoding='utf-8-sig', errors='replace')):
            if not x.get('HomeTeam') or not x.get('FTHG'): continue
            ms.append(dict(d=datetime.strptime(x['Date'], '%d/%m/%Y').date(), h=x['HomeTeam'], a=x['AwayTeam'], hg=int(x['FTHG']), ag=int(x['FTAG']), hx=np.nan, ax=np.nan, hst=num(x, 'HST'), ast=num(x, 'AST'),
                o=[num(x, 'Avg' + k) for k in 'HDA'], ou=[num(x, 'Avg>2.5'), num(x, 'Avg<2.5')], cq=[num(x, 'AvgC' + k, 'PSC' + k) for k in 'HDA'] + [num(x, 'AvgC' + k, 'Avg' + k) for k in ('>2.5', '<2.5')]))
    ms.sort(key=lambda m: m['d']); goles_mercado(ms); return ms

def valor(descargar=True, nombre=lambda t: t, ahora=None):
    ahora = ahora or datetime.now(timezone.utc); hoy = ahora.date(); u = 'https://www.football-data.co.uk/'
    if descargar:
        os.makedirs('datos', exist_ok=True); baja(u + 'fixtures.csv', 'datos/cuotas.csv', 'Div,')
    X = [x for x in csv.DictReader(open('datos/cuotas.csv', encoding='utf-8-sig', errors='replace')) if x.get('Div') in VL and x.get('HomeTeam')]
    for x in X: x['t'] = datetime.strptime(x['Date'] + ' ' + (x.get('Time') or '15:00'), '%d/%m/%Y %H:%M').replace(tzinfo=ZoneInfo('Europe/London')).astimezone(timezone.utc)
    X = [x for x in X if x['t'] > ahora]; L = sorted({x['Div'] for x in X})
    if descargar:
        with ThreadPoolExecutor(6) as p: list(p.map(lambda a: baja(f'{u}mmz4281/{a[0]}/{a[1]}.csv', f'datos/fd-{a[0]}-{a[1]}.csv', 'Div,'), [(s, l) for l in L for s in TEMP[-2:] if not (l in LIGAS and os.path.exists(f'datos/fd-{s}-{l}.csv'))]))
    out = []; vistos = 0
    for l in L:
        ms = [m for m in historia(l) if (hoy - m['d']).days <= 420]; fi = ajustar(ms, hoy, **CFG)
        for x in X:
            if x['Div'] != l: continue
            h, a = x['HomeTeam'], x['AwayTeam']
            if h not in fi['at'] or a not in fi['at']: print('AVISO: equipo sin historial', l, h, a); continue
            av, mx = ([num(x, c + k) for k in ('H', 'D', 'A', '>2.5', '<2.5')] for c in ('Avg', 'Max')); vistos += all(v > 1 for v in av)
            y, z = lambdas(fi, h, a); r = (y / z) ** .55; g = (y * z) ** .5; M = matriz(g * r, g / r); o = M[S > 2].sum(); H, A = nombre(h), nombre(a)
            for i, p, c, m, mi in elegir([*p1x2(M), o, 1 - o], av, mx):
                k = ('H', 'D', 'A', '>2.5', '<2.5')[i]; casa = [n for b, n in CASAS.items() if abs(num(x, b + k) - c) < 1e-9]
                out.append(dict(t=x['t'].strftime('%Y-%m-%dT%H:%M:00Z'), l=VL[l], h=H, a=A, s=['Gana ' + H, 'Empate', 'Gana ' + A, 'Más de 2,5 goles', 'Menos de 2,5 goles'][i],
                    p=round(float(p), 3), max=round(c, 2), avg=round(m, 2), min=float(np.ceil(mi * 100 - 1e-9) / 100), casa=casa))
    print('cuotas con valor:', len(out), 'de', vistos, 'partidos con cuotas')
    return dict(dia=str(hoy), n=vistos, ops=sorted(out, key=lambda o: (o['t'], -o['p'])), estudio=ESTUDIO)
if __name__ == '__main__': print(valor())
