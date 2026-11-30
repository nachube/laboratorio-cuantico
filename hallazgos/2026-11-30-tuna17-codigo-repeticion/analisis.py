"""Self-contained analysis for the Tuna-17 repetition-code technical note.

Reads the raw per-shot data in datos/crudo/*.json (one file per hardware job) and regenerates
every table (datos/*.csv) and figure (figuras/*.png) quoted in README.md.
Needs only numpy and matplotlib:   python analisis.py     (run from this folder)

Bit convention: each shot is a string whose LAST character is classical bit b[0]
(verified on hardware with job `orden_bits`). In the repetition-code circuits, bit
t*(d-1)+k is ancilla k in round t, and the last d bits are the final data-qubit readout.
"""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

AQUI = Path(__file__).resolve().parent
CHAINS = {3: ([1, 2, 3], [4, 5]), 5: ([1, 2, 3, 9, 15], [4, 5, 6, 12])}   # data, ancilla qubits
CAL_ANC, CAL_DATA = [4, 5, 6, 12], [1, 2, 3, 9, 15]
WAIT_US = {0: 0.0, 50: 1.0, 250: 5.0}                                     # wait(n): n x 20 ns


def shots(name: str, n_bits: int) -> np.ndarray:
    """Raw shots of a job as a bool matrix [shot, bit], column j = classical bit b[j]."""
    raw = json.loads((AQUI / "datos" / "crudo" / f"{name}.json").read_text())["raw_shots_last_char_is_b0"]
    return np.array([[c == "1" for c in s.zfill(n_bits)[::-1]] for s in raw], dtype=bool)


def wilson(k: float, n: int) -> tuple[float, float, float]:
    """Estimate and 95 % Wilson interval of a proportion (k successes out of n)."""
    z, p = 1.96, k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / (1 + z * z / n)
    return p, max(c - h, 0.0), min(c + h, 1.0)


def fila(valores: np.ndarray) -> list:
    p, lo, hi = wilson(int(valores.sum()), valores.size)
    return [f"{p:.4f}", f"{lo:.4f}", f"{hi:.4f}", valores.size]


def guardar(nombre: str, cabecera: list, filas: list):
    with open(AQUI / "datos" / nombre, "w", newline="") as f:
        csv.writer(f).writerows([cabecera, *filas])


def rep(d, r, l, w=0):
    m = shots(f"rep_d{d}_r{r}_l{l}_w{w}", r * (d - 1) + d)
    return m[:, :r * (d - 1)].reshape(-1, r, d - 1), m[:, r * (d - 1):]      # ancilla[shot,round,k], data


def main():
    ic = ["estimate", "ci95_low", "ci95_high", "n"]

    # ---- Table 1: effect of `reset` on idle data qubits prepared in |1>
    t1 = []
    for etiqueta, nombre in (("with_reset_on_ancillas", "reset_d3_r1_l1"), ("no_reset", "rep_d3_r1_l1_w0")):
        m = shots(nombre, 5)
        for i, q in enumerate(CHAINS[3][0]):
            t1.append([etiqueta, f"q{q}", *fila(m[:, 2 + i])])
    guardar("table1_reset.csv", ["circuit", "data_qubit", *ic], t1)

    # ---- Table 2: four consecutive measurements of the ancillas, with a wait in between
    t2, cal = [], {}
    for prep, caso in ((1, "calA"), (0, "calC")):
        for w in WAIT_US:
            a = shots(f"{caso}_w{w}", 21)[:, :16].reshape(-1, 4, 4)
            cal[(prep, w)] = a
            for k, q in enumerate(CAL_ANC):
                for t in range(4):
                    t2.append([f"q{q}", prep, WAIT_US[w], t + 1, *fila(a[:, t, k])])
    guardar("table2_repeated_readout.csv", ["qubit", "prepared_state", "wait_us", "readout_number", *ic], t2)

    # ---- Table 3: repetition code, majority vote on the final data readout
    t3, cfgs = [], [(d, r, l, 0) for d in (3, 5) for r in (1, 2, 4, 8) for l in (0, 1)]
    cfgs += [(3, 4, l, w) for w in (50, 250) for l in (0, 1)]
    for d, r, l, w in cfgs:
        anc, dat = rep(d, r, l, w)
        falla = (dat.sum(axis=1) > d // 2) != bool(l)
        # Syndrome quality: without reset, the last parity is m[R-1] xor m[R-2]; how often does it
        # agree with the parity of the two neighbouring data qubits read out right after?
        acuerdo = "" if r < 2 else f"{np.mean([((dat[:, k] ^ dat[:, k + 1]) == (anc[:, -1, k] ^ anc[:, -2, k])).mean() for k in range(d - 1)]):.4f}"
        t3.append([d, r, l, WAIT_US[w], *fila(falla), f"{dat.mean():.4f}", f"{anc.mean():.4f}", acuerdo])
    guardar("table3_repetition_code.csv", ["distance", "rounds", "logical_state", "wait_us",
                                           "majority_vote_error", "ci95_low", "ci95_high", "n",
                                           "data_read_as_1", "ancilla_read_as_1",
                                           "last_syndrome_agrees_with_final_data_parity"], t3)

    # ---- Table 4: first-round parity check vs data state (4 independent runs per row, no wait)
    t4 = []
    for d in (3, 5):
        for k, q in enumerate(CHAINS[d][1]):
            for l in (0, 1):
                runs = [rep(d, r, l)[0][:, 0, k] for r in (1, 2, 4, 8)]
                por_run = [x.mean() for x in runs]
                t4.append([d, f"q{q}", l, *fila(np.concatenate(runs)), f"{min(por_run):.4f}", f"{max(por_run):.4f}"])
    guardar("table4_first_round_parity.csv", ["distance", "ancilla", "data_state", "ancilla_reads_1",
                                              "ci95_low", "ci95_high", "n", "min_over_runs", "max_over_runs"], t4)

    # ---- Table 5: per-qubit final data readout
    t5 = []
    for d, r, l, w in cfgs:
        _, dat = rep(d, r, l, w)
        for i, q in enumerate(CHAINS[d][0]):
            t5.append([d, r, l, WAIT_US[w], f"q{q}", *fila(dat[:, i])])
    guardar("table5_data_qubits.csv", ["distance", "rounds", "logical_state", "wait_us", "qubit",
                                       "read_as_1", "ci95_low", "ci95_high", "n"], t5)

    # ---- Figure 1: repeated readout
    fig, ejes = plt.subplots(2, 4, figsize=(13, 5.6), sharex=True, sharey=True)
    for fila_ax, prep in zip(ejes, (0, 1)):
        for ax, (k, q) in zip(fila_ax, enumerate(CAL_ANC)):
            for w, color in zip(WAIT_US, ("tab:red", "tab:green", "tab:blue")):
                est = [wilson(int(cal[(prep, w)][:, t, k].sum()), len(cal[(prep, w)])) for t in range(4)]
                ax.errorbar(range(1, 5), [e[0] for e in est],
                            yerr=[[e[0] - e[1] for e in est], [e[2] - e[0] for e in est]],
                            fmt="o-", color=color, capsize=3, label=f"wait {WAIT_US[w]:g} µs")
            ax.set_title(f"q{q}, prepared in |{prep}⟩"); ax.grid(alpha=0.3); ax.set_ylim(-0.03, 1.03)
    for ax in ejes[1]:
        ax.set_xlabel("readout number (4 in a row)"); ax.set_xticks(range(1, 5))
    for ax in ejes[:, 0]:
        ax.set_ylabel("fraction read as 1")
    ejes[0, 0].legend(fontsize=8)
    fig.suptitle("Tuna-17: four consecutive readouts of the same qubit (ideal: 0 in the top row, 1 in the bottom row)")
    fig.tight_layout(); fig.savefig(AQUI / "figuras" / "fig1_repeated_readout.png", dpi=130); plt.close(fig)

    # ---- Figure 2: repetition code
    fig, ejes = plt.subplots(1, 2, figsize=(11, 4.6))
    for ax, l in zip(ejes, (0, 1)):
        for d, color in ((3, "tab:blue"), (5, "tab:orange")):
            fs = [f for f in t3 if f[0] == d and f[2] == l and f[3] == 0.0]
            p, lo, hi = (np.array([float(f[j]) for f in fs]) for j in (4, 5, 6))
            ax.errorbar([f[1] for f in fs], p, yerr=[p - lo, hi - p], fmt="o-", color=color, capsize=3,
                        label=f"d = {d}")
        ax.set_title(f"logical |{l}⟩"); ax.set_xlabel("syndrome-extraction rounds")
        ax.set_xticks([1, 2, 4, 8]); ax.grid(alpha=0.3); ax.legend(loc="center right" if l == 0 else "upper left")
    ejes[0].set_ylabel("logical error (majority vote of final data readout)")
    fig.suptitle("Tuna-17 bit-flip repetition code (no ancilla reset, 4096 shots per point)")
    fig.tight_layout(); fig.savefig(AQUI / "figuras" / "fig2_repetition_code.png", dpi=130); plt.close(fig)

    # ---- Figure 3: first-round parity check depends on the data state
    fig, ax = plt.subplots(figsize=(7.5, 4.6))
    etiquetas = [f"d={f[0]}, {f[1]}" for f in t4 if f[2] == 0]
    x = np.arange(len(etiquetas))
    for l, color, des in ((0, "tab:blue", -0.18), (1, "tab:red", 0.18)):
        fs = [f for f in t4 if f[2] == l]
        p, lo, hi = (np.array([float(f[j]) for f in fs]) for j in (3, 4, 5))
        ax.bar(x + des, p, 0.36, yerr=[p - lo, hi - p], capsize=3, color=color,
               label=f"both neighbouring data qubits in |{l}⟩")
    ax.set_xticks(x); ax.set_xticklabels(etiquetas); ax.grid(alpha=0.3, axis="y"); ax.legend()
    ax.set_ylabel("ancilla reads 1 in the first round (ideal: 0)")
    ax.set_title("Tuna-17: first-round parity check vs. data state")
    fig.tight_layout(); fig.savefig(AQUI / "figuras" / "fig3_first_round_parity.png", dpi=130); plt.close(fig)

    # ---- Figure 4: waiting after each mid-circuit measurement (d = 3, 4 rounds)
    fig, ax = plt.subplots(figsize=(6.5, 4.4))
    for l, color in ((0, "tab:blue"), (1, "tab:red")):
        fs = sorted((f for f in t3 if f[0] == 3 and f[1] == 4 and f[2] == l), key=lambda f: f[3])
        p, lo, hi = (np.array([float(f[j]) for f in fs]) for j in (4, 5, 6))
        ax.errorbar([f[3] for f in fs], p, yerr=[p - lo, hi - p], fmt="o-", color=color, capsize=3,
                    label=f"logical |{l}⟩")
    ax.set_xlabel("wait after each mid-circuit measurement (µs)"); ax.set_ylabel("logical error (majority vote)")
    ax.set_title("d = 3, 4 rounds: waiting makes |1⟩ worse (T1 decay)"); ax.grid(alpha=0.3); ax.legend()
    fig.tight_layout(); fig.savefig(AQUI / "figuras" / "fig4_wait.png", dpi=130); plt.close(fig)

    # ---- Derived estimates quoted in the text (printed, not stored)
    print("Per-readout loss of |1> (log slope over readouts 1..4) and two-point T1 estimate:")
    for k, q in enumerate(CAL_ANC):
        s = {w: np.log(cal[(1, w)][:, 0, k].mean() / cal[(1, w)][:, 3, k].mean()) / 3 for w in (50, 250)}
        T1 = (5.0 - 1.0) / (s[250] - s[50])
        print(f"  q{q}: loss/readout {s[50]:.3f} (1 µs wait), {s[250]:.3f} (5 µs wait) -> T1 ~ {T1:.0f} µs, "
              f"measurement-induced loss ~ {s[50] - 1.8 / T1:.3f}")
    print("Tables written to datos/, figures to figuras/.")


if __name__ == "__main__":
    main()
