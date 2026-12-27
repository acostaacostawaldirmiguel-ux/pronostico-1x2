"""Elige vida y regresión de estadisticas.py con 2024/25 y comprueba con 2025/26 y 2026/27 (5 ligas europeas). Escribe prueba_est.json"""
import csv, json, itertools
from concurrent.futures import ProcessPoolExecutor
from modelo import *
from estadisticas import *
LIN = dict(r=[21.5, 24.5, 27.5], p=[7.5, 8.5, 9.5], c=[8.5, 9.5, 10.5], t=[2.5, 3.5, 4.5, 5.5]); LE = dict(r=[9.5, 12.5, 15.5], p=[3.5, 4.5], c=[3.5, 4.5, 5.5], t=[1.5, 2.5])
def datos(l):
    base = cargar(l); X = {}
    for s in TEMP:
        for x in csv.DictReader(open(f'datos/fd-{s}-{l}.csv', encoding='utf-8-sig')):
            if x.get('HC'): X[s, x['HomeTeam'], x['AwayTeam']] = x
    o = []
    for m in base:
        x = X.get((m['s'], m['h'], m['a']))
        if x is None or np.isnan(m['mh']): continue
        g = lambda k: int(float(x[k])) if x.get(k) not in (None, '') else None
        o.append(dict(s=m['s'], d=m['d'], h=m['h'], a=m['a'], hg=m['hg'], ag=m['ag'], rh=g('HS'), ra=g('AS'), ph=g('HST'), pa=g('AST'), ch=g('HC'), ca=g('AC'), th=(g('HY') or 0) + (g('HR') or 0), ta=(g('AY') or 0) + (g('AR') or 0), fz=float(np.log(m['mh'] / m['ma']))))
    return base, o
def corre(j):
    l, k, v, r, fz, tp = j; base, ms = datos(l); out = []; ult = None; G = B = None
    for m in ms:
        if m['s'] not in tp or m[k + 'h'] is None: continue
        if ult is None or (m['d'] - ult).days >= 7:
            ant = [x for x in ms if x['d'] < m['d']]; G = ajusta(ant, m['d'], k, v, r, fz)
            F = ajustar([x for x in base if x['d'] < m['d']], m['d'], **CFG); ult = m['d']
        y, z = lambdas(F, m['h'], m['a']); s = 1.1 * float(np.log(y / z))  # fuerza prevista por el modelo de goles, sin mirar las cuotas del partido
        e = espera(G, m['h'], m['a'], s if fz else 0); out.append((l, m['s'], *e, G['d1'], G['d2'], *G['media'], m[k + 'h'], m[k + 'a']))
    return j, out
ll = lambda p, y: -np.mean(np.where(y, np.log(np.clip(p, 1e-6, 1)), np.log(np.clip(1 - p, 1e-6, 1))))
def mide(o, k):
    R = {}
    for L, c in ((LIN[k], 't'), (LE[k], 'e')):
        for li in L:
            P = []; Q = []; Y = []
            for q in o:
                if c == 't': P.append(mas(q[2] + q[3], q[5], li)); Q.append(mas(q[6] + q[7], q[5], li)); Y.append(q[8] + q[9] > li)
                else:
                    for i in (0, 1): P.append(mas(q[2 + i], q[4], li)); Q.append(mas(q[6 + i], q[4], li)); Y.append(q[8 + i] > li)
            P, Q, Y = map(np.array, (P, Q, Y)); al = np.maximum(P, 1 - P) > .7
            R[f'{c}{li}'] = dict(n=len(Y), p=P.mean(), real=Y.mean(), ac=((P > .5) == Y).mean(), ac0=max(Y.mean(), 1 - Y.mean()), ll=ll(P, Y), ll0=ll(Q, Y), n70=int(al.sum()), p70=float(np.maximum(P, 1 - P)[al].mean()) if al.any() else 0, r70=float(((P > .5) == Y)[al].mean()) if al.any() else 0)
    return {a: {b: round(float(v), 4) for b, v in q.items()} for a, q in R.items()}
if __name__ == '__main__':
    J = [(l, k, v, r, fz, ('2425',)) for l in LIGAS for k in 'rpct' for v in (120, 300, 700) for r in (20, 40, 80, 160) for fz in (True, False)]
    with ProcessPoolExecutor() as px:
        S = {}
        for j, o in px.map(corre, J, chunksize=2): S.setdefault(j[1:5], []).extend(o)
        CFGE = {}
        for k in 'rpct':
            t = sorted((sum(x['ll'] - x['ll0'] for x in mide(o, k).values()) / 7, c) for c, o in S.items() if c[0] == k); CFGE[k] = t[0][1][1:]; print(k, [(round(a, 4), c[1:]) for a, c in t[:3]])
        Z = {}
        for j, o in px.map(corre, [(l, k, *CFGE[k], ('2526', '2627')) for l in LIGAS for k in 'rpct']): Z.setdefault(j[1], []).extend(o)
    R = dict(cfg=CFGE, res={k: mide(o, k) for k, o in Z.items()}); json.dump(R, open('prueba_est.json', 'w'), indent=1)
    for k in R['res']:
        for a, x in R['res'][k].items(): print(k, a, x)
