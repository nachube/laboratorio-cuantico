"""Self-contained analysis for the second follow-up on Tuna-17's state-dependent parity-check error.

Reads the raw per-shot data in datos/crudo/*.json (one file per hardware job) and regenerates the
tables (datos/*.csv) and figures (figuras/*.png) quoted in README.md.
Needs only numpy and matplotlib:  python analisis.py

Bit convention: each shot is a string whose LAST character is classical bit b[0].
  5-bit circuits: b[0], b[1] = q4, q5;  b[2..4] = q1, q2, q3.
  Repetition code (d=3, R rounds): bit 2t+k = ancilla k (q4, q5) in round t; last 3 bits = q1, q2, q3.

Quantity S for a tested qubit:  S = P(read 1 | no final X) + P(read 1 | final X) - 1.
It is 0 for an ideal qubit and readout, and it does not change if the qubit decays before the
final X. It is NOT a fraction of shots: the two terms come from two different jobs.
"""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

AQUI = Path(__file__).resolve().parent
# case -> (label, column of tested qubit, ideal (q4, q5) outcome or None, control used, session block)
CASOS = {
    "ancla_ctrl":  ("q2=1, no CZ (control, block 1)", 3, None, "ancla_ctrl", 1),
    "ancla_cz":    ("q2=1, full parity round", 3, (1, 1), "ancla_ctrl", 1),
    "s0":          ("q2=0, q1=q3=1, full parity round", 3, (1, 1), "ancla_ctrl", 1),
    "cz4":         ("q2=1, only CZ(q2,q4)", 3, (1, 0), "ancla_ctrl", 1),
    "cz5":         ("q2=1, only CZ(q2,q5)", 3, (0, 1), "ancla_ctrl", 1),
    "q1":          ("q1=1, only CZ(q1,q4); test on q1", 2, (1, 0), "ancla_ctrl", 1),
    "ancla2_ctrl": ("q2=1, no CZ (control, block 2)", 3, None, "ancla2_ctrl", 2),
    "ancla2_cz":   ("q2=1, full parity round", 3, (1, 1), "ancla2_ctrl", 2),
    "esp4":        ("q2=1, only CZ(q1,q4) (q2 spectator)", 3, (0, 0), "ancla2_ctrl", 2),
    "esp5":        ("q2=1, only CZ(q3,q5) (q2 spectator)", 3, (0, 0), "ancla2_ctrl", 2),
    "propias":     ("q2=1, CZ(q2,q4) then CZ(q2,q5)", 3, (1, 1), "ancla2_ctrl", 2),
    "propiasb":    ("q2=1, CZ(q2,q4) | barrier | CZ(q2,q5)", 3, (1, 1), "ancla2_ctrl", 2),
    "rondab":      ("q2=1, full round with barrier between checks", 3, (1, 1), "ancla2_ctrl", 2),
}


def shots(name: str, n_bits: int = 5) -> np.ndarray:
    raw = json.loads((AQUI / "datos" / "crudo" / f"{name}.json").read_text())["raw_shots_last_char_is_b0"]
    return np.array([[c == "1" for c in s.zfill(n_bits)[::-1]] for s in raw], dtype=bool)


def wilson(k: float, n: int) -> tuple[float, float, float]:
    z, p = 1.96, k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / (1 + z * z / n)
    return p, max(c - h, 0.0), min(c + h, 1.0)


def w(v: np.ndarray) -> list[str]:
    return [f"{x:.4f}" for x in wilson(int(v.sum()), v.size)]


def guardar(nombre: str, cabecera: list, filas: list):
    with open(AQUI / "datos" / nombre, "w", newline="") as f:
        csv.writer(f).writerows([cabecera, *filas])


def main():
    # ---- Table 1: S test and ancilla failures for every circuit variant
    S, falla, t1 = {}, {}, []
    for caso, (_, col, _, _, _) in CASOS.items():
        a, b = shots(f"{caso}_sinx"), shots(f"{caso}_x")
        pa, pb = a[:, col].mean(), b[:, col].mean()
        S[caso] = (pa + pb - 1, float(np.sqrt(pa * (1 - pa) / len(a) + pb * (1 - pb) / len(b))), pa, pb, a)
    for caso, (etiqueta, col, ideal, ctrl, bloque) in CASOS.items():
        s, g, pa, pb, a = S[caso]
        s0, g0 = S[ctrl][:2]
        f4 = w(a[:, 0] != bool(ideal[0])) if ideal else ["", "", ""]
        f5 = w(a[:, 1] != bool(ideal[1])) if ideal else ["", "", ""]
        falla[caso] = (f4, f5)
        t1.append([bloque, caso, etiqueta, f"{pa:.4f}", f"{pb:.4f}", f"{s:+.4f}", f"{1.96 * g:.4f}",
                   "" if caso == ctrl else f"{s - s0:+.4f}", "" if caso == ctrl else f"{1.96 * np.hypot(g, g0):.4f}",
                   *f4, *f5])
    guardar("table1_S_test.csv",
            ["block", "case", "circuit", "p1_no_final_X", "p1_final_X", "S", "S_ci95_halfwidth",
             "S_minus_control", "difference_ci95_halfwidth", "q4_fails", "q4_ci95_low", "q4_ci95_high",
             "q5_fails", "q5_ci95_low", "q5_ci95_high"], t1)

    # ---- Table 1b: Y90 instead of X as final pulse on q2
    guardar("table1b_y90.csv", ["circuit", "q2_read_as_1", "ci95_low", "ci95_high"],
            [["full parity round", *w(shots("y90_cz")[:, 3])], ["no CZ (control)", *w(shots("y90_ctrl")[:, 3])]])

    # ---- Table 2: repetition code with and without a barrier between the two checks of a round
    t2, rep = [], {}
    for (r, l) in ((1, 1), (4, 1), (8, 1), (4, 0)):
        for tipo in ("plano", "barrera"):
            m = shots(f"rep_{tipo}_r{r}_l{l}", 2 * r + 3)
            anc, dat = m[:, :2 * r].reshape(-1, r, 2), m[:, 2 * r:]
            e = (dat.sum(axis=1) >= 2) != bool(l)
            ext = np.concatenate([np.zeros((len(m), 2, 2), bool), anc], axis=1)
            det = (ext[:, 2:] ^ ext[:, :-2]).mean()            # no-reset detection events m_t xor m_(t-2)
            rep[(tipo, r, l)] = (wilson(int(e.sum()), e.size), det, anc[:, 0].mean(axis=0))
            t2.append(["no barrier" if tipo == "plano" else "barrier", r, l, *w(e), *w(anc[:, 0, 0]), *w(anc[:, 0, 1]),
                       f"{det:.4f}", *[f"{v:.4f}" for v in dat.mean(axis=0)]])
    guardar("table2_repetition_code.csv",
            ["variant", "rounds", "logical_state", "majority_vote_error", "error_ci95_low", "error_ci95_high",
             "q4_round1_p1", "q4_ci95_low", "q4_ci95_high", "q5_round1_p1", "q5_ci95_low", "q5_ci95_high",
             "mean_detection_fraction", "q1_read_as_1", "q2_read_as_1", "q3_read_as_1"], t2)

    guardar("trabajos.csv", ["file", "job_id", "shots"],
            [[f.stem, (j := json.loads(f.read_text()))["job"], j["shots"]]
             for f in sorted((AQUI / "datos" / "crudo").glob("*.json"))])

    # ---- Fig. 1: S minus control, and ancilla failures, per circuit variant
    orden = ["s0", "q1", "cz4", "cz5", "esp4", "esp5", "ancla_cz", "ancla2_cz", "propias", "propiasb", "rondab"]
    nombres = ["q2=0,\nfull round", "q1 test,\nCZ(q1,q4)", "only\nCZ(q2,q4)", "only\nCZ(q2,q5)", "only\nCZ(q1,q4)",
               "only\nCZ(q3,q5)", "full round\n(block 1)", "full round\n(block 2)", "both CZs\nof q2", "both CZs,\nbarrier",
               "full round,\nbarrier"]
    col = ["tab:gray"] * 6 + ["tab:red"] * 3 + ["tab:green"] * 2
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 7), sharex=True)
    d = [S[c][0] - S[CASOS[c][3]][0] for c in orden]
    e = [1.96 * np.hypot(S[c][1], S[CASOS[c][3]][1]) for c in orden]
    ax1.bar(nombres, d, yerr=e, color=col, capsize=3)
    ax1.axhline(0, color="k", lw=0.8)
    ax1.set(ylabel="S minus control", title="Response of the tested qubit to a final X (0 = normal)")
    x = np.arange(len(orden))
    for k, (desp, nombre, tono) in enumerate(((-0.2, "q4", 0.9), (0.2, "q5", 0.55))):
        p = np.array([[float(v) if v else np.nan for v in falla[c][k]] for c in orden])
        ax2.bar(x + desp, p[:, 0], 0.38, yerr=[p[:, 0] - p[:, 1], p[:, 2] - p[:, 0]], capsize=2,
                color=[matplotlib.colors.to_rgba(c, tono) for c in col], edgecolor="k", linewidth=0.4,
                hatch="" if k == 0 else "//", label=nombre)
    ax2.set(ylabel="ancilla differs from ideal outcome", title="Parity-check failures (left bar q4, hatched bar q5)")
    for ax in (ax1, ax2):
        ax.grid(alpha=0.3, axis="y")
    fig.tight_layout()
    fig.savefig(AQUI / "figuras" / "fig1_S_test.png", dpi=140)

    # ---- Fig. 2: repetition code with and without barrier
    fig, ejes = plt.subplots(1, 3, figsize=(14, 3.9))
    for tipo, color, nombre in (("plano", "tab:red", "no barrier"), ("barrera", "tab:green", "barrier between checks")):
        p = np.array([rep[(tipo, r, 1)][0] for r in (1, 4, 8)])
        ejes[0].errorbar([1, 4, 8], p[:, 0], yerr=[p[:, 0] - p[:, 1], p[:, 2] - p[:, 0]], marker="o", color=color,
                         capsize=3, label=nombre)
        ejes[1].plot([1, 4, 8], [rep[(tipo, r, 1)][1] for r in (1, 4, 8)], "o-", color=color, label=nombre)
        ejes[2].plot([1, 4, 8], [rep[(tipo, r, 1)][2][0] for r in (1, 4, 8)], "o-", color=color, label=f"q4, {nombre}")
        ejes[2].plot([1, 4, 8], [rep[(tipo, r, 1)][2][1] for r in (1, 4, 8)], "s--", color=color, label=f"q5, {nombre}")
    ejes[0].set(title="Logical |1>: majority-vote error", xlabel="rounds", ylabel="logical error")
    ejes[1].set(title="Logical |1>: detection events per check", xlabel="rounds")
    ejes[2].set(title="Logical |1>: ancilla reads 1 in round 1 (ideal 0)", xlabel="rounds of the job")
    for ax in ejes:
        ax.set_xticks([1, 4, 8])
        ax.grid(alpha=0.3)
        ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(AQUI / "figuras" / "fig2_repetition_code.png", dpi=140)
    print("ok: tables in datos/, figures in figuras/")


if __name__ == "__main__":
    main()
