"""Latinoamérica: configuración elegida con 2025, validada una vez con 2026. Genera prueba_lat.json."""
import json, itertools
from concurrent.futures import ProcessPoolExecutor
from latam import *
from mejora import estira
CON = list(CUOTAS); SIN = [l for l in LAT if l not in CUOTAS]; MS = {l: cargar_lat(l)[0] for l in LAT}
CORN = [l for l in LAT if np.mean([m['hc'] == m['hc'] for m in MS[l]]) > .7]
def ajusta_nuevos(f):  # equipo sin datos (ascendido): percentil 20 de la liga
    f['nuevo'] = tuple(float(np.percentile(list(f[k].values()), 20)) for k in ('at', 'de')); return f
def walk(a):
    l, (v, r, w, wm, rl), t, cor = a; ms = MS[l]; out = []; ult = None
    for m in ms:
        if m['s'] != t: continue
        if ult is None or (m['d'] - ult).days >= 6:
            pv = [x for x in ms if x['d'] < m['d']]; f = ajusta_nuevos(ajustar(pv, m['d'], v, r, w, wm=wm, rl=rl)); ult = m['d']
            if cor: g = ajustar(pv, m['d'], 300, 40, 1, 'cor')
        out.append((*lambdas(f, m['h'], m['a']), 0 if m['hg'] > m['ag'] else 1 if m['hg'] == m['ag'] else 2, m['hg'], m['ag'], *m['o'], sum(lambdas(g, m['h'], m['a'])) if cor else np.nan, m['hc'] + m['ac']))
    return np.array(out, float)
def ev(D, c=1.):
    P = np.array([p1x2(matriz(*estira(x[0], x[1], c))) for x in D]); y = D[:, 2].astype(int); return float(-np.log(P[np.arange(len(y)), y]).mean()), float((P.argmax(1) == y).mean()), P, y
if __name__ == '__main__':
    out = {}
    with ProcessPoolExecutor() as p:
        for g, L, G in (('con', CON, itertools.product((20, 40, 80, 150), (.01, .05, .3), (.5,), (.8, .9, 1.), (0, 3, 10))), ('sin', SIN, itertools.product((120, 200, 350, 600), (2, 5, 10), (.3, .5, .8), (0,), (0, 3, 10)))):
            G = list(G); R = list(p.map(walk, [(l, x, '2025', 0) for x in G for l in L], chunksize=8)); k = len(L)
            t = sorted((ev(np.vstack(R[i * k:i * k + k]))[0], x) for i, x in enumerate(G)); print(g, *t[:4], 'peor', t[-1][0]); x = t[0][1]
            A = np.vstack(list(p.map(walk, [(l, x, '2025', 0) for l in L]))); c = min((.9, .95, 1, 1.05, 1.1, 1.15, 1.2), key=lambda c: ev(A, c)[0])
            out[g] = dict(cfg=x, c=c, ligas={}); T = {l: d for l, d in zip(L, p.map(walk, [(l, x, '2026', l in CORN) for l in L]))}
            fr = np.bincount(A[:, 2].astype(int)) / len(A)
            def res(D):
                e = ev(D, c); y = e[3]; r = dict(n=len(y), ll=e[0], acierto=e[1], ll_base=float(-np.log(fr[y]).mean()), acierto_local=float((y == 0).mean())); O = D[:, 5:8]; ok = ~np.isnan(O).any(1)
                if ok.mean() > .9: q = 1 / O[ok]; q /= q.sum(1, keepdims=True); r.update(ll_mercado=float(-np.log(q[np.arange(len(q)), y[ok]]).mean()), acierto_mercado=float((q.argmax(1) == y[ok]).mean()))
                M = [matriz(*estira(a[0], a[1], c)) for a in D]; o25 = np.array([m[S > 2].sum() for m in M]); h = D[:, 3] + D[:, 4] > 2; r['mas25'] = dict(p=float(o25.mean()), r=float(h.mean()), acierto=float(((o25 > .5) == h).mean())); return r, e
            for l in L: out[g]['ligas'][l] = res(T[l])[0]; print(l, {a: round(b, 3) if not isinstance(b, dict) else {i: round(j, 3) for i, j in b.items()} for a, b in out[g]['ligas'][l].items()})
            D = np.vstack(list(T.values())); r, e = res(D); out[g]['total'] = r; print(g, 'cfg', x, 'c', c, r)
            P = e[2].ravel(); H = (e[3][:, None] == np.arange(3)).ravel(); out[g]['calib'] = [dict(p=float(P[k].mean()), r=float(H[k].mean()), n=int(k.sum())) for lo in np.arange(0, .9, .1) for k in [(P >= lo) & (P < lo + .1)] if k.sum() > 25]; print([(round(z['p'], 2), round(z['r'], 2), z['n']) for z in out[g]['calib']])
            K = D[~np.isnan(D[:, 8:]).any(1)]; pr = lambda l, k: 1 - sum(np.exp(i * np.log(l) - l - lgamma(i + 1)) for i in range(k + 1))
            print('córners', len(K), 'medias', K[:, 8].mean(), K[:, 9].mean(), 'p>9.5', pr(K[:, 8], 9).mean(), (K[:, 9] > 9).mean(), 'corr', np.corrcoef(K[:, 8], K[:, 9])[0, 1])
    out['corners'] = CORN; print(CORN); json.dump(out, open('prueba_lat.json', 'w'), indent=1)
