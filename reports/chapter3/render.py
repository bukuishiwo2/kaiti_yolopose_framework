"""Render the chapter figures and two skeleton-only UR Fall clips from the archived CSVs."""

import csv
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FFMpegWriter

ROOT = Path(__file__).resolve().parent
TEAL = "#07656a"
ORANGE = "#ae4e25"
LIMBS = (
    (0, 1), (0, 2), (1, 3), (2, 4), (5, 6), (5, 7), (7, 9), (6, 8),
    (8, 10), (5, 11), (6, 12), (11, 12), (11, 13), (13, 15), (12, 14), (14, 16),
)


def read(name):
    with (ROOT / "data" / name).open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def save(fig, name):
    fig.savefig(ROOT / "figures" / f"{name}.png", dpi=240)
    plt.close(fig)


def draw_pose(ax, points):
    visible = {int(row["joint"]): (float(row["x"]), float(row["y"]))
               for row in points if float(row["confidence"]) >= 0.30}
    for left, right in LIMBS:
        if left in visible and right in visible:
            x, y = zip(visible[left], visible[right])
            ax.plot(x, y, color=TEAL, linewidth=2)
    if visible:
        x, y = zip(*visible.values())
        ax.scatter(x, y, s=19, color="#df935c", zorder=3)
    else:
        ax.text(0, 0, "No visible pose", ha="center", color="#526471")
    ax.set(xlim=(-0.62, 0.62), ylim=(0.62, -0.62), aspect="equal", xticks=[], yticks=[])
    ax.set_facecolor("#f6f8fa")
    for spine in ax.spines.values():
        spine.set_color("#d4dde3")


def draw_timeline(ax, rows, span):
    times = [float(row["source_time_s"]) for row in rows]
    scores = [float(row["score"]) if row["score"] else np.nan for row in rows]
    candidates = [t for t, row in zip(times, rows) if row["candidate"] == "True"]
    if span:
        a, b = map(float, span.split("-"))
        ax.axvspan(a, b, color="#f2dac5", alpha=0.65, label="Annotated fall interval")
    ax.plot(times, scores, color=TEAL, linewidth=1.8, label="LSTM score")
    ax.axhline(0.60, color=ORANGE, linestyle="--", linewidth=1.2, label="Threshold 0.60")
    for i, time in enumerate(candidates):
        ax.axvline(time, color="#35435b", linestyle=":", linewidth=1.5,
                   label="Candidate" if i == 0 else None)
    ax.set(xlim=(0, times[-1]), ylim=(-0.04, 1.05), xlabel="Source video time (s)", ylabel="Score")
    ax.legend(loc="upper left", ncol=2, fontsize=8, frameon=False)
    return candidates


def render_example(video, rows, poses, span):
    candidate = next(row for row in rows if row["candidate"] == "True")
    index = int(candidate["frame"])
    first = index - 31
    samples = [max(0, first - 18), first, (first + index) // 2, index]
    fig = plt.figure(figsize=(9.2, 5.4), layout="constrained")
    grid = fig.add_gridspec(3, 4, height_ratios=(2.4, 1.4, 0.52))
    for col, frame in enumerate(samples):
        ax = fig.add_subplot(grid[0, col])
        draw_pose(ax, poses[(video, frame)])
        ax.set_title(f"Frame {frame} · {float(rows[frame]['source_time_s']):.3f} s")
    ax = fig.add_subplot(grid[1, :])
    draw_timeline(ax, rows, span)
    for frame in samples:
        ax.axvline(float(rows[frame]["source_time_s"]), color="#9aa9b1", linewidth=0.65, alpha=0.65)
    state = fig.add_subplot(grid[2, :], sharex=ax)
    state.axvspan(float(rows[first]["source_time_s"]), float(candidate["source_time_s"]),
                 color="#bddfd8", alpha=0.70, label="32-frame input at candidate")
    state.step([float(r["source_time_s"]) for r in rows], [r["stable"] == "True" for r in rows],
               color=TEAL, where="post", linewidth=1.5)
    state.set(yticks=[0, 1], ylim=(-0.2, 1.3), ylabel="Stable")
    state.legend(loc="upper left", frameon=False, fontsize=8)
    ax.set_xlabel("")
    ax.tick_params(labelbottom=False)
    state.set_xlabel("Source video time (s)")
    label = "annotated fall" if span else "daily activity · false verification candidate"
    fig.suptitle(f"UR Fall {video} · {label}", fontsize=14, weight="bold")
    save(fig, f"{video}_timeline")


def render_clip(video, rows, poses, span):
    fig, (body, timeline) = plt.subplots(1, 2, figsize=(10, 4.5), width_ratios=(1, 1.75))
    fig.subplots_adjust(left=0.06, right=0.965, top=0.78, bottom=0.19, wspace=0.28)
    fig.suptitle(f"UR Fall {video} · skeleton sequence and candidate", y=0.95, weight="bold", fontsize=16)
    fig.text(0.06, 0.055, "Kwolek and Kepski · UR Fall cam0 · pose-only adaptation · CC BY-NC-SA 4.0",
             fontsize=9, color="#4b5d69")
    candidates = draw_timeline(timeline, rows, span)
    playhead = timeline.axvline(0, color="#111d28", linewidth=1.3, alpha=0.8)
    writer = FFMpegWriter(fps=30, codec="libx264",
                          extra_args=["-pix_fmt", "yuv420p", "-movflags", "+faststart"])
    with writer.saving(fig, str(ROOT / "media" / f"{video}_annotated.mp4"), dpi=120):
        for row in rows:
            i = int(row["frame"])
            time = float(row["source_time_s"])
            body.clear()
            draw_pose(body, poses[(video, i)])
            score = f"{float(row['score']):.3f}" if row["score"] else "window filling"
            stable = "FALL CANDIDATE" if row["stable"] == "True" else "No stable candidate"
            body.set_title(f"{time:.3f} s · frame {i}\nScore {score} · {stable}", fontsize=10)
            playhead.set_xdata([time, time])
            timeline.set_title(f"First candidate {candidates[0]:.3f} s", fontsize=10)
            writer.grab_frame()
    plt.close(fig)


def confusion():
    titles = ["Rule baseline", "UR Fall LSTM", "FallVision 5% + LSTM"]
    fig, axes = plt.subplots(1, 3, figsize=(9.2, 3.1), layout="constrained")
    for ax, row, title in zip(axes, read("frame_metrics.csv"), titles):
        tp, fp, fn, tn = (int(row[f"{key}_frames"]) for key in ("tp", "fp", "fn", "tn"))
        counts = np.array([[tn, fp], [fn, tp]])
        rates = counts / counts.sum(axis=1, keepdims=True)
        ax.imshow(rates, vmin=0, vmax=1, cmap="Blues")
        for i, j in np.ndindex(2, 2):
            ax.text(j, i, f"{counts[i,j]:,}\n{rates[i,j]:.1%}", ha="center", va="center",
                    color="white" if rates[i,j] > 0.58 else "#173344", fontsize=11)
        ax.set(xticks=[0, 1], yticks=[0, 1], xticklabels=["Non-fall", "Fall"],
               yticklabels=["Non-fall", "Fall"], xlabel="Prediction", title=title)
    axes[0].set_ylabel("Frame label")
    fig.suptitle("Stable frame decisions · historical composite inputs · development split", fontsize=12)
    save(fig, "frame_confusion")


def supplementary_figures():
    rows = read("lstm_training_history.csv")
    fig, ax = plt.subplots(figsize=(7, 3.0), layout="constrained")
    for key, name, color in (("train_loss", "Training loss", TEAL), ("val_loss", "Validation loss", ORANGE)):
        ax.plot([int(row["epoch"]) for row in rows], [float(row[key]) for row in rows], "o-",
                markersize=4, color=color, label=name)
    ax.set(xlabel="Saved epoch", ylabel="Loss", title="Frozen LSTM fine-tuning · saved history")
    ax.legend(frameon=False)
    save(fig, "lstm_training_history")
    pair_rows = [row for row in read("duct_rgbd_pairs.csv") if row["association"] == "paired"]
    times = [float(row["source_time_s"]) for row in pair_rows]
    fig, axes = plt.subplots(2, 1, sharex=True, figsize=(8, 4.1), layout="constrained")
    axes[0].plot(times, [float(row["score"]) for row in pair_rows], ".-", color=TEAL, markersize=3)
    axes[0].set(ylabel="LSTM score", title="DUCT · 82 historical same-frame, same-person pairs")
    for axis, color in zip("xyz", (TEAL, ORANGE, "#385889")):
        axes[1].plot(times, [float(row[f"relative_{axis}_m"]) for row in pair_rows], label=axis.upper(), color=color)
    axes[1].set(xlabel="Time since first paired source image (s)", ylabel="Relative map position (m)")
    axes[1].legend(frameon=False, ncol=3)
    save(fig, "duct_rgbd_association")


def main():
    poses, streams = defaultdict(list), defaultdict(list)
    for row in read("example_keypoints.csv"):
        poses[(row["video"], int(row["frame"]))].append(row)
    for row in read("event_frames.csv"):
        streams[row["video"]].append(row)
    labels = {row["video"]: row["annotated_intervals_s"] for row in read("dataset_split.csv")}
    for video in ("fall-05", "fall-07", "adl-37"):
        render_example(video, streams[video], poses, labels[video])
    for video in ("fall-05", "fall-07"):
        render_clip(video, streams[video], poses, labels[video])
    confusion()
    supplementary_figures()


if __name__ == "__main__":
    main()
