"""Busca la configuración con mercado pasado. Selección: solo 2024/25. Evaluación final: 2025/26 + 2026/27."""
import json, itertools
from concurrent.futures import ProcessPoolExecutor
from modelo import *
MS = {l: cargar(l) for l in LIGAS}
def estira(l, m, c): g = (l * m) ** .5; r = (l / m) ** (c / 2); return g * r, g / r
def walk(a):
    l, (v, r, w, wm), temps, paso = a; ms = MS[l]; out = []; ult = None
    for m in ms:
        if m['s'] not in temps: continue
        if ult is None or (m['d'] - ult).days >= paso: f = ajustar([x for x in ms if x['d'] < m['d']], m['d'], v, r, w, wm=wm); ult = m['d']
        out.append((*lambdas(f, m['h'], m['a']), 0 if m['hg'] > m['ag'] else 1 if m['hg'] == m['ag'] else 2, *m['o']))
    return np.array(out, float)
def ev(D, c=1.):
    P = np.array([p1x2(matriz(*estira(x[0], x[1], c))) for x in D]); y = D[:, 2].astype(int); return float(-np.log(P[np.arange(len(y)), y]).mean()), float((P.argmax(1) == y).mean()), P, y
if __name__ == '__main__':
    assert all(np.nanmax([m['mh'] for m in x]) < 6 for x in MS.values())
    G = list(itertools.product((20, 30, 40, 60), (.01, .03, .05, .1), (.3, .5, .7), (.8, .9)))
    with ProcessPoolExecutor() as p:
        J = [(l, g, ('2425',), 7) for g in G for l in LIGAS]; R = list(p.map(walk, J, chunksize=5))
        t = sorted((ev(np.vstack(R[i * 5:i * 5 + 5]))[0], g) for i, g in enumerate(G)); print(*t[:6], sep='\n')
        g = t[0][1]; A = np.vstack(list(p.map(walk, [(l, g, ('2425',), 7) for l in LIGAS])))
        c = min((1, 1.03, 1.06, 1.1, 1.15), key=lambda c: ev(A, c)[0]); print('elegido', g, 'c', c)
        for nom, cfg, cc in (('anterior', (200, .7, .5, 0.), 1.1), ('nuevo', g, c)):
            B = np.vstack(list(p.map(walk, [(l, cfg, ('2526', '2627'), 5) for l in LIGAS]))); e = ev(B, cc); ok = ~np.isnan(B[:, 3:]).any(1)
            print(nom, 'n', len(B), 'll', e[0], 'acierto', e[1]); globals()[nom] = e
        q = 1 / B[:, 3:]; q /= q.sum(1, keepdims=True); y = e[3]; print('mercado ll', -np.log(q[np.arange(len(y)), y])[ok].mean(), 'acierto', (q.argmax(1) == y)[ok].mean())
        L = lambda e: -np.log(e[2][np.arange(len(y)), y]); d = L(anterior) - L(nuevo); print('mejora ll', d.mean(), '+-', d.std() / len(d) ** .5)
        a, b = anterior[2].argmax(1) == y, nuevo[2].argmax(1) == y; print('solo nuevo acierta', (b & ~a).sum(), 'solo anterior', (a & ~b).sum())
