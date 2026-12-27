"""Mismos ajustes de prueba_est.json en Latinoamérica (sin la fuerza del modelo de goles): comprobación desde el 15 de julio de 2026."""
import json
from datetime import date
from prueba_est import *
from fichas import lee
from plantillas import equipos
C = json.load(open('prueba_est.json')); Z = {}
for l in ('arg.1', 'bra.1', 'mex.1', 'col.1', 'per.1', 'chi.1', 'ecu.1', 'bol.1'):
    E = equipos(lee(l))
    for k in 'rpct':
        ult = None
        for m in E:
            if m['d'] < date(2026, 7, 15): continue
            if ult is None or (m['d'] - ult).days >= 7: G = ajusta([x for x in E if x['d'] < m['d']], m['d'], k, *C['cfg'][k][:2], False); ult = m['d']
            if m[k + 'h'] is None: continue
            Z.setdefault(k, []).append((l, '', *espera(G, m['h'], m['a']), G['d1'], G['d2'], *G['media'], m[k + 'h'], m[k + 'a']))
C['lat'] = {k: mide(o, k) for k, o in Z.items()}; json.dump(C, open('prueba_est.json', 'w'), indent=1)
for k in C['lat']:
    for a, x in C['lat'][k].items(): print(k, a, {q: x[q] for q in ('n', 'p', 'real', 'll', 'll0', 'n70', 'p70', 'r70')})
