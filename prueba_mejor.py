"""¿Qué habría pasado siguiendo cada semana las opciones más probables del modelo? 2025/26 en adelante (Europa) y 2026 (Latinoamérica). Genera prueba_mejor.json."""
import json
from concurrent.futures import ProcessPoolExecutor
from datetime import timedelta
from latam import *
from mejora import estira
PL = json.load(open('prueba_lat.json')); PR = json.load(open('prueba2.json'))
def walk(l):
    lat = l in LAT; ms = cargar_lat(l)[0] if lat else cargar(l); K = PL['con' if l in CUOTAS else 'sin'] if lat else None; c = K['c'] if lat else PR['c']; out = []; ult = None
    for m in ms:
        if m['s'] not in (('2026',) if lat else ('2526', '2627')): continue
        if ult is None or (m['d'] - ult).days >= 5:
            pv = [x for x in ms if x['d'] < m['d']]; ult = m['d']
            if lat: v, r, w, wm, rl = K['cfg']; f = ajustar(pv, m['d'], v, r, w, wm=wm, rl=rl); f['nuevo'] = tuple(float(np.percentile(list(f[k].values()), 20)) for k in ('at', 'de'))
            else: f = ajustar(pv, m['d'], **CFG)
        M = matriz(*estira(*lambdas(f, m['h'], m['a']), c)); p = p1x2(M); o = M[S > 2].sum(); b = M[1:, 1:].sum(); t = m['hg'] + m['ag']; res = 0 if m['hg'] > m['ag'] else 1 if m['hg'] == m['ag'] else 2; am = min(m['hg'], m['ag']) > 0
        sem = str(m['d'] - timedelta(days=m['d'].weekday()))
        for i in range(3): out.append((sem, lat, 'gana', float(p[i]), res == i, m['o'][i]))
        out += [(sem, lat, 'goles', float(o), t > 2, m['ou'][0]), (sem, lat, 'goles', float(1 - o), t <= 2, m['ou'][1]), (sem, lat, 'ambos', float(b), am, np.nan), (sem, lat, 'ambos', float(1 - b), not am, np.nan)]
    return out
if __name__ == '__main__':
    with ProcessPoolExecutor() as p: R = sum(p.map(walk, [*LIGAS, *LAT]), [])
    out = {}
    for fam in ('gana', 'goles', 'ambos'):
        for n in (1, 5):
            sem = {}
            for r in R:
                if r[2] == fam: sem.setdefault(r[0], []).append(r)
            X = [r for s in sem.values() for r in sorted(s, key=lambda r: -r[3])[:n]]; g = np.array([(r[5] - 1 if r[4] else -1) for r in X if r[5] == r[5]])
            z = dict(n=len(X), semanas=len(sem), p=float(np.mean([r[3] for r in X])), acierto=float(np.mean([r[4] for r in X])), con_cuota=len(g))
            if len(g) > 30: z.update(cuota=float(np.mean([r[5] for r in X if r[5] == r[5]])), roi=float(g.mean()), ee=float(g.std() / len(g) ** .5))
            out[f'{fam}{n}'] = z; print(fam, n, {k: round(v, 3) for k, v in z.items()})
    json.dump(out, open('prueba_mejor.json', 'w'), indent=1)
