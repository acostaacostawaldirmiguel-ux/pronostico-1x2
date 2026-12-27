"""Probabilidades por jugador (rematar, a puerta, marcar, tarjeta) si sale de titular. Tasa por 90' con regresión a la media de su puesto, corregida por el rival."""
import numpy as np
from collections import defaultdict
from datetime import date
MIN = {2: 90, 1: 70, 0: 22}  # minutos aproximados: titular completo, titular cambiado, suplente
EST = dict(r=4, p=5, g=6, t=9)  # columna en la ficha del jugador
def puesto(p):
    if p in ('SUB', ''): return ''
    if p == 'G': return 'G'
    if 'F' in p or p in ('ST', 'LW', 'RW', 'CF') or p.startswith('AM'): return 'F' if not p.startswith('AM') else 'A'
    if 'B' in p or p.startswith('CD') or p == 'SW' or p == 'D': return 'D'
    return 'M'
def fecha(x): return date.fromisoformat(x['d'][:10])
def equipos(F):
    """fichas -> partidos con el formato de estadisticas.ajusta"""
    o = []
    for x in F:
        if 'x' in x: continue
        m = dict(d=fecha(x), h=x['h']['id'], a=x['a']['id'])
        for s in 'ha':
            e = x[s]; m['r' + s], m['p' + s], m['c' + s] = e['r'], e['p'], e['c']; m['t' + s] = None if e['am'] is None else e['am'] + (e['ro'] or 0)
        o.append(m)
    return o
class Jugadores:
    """Acumula con decaimiento: sirve igual para la prueba (partido a partido) y para la app"""
    def __init__(s, vida, k, kt): s.v, s.k, s.kt = vida, k, kt; s.J = {}; s.P = defaultdict(lambda: np.zeros(5))
    def suma(s, x):
        d = fecha(x)
        for l in 'ha':
            for q in x[l]['j']:
                j = s.J.setdefault(q[0], dict(y=np.zeros(4), m=0., u=d, pos=defaultdict(int), tit=0, n=0, eq=x[l]['id'], nom=q[1], fin=[], tot=np.zeros(4, int)))
                f = .5 ** ((d - j['u']).days / s.v); y = np.array([q[EST[k]] for k in 'rpgt'], float); y[3] = min(1, q[9] + q[10]); mi = MIN[q[3]] / 90
                j['y'] = j['y'] * f + y; j['m'] = j['m'] * f + mi; j['u'] = d; j['n'] += 1; j['tit'] += q[3] > 0; j['eq'] = x[l]['id']; j['nom'] = q[1]; j['fin'] = (j['fin'] + [(d, x['i'], q[3])])[-10:]; j['tot'] += y.astype(int)
                p = puesto(q[2])
                if p: j['pos'][p] += 1; s.P[p] += np.r_[y, mi]
    def tasa(s, i):
        j = s.J[i]; p = max(j['pos'], key=j['pos'].get) if j['pos'] else 'M'; P = s.P[p]; b = P[:4] / max(P[4], 1); k = np.array([s.k] * 3 + [s.kt]); return (j['y'] + k * b) / (j['m'] + k), p

def para_app(l, prop, nom2eq, sup=None):
    """Bloque de estadísticas y jugadores de una liga. prop: partidos propios (football-data) o None para usar las fichas; nom2eq: id de ESPN -> índice en la app; sup: False en ligas sin fuerza de goles"""
    import json
    from fichas import lee
    from estadisticas import ajusta
    CE = json.load(open('prueba_est.json'))['cfg']; J = json.load(open('prueba_jug.json')); r3 = lambda v: round(float(v), 3)
    F = [x for x in lee(l) if 'x' not in x]; E = equipos(F); hoy = max(m['d'] for m in E); inv = {i: e for e, i in nom2eq.items()}
    ms = prop or E; id_ = (lambda i: prop and prop_eq[i]) if prop else (lambda i: inv.get(i)); es = {}; T = {i: dict(e=[], jc=[]) for i in set(nom2eq.values())}
    prop_eq = {i: n for n, i in (sup or {}).items()} if prop else {}
    for k in 'rpct':
        G = ajusta(ms, max(m['d'] for m in ms), k, CE[k][0], CE[k][1], bool(prop and CE[k][2])); es[k] = [r3(G[q]) for q in ('mu', 'loc', 'fz', 'd1', 'd2')]
        for i in T: T[i]['e'] += [r3(G['f'].get(id_(i), 0)), r3(G['c'].get(id_(i), 0))]
    es['jl'] = []
    for k in 'rpt':
        G = ajusta(E, hoy, k, CE[k][0], CE[k][1], False); es['jl'].append(r3(G['loc']))
        for i in T: T[i]['jc'].append(r3(G['c'].get(inv.get(i), 0)))
    S = Jugadores(*J['cfg']); por = defaultdict(list)
    for x in F:
        S.suma(x)
        for s in 'ha': por[x[s]['id']].append((x['i'], fecha(x), {q[0]: q[3] for q in x[s]['j']}))
    for i in T:
        u = por.get(inv.get(i), [])[-10:]; o = []
        if not u or (hoy - u[-1][1]).days > 60: T[i]['ju'] = []; continue
        for z, j in S.J.items():
            if j['eq'] != inv[i] or j['n'] < 5: continue
            ti = [q[2].get(z, -1) for q in u]; t, p = S.tasa(z)
            if p == 'G' or sum(v > 0 for v in ti) < 3 or max(ti[-4:]) < 0: continue  # titular 3+ veces en los últimos 10 y visto en los últimos 4
            o.append([j['nom'], p, *[r3(v) for v in t], sum(v > 0 for v in ti[-5:]), j['n'], *[int(v) for v in j['tot']]])
        T[i]['ju'] = sorted(o, key=lambda q: -q[3])[:14]
    return es, T
