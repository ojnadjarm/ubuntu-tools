"""Schwarzschild black hole image by ray tracing (G = c = M = 1): photon orbit table u(b, phi), thin-disk hits (Luminet 1979), redshift, sky directions."""
import os

import cv2
import numpy as np

BC = np.sqrt(27.0)  # critical impact parameter: rays with b < BC fall in (the shadow edge)
PHIMAX = 3.3 * np.pi
NB, NPHI = 2400, 1600
_K, _C = 2.2, 0.8  # b grid: b = BC + C sinh(K s), dense near the shadow edge


def _b_of_s(s):
    return BC + _C * np.sinh(_K * s)


def _s_of_b(b):
    return np.arcsinh((b - BC) / _C) / _K


S0, S1 = _s_of_b(0.02), _s_of_b(80.0)


def orbit_table(cache=None):
    """u = 1/r along every photon orbit from infinity, on a (b, phi) grid; captured rays hold u = 9, escaped rays u = -1.
    Returns (U[NB, NPHI] float32, phi_inf[NB] escape angle or nan)."""
    if cache and os.path.exists(cache):
        z = np.load(cache)
        return z["U"], z["phi_inf"]
    b = _b_of_s(np.linspace(S0, S1, NB))
    h = PHIMAX / (NPHI - 1)
    sub = 6
    hh = h / sub
    u = np.zeros(NB)
    v = 1.0 / b
    U = np.zeros((NB, NPHI), np.float32)
    phi_inf = np.full(NB, np.nan)
    state = np.zeros(NB, np.int8)  # 0 flying, 1 captured, 2 escaped

    def acc(u):
        return 3 * u * u - u

    for i in range(1, NPHI):
        for _ in range(sub):
            k1u, k1v = v, acc(u)
            k2u, k2v = v + 0.5 * hh * k1v, acc(u + 0.5 * hh * k1u)
            k3u, k3v = v + 0.5 * hh * k2v, acc(u + 0.5 * hh * k2u)
            k4u, k4v = v + hh * k3v, acc(u + hh * k3u)
            u = u + hh / 6 * (k1u + 2 * k2u + 2 * k3u + k4u)
            v = v + hh / 6 * (k1v + 2 * k2v + 2 * k3v + k4v)
            cap = (state == 0) & (u >= 0.5)
            state[cap] = 1
            esc = (state == 0) & (u <= 0) & (v < 0)
            if esc.any():
                phi_inf[esc] = i * h
            state[esc] = 2
            u = np.where(state == 0, u, 0.0)
            v = np.where(state == 0, v, 0.0)
        U[:, i] = np.where(state == 1, 9.0, np.where(state == 2, -1.0, u))
    if cache:
        np.savez(cache, U=U, phi_inf=phi_inf)
    return U, phi_inf


class Hole:
    """Image of a thin disk (r_in..r_out) around a Schwarzschild hole seen at inclination `incl` (rad from the disk axis)."""

    def __init__(self, cache, incl=np.radians(82), rin=6.0, rout=15.0):
        self.U, self.phi_inf = orbit_table(cache)
        self.incl, self.rin, self.rout = incl, rin, rout
        self.bgrid = _b_of_s(np.linspace(S0, S1, NB))

    def image(self, X, Y, nmax=2):
        """Image-plane coords (M units, Y up) -> dict: r, psi (disk azimuth), n (image order, -1 none), g (1/(1+z)),
        I (observed intensity), shadow (b < BC), sky (unit direction of escaped rays, for star maps)."""
        th = self.incl
        b = np.hypot(X, Y).astype(np.float32)
        al = np.arctan2(Y, X)
        ca, sa = np.cos(al), np.sin(al)
        delta = np.arctan2(sa * np.sin(th), np.cos(th))
        row = ((_s_of_b(np.maximum(b, 0.02)) - S0) / (S1 - S0) * (NB - 1)).astype(np.float32)
        r = np.full(b.shape, np.nan, np.float32)
        n_hit = np.full(b.shape, -1, np.int8)
        phi_hit = np.zeros(b.shape, np.float32)
        for n in range(nmax + 1):
            phi = (delta + np.pi / 2 + n * np.pi).astype(np.float32)
            col = phi / PHIMAX * (NPHI - 1)
            u = cv2.remap(self.U, col, row, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            rn = np.where((u > 1e-4) & (u < 0.55), 1 / np.maximum(u, 1e-4), np.nan)
            hit = (n_hit < 0) & (rn >= self.rin) & (rn <= self.rout)
            r = np.where(hit, rn, r)
            phi_hit = np.where(hit, phi, phi_hit)
            n_hit = np.where(hit, n, n_hit)
        # disk azimuth of the hit point: p = cos(phi) o + sin(phi) d, o = (0, -sin th, cos th), d = ca ex + sa ey
        o = np.array([0, -np.sin(th), np.cos(th)])
        ey = np.array([0, np.cos(th), np.sin(th)])
        cp, sp = np.cos(phi_hit), np.sin(phi_hit)
        px = sp * ca
        py = cp * o[1] + sp * sa * ey[1]
        psi = np.arctan2(py, px)
        rr = np.where(np.isnan(r), self.rin, r)
        one_z = (1 + rr ** -1.5 * b * np.sin(th) * ca) / np.sqrt(1 - 3 / rr)
        g = 1 / one_z
        F = rr ** -3 * np.maximum(1 - np.sqrt(6 / rr), 0)
        I = np.where(n_hit >= 0, F * g ** 4, 0)
        shadow = b < BC
        pin = np.interp(b, self.bgrid, np.nan_to_num(self.phi_inf, nan=0.0))
        cpi, spi = np.cos(pin), np.sin(pin)
        sky = np.stack([spi * ca, cpi * o[1] + spi * sa * ey[1], cpi * o[2] + spi * sa * ey[2]], axis=-1)
        return dict(r=r, psi=psi.astype(np.float32), n=n_hit, g=g.astype(np.float32), I=I.astype(np.float32), shadow=shadow,
                    sky=sky.astype(np.float32), b=b)


I_PEAK = 6.0 ** -3 * 0.25  # scale for intensity -> tone (about the brightest approaching-side value / 4)
