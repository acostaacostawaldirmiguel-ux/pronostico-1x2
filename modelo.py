"""Dixon-Coles con decaimiento temporal y regresión a la media. Ver README.md."""
import csv, numpy as np
from datetime import datetime, date
from math import lgamma
LIGAS = dict(SP1='la-liga', E0='epl', I1='serie-a', D1='bundesliga', F1='ligue-1')
TEMP = ['2324', '2425', '2526', '2627']
CFG = dict(vida=20, ridge=0.01, w=0.3, wm=0.9)  # elegido en mejora.py con 2024/25
fl = lambda v: float(v) if v not in (None, '') else np.nan

def goles_mercado(ms):
    """Goles esperados implícitos en las cuotas de cierre de partidos YA jugados (columnas mh, ma)."""
    Q = np.array([m['cq'] for m in ms]); Q0 = np.array([m['o'] + m['ou'] for m in ms]); Q = np.where(np.isnan(Q).any(1, keepdims=True), Q0, Q)
    ok = (Q > 1).all(1); I = 1 / np.where(ok[:, None], Q, 2.); a = I[:, :3] / I[:, :3].sum(1, keepdims=True); o = I[:, 3] / I[:, 3:].sum(1)
    T = np.c_[a[:, 0], a[:, 2], o]; k = np.arange(11); lg = np.array([lgamma(i + 1) for i in k]); rho = -.06
    def f(z):
        l, m = np.exp(z).T; P = np.exp(k * z[:, :1] - l[:, None] - lg)[:, :, None] * np.exp(k * z[:, 1:] - m[:, None] - lg)[:, None]
        P[:, 0, 0] *= 1 - l * m * rho; P[:, 0, 1] *= 1 + l * rho; P[:, 1, 0] *= 1 + m * rho; P[:, 1, 1] *= 1 - rho; P /= P.sum((1, 2), keepdims=True)
        d = k[:, None] - k; return np.c_[(P * (d > 0)).sum((1, 2)), (P * (d < 0)).sum((1, 2)), (P * (k[:, None] + k > 2)).sum((1, 2))]
    z = np.tile(np.log([1.5, 1.2]), (len(ms), 1))
    for _ in range(12):
        F = f(z); J = np.stack([(f(z + e) - F) / 1e-4 for e in (np.array([1e-4, 0]), np.array([0, 1e-4]))], 2); Jt = J.transpose(0, 2, 1)
        z += np.clip(np.linalg.solve(Jt @ J + 1e-6 * np.eye(2), (Jt @ (T - F)[:, :, None]))[:, :, 0], -.5, .5)
    for m, v, b in zip(ms, np.exp(z), ok): m['mh'], m['ma'] = v if b else (np.nan, np.nan)

def cargar(l):
    out = []
    for s in TEMP:
        for x in csv.DictReader(open(f'datos/fd-{s}-{l}.csv', encoding='utf-8-sig')):
            if not x.get('HomeTeam') or x.get('FTHG') in (None, ''): continue
            g = lambda k: fl(x.get(k))
            out.append(dict(s=s, d=datetime.strptime(x['Date'], '%d/%m/%Y').date(), h=x['HomeTeam'], a=x['AwayTeam'],
                hg=int(x['FTHG']), ag=int(x['FTAG']), hx=g('HxG'), ax=g('AxG'), hst=g('HST'), ast=g('AST'), hc=g('HC'), ac=g('AC'),
                o=[g('AvgH'), g('AvgD'), g('AvgA')], m=[g('MaxH'), g('MaxD'), g('MaxA')], ou=[g('Avg>2.5'), g('Avg<2.5')],
                cq=[g('AvgCH'), g('AvgCD'), g('AvgCA'), g('AvgC>2.5'), g('AvgC<2.5')]))
    goles_mercado(out)
    return sorted(out, key=lambda r: r['d'])

def ajustar(ms, hoy, vida=240, ridge=6., w=0.5, campo='gol', wm=0., rl=0.):
    """Regresión de Poisson ponderada: log(lambda)=mu+local+ataque-defensa. w = peso de los goles frente a xG/tiros; wm = peso del mercado en partidos jugados; rl>0 = ventaja de local propia de cada equipo con esa regresión a la media."""
    eq = sorted({t for m in ms for t in (m['h'], m['a'])}); ix = {t: i for i, t in enumerate(eq)}; n = len(eq)
    hi = np.array([ix[m['h']] for m in ms]); ai = np.array([ix[m['a']] for m in ms])
    wt = 0.5 ** (np.array([(hoy - m['d']).days for m in ms]) / vida)
    col = lambda k: np.array([m[k] for m in ms], float)
    if campo == 'gol':
        H, A = col('hg'), col('ag'); sh, sa = col('hst'), col('ast')
        t = ~np.isnan(sh + sa); r = (H + A)[t].sum() / max((sh + sa)[t].sum(), 1)  # solo partidos con tiros registrados
        px = lambda x, s, g: np.where(np.isnan(x), np.where(np.isnan(s), g, s * r), x)
        H, A = w * H + (1 - w) * px(col('hx'), sh, H), w * A + (1 - w) * px(col('ax'), sa, A)
        if wm: mh, ma = col('mh'), col('ma'); H, A = np.where(np.isnan(mh), H, (1 - wm) * H + wm * mh), np.where(np.isnan(ma), A, (1 - wm) * A + wm * ma)
    else:
        H, A = col('hc'), col('ac'); ok = ~np.isnan(H + A); H, A, hi, ai, wt = H[ok], A[ok], hi[ok], ai[ok], wt[ok]
    k = len(H); X = np.zeros((2 * k, 2 + 2 * n)); I = np.arange(k)
    X[:, 0] = 1; X[:k, 1] = 1
    X[I, 2 + hi] = 1; X[I, 2 + n + ai] = -1; X[k + I, 2 + ai] = 1; X[k + I, 2 + n + hi] = -1
    y = np.r_[H, A]; W = np.r_[wt, wt]; R = np.r_[0, 0, np.full(2 * n, ridge)]
    if rl: Z = np.zeros((2 * k, n)); Z[I, hi] = .5; Z[k + I, hi] = -.5; X = np.c_[X, Z]; R = np.r_[R, np.full(n, rl)]
    b = np.zeros(X.shape[1]); b[0] = np.log(max(y.mean(), .1))
    for _ in range(12):
        mu = np.exp(X @ b); G = X.T @ (W * (y - mu)) - R * b
        st = np.linalg.solve((X * (W * mu)[:, None]).T @ X + np.diag(R + 1e-9), G); b += st
        if abs(st).max() < 1e-6: break
    return dict(mu=b[0], loc=b[1], at={t: b[2 + i] for t, i in ix.items()}, de={t: b[2 + n + i] for t, i in ix.items()}, ho={t: b[2 + 2 * n + i] if rl else 0. for t, i in ix.items()})

def lambdas(f, h, a):
    nv = f.get('nuevo', (0., 0.)); A = lambda t: f['at'].get(t, nv[0]); D = lambda t: f['de'].get(t, nv[1]); o = f['ho'].get(h, 0.) / 2
    return np.exp(f['mu'] + f['loc'] + o + A(h) - D(a)), np.exp(f['mu'] - o + A(a) - D(h))

LG = np.array([lgamma(i + 1) for i in range(11)]); K = np.arange(11)
def matriz(l, m, rho=-0.06):
    M = np.outer(np.exp(K * np.log(l) - l - LG), np.exp(K * np.log(m) - m - LG))
    M[0, 0] *= 1 - l * m * rho; M[0, 1] *= 1 + l * rho; M[1, 0] *= 1 + m * rho; M[1, 1] *= 1 - rho
    return M / M.sum()
def p1x2(M): return np.array([np.tril(M, -1).sum(), np.trace(M), np.triu(M, 1).sum()])
S = K[:, None] + K[None]
