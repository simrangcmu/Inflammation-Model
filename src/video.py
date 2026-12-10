"""
Author: Srujana Dunnara
Verified and debugged by: AI (Claude)
mp4 of one simulation run (used by main.py, sweep.py and the dashboard).

Top row     the tissue grid (grey = pro-inflammatory c; blue = neutrophils, orange = apoptotic
            neutrophils, green = macrophages), a heat map of c and a heat map of g
Bottom row  mean c and mean g over time, drawn as they unfold.
"""
import matplotlib
matplotlib.use("Agg")                 # draw to memory, no window (needed for making video files)
import matplotlib.pyplot as plt
import imageio.v2 as imageio          # writes the frames into an mp4 file
import numpy as np
from matplotlib.colors import PowerNorm
from matplotlib.lines import Line2D

from plots import BLUE, ORANGE, AQUA, INK, INK2, SURF, GRID   # shared figure colours
from abm_runner import TICKS_PER_DAY                          # 1440 ticks = 1 day (1 tick = 1 minute)


def render_scenario(path, snaps, rec, title, fps=25, dpi=80, progress=True):
    """
    One scenario on its own (used by the dashboard).
    Top: tissue grid with cells | heat map of c | heat map of g.   Bottom: mean c and mean g so far.
    snaps  list of snapshots from abm_runner.run(snap_every=...);  rec  its record dict.
    """
    n_frames = len(snaps)
    # colour scales are fixed for the whole video so frames can be compared with each other
    # scale on the settled field (t >= 500) so the later stages are visible; the initial disc saturates
    late = [s for s in snaps if s["t"] >= 500] or snaps
    vmax_c = max(1.2 * max(float(s["c"].max()) for s in late), 0.05)
    vmax_g = max(float(s["g"].max()) for s in snaps) or 1e-6
    # figure layout: top row has three panels, bottom row is one wide time-series panel
    fig = plt.figure(figsize=(14, 7.5), dpi=dpi, facecolor=SURF)
    gs = fig.add_gridspec(2, 3, height_ratios=[1.5, 1], hspace=0.32, wspace=0.18,
                          left=0.05, right=0.93, top=0.86, bottom=0.12)
    s0 = snaps[0]    # first snapshot (t = 0), used to set up the images

    # top left: the tissue grid. Grey background = c; dots = cells (blue active neutrophils,
    # orange apoptotic neutrophils, green macrophages). The dots start empty and are filled in every frame.
    # .T because the snapshots are indexed [x, y] and imshow expects [row = y, column = x]
    ax0 = fig.add_subplot(gs[0, 0]); ax0.grid(False)
    img0 = ax0.imshow(s0["c"].T, origin="lower", cmap="Greys", norm=PowerNorm(gamma=0.35, vmin=0, vmax=1))
    sc_n = ax0.scatter([], [], s=2.0, color=BLUE, lw=0)
    sc_a = ax0.scatter([], [], s=9, color=ORANGE, lw=0)
    sc_m = ax0.scatter([], [], s=26, color=AQUA, edgecolor=INK, lw=0.5)
    ax0.set_title("cells on the tissue grid", fontsize=11)
    # top middle: heat map of the pro-inflammatory signal c
    ax1 = fig.add_subplot(gs[0, 1]); ax1.grid(False)
    img1 = ax1.imshow(s0["c"].T, origin="lower", cmap="inferno", vmin=0, vmax=vmax_c)
    ax1.set_title("pro-inflammatory c (heat map)", fontsize=11)
    fig.colorbar(img1, ax=ax1, fraction=0.046, pad=0.02)
    # top right: heat map of the anti-inflammatory signal g
    ax2 = fig.add_subplot(gs[0, 2]); ax2.grid(False)
    img2 = ax2.imshow(s0["g"].T, origin="lower", cmap="viridis", vmin=0, vmax=vmax_g)
    ax2.set_title("anti-inflammatory g (heat map)", fontsize=11)
    fig.colorbar(img2, ax=ax2, fraction=0.046, pad=0.02)
    for a in (ax0, ax1, ax2):
        a.set_xticks([]); a.set_yticks([])      # grid positions need no axis numbers
    # text box in the grid panel: current time and cell counts
    txt = ax0.text(0.02, 0.97, "", transform=ax0.transAxes, va="top", fontsize=9.5,
                   bbox=dict(fc=SURF, ec="none", alpha=0.85))

    # bottom: mean c (solid, left axis) and mean g (dashed, right axis) over time. The axis limits are set
    # from the whole run so the plot does not rescale while the video plays.
    bx = fig.add_subplot(gs[1, :])
    tmax = len(rec["c"]) - 1
    bx.set_xlim(0, tmax)
    bx.set_ylim(0, max(rec["c"].max(), 1e-3) * 1.15)
    bx.set_xlabel("time (ticks; 1440 ticks = 1 day)")
    bx.set_ylabel("mean c", color=BLUE)
    line_c, = bx.plot([], [], color=BLUE)
    dot_c, = bx.plot([], [], "o", color=BLUE, ms=6)       # dot marking the current time on the c curve
    bx2 = bx.twinx(); bx2.grid(False); bx2.spines["right"].set_visible(True)   # second y axis for g
    bx2.set_ylim(0, max(rec["g"].max(), 1e-6) * 1.15)
    bx2.set_ylabel("mean g", color=ORANGE)
    line_g, = bx2.plot([], [], color=ORANGE, ls="--")

    # legend for the three cell types, and the video title
    handles = [Line2D([], [], marker="o", ls="", color=BLUE, ms=5, label="active neutrophil"),
               Line2D([], [], marker="o", ls="", color=ORANGE, ms=6, label="apoptotic neutrophil"),
               Line2D([], [], marker="o", ls="", color=AQUA, mec=INK, ms=8, label="macrophage")]
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False, fontsize=10)
    fig.suptitle(title, fontsize=14, fontweight="bold", color=INK, y=0.96)

    # open the mp4 file; frames are appended one at a time
    writer = imageio.get_writer(path, fps=fps, codec="libx264", quality=7,
                                pixelformat="yuv420p", macro_block_size=2)
    try:
        # one video frame per snapshot: update the images, dots, text and curves, then save the picture
        for f, s in enumerate(snaps):
            img0.set_data(s["c"].T); img1.set_data(s["c"].T); img2.set_data(s["g"].T)
            # an empty cell list is replaced by an empty (0, 2) array, which scatter accepts
            sc_n.set_offsets(s["N"] if len(s["N"]) else np.empty((0, 2)))
            sc_a.set_offsets(s["A"] if len(s["A"]) else np.empty((0, 2)))
            sc_m.set_offsets(s["M"] if len(s["M"]) else np.empty((0, 2)))
            t = s["t"]
            txt.set_text(f"t = {t} ({t / TICKS_PER_DAY:.1f} days)\nneutrophils {len(s['N'])}  "
                         f"apoptotic {len(s['A'])}  macrophages {len(s['M'])}")
            # the curves show the run up to the current tick only
            line_c.set_data(np.arange(t + 1), rec["c"][: t + 1]); dot_c.set_data([t], [rec["c"][t]])
            line_g.set_data(np.arange(t + 1), rec["g"][: t + 1])
            fig.canvas.draw()
            # grab the drawn picture as an array and drop the transparency channel ([:, :, :3] keeps red, green, blue)
            writer.append_data(np.asarray(fig.canvas.buffer_rgba())[:, :, :3])
            if progress and f % 100 == 0:
                print(f"  video frame {f}/{n_frames}", flush=True)
    finally:
        # always close the file and the figure, even if a frame fails, so nothing is left half written or open
        writer.close()
        plt.close(fig)
