"""Runs the complete Week 3 CPU, Pipeline, and Cache Performance Analysis for Team E.

Simulates 2 minutes of play (7,200 frames @ 60 FPS, 12 instructions/frame) on:
  - Pong (roms/pong.ch8)
  - Breakout (roms/breakout.ch8)
  - Tetris (roms/tetris.ch8)

Generates:
  - analysis/results_summary.json
  - analysis/cache_results.csv
  - High-DPI figures for the Performance Report
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from analysis.cache_sim import simulate_cache
from chip8.cpu import Chip8CPU


CACHE_SIZES = [16, 32, 64, 128, 256, 512]
BLOCK_SIZES = [2, 4, 8, 16]
ASSOC_LEVELS = [1, 2, 4]
MISS_PENALTY = 60.0
HIT_TIME = 1.0
CLOCK_MHZ = 1.0  # 1 MHz -> 1 cycle = 1 microsecond


def run_game_2min(rom_name: str, rom_path: Path) -> tuple[dict, list[int]]:
    cpu = Chip8CPU(trace=False, profile=True, seed=42)
    cpu.load_rom(str(rom_path))

    frames = 7200  # 2 minutes * 60 FPS
    ipf = 12       # 12 instructions per frame

    for f in range(frames):
        # Simulate periodic player input during 2-minute play
        if rom_name == "Pong":
            cpu.set_key(0x1, (f % 40) < 12)
            cpu.set_key(0x4, 18 <= (f % 40) < 30)
        elif rom_name == "Breakout":
            cpu.set_key(0x4, (f % 50) < 20)
            cpu.set_key(0x6, 25 <= (f % 50) < 45)
        elif rom_name == "Tetris":
            cpu.set_key(0x4, (f % 60) == 10)
            cpu.set_key(0x6, (f % 60) == 30)
            cpu.set_key(0x5, (f % 90) == 45)

        for _ in range(ipf):
            cpu.step()
        cpu.tick_timers()

    st = cpu.stats
    ic = st.total_instructions
    cpi = st.total_cycles / ic
    cpu_time_ms = (ic * cpi * (1.0 / CLOCK_MHZ)) / 1000.0  # in ms

    # 5-stage pipeline with forwarding:
    # 2 lost cycles per taken jump/skip, 1 stall per load-use hazard
    pipe_cycles = ic + 2 * st.taken_branch_skips + st.load_use_stalls
    pipe_cpi = pipe_cycles / ic
    pipe_time_ms = (pipe_cycles * (1.0 / CLOCK_MHZ)) / 1000.0

    summary = {
        "game": rom_name,
        "ic": ic,
        "arith_logic": st.arith_logic_count,
        "data_transfer": st.data_transfer_count,
        "control": st.control_count,
        "arith_pct": round(100.0 * st.arith_logic_count / ic, 2),
        "data_pct": round(100.0 * st.data_transfer_count / ic, 2),
        "control_pct": round(100.0 * st.control_count / ic, 2),
        "total_cycles": st.total_cycles,
        "cpi": round(cpi, 4),
        "cpu_time_ms": round(cpu_time_ms, 2),
        "taken_branch_skips": st.taken_branch_skips,
        "load_use_stalls": st.load_use_stalls,
        "pipe_cycles": pipe_cycles,
        "pipe_cpi": round(pipe_cpi, 4),
        "pipe_time_ms": round(pipe_time_ms, 2),
        "mem_accesses": len(st.memory_trace),
        "unique_addrs": len(set(st.memory_trace)),
    }
    return summary, st.memory_trace


def make_plots(summaries: list[dict], cache_rows: list[dict], fig_dir: Path) -> None:
    plt.rcParams.update({
        "font.size": 10,
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.spines.top": False,
        "axes.spines.right": False,
    })

    # Palette matching Team E (dark blue, steel blue, amber accent)
    colors = ["#0A192F", "#2563EB", "#D97706"]
    games = [s["game"] for s in summaries]

    # --- Figure 1: Instruction Mix & CPI Comparison ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.0, 3.3), dpi=220, constrained_layout=True)

    x = np.arange(len(games))
    arith = [s["arith_pct"] for s in summaries]
    data = [s["data_pct"] for s in summaries]
    ctrl = [s["control_pct"] for s in summaries]

    ax1.bar(x, arith, width=0.52, label="Arithmetic/Logic", color="#0A192F")
    ax1.bar(x, data, width=0.52, bottom=arith, label="Data Transfer", color="#2563EB")
    bottom2 = [a + d for a, d in zip(arith, data)]
    ax1.bar(x, ctrl, width=0.52, bottom=bottom2, label="Control (Jump/Skip)", color="#D97706")
    ax1.set_xticks(x)
    ax1.set_xticklabels(games)
    ax1.set_ylabel("Instruction Share (%)")
    ax1.set_ylim(0, 112)
    ax1.set_title("Instruction Mix (2 Min Play)")
    ax1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=2, frameon=False, fontsize=8.5)

    w = 0.34
    non_pipe = [s["cpi"] for s in summaries]
    pipe_cpi = [s["pipe_cpi"] for s in summaries]
    b1 = ax2.bar(x - w / 2, non_pipe, width=w, label="Multi-Cycle CPI", color="#0A192F")
    b2 = ax2.bar(x + w / 2, pipe_cpi, width=w, label="5-Stage Pipeline CPI", color="#2563EB")
    ax2.bar_label(b1, fmt="%.2f", padding=2, fontsize=8.5)
    ax2.bar_label(b2, fmt="%.2f", padding=2, fontsize=8.5)
    ax2.set_xticks(x)
    ax2.set_xticklabels(games)
    ax2.set_ylabel("Cycles Per Instruction (CPI)")
    ax2.set_ylim(0, max(max(non_pipe), max(pipe_cpi)) * 1.22)
    ax2.set_title("Multi-Cycle vs. 5-Stage Pipeline CPI")
    ax2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=2, frameon=False, fontsize=8.5)

    fig.savefig(fig_dir / "fig1_instruction_mix.png", bbox_inches="tight", dpi=220)
    plt.close(fig)

    # --- Figure 2: Cache Miss Rate vs. Cache Size (by Block Size & Associativity) ---
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 3.2), dpi=220, constrained_layout=True, sharey=True)
    block_colors = {2: "#0A192F", 4: "#2563EB", 8: "#059669", 16: "#D97706"}

    # Plot 2-way LRU across block sizes for each game
    for ax, game in zip(axes, games):
        for blk in BLOCK_SIZES:
            pts = [
                (r["cache_size"], r["miss_rate"] * 100.0)
                for r in cache_rows
                if r["game"] == game and r["block_size"] == blk and r["associativity"] == 2
            ]
            if pts:
                xs, ys = zip(*pts)
                ax.plot(xs, ys, marker="o", markersize=4, linewidth=1.6, label=f"{blk}B block", color=block_colors[blk])
        ax.set_xscale("log", base=2)
        ax.set_xticks(CACHE_SIZES)
        ax.set_xticklabels([str(s) for s in CACHE_SIZES], fontsize=8)
        ax.set_title(f"{game} (2-Way LRU)")
        ax.set_xlabel("Cache Size (Bytes)")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
    axes[0].set_ylabel("Miss Rate (%)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", bbox_to_anchor=(0.5, -0.08), ncol=4, frameon=False, fontsize=9)
    fig.savefig(fig_dir / "fig2_cache_miss_rate.png", bbox_inches="tight", dpi=220)
    plt.close(fig)

    # --- Figure 3: AMAT vs. Associativity (8B Block, 60-Cycle Miss Penalty) ---
    fig, ax = plt.subplots(figsize=(6.8, 3.2), dpi=220, constrained_layout=True)
    assoc_styles = {1: ("--", "s"), 2: ("-", "o"), 4: (":", "^")}
    for game, col in zip(games, colors):
        for assoc in [1, 2]:
            ls, mk = assoc_styles[assoc]
            pts = [
                (r["cache_size"], r["amat"])
                for r in cache_rows
                if r["game"] == game and r["block_size"] == 8 and r["associativity"] == assoc
            ]
            if pts:
                xs, ys = zip(*pts)
                lbl = f"{game} ({'DM' if assoc == 1 else f'{assoc}-way'})"
                ax.plot(xs, ys, linestyle=ls, marker=mk, markersize=4.5, linewidth=1.6, color=col, label=lbl)

    ax.axhline(1.0, color="#64748B", linestyle=":", linewidth=1.0, label="Ideal Hit Time (1.0 cyc)")
    ax.set_xscale("log", base=2)
    ax.set_xticks(CACHE_SIZES)
    ax.set_xticklabels([str(s) for s in CACHE_SIZES])
    ax.set_xlabel("Cache Size (Bytes) — 8-Byte Blocks")
    ax.set_ylabel("AMAT (Cycles)")
    ax.set_title("Average Memory Access Time (AMAT) at 60-Cycle Miss Penalty")
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(loc="upper right", ncol=2, frameon=True, fontsize=8)
    fig.savefig(fig_dir / "fig3_amat_comparison.png", bbox_inches="tight", dpi=220)
    plt.close(fig)


def main() -> None:
    roms = [
        ("Pong", ROOT / "roms" / "pong.ch8"),
        ("Breakout", ROOT / "roms" / "breakout.ch8"),
        ("Tetris", ROOT / "roms" / "tetris.ch8"),
    ]

    summaries = []
    cache_rows = []

    for name, path in roms:
        summary, trace = run_game_2min(name, path)
        summaries.append(summary)
        for csize in CACHE_SIZES:
            for bsize in BLOCK_SIZES:
                for assoc in ASSOC_LEVELS:
                    res = simulate_cache(
                        trace,
                        cache_size=csize,
                        block_size=bsize,
                        associativity=assoc,
                        hit_time=HIT_TIME,
                        miss_penalty=MISS_PENALTY,
                    )
                    if res is not None:
                        cache_rows.append({
                            "game": name,
                            "cache_size": res.cache_size,
                            "block_size": res.block_size,
                            "associativity": res.associativity,
                            "num_sets": res.num_sets,
                            "accesses": res.accesses,
                            "hits": res.hits,
                            "misses": res.misses,
                            "miss_rate": round(res.miss_rate, 6),
                            "amat": round(res.amat, 4),
                        })

    out_dir = Path(__file__).resolve().parent
    (out_dir / "results_summary.json").write_text(
        json.dumps(summaries, indent=2), encoding="utf-8"
    )
    csv_path = out_dir / "cache_results.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(cache_rows[0].keys()))
        writer.writeheader()
        writer.writerows(cache_rows)

    fig_dir = ROOT.parent  # artifacts/file_generation/ttl=63d/intermediate/
    make_plots(summaries, cache_rows, fig_dir)

    print("=== Week 3 CPU & Pipeline Summary ===")
    print(json.dumps(summaries, indent=2))
    print(f"\nSaved {csv_path} ({len(cache_rows)} configurations) and 3 figures in {fig_dir}")


if __name__ == "__main__":
    main()
