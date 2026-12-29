import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter, MaxNLocator
from matplotlib.colors import LogNorm

from lfsr_breaker.paths import FIGURES_DIR, COMPLEXITY_CSV, PARALLEL_THRESHOLD_CSV


OUTPUT = FIGURES_DIR


def save_figure(fig, name):

    fig.tight_layout()

    for extension in ("png", "svg"):

        fig.savefig(
            OUTPUT / f"{name}.{extension}",
            bbox_inches="tight"
        )

    plt.close(fig)


def main():
    plt.rcParams.update({
        "font.family": "DejaVu Serif",
        "font.size": 11,
        "axes.labelsize": 12,
        "axes.titlesize": 13,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.15,
        "legend.frameon": False,
        "figure.dpi": 120,
        "savefig.dpi": 300,
    })

    OUTPUT.mkdir(exist_ok=True)

    # ============================================================
    # FIGURE 1: LINEAR COMPLEXITY
    # ============================================================

    complexity = pd.read_csv(COMPLEXITY_CSV)

    complexity["deficit"] = complexity["n"] - complexity["L"]
    complexity["reduced"] = complexity["deficit"] > 0

    summary = complexity.groupby("n").agg(
        mean_deficit=("deficit", "mean"),
        reduced_probability=("reduced", "mean")
    )

    n = summary.index.to_numpy()

    theoretical_deficit = 1 - n / (2.0**n - 1)

    theoretical_probability = (
        (2.0**(n - 1) - 1) /
        (2.0**n - 1)
    )

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))

    axes[0].plot(
        n,
        summary["mean_deficit"],
        "ko",
        markersize=4,
        label="Simulation"
    )

    axes[0].plot(
        n,
        theoretical_deficit,
        color="#777777",
        label="Exact theory"
    )

    axes[0].set_xlabel("Register length")
    axes[0].set_ylabel("Mean complexity deficit")
    axes[0].legend()

    axes[1].plot(
        n,
        summary["reduced_probability"],
        "ko",
        markersize=4,
        label="Simulation"
    )

    axes[1].plot(
        n,
        theoretical_probability,
        color="#777777",
        label="Exact theory"
    )

    axes[1].set_xlabel("Register length")
    axes[1].set_ylabel("Probability of reduced complexity")
    axes[1].yaxis.set_major_formatter(PercentFormatter(1))
    axes[1].legend()

    save_figure(fig, "01_linear_complexity")


    # ============================================================
    # LOAD NULL-SPACE EXPERIMENT
    # ============================================================

    df = pd.read_csv(PARALLEL_THRESHOLD_CSV)

    df["correct"] = df["outcome"] == "correct"
    df["false"] = df["outcome"] == "false_acceptance"
    df["accepted"] = df["correct"] | df["false"]

    df["failure"] = ~df["correct"]

    df["single_candidate_model"] = (
        df["candidate_budget"] / df["total_candidates"]
    )

    baseline = df[df["threshold"] == 2].copy()

    group = baseline.groupby("n")

    n = group.size().index.to_numpy()

    success = group["correct"].mean().to_numpy()
    trials = group.size().to_numpy()


    # ============================================================
    # FIGURE 2: RECOVERY PROBABILITY
    # ============================================================

    # 95% Wilson confidence intervals
    z = 1.96

    denominator = 1 + z**2 / trials

    center = (
        success + z**2 / (2 * trials)
    ) / denominator

    margin = (
        z * np.sqrt(
            success * (1 - success) / trials
            + z**2 / (4 * trials**2)
        )
    ) / denominator

    lower = np.clip(center - margin, 0, 1)
    upper = np.clip(center + margin, 0, 1)

    fig, ax = plt.subplots(figsize=(8, 5))

    ax.fill_between(
        n, lower, upper,
        color="black",
        alpha=0.12,
        label="95% confidence interval"
    )

    ax.plot(
        n, success,
        "ko-",
        label="Experimental recovery rate"
    )

    ax.plot(
        n,
        group["single_candidate_model"].mean(),
        "--",
        color="#777777",
        label="Single valid candidate model"
    )

    ax.set_xlabel("Register length")
    ax.set_ylabel("Recovery probability")
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set_ylim(0, 1.05)
    ax.legend()

    save_figure(fig, "02_recovery_probability")


    # ============================================================
    # FIGURE 3: COMPUTATIONAL PERFORMANCE
    # ============================================================

    mean_time = group["elapsed_seconds"].mean()

    median_time = group["elapsed_seconds"].median()

    q25 = group["elapsed_seconds"].quantile(0.25)
    q75 = group["elapsed_seconds"].quantile(0.75)

    correct_time = (
        baseline[baseline["correct"]]
        .groupby("n")["elapsed_seconds"]
        .mean()
        .reindex(n)
    )

    fig, ax = plt.subplots(figsize=(8, 5))

    ax.fill_between(
        n,
        q25.to_numpy(),
        q75.to_numpy(),
        color="black",
        alpha=0.12,
        label="Interquartile range"
    )

    ax.plot(
        n,
        mean_time,
        "ko-",
        label="Mean search time"
    )

    ax.plot(
        n,
        median_time,
        ":",
        color="#777777",
        label="Median search time"
    )

    ax.plot(
        n,
        correct_time,
        "s--",
        color="#999999",
        label="Successful trials only"
    )

    ax.set_yscale("log")
    ax.set_xlabel("Register length")
    ax.set_ylabel("Search time (seconds)")
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.legend()

    save_figure(fig, "03_computational_performance")


    # ============================================================
    # FIGURE 4: FALSE ACCEPTANCE
    # ============================================================

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))

    for threshold, style in [(1, "ko-"), (2, "s--")]:

        subset = df[df["threshold"] == threshold]

        g = subset.groupby("n")

        false_rate = g["false"].mean()

        false_discovery_rate = (
            g["false"].sum()
            / g["accepted"].sum().replace(0, np.nan)
        )

        axes[0].plot(
            false_rate.index,
            false_rate,
            style,
            label=f"Threshold = {threshold}"
        )

        axes[1].plot(
            false_discovery_rate.index,
            false_discovery_rate,
            style,
            label=f"Threshold = {threshold}"
        )

    axes[0].set_ylabel("False acceptances / all trials")
    axes[1].set_ylabel("False acceptances / accepted trials")

    for ax in axes:

        ax.set_xlabel("Register length")
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        ax.legend()

    save_figure(fig, "04_false_acceptance")


    # ============================================================
    # FIGURE 5: PARAMETER SPACE HEATMAPS
    # ============================================================

    failure_map = df.pivot_table(
        index="n",
        columns="threshold",
        values="failure",
        aggfunc="mean"
    )

    time_map = df.pivot_table(
        index="n",
        columns="threshold",
        values="elapsed_seconds",
        aggfunc="mean"
    )

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))

    extent = [
        failure_map.columns.min() - 0.5,
        failure_map.columns.max() + 0.5,
        failure_map.index.min() - 0.5,
        failure_map.index.max() + 0.5
    ]

    im1 = axes[0].imshow(
        failure_map.to_numpy(),
        origin="lower",
        aspect="auto",
        interpolation="nearest",
        cmap="Greys",
        vmin=0,
        vmax=1,
        extent=extent
    )

    cbar1 = fig.colorbar(im1, ax=axes[0])
    cbar1.set_label("Failure rate")
    cbar1.ax.yaxis.set_major_formatter(PercentFormatter(1))

    im2 = axes[1].imshow(
        time_map.to_numpy(),
        origin="lower",
        aspect="auto",
        interpolation="nearest",
        cmap="Greys",
        norm=LogNorm(
            vmin=time_map.min().min(),
            vmax=time_map.max().max()
        ),
        extent=extent
    )

    cbar2 = fig.colorbar(im2, ax=axes[1])
    cbar2.set_label("Mean search time (seconds, log scale)")

    axes[0].set_title("Failure probability")
    axes[1].set_title("Computational performance")

    for ax in axes:

        ax.set_xlabel("Acceptance threshold")
        ax.set_ylabel("Register length")
        ax.set_yticks(failure_map.index)
        ax.grid(False)

    save_figure(fig, "05_parameter_heatmaps")

    print("All report figures generated.")


if __name__ == "__main__":
    main()
