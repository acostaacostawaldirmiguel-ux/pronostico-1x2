"""Ajusta el modelo con todo lo jugado y escribe app/datos.json. Uso: python3 exportar.py [--descargar]"""
import sys, json, subprocess
from modelo import *
N = {}  # nombre football-data -> (nombre visible, nombre en el calendario)
for ln in '''Alaves|Alavés|Deportivo Alavés
Ath Bilbao|Athletic Club|Athletic Club
Ath Madrid|Atlético de Madrid|Atlético de Madrid
Barcelona|Barcelona|FC Barcelona
Betis|Betis|Real Betis
Elche|Elche|Elche CF
Espanol|Espanyol|RCD Espanyol de Barcelona
Getafe|Getafe|Getafe CF
La Coruna|Deportivo|RC Deportivo
Levante|Levante|Levante UD
Malaga|Málaga|Málaga CF
Osasuna|Osasuna|CA Osasuna
Santander|Racing|R. Racing Club
Sevilla|Sevilla|Sevilla FC
Sociedad|Real Sociedad|Real Sociedad
Valencia|Valencia|Valencia CF
Vallecano|Rayo Vallecano|Rayo Vallecano
Villarreal|Villarreal|Villarreal CF
Man City|Manchester City|Man City
Man United|Manchester United|Man Utd
Nott'm Forest|Nottingham Forest|Nott'm Forest
Tottenham|Tottenham|Spurs
Inter|Inter|Internazionale
Augsburg|Augsburgo|FC Augsburg
Bayern Munich|Bayern Múnich|FC Bayern München
Dortmund|Borussia Dortmund|Borussia Dortmund
Ein Frankfurt|Eintracht Fráncfort|Eintracht Frankfurt
Elversberg|Elversberg|SV Elversberg
FC Koln|Colonia|1. FC Köln
Freiburg|Friburgo|Sport-Club Freiburg
Hamburg|Hamburgo|Hamburger SV
Hoffenheim|Hoffenheim|TSG Hoffenheim
Leverkusen|Bayer Leverkusen|Bayer 04 Leverkusen
M'gladbach|Mönchengladbach|Borussia Mönchengladbach
Mainz|Mainz|1. FSV Mainz 05
Paderborn|Paderborn|SC Paderborn 07
Schalke 04|Schalke 04|FC Schalke 04
Stuttgart|Stuttgart|VfB Stuttgart
Union Berlin|Unión Berlín|1. FC Union Berlin
Werder Bremen|Werder Bremen|SV Werder Bremen
Angers|Angers|Angers SCO
Auxerre|Auxerre|AJ Auxerre
Brest|Brest|Stade Brestois 29
Le Havre|Le Havre|Havre Athletic Club
Le Mans|Le Mans|Le Mans FC
Lens|Lens|RC Lens
Lille|Lille|LOSC Lille
Lorient|Lorient|FC Lorient
Lyon|Lyon|Olympique Lyonnais
Marseille|Marsella|Olympique de Marseille
Monaco|Mónaco|AS Monaco
Nice|Niza|OGC Nice
Paris SG|PSG|Paris Saint-Germain
Rennes|Rennes|Stade Rennais FC
Strasbourg|Estrasburgo|RC Strasbourg Alsace
Toulouse|Toulouse|Toulouse FC
Troyes|Troyes|ESTAC Troyes'''.split('\n'): a, b, c = ln.split('|'); N[a] = (b, c)
if '--descargar' in sys.argv:
    import os
    os.makedirs('datos', exist_ok=True); os.makedirs('app', exist_ok=True)
    for l, f in LIGAS.items():
        us = [(f'https://www.football-data.co.uk/mmz4281/{t}/{l}.csv', f'fd-{t}-{l}.csv') for t in TEMP if t == TEMP[-1] or not os.path.exists(f'datos/fd-{t}-{l}.csv')]
        for u, o in us + [(f'https://fixturedownload.com/feed/json/{f}-20{TEMP[-1][:2]}', f'fx-{f}.json')]:
            subprocess.run(['curl', '-fsSL', '--retry', '3', '-m', '40', '-o', f'datos/{o}.tmp', u], check=True)
            # una descarga rota o más corta que la anterior nunca sustituye a la buena
            if o.endswith('.csv'):
                n = lambda p: sum(1 for _ in open(p, encoding='utf-8-sig')) if os.path.exists(p) else 0
                assert open(f'datos/{o}.tmp', encoding='utf-8-sig').readline().startswith('Div,') and n(f'datos/{o}.tmp') >= n(f'datos/{o}'), o
            else: assert len(json.load(open(f'datos/{o}.tmp'))) >= 300, o
            os.replace(f'datos/{o}.tmp', f'datos/{o}')
if '--descargar' in sys.argv:
    import fichas
    try: fichas.bajar(list(fichas.DESDE), fichas.DESDE)
    except Exception as e: print('AVISO: fichas sin actualizar', repr(e)[:200])
def estadisticas_app(l, fic, eq, ids):
    """Añade es (liga), e/jc/ju (equipos). Si algo falla, la liga se queda sin este bloque y la app lo oculta."""
    from plantillas import para_app
    prop = sup = None
    if l in LIGAS:
        from prueba_est import datos
        from fichas import lee
        from collections import Counter
        from datetime import date, timedelta
        prop = datos(l)[1]; C = Counter(); por = {}
        for m in prop:
            for k in (-1, 0, 1): por.setdefault((m['d'] + timedelta(k), m['hg'], m['ag']), []).append(m)
        for x in lee(fic):
            if 'x' in x: continue
            for m in por.get((date.fromisoformat(x['d'][:10]), x['h']['g'], x['a']['g']), []): C[x['h']['id'], m['h']] += 1; C[x['a']['id'], m['a']] += 1
        ids = {}; us = set()
        for (i, n), k in C.most_common():
            if i not in ids and n not in us and k >= 4: ids[i] = n; us.add(n)
        ids = {i: eq.index(n) for i, n in ids.items() if n in eq}; sup = {n: i for i, n in enumerate(eq)}
        assert len(ids) == len(eq), (l, len(ids))
    return para_app(fic, prop, ids, sup)
NOM = dict(SP1='LaLiga', E0='Premier League', I1='Serie A', D1='Bundesliga', F1='Ligue 1')
def pon_est(L, l, fic, eq, ids):
    from fichas import EUR
    try:
        es, T = estadisticas_app(l, fic or EUR[l], eq, ids); L['es'] = es
        for i, t in enumerate(L['eq']): t.update(T.get(i, dict(e=[0] * 8, jc=[0] * 3, ju=[])))
    except Exception as e:
        print('AVISO: estadísticas sin actualizar', l, repr(e)[:200])
PR = json.load(open('prueba2.json')); ligas = []; r3 = lambda v: round(float(v), 3)
for l, f in LIGAS.items():
    ms = cargar(l); hoy = max(m['d'] for m in ms); act = [m for m in ms if m['s'] == TEMP[-1]]
    G = ajustar(ms, hoy, **CFG); C = ajustar(ms, hoy, 300, 40, 1, 'cor')
    eq = sorted({m['h'] for m in act} | {m['a'] for m in act}, key=lambda t: N.get(t, (t,))[0]); cal = {N.get(t, (t, t))[1]: i for i, t in enumerate(eq)}
    T = []
    for t in eq:
        p = [m for m in act if t in (m['h'], m['a'])]; v = []
        for m in p:
            loc = m['h'] == t; gf, gc = (m['hg'], m['ag']) if loc else (m['ag'], m['hg']); xf, xc = (m['hx'], m['ax']) if loc else (m['ax'], m['hx'])
            v.append((gf, gc, xf, xc, m['a'] if loc else m['h'], int(loc)))
        T.append(dict(n=N.get(t, (t,))[0], a=r3(G['at'][t]), d=r3(G['de'][t]), ca=r3(C['at'][t]), cd=r3(C['de'][t]), pj=len(v), pts=sum(3 * (x[0] > x[1]) + (x[0] == x[1]) for x in v),
            gf=sum(x[0] for x in v), gc=sum(x[1] for x in v), xf=round(float(np.nanmean([x[2] for x in v])), 2), xc=round(float(np.nanmean([x[3] for x in v])), 2),
            u=[[x[0], x[1], eq.index(x[4]), x[5]] for x in v[-5:]]))
    for p, t in enumerate(sorted(T, key=lambda t: (-t['pts'], t['gc'] - t['gf'], -t['gf']))): t['pos'] = p + 1
    fx = json.load(open(f'datos/fx-{f}.json'))
    P = [[x['DateUtc'].replace(' ', 'T'), cal[x['HomeTeam']], cal[x['AwayTeam']], x['RoundNumber']] for x in fx if x['HomeTeamScore'] is None]
    jug = {(m['h'], m['a']) for m in act}; P = [x for x in P if (eq[x[1]], eq[x[2]]) not in jug]
    ligas.append(dict(id=l, n=NOM[l], hasta=str(hoy), mu=r3(G['mu']), loc=r3(G['loc']), cmu=r3(C['mu']), cloc=r3(C['loc']), eq=T, prox=sorted(P)))
    pon_est(ligas[-1], l, None, eq, None)
    print(l, len(eq), 'pendientes', len(P), P and min(P)[0], [t['n'] for t in sorted(T, key=lambda t: -t['a'] - t['d'])[:4]], [t['n'] for t in sorted(T, key=lambda t: t['pos'])[:4]])
assert all(len(L['eq']) in (18, 20) for L in ligas)

def latinas():
    from latam import LAT, CUOTAS, cargar_lat, descargar
    from datetime import timedelta
    if '--descargar' in sys.argv: descargar()
    PL = json.load(open('prueba_lat.json')); sal = []
    for l, n in LAT.items():
        ms, pend, nom = cargar_lat(l); hoy = ms[-1]['d']; K = PL['con' if l in CUOTAS else 'sin']; v, r, w, wm, rl = K['cfg']
        G = ajustar(ms, hoy, v, r, w, wm=wm, rl=rl); cor = l in PL['corners']; C = ajustar(ms, hoy, 300, 40, 1, 'cor') if cor else None
        nv = [float(np.percentile(list(G[k].values()), 20)) for k in ('at', 'de')]
        for x in pend: nom[x[1]], nom[x[2]] = x[3], x[4]
        ult = [m for m in ms if (hoy - m['d']).days <= 365]; act = {t for m in ms if (hoy - m['d']).days <= 180 for t in (m['h'], m['a'])}; prox = {t for x in pend for t in x[1:3]}
        eq = sorted(prox if len(prox) >= .8 * len(act) else act | prox, key=lambda t: nom[t]); ix = {t: i for i, t in enumerate(eq)}; T = []
        for t in eq:
            u = [(m['hg'], m['ag'], m['a'], 1) if m['h'] == t else (m['ag'], m['hg'], m['h'], 0) for m in ult if t in (m['h'], m['a'])]
            T.append(dict(n=nom[t], a=r3(G['at'].get(t, nv[0])), d=r3(G['de'].get(t, nv[1])), o=r3(G['ho'].get(t, 0)), ca=r3(C['at'].get(t, 0)) if cor else 0, cd=r3(C['de'].get(t, 0)) if cor else 0, pj=len(u),
                pts=sum(3 * (x[0] > x[1]) + (x[0] == x[1]) for x in u), gf=sum(x[0] for x in u), gc=sum(x[1] for x in u), u=[[x[0], x[1], ix.get(x[2], nom[x[2]]), x[3]] for x in u[-5:]]))
        lunes = lambda t: (lambda d: str(d - timedelta(days=d.weekday())))((t - timedelta(hours=5)).date())
        sal.append(dict(id=l, n=n, lat=1, cor=int(cor), cuotas=int(l in CUOTAS), c=K['c'], hasta=str(hoy), mu=r3(G['mu']), loc=r3(G['loc']), cmu=r3(C['mu']) if cor else 0, cloc=r3(C['loc']) if cor else 0, eq=T,
            prox=[[t.strftime('%Y-%m-%dT%H:%M:00Z'), ix[h], ix[a], lunes(t)] for t, h, a, _, _ in pend]))
        from fichas import LATF
        if l in LATF and l != 'par.1': pon_est(sal[-1], l, l, eq, ix)
        print(l, len(eq), 'pendientes', len(pend), [t['n'] for t in sorted(T, key=lambda t: -t['a'] - t['d'])[:4]], 'nuevos', [t['n'] for t in T if not t['pj']])
    return sal, PL
try: L2, PL = latinas()
except Exception as e:  # si ESPN falla, Europa se actualiza igual y se conservan las latinas publicadas
    v = json.load(open('app/datos.json')); L2 = [x for x in v['ligas'] if x.get('lat')]; PL = v['pruebaLat']; assert L2; print('AVISO: ligas latinoamericanas sin actualizar:', repr(e)[:300])
ligas += L2
try:
    from valor import valor
    VA = valor('--descargar' in sys.argv, lambda t: N.get(t, (t,))[0])
except Exception as e:  # sin cuotas nuevas se conservan las publicadas; la app oculta los partidos ya empezados
    VA = json.load(open('app/datos.json')).get('valor'); print('AVISO: cuotas sin actualizar:', repr(e)[:300])
assert all(np.isfinite([t['a'], t['d'], t['ca'], t['cd']]).all() for L in ligas for t in L['eq'])
PE, PJ = json.load(open('prueba_est.json')), json.load(open('prueba_jug.json'))
json.dump(dict(pest=dict(eur=PE['res'], lat=PE['lat']), pjug=PJ['res'], dr=PJ['dr'], c=PR['c'], rho=-.06, prueba=PR, pruebaLat=PL, mejor=json.load(open('prueba_mejor.json')), valor=VA, ligas=ligas), open('app/datos.json', 'w'), ensure_ascii=False, separators=(',', ':'))
