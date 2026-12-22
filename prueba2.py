"""Corrección de favoritos (c, ajustada en 2024/25) y validación por mercados en 2025/26 + 2026/27."""
import json
from concurrent.futures import ProcessPoolExecutor
from modelo import *
def walk(l):
    ms = cargar(l); out = []; ult = None
    for m in ms:
        if m['s'] == '2324': continue
        if ult is None or (m['d'] - ult).days >= 5:
            prev = [x for x in ms if x['d'] < m['d']]; f = ajustar(prev, m['d'], **CFG); g = ajustar(prev, m['d'], 300, 40, 1, 'cor'); ult = m['d']
        out.append((m['s'], *lambdas(f, m['h'], m['a']), sum(lambdas(g, m['h'], m['a'])), m['hg'], m['ag'], m['hc'] + m['ac'], *m['o']))
    return out
def estira(l, m, c): g = (l * m) ** .5; r = (l / m) ** (c / 2); return g * r, g / r
def nll(p, y): p = np.clip(p, 1e-6, 1 - 1e-6); return float(-np.where(y, np.log(p), np.log(1 - p)).mean())
if __name__ == '__main__':
    with ProcessPoolExecutor() as p: R = sum(p.map(walk, LIGAS), [])
    A = [r for r in R if r[0] == '2425']; B = [r for r in R if r[0] != '2425' and r[7] == r[7]]
    res = lambda r: 0 if r[4] > r[5] else 1 if r[4] == r[5] else 2
    def P(D, c): return np.array([p1x2(matriz(*estira(r[1], r[2], c))) for r in D])
    L = lambda D, c: float(-np.log(P(D, c)[np.arange(len(D)), [res(r) for r in D]]).mean())
    cs = [1, 1.05, 1.1, 1.15, 1.2, 1.25, 1.3, 1.4]; t = {c: L(A, c) for c in cs}; c = min(t, key=t.get)
    print('2024/25', t, 'elegido', c); print('fuera de muestra: sin', L(B, 1), 'con', L(B, c))
    Q = P(B, c); y = np.array([res(r) for r in B]); O = np.array([r[7:10] for r in B]); q = 1 / O; q /= q.sum(1, keepdims=True)
    hit = y[:, None] == np.arange(3); s = dict(c=c, n=len(B), partidos_desde=2025, acierto=float((Q.argmax(1) == y).mean()), acierto_mercado=float((q.argmax(1) == y).mean()),
      ll=L(B, c), ll_mercado=float(-np.log(q[np.arange(len(y)), y]).mean()), margen=float((1 / O).sum(1).mean() - 1), roi={})
    F = np.bincount([res(r) for r in A], minlength=3) / len(A); s['ll_base'] = float(-np.log(F[y]).mean()); s['acierto_local'] = float((y == 0).mean())
    Z = .25 * Q + .75 * q; s['ll_mezcla'] = float(-np.log(Z[np.arange(len(y)), y]).mean())
    for n, sel in dict(modelo=Q * O > 1.05, mezcla=Z * O > 1, favorito=q == q.max(1, keepdims=True), todo=O > 0).items():
        g = np.where(hit, O - 1, -1)[sel]; s['roi'][n] = dict(n=len(g), roi=float(g.mean()), ee=float(g.std() / len(g) ** .5))
    s['calib'] = [dict(p=float(Q[k].mean()), r=float(hit[k].mean()), n=int(k.sum())) for lo in np.arange(0, .9, .1) for k in [(Q >= lo) & (Q < lo + .1)] if k.sum() > 25]
    M = [matriz(*estira(r[1], r[2], c)) for r in B]; tot = np.array([r[4] + r[5] for r in B]); amb = np.array([min(r[4], r[5]) > 0 for r in B])
    mk = {'Más de 1.5': ([m[S > 1].sum() for m in M], tot > 1), 'Más de 2.5': ([m[S > 2].sum() for m in M], tot > 2), 'Más de 3.5': ([m[S > 3].sum() for m in M], tot > 3), 'Ambos marcan': ([m[1:, 1:].sum() for m in M], amb)}
    C = [r for r in B if r[6] == r[6]]; ct = np.array([r[6] for r in C]); lc = np.array([r[3] for r in C]); print('córners var/mu', ((ct - lc) ** 2).mean() / lc.mean(), 'media', ct.mean(), lc.mean(), 'corr', np.corrcoef(ct, lc)[0, 1])
    pois = lambda l, k: 1 - sum(np.exp(i * np.log(l) - l - lgamma(i + 1)) for i in range(k + 1))
    for k in (8, 9, 10): mk[f'Más de {k}.5 córners'] = (pois(lc, k), ct > k)
    s['mercados'] = {}
    for n, (p, h) in mk.items():
        p = np.array(p); s['mercados'][n] = dict(p=float(p.mean()), r=float(h.mean()), acierto=float(((p > .5) == h).mean()), base=float(max(h.mean(), 1 - h.mean())), nll=nll(p, h), nll_base=nll(np.full(len(h), h.mean()), h))
    json.dump(s, open('prueba2.json', 'w'), indent=1, ensure_ascii=False)
    for k, v in s.items(): print(k, v if not isinstance(v, dict) else ''); isinstance(v, dict) and [print('   ', a, b) for a, b in v.items()]
