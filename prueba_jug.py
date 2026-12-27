"""Elige vida y regresión de plantillas.py con partidos hasta la fecha de corte y comprueba con los posteriores. Escribe prueba_jug.json"""
import json
from concurrent.futures import ProcessPoolExecutor
from datetime import timedelta
from fichas import lee, EUR
from estadisticas import ajusta, espera
from plantillas import *
DR = (0, .2, .4, .6)  # dispersión de los remates por jugador
cero = lambda m, d: np.exp(-m) if not d else (1 + m * d) ** (-1 / d)
dos = lambda m, d: 1 - cero(m, d) - (m * np.exp(-m) if not d else m * (1 + m * d) ** (-1 / d - 1))
LS = [*EUR.values(), 'arg.1', 'bra.1', 'mex.1', 'col.1', 'per.1', 'chi.1', 'ecu.1', 'bol.1']; CE = json.load(open('prueba_est.json'))['cfg']
ev = lambda t: 1 - np.exp(-t)
def corre(a):
    l, cfg = a; F = [x for x in lee(l) if 'x' not in x]; E = equipos(F); C = {c: Jugadores(*c) for c in cfg}; O = {c: [] for c in cfg}; ult = None; d0 = fecha(F[0]) + timedelta(100); G = {}; pend = []
    corte = date(2026, 3, 1) if l in EUR.values() else date(2026, 7, 15)
    for x, e in zip(F, E):
        while pend and fecha(pend[0]) < e['d']:
            z = pend.pop(0); [c.suma(z) for c in C.values()]
        if e['d'] >= d0:
            if ult is None or (e['d'] - ult).days >= 7:
                ant = [m for m in E if m['d'] < e['d']]; G = {k: ajusta(ant, e['d'], k, CE[k][0], CE[k][1], False) for k in 'rpt'}; ult = e['d']
            fa = {}
            for k in 'rpt':
                z = espera(G[k], e['h'], e['a']); g = G[k]
                for s, v, t in (('h', z[0], e['h']), ('a', z[1], e['a'])): fa[s, k] = v / (np.exp(g['mu'] + g['loc'] / 2 + g['f'].get(t, 0)))
            for c, S in C.items():
                for s in 'ha':
                    f = np.array([fa[s, 'r'], fa[s, 'p'], fa[s, 'p'], fa[s, 't']])
                    for q in x[s]['j']:
                        if q[3] == 0 or q[2] == 'G' or q[0] not in S.J or S.J[q[0]]['n'] < 5: continue
                        t, p = S.tasa(q[0]); lam = t * f * .92; P = S.P[p][:4] / S.P[p][4] * .92
                        r2 = lambda m: 0
                        O[c].append((e['d'] >= corte, *ev(lam), r2(lam[0]), *ev(P), r2(P[0]), q[4] > 0, q[5] > 0, q[6] > 0, q[9] + q[10] > 0, q[4] > 1, lam[0], P[0], fa[s, 't']))
        pend.append(x)
    return {c: np.array(o, float) for c, o in O.items()}
ll = lambda p, y: float(-np.mean(np.where(y > 0, np.log(p.clip(1e-6, 1)), np.log((1 - p).clip(1e-6, 1)))))
if __name__ == '__main__':
    cfg = [(v, 8, kt) for v in (200, 500) for kt in (8, 25, 60, 150)]
    with ProcessPoolExecutor() as p: R = list(p.map(corre, [(l, cfg) for l in LS]))
    T = {c: np.concatenate([r[c] for r in R]) for c in cfg}
    for o in T.values(): o[:, 5], o[:, 10] = dos(o[:, 16], 0), dos(o[:, 17], 0)
    a = T[cfg[0]][T[cfg[0]][:, 0] == 0]; dr = min(DR, key=lambda d: ll(1 - cero(a[:, 16], d), a[:, 11]) + ll(dos(a[:, 16], d), a[:, 15])); print('dispersión', dr)
    for o in T.values(): o[:, 1], o[:, 5], o[:, 6], o[:, 10] = 1 - cero(o[:, 16], dr), dos(o[:, 16], dr), 1 - cero(o[:, 17], dr), dos(o[:, 17], dr)
    s = sorted((sum(ll(o[o[:, 0] == 0][:, 1 + i], o[o[:, 0] == 0][:, 11 + i]) for i in range(5)), c) for c, o in T.items()); print(s[:4]); c = s[0][1]
    o = T[c][T[c][:, 0] == 1]; res = {}
    for i, n in enumerate(('remata', 'a_puerta', 'marca', 'tarjeta', 'remata2')):
        P, Q, Y = o[:, 1 + i], o[:, 6 + i], o[:, 11 + i]; q = np.quantile(P, .9); top = P >= q
        res[n] = dict(n=len(Y), p=P.mean(), real=Y.mean(), ll=ll(P, Y), ll0=ll(Q, Y), top_p=P[top].mean(), top_real=Y[top].mean(), cal=[[round(float(P[b].mean()), 3), round(float(Y[b].mean()), 3), int(b.sum())] for lo in np.arange(0, 1, .1) for b in [(P >= lo) & (P < lo + .1)] if b.sum() > 100])
        res[n] = {a: v if isinstance(v, (list, int)) else round(float(v), 4) for a, v in res[n].items()}; print(n, res[n])
    json.dump(dict(cfg=c, dr=dr, res=res), open('prueba_jug.json', 'w'), indent=1)
