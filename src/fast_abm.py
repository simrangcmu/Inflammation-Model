"""
Fast vectorised version of the agent-based model (same rules as the object-oriented
engine in simulation.py, Bayani et al. 2020, Table 1 baseline values).

Agents are stored as numpy arrays instead of Python objects, so 5000 ticks with
~4000 neutrophils take about half a minute instead of an hour.

tests/test_engines_agree.py checks that both engines give the same behaviour.
Choices the paper does not pin down are marked ASSUMPTION.
"""
from dataclasses import dataclass, replace

import numpy as np

from chemotaxis_markov import p_mem

# heading index -> (dx, dy); index 8 means "no previous heading" (uniform memory)
OFF = np.array([(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)])
NO_HEADING = 8


@dataclass(frozen=True)
class P:
    L: int = 100                 # grid is L x L, periodic
    c0: float = 1.0              # initial c inside the damaged disc
    r: float = 10.0              # radius of the damaged disc (grid squares)
    Dc: float = 1.5
    Dg: float = 1.5
    gam_c: float = 0.002
    gam_g: float = 0.002
    d_ac: float = 1.0            # c released by a necrotic cell
    d_nc: float = 0.001          # c released per active neutrophil release
    d_mg: float = 0.001          # g released per activated macrophage release
    p_nr: float = 0.02           # neutrophil recruitment probability
    p_nc: float = 0.5
    p_mr: float = 0.04           # macrophage recruitment probability
    p_mg: float = 0.8
    p_ml: float = 0.8
    p_ma: float = 1.0
    a_ncr: float = 0.05          # min c for neutrophil recruitment
    a_ngr: float = 0.015         # max g for neutrophil recruitment
    a_mr: float = 0.4            # min c for macrophage recruitment
    a_ml: float = 0.02           # macrophages may leave when local c is below this
    leave_rule: str = "neighbourhood"   # "neighbourhood": sum of c over the 8 neighbours (team code); "cell": c at own square
    order: str = "oldest"        # phagocytosis order: "oldest" (array order, matches the paper's chronic baseline) or "random"
    k_grad: float = 80.0         # chemotactic sensitivity
    sigma_mem: float = 1.0       # directional memory width
    n_moves: int = 2             # neutrophil moves per tick
    m_moves: int = 1             # macrophage moves per tick
    n_max: int = 4000
    m_max: int = 1000
    substeps: int = 10           # PDE sub-steps per tick (dt = 0.1, D*dt = 0.15 < 0.25: stable)

    def with_(self, **kw):
        return replace(self, **kw)


def lap(f):
    return np.roll(f, 1, 0) + np.roll(f, -1, 0) + np.roll(f, 1, 1) + np.roll(f, -1, 1) - 4 * f


def chemo_move(x, y, prev, c, L, k, mem, rng):
    """Biased persistent random walk (Eqs 4-7) for many cells at once."""
    n = len(x)
    if n == 0:
        return x, y, prev
    nx = (x[:, None] + OFF[None, :, 0]) % L
    ny = (y[:, None] + OFF[None, :, 1]) % L
    z = k * (c[nx, ny] - c[x, y][:, None])
    z -= z.max(axis=1, keepdims=True)                  # softmax for numerical safety
    w = np.exp(z)
    pg = w / w.sum(axis=1, keepdims=True)              # Eqs 4-5: gradient probabilities
    q = pg * mem[prev]                                 # Eq 6: times memory probabilities
    q /= q.sum(axis=1, keepdims=True)                  # Eq 7: renormalise
    j = (rng.random(n)[:, None] > np.cumsum(q, axis=1)).sum(axis=1)
    j = np.minimum(j, 7)
    return nx[np.arange(n), j], ny[np.arange(n), j], j


def run(p: P, T=5000, seed=0, snap_every=0, progress=False):
    """Simulate T ticks. Returns (records, snapshots).

    records   dict of arrays of length T+1: mean c, mean g, counts, ...
    snapshots list of dicts (every `snap_every` ticks, plus t = 0 and t = T):
              t, c, g, neutrophil / macrophage / apoptotic positions, activated flags
    """
    rng = np.random.default_rng(seed)
    L = p.L
    mem = np.vstack([p_mem(p.sigma_mem, wrap=True), np.full(8, 1 / 8)])   # row 8: no memory yet
    X, Y = np.meshgrid(np.arange(L), np.arange(L), indexing="ij")
    c = np.where((X - L // 2) ** 2 + (Y - L // 2) ** 2 <= p.r ** 2, p.c0, 0.0)
    g = np.zeros((L, L))

    # agent arrays (positions x, y; heading h; death time d; ...)
    nx = ny = nh = nd = np.zeros(0, int)               # active neutrophils
    ax = ay = at = np.zeros(0, int)                    # apoptotic neutrophils (necrosis time at)
    mx = my = mh = md = np.zeros(0, int)               # macrophages
    me = np.zeros(0, bool)                             # macrophage has phagocytosed (activated)
    apop = np.zeros((L, L), int)                       # apoptotic count per square

    keys = ("c", "g", "cmax", "N", "A", "M", "Mact", "eaten", "necrosis", "left_active", "left_naive")
    rec = {k: np.zeros(T + 1) for k in keys}
    snaps = []
    eaten = necrosis = left_active = left_naive = 0

    def record(t):
        rec["c"][t], rec["g"][t], rec["cmax"][t] = c.mean(), g.mean(), c.max()
        rec["N"][t], rec["A"][t], rec["M"][t] = len(nx), len(ax), len(mx)
        rec["Mact"][t], rec["eaten"][t], rec["necrosis"][t] = me.sum(), eaten, necrosis
        rec["left_active"][t], rec["left_naive"][t] = left_active, left_naive

    def snapshot(t):
        snaps.append(dict(t=t, c=c.astype(np.float32), g=g.astype(np.float32),
                          N=np.c_[nx, ny].astype(np.int16), A=np.c_[ax, ay].astype(np.int16),
                          M=np.c_[mx, my].astype(np.int16), Mact=me.copy()))

    record(0)
    if snap_every:
        snapshot(0)
    for t in range(1, T + 1):
        tick = t - 1            # the object-based engine's `time` during this step (starts at 0)

        # ---- recruitment (every eligible square, random order, until the cap)
        if tick % 2 == 0 and len(nx) + len(ax) < p.n_max:
            elig = np.argwhere((c > p.a_ncr) & (g < p.a_ngr))
            new = elig[rng.random(len(elig)) < p.p_nr]
            new = new[rng.permutation(len(new))][: p.n_max - len(nx) - len(ax)]
            k = len(new)
            if k:
                nx, ny = np.r_[nx, new[:, 0]], np.r_[ny, new[:, 1]]
                nh = np.r_[nh, np.full(k, NO_HEADING)]
                nd = np.r_[nd, tick + rng.integers(60, 1441, k)]         # lifespan 60-1440 ticks
        if tick % 5 == 0 and len(mx) < p.m_max:
            elig = np.argwhere(c > p.a_mr)
            new = elig[rng.random(len(elig)) < p.p_mr]
            new = new[rng.permutation(len(new))][: p.m_max - len(mx)]
            k = len(new)
            if k:
                mx, my = np.r_[mx, new[:, 0]], np.r_[my, new[:, 1]]
                mh = np.r_[mh, np.full(k, NO_HEADING)]
                md = np.r_[md, tick + rng.integers(1440, 86401, k)]      # lifespan 1440-86400 ticks
                me = np.r_[me, np.zeros(k, bool)]

        # ---- neutrophils: expired ones become apoptotic cells, the rest move and release c
        dying = nd <= tick
        if dying.any():
            k = dying.sum()
            ax, ay = np.r_[ax, nx[dying]], np.r_[ay, ny[dying]]
            at = np.r_[at, tick + rng.integers(60, 721, k)]              # necrosis after 60-720 ticks
            np.add.at(apop, (nx[dying], ny[dying]), 1)
            nx, ny, nh, nd = nx[~dying], ny[~dying], nh[~dying], nd[~dying]
        for _ in range(p.n_moves):
            nx, ny, nh = chemo_move(nx, ny, nh, c, L, p.k_grad, mem, rng)
        if len(nx):
            rel = rng.random(len(nx)) < p.p_nc
            np.add.at(c, (nx[rel], ny[rel]), p.d_nc)

        # ---- macrophages (priority: stay on apoptotic cell > go to neighbouring one > chemotaxis > random)
        for _ in range(p.m_moves):
            if not len(mx):
                break
            qx = (mx[:, None] + OFF[None, :, 0]) % L
            qy = (my[:, None] + OFF[None, :, 1]) % L
            has_ap = apop[qx, qy] > 0
            has_c = (c[qx, qy] > 0).any(axis=1)
            idx = np.arange(len(mx))
            on_ap = apop[mx, my] > 0
            to_ap = has_ap.any(axis=1) & ~on_ap
            cx, cy, ch = chemo_move(mx, my, mh, c, L, p.k_grad, mem, rng)
            rj = rng.integers(0, 8, len(mx))
            newx = np.where(has_c, cx, qx[idx, rj])
            newy = np.where(has_c, cy, qy[idx, rj])
            newh = np.where(has_c, ch, rj)
            if to_ap.any():
                pick = (rng.random(has_ap.shape) * has_ap).argmax(axis=1)
                newx = np.where(to_ap, qx[idx, pick], newx)
                newy = np.where(to_ap, qy[idx, pick], newy)
                newh = np.where(to_ap, pick, newh)
            mx = np.where(on_ap, mx, newx)
            my = np.where(on_ap, my, newy)
            mh = np.where(on_ap, mh, newh)

        # phagocytosis (sequential so two macrophages cannot eat the same cell)
        if len(mx):
            # ASSUMPTION: the paper does not give the update order. "oldest" reproduces its chronic baseline; "random" resolves it.
            cand = np.flatnonzero(apop[mx, my] > 0)
            for i in (rng.permutation(cand) if p.order == "random" else cand):
                if apop[mx[i], my[i]] > 0 and rng.random() < p.p_ma:
                    j = np.flatnonzero((ax == mx[i]) & (ay == my[i]))[0]
                    keep = np.ones(len(ax), bool)
                    keep[j] = False
                    ax, ay, at = ax[keep], ay[keep], at[keep]
                    apop[mx[i], my[i]] -= 1
                    me[i] = True
                    eaten += 1

            # activated macrophages release g
            rel = me & (rng.random(len(mx)) < p.p_mg)
            np.add.at(g, (mx[rel], my[rel]), p.d_mg)

            # departure (low local c) or death of old age
            if p.leave_rule == "neighbourhood":
                local = sum(c[(mx + dx) % L, (my + dy) % L] for dx, dy in OFF)
            else:
                local = c[mx, my]
            leave = ((local < p.a_ml) & (rng.random(len(mx)) < p.p_ml)) | (md <= tick)
            if leave.any():
                left_active += int((leave & me).sum())
                left_naive += int((leave & ~me).sum())
                keep = ~leave
                mx, my, mh, md, me = mx[keep], my[keep], mh[keep], md[keep], me[keep]

        # ---- secondary necrosis of apoptotic cells: releases c, cell removed
        nec = at <= tick
        if nec.any():
            np.add.at(c, (ax[nec], ay[nec]), p.d_ac)
            np.add.at(apop, (ax[nec], ay[nec]), -1)
            necrosis += int(nec.sum())
            ax, ay, at = ax[~nec], ay[~nec], at[~nec]

        # ---- PDEs: diffusion + decay (forward Euler, sub-stepped)
        dt = 1.0 / p.substeps
        for _ in range(p.substeps):
            c = np.maximum(c + dt * (p.Dc * lap(c) - p.gam_c * c), 0)
            g = np.maximum(g + dt * (p.Dg * lap(g) - p.gam_g * g), 0)

        record(t)
        if snap_every and (t % snap_every == 0 or t == T):
            snapshot(t)
        if progress and t % 500 == 0:
            print(f"  t={t:5d}  mean c={c.mean():.4f}  mean g={g.mean():.5f}  "
                  f"N={len(nx)} A={len(ax)} M={len(mx)} (activated {me.sum()})", flush=True)
    return rec, snaps
