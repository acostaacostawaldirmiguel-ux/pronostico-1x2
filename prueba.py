import sys, json, numpy as np
from concurrent.futures import ProcessPoolExecutor
from modelo import *
def walk(a):
    l, vida, ridge, w, temps = a; ms = cargar(l); out = []; f = None; ult = None
    for i, m in enumerate(ms):
        if m['s'] not in temps: continue
        if ult is None or (m['d'] - ult).days >= 5:
            prev = [x for x in ms if x['d'] < m['d']]; f = ajustar(prev, m['d'], vida, ridge, w); ult = m['d']
        L, A = lambdas(f, m['h'], m['a']); M = matriz(L, A)
        out.append((*p1x2(M), M[S > 2].sum(), 0 if m['hg'] > m['ag'] else 1 if m['hg'] == m['ag'] else 2, m['hg'] + m['ag'] > 2, *m['o'], *m['m'], *m['ou']))
    return np.array(out, float)
def ll(p, y): return -np.log(p[np.arange(len(y)), y.astype(int)]).mean()
def corre(pool, v, r, w, t): return np.vstack(list(pool.map(walk, [(l, v, r, w, t) for l in LIGAS])))
if __name__ == '__main__':
    with ProcessPoolExecutor() as pool:
        # hiperparámetros elegidos SOLO con 2024/25
        res = []
        for v in (200, 300, 450):
            for r in (.3, .7, 1.2, 2, 3, 6):
                for w in (.3, .5, .7, 1): D = corre(pool, v, r, w, ('2425',)); res.append((ll(D[:, :3], D[:, 4]), v, r, w))
        res.sort(); print(*res[:5], res[-1], sep='\n'); _, v, r, w = res[0]
        D = corre(pool, v, r, w, ('2526', '2627'))
    y = D[:, 4]; ok = ~np.isnan(D[:, 6:9]).any(1); q = 1 / D[:, 6:9]; q /= q.sum(1, keepdims=True); P = D[:, :3]
    base = np.tile(np.bincount(y.astype(int)) / len(y), (len(y), 1))
    out = dict(vida=v, ridge=r, w=w, n=int(ok.sum()), ll_modelo=ll(P[ok], y[ok]), ll_mercado=ll(q[ok], y[ok]), ll_base=ll(base[ok], y[ok]),
      acierto=float((P[ok].argmax(1) == y[ok]).mean()), acierto_mercado=float((q[ok].argmax(1) == y[ok]).mean()), ou_acierto=float(((D[:, 3] > .5) == D[:, 5]).mean()))
    out['mezcla'] = {a: ll(a * P[ok] + (1 - a) * q[ok], y[ok]) for a in (.1, .25, .5)}
    out['roi'] = []
    for e in (0, .05, .1, .2):
        fila = dict(umbral=e)
        for nom, c in (('media', 6), ('max', 9)):
            O = D[:, c:c + 3]; B = (P * O - 1 > e) & ~np.isnan(O); g = np.where(y[:, None] == np.arange(3), O - 1, -1)[B]
            fila[nom] = dict(n=int(B.sum()), roi=float(g.mean()), ee=float(g.std() / len(g) ** .5))
        out['roi'].append(fila)
    # estrategia "mezcla": probabilidad = 25 % modelo + 75 % mercado sin margen
    out['roi_mezcla'] = []
    Z = .25 * P + .75 * q
    for e in (0, .02, .05):
        fila = dict(umbral=e)
        for nom, c in (('media', 6), ('max', 9)):
            O = D[:, c:c + 3]; B = (Z * O - 1 > e) & ~np.isnan(O); g = np.where(y[:, None] == np.arange(3), O - 1, -1)[B]
            fila[nom] = dict(n=int(B.sum()), roi=float(g.mean()) if len(g) else None, ee=float(g.std() / max(len(g), 1) ** .5))
        out['roi_mezcla'].append(fila)
    fav = q[ok].argmax(1); of = D[ok, 6:9][np.arange(ok.sum()), fav]; g = np.where(fav == y[ok], of - 1, -1)
    out['roi_favorito'] = float(g.mean()); out['margen'] = float((1 / D[ok, 6:9]).sum(1).mean() - 1)
    pf = P.ravel(); hit = (y[:, None] == np.arange(3)).ravel()
    out['calib'] = [dict(p=float(pf[s].mean()), r=float(hit[s].mean()), n=int(s.sum())) for lo in np.arange(0, .9, .1) for s in [(pf >= lo) & (pf < lo + .1)] if s.sum() > 25]
    json.dump(out, open('prueba.json', 'w'), indent=1); print(json.dumps(out, indent=1))
