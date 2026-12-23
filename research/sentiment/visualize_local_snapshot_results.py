#!/usr/bin/env python3
"""Render figures from the frozen local-snapshot experiment results."""

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from research.sentiment.run_local_snapshot_experiments import OUT, FEATURES


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=OUT)
    args = parser.parse_args()
    results = json.loads((args.directory / "results.json").read_text())["results"]
    colors = {"polarization": "#277d78", "variance": "#b65f46"}
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    for i, (scope, result) in enumerate(results.items()):
        for name, offset in (("polarization", -0.12), ("variance", 0.12)):
            record = result["associations"][name]
            if record["status"] != "ok":
                continue
            value = record["features"][FEATURES[name][0]]
            effect, ci = value["standardized_effect"], value["ci95"]
            axes[0].plot(ci, [i + offset] * 2, color=colors[name], linewidth=2)
            axes[0].plot(effect, i + offset, "o", color=colors[name],
                         label=name if i == 0 else None)
            forecast = result["forecast"]["fixed_2022_split"]
            if "models" in forecast:
                value = forecast["models"][name]
                effect = value["incremental_oos_r2"]
                ci = value["incremental_oos_r2_block_ci95"]
                axes[1].plot(ci, [i + offset] * 2, color=colors[name], linewidth=2)
                axes[1].plot(effect, i + offset, "o", color=colors[name])
    labels = [scope.replace("_", " ").title() for scope in results]
    for ax in axes:
        ax.axvline(0, color="#888888", linewidth=1)
        ax.set(yticks=range(len(labels)), yticklabels=labels)
        ax.invert_yaxis()
    axes[0].set(xlabel="Effect per feature SD on log future RV5",
                title="Association and cluster 95% interval")
    axes[1].set(xlabel="Incremental OOS R-squared vs baseline",
                title="2022 evaluation and time-block 95% interval")
    handles, legend_labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, legend_labels, loc="upper center", bbox_to_anchor=(0.5, 0.91),
               ncol=2, frameon=False)
    fig.suptitle("Local snapshot: shape beyond mean and mean squared", fontsize=15, y=0.98)
    fig.text(0.5, 0.015, "Exploratory; historical periods previously inspected; local-model validation pending",
             ha="center", fontsize=9)
    fig.tight_layout(rect=(0, 0.035, 1, 0.82))
    for extension in ("png", "pdf"):
        fig.savefig(args.directory / ("primary_results." + extension), dpi=180, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
