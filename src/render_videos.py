"""
Pre-render one MP4 per dashboard combination (2 regimes x 3 PNR x 3 PMR = 18 videos).

    python render_videos.py                 # render everything missing
    python render_videos.py --ticks 2000    # quick test

Filenames: videos/{regime}_pnr{pnr:.2f}_pmr{pmr:.2f}.mp4
Needs ffmpeg on PATH (matplotlib's FFMpegWriter).
"""
import argparse
import itertools
import multiprocessing as mp
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FFMpegWriter

import fast_abm as F

PNR_VALUES = [0.01, 0.02, 0.04]
PMR_VALUES = [0.01, 0.04, 0.16]
REGIMES = ["Healthy", "Impaired"]

REGIME_OVERRIDES = {
    "Healthy": {},
    "Impaired": {"k_grad": 8.0, "sigma_mem": 1.2},
}

VIDEO_DIR = "videos"


def video_path(regime, pnr, pmr):
    return os.path.join(VIDEO_DIR, f"{regime.lower()}_pnr{pnr:.2f}_pmr{pmr:.2f}.mp4")


def make_params(regime, pnr, pmr):
    return F.P(p_nr=pnr, p_mr=pmr, **REGIME_OVERRIDES[regime])


def render(job):
    regime, pnr, pmr, ticks, snap_every, seed = job
    out = video_path(regime, pnr, pmr)
    if os.path.exists(out):
        return out
    os.makedirs(VIDEO_DIR, exist_ok=True)
    rec, snaps = F.run(make_params(regime, pnr, pmr), T=ticks, seed=seed, snap_every=snap_every)

    fig = plt.figure(figsize=(14, 5.5))
    ax_c = fig.add_subplot(1, 3, 1)
    ax_g = fig.add_subplot(1, 3, 2)
    ax_t = fig.add_subplot(1, 3, 3)
    vmax_c = max(1.0, max(float(s["c"].max()) for s in snaps))
    vmax_g = max(0.05, max(float(s["g"].max()) for s in snaps))
    t_all = list(range(len(rec["c"])))

    writer = FFMpegWriter(fps=20, bitrate=1800)
    with writer.saving(fig, out, dpi=90):
        for s in snaps:
            t = s["t"]
            for ax in (ax_c, ax_g, ax_t):
                ax.clear()

            # fast_abm indexes fields as [x, y], so transpose for imshow
            ax_c.imshow(s["c"].T, origin="lower", cmap="Reds", vmin=0, vmax=vmax_c)
            ax_c.scatter(s["N"][:, 0], s["N"][:, 1], s=4, c="#2563EB")
            ax_c.scatter(s["A"][:, 0], s["A"][:, 1], s=6, c="black", marker="x")
            M, act = s["M"], s["Mact"]
            ax_c.scatter(M[~act, 0], M[~act, 1], s=25, c="#86EFAC", edgecolors="k", linewidths=0.4)
            ax_c.scatter(M[act, 0], M[act, 1], s=25, c="#15803D", edgecolors="k", linewidths=0.4)
            ax_c.set_title("Pro-inflammatory mediator (c) + cells")

            ax_g.imshow(s["g"].T, origin="lower", cmap="Blues", vmin=0, vmax=vmax_g)
            ax_g.set_title("Anti-inflammatory mediator (g)")

            ax_t.plot(t_all[: t + 1], rec["c"][: t + 1], color="#EF4444", label="mean c")
            ax_t.plot(t_all[: t + 1], rec["g"][: t + 1], color="#2563EB", label="mean g")
            ax_t.set_xlim(0, ticks)
            ax_t.set_ylim(0, max(rec["c"].max(), rec["g"].max()) * 1.05)
            ax_t.set_xlabel("tick")
            ax_t.legend(loc="upper right")
            ax_t.set_title("Mean mediator concentrations")

            fig.suptitle(f"{regime} | PNR={pnr:.2f} | PMR={pmr:.2f} | tick {t:,}")
            writer.grab_frame()
    plt.close(fig)
    print(f"finished {out}", flush=True)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ticks", type=int, default=12000)
    ap.add_argument("--snap-every", type=int, default=50)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--processes", type=int, default=min(4, os.cpu_count() or 1))
    a = ap.parse_args()

    jobs = [(r, pn, pm, a.ticks, a.snap_every, a.seed)
            for r, pn, pm in itertools.product(REGIMES, PNR_VALUES, PMR_VALUES)]
    with mp.Pool(a.processes) as pool:
        pool.map(render, jobs)