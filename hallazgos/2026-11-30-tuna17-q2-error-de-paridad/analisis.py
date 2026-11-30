"""Self-contained analysis for the follow-up note on Tuna-17's state-dependent parity-check error.

Reads the raw per-shot data in datos/crudo/*.json (one file per hardware job; prefix a_ = session A,
b_ = session B after a recalibration) and regenerates every table (datos/*.csv) and figure
(figuras/*.png) quoted in README.md. Table 0 re-analyses the raw data of the earlier note
(../2026-11-30-tuna17-codigo-repeticion). Needs only numpy and matplotlib:  python analisis.py

Bit convention: each shot is a string whose LAST character is classical bit b[0].
  5-bit circuits (truth table, Ramsey, leakage test): b[0], b[1] = q4, q5;  b[2..4] = q1, q2, q3.
  Repetition code (d=3, R rounds): bit 2t+k = ancilla k (q4, q5) in round t; last 3 bits = data.
"""
import csv
import json
from itertools import product
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

AQUI = Path(__file__).resolve().parent
ANTERIOR = AQUI.parent / "2026-11-30-tuna17-codigo-repeticion" / "datos" / "crudo"
PREPS = ["".join(x) for x in product("01", repeat=3)]


def shots(name: str, n_bits: int = 5, carpeta: Path = AQUI / "datos" / "crudo") -> np.ndarray:
    """Raw shots of a job as a bool matrix [shot, bit], column j = classical bit b[j]."""
    raw = json.loads((carpeta / f"{name}.json").read_text())["raw_shots_last_char_is_b0"]
    return np.array([[c == "1" for c in s.zfill(n_bits)[::-1]] for s in raw], dtype=bool)


def wilson(k: float, n: int) -> tuple[float, float, float]:
    z, p = 1.96, k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / (1 + z * z / n)
    return p, max(c - h, 0.0), min(c + h, 1.0)


def est(v: np.ndarray) -> list:
    p, lo, hi = wilson(int(v.sum()), v.size)
    return [f"{p:.4f}", f"{lo:.4f}", f"{hi:.4f}", v.size]


def guardar(nombre: str, cabecera: list, filas: list):
    with open(AQUI / "datos" / nombre, "w", newline="") as f:
        csv.writer(f).writerows([cabecera, *filas])


def main():
    ic = ["estimate", "ci95_low", "ci95_high", "n"]

    # ---- Table 0: earlier note's 1-round runs, ancilla outcome conditioned on the data readout
    t0 = []
    for d, datos, anc in ((3, [1, 2, 3], [4, 5]), (5, [1, 2, 3, 9, 15], [4, 5, 6, 12])):
        for l in (0, 1):
            m = shots(f"rep_d{d}_r1_l{l}_w0", 2 * d - 1, ANTERIOR)
            a, dat = m[:, :d - 1], m[:, d - 1:]
            for k, q in enumerate(anc):
                ok = (dat[:, k] == bool(l)) & (dat[:, k + 1] == bool(l))
                t0.append([d, l, f"q{q}", f"q{datos[k]},q{datos[k + 1]}", *est(a[:, k]), *est(a[ok, k])])
    guardar("table0_earlier_data_conditioned.csv",
            ["distance", "prepared", "ancilla", "neighbours", *[f"p1_{c}" for c in ic],
             *[f"p1_neighbours_read_as_prepared_{c}" for c in ic]], t0)

    # ---- Table 1: parity-check truth table (session A)
    cal = shots("a_cal_anc1")
    guardar("table1b_ancilla_prepared_in_1.csv", ["ancilla", *[f"read_as_0_{c}" for c in ic]],
            [["q4", *est(~cal[:, 0])], ["q5", *est(~cal[:, 1])]])
    t1, err = [], {}
    for prep in PREPS:
        m = shots(f"a_tabla_{prep}")
        x = np.array([c == "1" for c in prep])
        ok = (m[:, 2:] == x).all(axis=1)
        for k, a in enumerate((4, 5)):
            ideal = bool(x[k] ^ x[k + 1])
            e = m[:, k] != ideal
            err[(a, prep)] = wilson(int(e[ok].sum()), int(ok.sum()))
            t1.append([prep, f"q{a}", int(ideal), *est(e), *est(e[ok])])
    guardar("table1_parity_truth_table.csv",
            ["prepared_q1q2q3", "ancilla", "ideal_outcome", *[f"error_{c}" for c in ic],
             *[f"error_data_read_as_prepared_{c}" for c in ic]], t1)

    # ---- Table 2: Ramsey on the ancillas without CZ gates, for several data states
    t2, ram = [], {}
    for w, prep in product((7, 50, 150), ("000", "010", "101", "111")):
        m = shots(f"a_ramsey_{prep}_w{w}")
        for k, a in enumerate((4, 5)):
            ram[(a, prep, w)] = wilson(int(m[:, k].sum()), m.shape[0])
            t2.append([prep, w * 20, f"q{a}", *est(m[:, k]), *[f"{v:.4f}" for v in m[:, 2:].mean(axis=0)]])
    guardar("table2_ramsey_no_cz.csv", ["prepared_q1q2q3", "wait_ns", "ancilla", *[f"p1_{c}" for c in ic],
                                         "q1_read_as_1", "q2_read_as_1", "q3_read_as_1"], t2)

    # ---- Table 3: do q4 and q5 fail together? (shots with data read as prepared)
    t3 = []
    for prep in PREPS:
        m = shots(f"a_tabla_{prep}")
        x = np.array([c == "1" for c in prep])
        ok = (m[:, 2:] == x).all(axis=1)
        e4, e5 = m[ok, 0] != bool(x[0] ^ x[1]), m[ok, 1] != bool(x[1] ^ x[2])
        t3.append([prep, int(ok.sum()), f"{e4.mean():.4f}", f"{e5.mean():.4f}", *est(e4 & e5)[:3],
                   f"{e4.mean() * e5.mean():.4f}"])
    guardar("table3_joint_failures.csv", ["prepared_q1q2q3", "n", "q4_fails", "q5_fails", "both_fail",
                                           "both_ci95_low", "both_ci95_high", "product_if_independent"], t3)

    # ---- Table 4: leakage test on q2 (second X before readout), both sessions
    t4, S = [], {}
    casos = [("A", "parity round", 0.0, "a_tabla_010", "a_fuga_cz"), ("A", "parity round (repeat)", 0.0, "a_tabla_010_bis", "a_fuga_cz"),
             ("A", "no CZ (control)", 0.0, "a_ramsey_010_w7", "a_fuga_control")]
    for w in (0, 50, 250):
        casos.append(("B", "parity round", w * 0.02, f"b_fuga_cz_w{w}_sinx", f"b_fuga_cz_w{w}_x"))
    for w in (0, 250):
        casos.append(("B", "no CZ (control)", w * 0.02, f"b_fuga_ctrl_w{w}_sinx", f"b_fuga_ctrl_w{w}_x"))
    for ses, caso, w, sin, con in casos:
        a, b = shots(sin), shots(con)
        pa, pb = a[:, 3].mean(), b[:, 3].mean()
        sig = float(np.sqrt(pa * (1 - pa) / len(a) + pb * (1 - pb) / len(b)))
        S[(ses, caso, w)] = (pa + pb - 1, sig)
        extra = ["", ""]
        if "control" not in caso:  # ancilla failures (ideal 1,1) split by the q2 readout after the X
            f, q2 = (~b[:, 0]) & (~b[:, 1]), b[:, 3]
            extra = [f"{f[~q2].mean():.4f}", f"{f[q2].mean():.4f}"]
        t4.append([ses, caso, w, f"{pa:.4f}", f"{pb:.4f}", f"{pa + pb - 1:+.4f}", f"{1.96 * sig:.4f}", *extra])
    guardar("table4_leakage_test.csv", ["session", "circuit", "wait_before_final_X_us", "q2_read_1_without_final_X",
                                         "q2_read_1_with_final_X", "S", "S_ci95_halfwidth",
                                         "both_ancillas_fail_given_q2_read_0", "both_ancillas_fail_given_q2_read_1"], t4)

    # ---- Table 5: repetition code, chain through q2 vs chain through q8 (session B)
    t5, cad = [], {}
    for (r, l), c in product(((1, 1), (4, 1), (8, 1), (4, 0)), ("orig", "ctrl")):
        m = shots(f"b_rep_{c}_r{r}_l{l}", 2 * r + 3)
        anc, dat = m[:, :2 * r].reshape(-1, r, 2), m[:, 2 * r:]
        e = (dat.sum(axis=1) >= 2) != bool(l)
        ext = np.concatenate([np.zeros((len(m), 2, 2), bool), anc], axis=1)
        det = ext[:, 2:] ^ ext[:, :-2]                       # no-reset detection events m_t xor m_(t-2)
        cad[(c, r, l)] = (wilson(int(e.sum()), e.size), anc[:, 0].mean(axis=0), det.mean())
        t5.append(["q1,q2,q3" if c == "orig" else "q1,q8,q3", r, l, *est(e), *est(anc[:, 0, 0])[:3],
                   *est(anc[:, 0, 1])[:3], f"{det.mean():.4f}", *[f"{v:.4f}" for v in dat.mean(axis=0)]])
    guardar("table5_chain_comparison.csv",
            ["data_qubits", "rounds", "logical_state", *[f"majority_vote_error_{c}" for c in ic],
             "q4_round1_p1", "q4_ci95_low", "q4_ci95_high", "q5_round1_p1", "q5_ci95_low", "q5_ci95_high",
             "mean_detection_fraction", "data_left_read_as_1", "data_middle_read_as_1", "data_right_read_as_1"], t5)

    # ---- job ids
    guardar("trabajos.csv", ["file", "job_id", "shots"],
            [[f.stem, (j := json.loads(f.read_text()))["job"], j["shots"]]
             for f in sorted((AQUI / "datos" / "crudo").glob("*.json"))])

    # ---- Fig. 1: truth table
    fig, ejes = plt.subplots(1, 2, figsize=(11, 3.8), sharey=True)
    for ax, a in zip(ejes, (4, 5)):
        p = np.array([err[(a, prep)] for prep in PREPS])
        col = ["tab:red" if prep[1] == "1" else "tab:blue" for prep in PREPS]
        ax.bar(PREPS, p[:, 0], yerr=[p[:, 0] - p[:, 1], p[:, 2] - p[:, 0]], color=col, capsize=3)
        ax.set(title=f"Parity check on q{a}", xlabel="prepared state of q1 q2 q3")
        ax.grid(alpha=0.3, axis="y")
    ejes[0].set_ylabel("wrong parity outcome\n(shots with data read as prepared)")
    ejes[0].bar([0], [0], color="tab:red", label="q2 prepared in |1>")
    ejes[0].bar([0], [0], color="tab:blue", label="q2 prepared in |0>")
    ejes[0].legend()
    fig.tight_layout()
    fig.savefig(AQUI / "figuras" / "fig1_truth_table.png", dpi=140)

    # ---- Fig. 2: Ramsey without CZ
    fig, ejes = plt.subplots(1, 2, figsize=(11, 3.8))
    for ax, a in zip(ejes, (4, 5)):
        for prep, mk in zip(("000", "010", "101", "111"), "osD^"):
            p = np.array([ram[(a, prep, w)] for w in (7, 50, 150)])
            ax.errorbar([0.14, 1, 3], p[:, 0], yerr=[p[:, 0] - p[:, 1], p[:, 2] - p[:, 0]], marker=mk,
                        capsize=3, label=f"q1q2q3 = {prep}")
        ax.set(title=f"q{a}: H - wait - H, no CZ", xlabel="wait [us]", ylabel="read as 1 (ideal: 0)", xscale="log")
        ax.set_xticks([0.14, 1, 3], ["0.14", "1", "3"])
        ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
        ax.grid(alpha=0.3)
    ejes[0].legend()
    fig.tight_layout()
    fig.savefig(AQUI / "figuras" / "fig2_ramsey_no_cz.png", dpi=140)

    # ---- Fig. 3: leakage test
    fig, ax = plt.subplots(figsize=(6.5, 4))
    for caso, color in (("parity round", "tab:red"), ("no CZ (control)", "tab:gray")):
        pts = sorted((w, *S[k]) for k in S if k[0] == "B" and k[1] == caso for w in [k[2]])
        w, s, sg = map(np.array, zip(*pts))
        ax.errorbar(w, s, yerr=1.96 * sg, marker="o", color=color, capsize=3, label=f"session B, {caso}")
    for caso, color, mk in (("parity round", "tab:red", "s"), ("no CZ (control)", "tab:gray", "s")):
        s, sg = S[("A", caso, 0.0)]
        ax.errorbar([-0.25], [s], yerr=[1.96 * sg], marker=mk, mfc="none", color=color, capsize=3,
                    label=f"session A, {caso}")
    ax.axhline(0, color="k", lw=0.8)
    ax.set(xlabel="wait before the final X on q2 [us]", ylabel="S = P(1 | no final X) + P(1 | final X) - 1",
           title="q2 does not respond to an X after a parity round")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(AQUI / "figuras" / "fig3_leakage_test.png", dpi=140)

    # ---- Fig. 4: chain comparison
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 3.8))
    for c, color, nombre in (("orig", "tab:red", "data q1, q2, q3"), ("ctrl", "tab:blue", "data q1, q8, q3")):
        p = np.array([cad[(c, r, 1)][0] for r in (1, 4, 8)])
        ax1.errorbar([1, 4, 8], p[:, 0], yerr=[p[:, 0] - p[:, 1], p[:, 2] - p[:, 0]], marker="o", color=color,
                     capsize=3, label=nombre)
        ax2.plot([1, 4, 8], [cad[(c, r, 1)][2] for r in (1, 4, 8)], "o-", color=color, label=nombre)
    ax1.set(title="Logical |1>: majority-vote error", xlabel="rounds", ylabel="logical error")
    ax2.set(title="Logical |1>: mean detection fraction", xlabel="rounds", ylabel="detection events per check")
    for ax in (ax1, ax2):
        ax.set_xticks([1, 4, 8])
        ax.grid(alpha=0.3)
        ax.legend()
    fig.tight_layout()
    fig.savefig(AQUI / "figuras" / "fig4_chain_comparison.png", dpi=140)
    print("ok: tables in datos/, figures in figuras/")


if __name__ == "__main__":
    main()
