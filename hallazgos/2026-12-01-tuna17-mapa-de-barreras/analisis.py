"""Analysis for the note "Where a barrier between parity checks matters on Tuna-17".

Reads datos/crudo/*.json (one file per hardware job) and regenerates datos/*.csv and figuras/*.png.
Part A (map) needs numpy and matplotlib. Part B (decoding) also needs `stim`, `pymatching` and this
repository's `qlab/repeticion.py`; run it from the repository root as shown in reproducir.txt.

Bit convention: each shot is a string whose LAST character is classical bit b[0].
  Map jobs d<D>_a<A1>_a<A2>_<variant>: b[0] = A1, b[1] = A2, b[2] = D.
  Repetition code rep_<variant>_r<R>_l<L>: bit 2t+k = ancilla k (q4, q5) in round t; last 3 = q1, q2, q3.
Variants: "plano" = no barrier, "barrera" = barrier between the two parity checks.
"""
import csv
import json
import sys
from itertools import combinations, product
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent.parent))  # repository root, for qlab
ACOPLES = [(0, 1), (0, 2), (1, 4), (2, 4), (4, 7), (4, 8), (2, 5), (3, 5), (5, 8), (5, 9), (3, 6), (6, 9),
           (7, 10), (10, 13), (7, 11), (8, 11), (11, 13), (11, 14), (8, 12), (9, 12), (12, 14), (12, 15),
           (14, 16), (15, 16)]  # Tuna-17 couplings from `qi backends get 7`


def crudo(nombre: str) -> list[str]:
    return json.loads((AQUI / "datos" / "crudo" / f"{nombre}.json").read_text())["raw_shots_last_char_is_b0"]


def bits(nombre: str, n: int) -> np.ndarray:
    return np.array([[c == "1" for c in s.zfill(n)[::-1]] for s in crudo(nombre)], dtype=bool)


def guardar(nombre: str, filas: list[dict]):
    with open(AQUI / "datos" / nombre, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=filas[0].keys())
        w.writeheader()
        w.writerows(filas)


def mapa():
    vec = {q: sorted({b for a, b in ACOPLES if a == q} | {a for a, b in ACOPLES if b == q}) for q in range(17)}
    filas = []
    for d in range(17):
        for a1, a2 in combinations(vec[d], 2):
            p, b = bits(f"d{d}_a{a1}_a{a2}_plano", 3), bits(f"d{d}_a{a1}_a{a2}_barrera", 3)
            fila = {"data": d, "ancilla1": a1, "ancilla2": a2}
            for k, n in ((0, "ancilla1"), (1, "ancilla2")):
                fp, fb = (~p[:, k]).mean(), (~b[:, k]).mean()
                se = np.sqrt(fp * (1 - fp) / len(p) + fb * (1 - fb) / len(b))
                fila.update({f"{n}_fails_no_barrier": round(float(fp), 4), f"{n}_fails_barrier": round(float(fb), 4),
                             f"{n}_barrier_minus_no_barrier": round(float(fb - fp), 4), f"{n}_se": round(float(se), 4)})
            fila.update({"data_reads_1_no_barrier": round(float(p[:, 2].mean()), 4),
                         "data_reads_1_barrier": round(float(b[:, 2].mean()), 4)})
            filas.append(fila)
    guardar("table1_map.csv", filas)
    difs = [(f[f"{n}_barrier_minus_no_barrier"], f[f"{n}_se"], f, n) for f in filas for n in ("ancilla1", "ancilla2")]
    mejor = [(d, s, f, n) for d, s, f, n in difs if d <= -0.05 and -d > 3 * s]
    peor = [(d, s, f, n) for d, s, f, n in difs if d >= 0.03 and d > 3 * s]
    print(f"map: {len(filas)} triples, {len(difs)} ancilla checks")
    print("  barrier helps by >= 5 points (>3 se):", [(f['data'], f['ancilla1'], f['ancilla2'], n, d) for d, s, f, n in mejor])
    print("  barrier hurts by >= 3 points (>3 se):", [(f['data'], f['ancilla1'], f['ancilla2'], n, d) for d, s, f, n in peor])

    fig, ax = plt.subplots(figsize=(15, 4.6))
    x = np.arange(len(filas))
    for desp, n, marca in ((-0.17, "ancilla1", "o"), (0.17, "ancilla2", "s")):
        ax.vlines(x + desp, [f[f"{n}_fails_barrier"] for f in filas], [f[f"{n}_fails_no_barrier"] for f in filas], color="gray", lw=1)
        ax.plot(x + desp, [f[f"{n}_fails_no_barrier"] for f in filas], marca, color="tab:red", ms=4, label=f"{n}, no barrier")
        ax.plot(x + desp, [f[f"{n}_fails_barrier"] for f in filas], marca, color="tab:green", ms=4, label=f"{n}, barrier")
    ax.set_xticks(x, [f"{f['data']}|{f['ancilla1']},{f['ancilla2']}" for f in filas], rotation=90, fontsize=7)
    ax.set(xlabel="data qubit | ancilla 1, ancilla 2", ylabel="ancilla does not read 1 (ideal: 1)",
           title="Tuna-17: two consecutive parity checks on one data qubit in |1>, with and without a barrier between them")
    ax.grid(alpha=0.3, axis="y")
    ax.legend(fontsize=7, ncol=4)
    fig.tight_layout()
    fig.savefig(AQUI / "figuras" / "fig1_map.png", dpi=140)


def decodificacion():
    import pymatching
    from qlab.repeticion import Ruido, circuito_stim, crudo_a_mediciones, detecciones

    grilla = list(product((0.25, 1.0, 4.0), (0.02, 0.08, 0.2), (0.005, 0.03, 0.1), (0.0, 0.03, 0.1)))  # scale, pm, pidle, pT1

    def error(det, obs, r, l, g):
        ruido = Ruido(p1=0.001 * g[0], p2=0.01 * g[0], pm=g[1], pr=0.0, pidle=g[2], pT1=g[3])
        dem = circuito_stim(3, r, l, ruido).detector_error_model(decompose_errors=True)
        return float((pymatching.Matching.from_detector_error_model(dem).decode_batch(det)[:, 0] != obs).mean())

    filas = []
    for (r, l), tipo in product(((1, 1), (4, 1), (8, 1), (4, 0)), ("plano", "barrera")):
        m = crudo_a_mediciones(crudo(f"rep_{tipo}_r{r}_l{l}"), 3, r)
        det, obs = detecciones(3, r, l, m)                 # obs: final readout of q1 differs from the prepared value
        ent, pru = slice(0, None, 2), slice(1, None, 2)    # weights chosen on even shots, evaluated on odd shots
        g = min(grilla, key=lambda g: error(det[ent], obs[ent], r, l, g))
        e, n = error(det[pru], obs[pru], r, l, g), int(obs[pru].size)
        may = float(((m[pru, 2 * r:].sum(axis=1) >= 2) != bool(l)).mean())
        filas.append({"variant": "no barrier" if tipo == "plano" else "barrier", "rounds": r, "logical_state": l, "n_test": n,
                      "majority_vote_error": round(may, 4), "q1_alone_error": round(float(obs[pru].mean()), 4),
                      "mwpm_error": round(e, 4), "mwpm_ci95_halfwidth": round(1.96 * float(np.sqrt(e * (1 - e) / n)), 4),
                      "weights_scale_pm_pidle_pT1": str(g)})
        print("decoding:", filas[-1])
    guardar("table2_decoding.csv", filas)

    fig, ax = plt.subplots(figsize=(6.5, 4))
    for v, color in (("no barrier", "tab:red"), ("barrier", "tab:green")):
        fs = [f for f in filas if f["variant"] == v and f["logical_state"] == 1]
        ax.errorbar([f["rounds"] for f in fs], [f["mwpm_error"] for f in fs], yerr=[f["mwpm_ci95_halfwidth"] for f in fs],
                    marker="o", color=color, capsize=3, label=f"{v}, matching decoder")
        ax.plot([f["rounds"] for f in fs], [f["majority_vote_error"] for f in fs], "x:", color=color, label=f"{v}, majority vote")
    ax.set(xlabel="rounds", ylabel="logical error, logical |1>", title="Distance-3 repetition code on q1 q2 q3 (test half, n = 2048)")
    ax.set_xticks([1, 4, 8])
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(AQUI / "figuras" / "fig2_decoding.png", dpi=140)


if __name__ == "__main__":
    mapa()
    decodificacion()
    guardar("trabajos.csv", [{"file": f.stem, "job_id": (j := json.loads(f.read_text()))["job"], "shots": j["shots"]}
                             for f in sorted((AQUI / "datos" / "crudo").glob("*.json"))])
    print("ok")
