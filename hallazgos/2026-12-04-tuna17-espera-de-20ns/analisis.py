"""Analysis for the note "A 20 ns wait on q2 is enough: the Tuna-17 parity-check anomaly three days later".

Reads datos/crudo/*.json (one file per hardware job) and regenerates datos/*.csv and figuras/*.png.
Needs numpy, matplotlib, `stim`, `pymatching` and this repository's `qlab/repeticion.py`; run it from
the repository root as shown in reproducir.txt.

Bit convention: each shot is a string whose LAST character is classical bit b[0].
  Five-qubit jobs (a_*, b_*):  b[0], b[1] = q4, q5;  b[2], b[3], b[4] = q1, q2, q3.
  Distance-5 jobs (c_*, d_*, e_*): bit 4t+k = ancilla k (q4, q5, q6, q12) in round t;
                                   last 5 bits = data q1, q2, q3, q9, q15.
File prefixes = blocks of the session: a persistence, b what sits between the two CZ of q2,
c distance 5 with a barrier after the q4 check, d distance 5 with waits / barriers, e one-round tests.
"""
import csv
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent.parent))  # repository root, for qlab
GRILLA = [(s, pm, pi, pt) for s in (0.25, 1.0, 4.0) for pm in (0.02, 0.08, 0.2)
          for pi in (0.005, 0.03, 0.1) for pt in (0.0, 0.03, 0.1)]  # scale, pm, pidle, pT1 (same grid as the previous note)


def crudo(nombre: str) -> list[str]:
    return json.loads((AQUI / "datos" / "crudo" / f"{nombre}.json").read_text())["raw_shots_last_char_is_b0"]


def bits(nombre: str, n: int) -> np.ndarray:
    return np.array([[c == "1" for c in s.zfill(n)[::-1]] for s in crudo(nombre)], dtype=bool)


def ic(p: float, n: int) -> float:
    return round(1.96 * float(np.sqrt(p * (1 - p) / n)), 4)


def guardar(nombre: str, filas: list[dict]):
    claves = list(dict.fromkeys(k for f in filas for k in f))
    with open(AQUI / "datos" / nombre, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=claves)
        w.writeheader()
        w.writerows(filas)


def persistencia():
    """S = P(q2=1 | no final X) + P(q2=1 | final X) - 1, minus the control without CZ; ancilla failures."""
    def s(caso):
        a, b = bits(f"a_{caso}_sinx", 5), bits(f"a_{caso}_x", 5)
        pa, pb = a[:, 3].mean(), b[:, 3].mean()
        return float(pa + pb - 1), float(np.sqrt(pa * (1 - pa) / len(a) + pb * (1 - pb) / len(b))), a
    s0, g0, _ = s("ancla_ctrl")
    filas = []
    for caso, texto in (("ancla_cz", "full round, q2 = 1"), ("propias", "CZ(q2,q4) then CZ(q2,q5)"),
                        ("propiasb", "CZ(q2,q4), barrier, CZ(q2,q5)")):
        v, g, a = s(caso)
        filas.append({"circuit": texto, "S_minus_control": round(v - s0, 4), "ci95": round(1.96 * float(np.hypot(g, g0)), 4),
                      "q4_fails": round(float((~a[:, 0]).mean()), 4), "q5_fails": round(float((~a[:, 1]).mean()), 4)})
        print("persistence:", filas[-1])
    guardar("table1_persistence.csv", filas)


def entre_cz():
    """q2 in |1>: H4 CZ(2,4) H4 [something] H5 CZ(2,5) H5. Failure = ancilla does not read 1."""
    casos = (("a_propias_sinx", "nothing"), ("b_medio_w1", "wait(1) q[2]  (20 ns)"), ("b_medio_w3", "wait(3) q[2]  (60 ns)"),
             ("b_medio_w10", "wait(10) q[2]  (200 ns)"), ("b_medio_b24", "barrier q[2, 4]"), ("b_medio_b25", "barrier q[2, 5]"),
             ("a_propiasb_sinx", "barrier q[1, 2, 3, 4, 5]"))
    filas = []
    for nombre, texto in casos:
        m = bits(nombre, 5)
        f4, f5 = float((~m[:, 0]).mean()), float((~m[:, 1]).mean())
        filas.append({"between_the_two_cz": texto, "q4_fails": round(f4, 4), "q4_ci95": ic(f4, len(m)),
                      "q5_fails": round(f5, 4), "q5_ci95": ic(f5, len(m)), "q2_reads_1": round(float(m[:, 3].mean()), 4)})
        print("between CZ:", filas[-1])
    guardar("table2_between_cz.csv", filas)
    fig, ax = plt.subplots(figsize=(8, 4))
    x = np.arange(len(filas))
    for d, q, color in ((-0.2, "q4", "tab:blue"), (0.2, "q5", "tab:orange")):
        ax.bar(x + d, [f[f"{q}_fails"] for f in filas], 0.4, yerr=[f[f"{q}_ci95"] for f in filas], color=color, capsize=2, label=q)
    ax.set_xticks(x, [f["between_the_two_cz"].replace("  ", "\n") for f in filas], rotation=25, ha="right", fontsize=8)
    ax.set(ylabel="ancilla does not read 1 (ideal: 1)", title="Tuna-17, q2 in |1>: what sits between CZ(q2,q4) and CZ(q2,q5)")
    ax.grid(alpha=0.3, axis="y")
    ax.legend()
    fig.tight_layout()
    fig.savefig(AQUI / "figuras" / "fig1_between_cz.png", dpi=140)


def distancia5():
    import pymatching
    from qlab.repeticion import Ruido, circuito_stim, crudo_a_mediciones, detecciones

    def error(det, obs, r, l, g):
        ruido = Ruido(p1=0.001 * g[0], p2=0.01 * g[0], pm=g[1], pr=0.0, pidle=g[2], pT1=g[3])
        dem = circuito_stim(5, r, l, ruido).detector_error_model(decompose_errors=True)
        return float((pymatching.Matching.from_detector_error_model(dem).decode_batch(det)[:, 0] != obs).mean())

    # (block, file, variant label)
    variantes = (("c", "plano", "nothing (block c)"), ("c", "barrera", "barrier after the q4 check (block c)"),
                 ("d", "plano", "nothing (block d)"), ("d", "w2", "wait(1) q[2] after the q4 check (block d)"),
                 ("d", "wtodos", "wait(1) on q2, q3, q9 (block d)"), ("d", "btodos", "barrier after every check (block d)"))
    filas = []
    for r, l in ((1, 1), (4, 1), (8, 1), (4, 0)):
        for bloque, v, texto in variantes:
            nombre = f"{bloque}_rep5_{v}_r{r}_l{l}"
            if not (AQUI / "datos" / "crudo" / f"{nombre}.json").exists():
                continue
            m = crudo_a_mediciones(crudo(nombre), 5, r)
            anc, dat = m[:, :4 * r].reshape(-1, r, 4), m[:, 4 * r:]
            ext = np.concatenate([np.zeros((len(m), 2, 4), bool), anc], axis=1)
            det_anc = (ext[:, 2:] ^ ext[:, :-2]).mean(axis=(0, 1))      # detection events without reset: m_t xor m_(t-2)
            det, obs = detecciones(5, r, l, m)                          # obs: final readout of q1 differs from the prepared value
            ent, pru = slice(0, None, 2), slice(1, None, 2)             # weights chosen on even shots, evaluated on odd shots
            g = min(GRILLA, key=lambda g: error(det[ent], obs[ent], r, l, g))
            e, n = error(det[pru], obs[pru], r, l, g), int(obs[pru].size)
            may = float(((dat[pru].sum(axis=1) >= 3) != bool(l)).mean())
            fila = {"variant": texto, "rounds": r, "logical_state": l, "n_test": n, "majority_vote_error": round(may, 4),
                    "mwpm_error": round(e, 4), "mwpm_ci95_halfwidth": ic(e, n)}
            fila |= {f"{q}_reads_1_round1": round(float(x), 4) for q, x in zip(("q4", "q5", "q6", "q12"), anc[:, 0].mean(axis=0))}
            fila |= {f"{q}_detection_fraction": round(float(x), 4) for q, x in zip(("q4", "q5", "q6", "q12"), det_anc)}
            fila |= {"data_read_1_q1_q2_q3_q9_q15": " ".join(f"{x:.3f}" for x in dat.mean(axis=0)),
                     "weights_scale_pm_pidle_pT1": str(g)}
            filas.append(fila)
            print("distance 5:", {k: fila[k] for k in ("variant", "rounds", "logical_state", "mwpm_error", "mwpm_ci95_halfwidth",
                                                       "q4_reads_1_round1", "q5_reads_1_round1", "q6_reads_1_round1")})
    guardar("table3_distance5.csv", filas)
    fig, ax = plt.subplots(figsize=(7.5, 4.3))
    for (bloque, v, texto), color in zip(variantes, ("tab:red", "tab:green", "darkred", "tab:blue", "tab:purple", "gray")):
        fs = [f for f in filas if f["variant"] == texto and f["logical_state"] == 1]
        ax.errorbar([f["rounds"] for f in fs], [f["mwpm_error"] for f in fs], yerr=[f["mwpm_ci95_halfwidth"] for f in fs],
                    marker="o", color=color, capsize=3, label=texto, ls="-" if bloque == "d" else "--")
    ax.set(xlabel="rounds", ylabel="logical error (matching decoder), logical |1>",
           title="Distance-5 repetition code on Tuna-17 (test half, n = 2048)")
    ax.set_xticks([1, 4, 8])
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(AQUI / "figuras" / "fig2_distance5.png", dpi=140)


def una_ronda():
    """One-round distance-5 jobs: fraction of shots in which each ancilla reads 1 (ideal: 0)."""
    casos = (("e_rep5_plano_l1", 1, "nothing"), ("e_rep5_plano_bmed_l1", 1, "barrier before all measurements"),
             ("e_rep5_w2_l1", 1, "wait(1) q[2]"), ("e_rep5_w2_bmed_l1", 1, "wait(1) q[2] + barrier before all measurements"),
             ("e_rep5_plano2_l1", 1, "nothing (repeat)"), ("e_rep5_plano_sep_l1", 1, "ancillas measured first, then barrier, then data"),
             ("e_rep5_plano_l0", 0, "nothing"), ("e_rep5_plano_bmed_l0", 0, "barrier before all measurements"),
             ("e_rep5_plano2_l0", 0, "nothing (repeat)"), ("e_rep5_plano_sep_l0", 0, "ancillas measured first, then barrier, then data"))
    filas = []
    for nombre, l, texto in casos:
        m = bits(nombre, 9)
        fila = {"logical_state": l, "variant": texto}
        fila |= {f"{q}_reads_1": round(float(x), 4) for q, x in zip(("q4", "q5", "q6", "q12"), m[:, :4].mean(axis=0))}
        fila["ci95_max"] = max(ic(float(x), len(m)) for x in m[:, :4].mean(axis=0))
        filas.append(fila)
        print("one round:", fila)
    guardar("table4_one_round.csv", filas)


if __name__ == "__main__":
    persistencia()
    entre_cz()
    distancia5()
    una_ronda()
    guardar("trabajos.csv", [{"file": f.stem, "job_id": (j := json.loads(f.read_text()))["job"], "shots": j["shots"]}
                             for f in sorted((AQUI / "datos" / "crudo").glob("*.json"))])
    print("ok")
