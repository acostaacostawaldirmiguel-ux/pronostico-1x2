"""Córners, remates y tarjetas por equipo: Poisson con regresión a la media (ataque = lo que hace el equipo, defensa = lo que concede) y dispersión binomial negativa."""
import numpy as np
from math import lgamma
CAMPOS_E = dict(r='remates', p='a puerta', c='córners', t='tarjetas')

def ajusta(ms, hoy, k, vida, ridge, fz=True):
    """ms: dicts con d, h, a, k+'h', k+'a' y opcionalmente fz (log de goles esperados local/visitante del mercado o modelo). -> parámetros"""
    ms = [m for m in ms if m[k + 'h'] is not None and m[k + 'a'] is not None]
    eq = sorted({t for m in ms for t in (m['h'], m['a'])}); ix = {t: i for i, t in enumerate(eq)}; n = len(eq); N = len(ms); I = np.arange(N)
    h = np.array([ix[m['h']] for m in ms]); a = np.array([ix[m['a']] for m in ms]); w = .5 ** (np.array([(hoy - m['d']).days for m in ms]) / vida)
    y = np.r_[[m[k + 'h'] for m in ms], [m[k + 'a'] for m in ms]].astype(float); W = np.r_[w, w]; X = np.zeros((2 * N, 3 + 2 * n))
    X[:, 0] = 1; X[:N, 1] = 1; X[I, 3 + h] = 1; X[I, 3 + n + a] = 1; X[N + I, 3 + a] = 1; X[N + I, 3 + n + h] = 1
    if fz: s = np.array([m['fz'] for m in ms]); X[:N, 2] = s; X[N:, 2] = -s
    R = np.r_[1e-6, 1e-6, 1e-6 if fz else 1e6, np.full(2 * n, ridge)]; b = np.zeros(3 + 2 * n); b[0] = np.log(np.average(y, weights=W))
    for _ in range(10):
        mu = np.exp(X @ b); st = np.linalg.solve((X * (W * mu)[:, None]).T @ X + np.diag(R), X.T @ (W * (y - mu)) - R * b); b += st
        if abs(st).max() < 1e-6: break
    mu = np.exp(X @ b); t = mu[:N] + mu[N:]; yt = y[:N] + y[N:]
    di = lambda y, mu, w: max(0., float((w * ((y - mu) ** 2 - mu)).sum() / (w * mu ** 2).sum()))  # var = mu + di*mu^2
    return dict(mu=b[0], loc=b[1], fz=b[2] if fz else 0., f={t: b[3 + i] for t, i in ix.items()}, c={t: b[3 + n + i] for t, i in ix.items()}, d1=di(y, mu, W), d2=di(yt, t, w), media=[float(np.average(y[:N], weights=w)), float(np.average(y[N:], weights=w))])

def espera(G, h, a, s=0.):
    q = lambda k, t: G[k].get(t, 0.)
    return float(np.exp(G['mu'] + G['loc'] + G['fz'] * s + q('f', h) + q('c', a))), float(np.exp(G['mu'] - G['fz'] * s + q('f', a) + q('c', h)))

def mas(m, d, k):
    """P(X > k) con media m y dispersión d"""
    if d < 1e-4: return 1 - sum(np.exp(i * np.log(m) - m - lgamma(i + 1)) for i in range(int(k) + 1))
    r = 1 / d; p = r / (r + m)
    return 1 - sum(np.exp(lgamma(i + r) - lgamma(r) - lgamma(i + 1) + r * np.log(p) + i * np.log(1 - p)) for i in range(int(k) + 1))
