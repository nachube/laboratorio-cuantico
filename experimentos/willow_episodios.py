"""T09 paso 4: los "episodios" de Willow — dónde y cuándo ocurren, y cuánto pesan en ε y Λ.

Episodio = par (shot, estabilizador) cuyo conteo de detecciones en el shot supera
mediana + 6σ (σ robusta por MAD). Un modelo de ruido Pauli casi nunca produce eso.

Mide, para cada instancia con rondas >= MIN_RONDAS (con menos rondas no hay potencia para
detectar episodios):
  - fracción de shots con algún episodio y su tasa de falla lógica vs. los shots limpios
    (falla lógica según el decodificador Libra de Google, incluido en el dataset);
  - TIEMPO: reparto de los shots con episodio entre las 10 tandas de 5.000 shots
    (cada dataset = 10 estados iniciales × 5.000 shots, según el suplemento de Google);
  - ESPACIO: cuántos estabilizadores caen a la vez (tamaño del racimo) y si siempre son los mismos;
  - COMIENZO: tasa de detección del estabilizador en el primer y el último tercio del shot
    (igual = ya venía mal antes del shot; creciente = empezó durante el shot).
Después reajusta ε por ciclo con todos los shots y sólo con los limpios, y recalcula Λ.
Errores: bootstrap paramétrico binomial (conservador para la diferencia).

Uso:  .\\lab.ps1 -u -m experimentos.willow_episodios
Salida: resultados/willow_episodios.csv y resumen por pantalla
"""
import csv
from collections import Counter, defaultdict

import numpy as np
import stim

from experimentos.willow_correlaciones import indices_por_estabilizador
from qlab.willow import cargar, error_por_ciclo, listar

VIA = "libra_decoder_with_rl_optimized_prior"
MIN_RONDAS = 90
UMBRAL_SIGMA = 6
TANDA = 5000
N_BOOT = 300


def procesar(inst) -> dict:
    circ, det, obs = cargar(inst)
    xs, idx = indices_por_estabilizador(circ)
    d = det[:, idx]                                    # [shots, estab, ronda]
    conteo = d.sum(axis=2)
    med = np.median(conteo, axis=0)
    sigma = np.maximum(1.4826 * np.median(np.abs(conteo - med), axis=0), 1.0)
    epi = conteo > med + UMBRAL_SIGMA * sigma          # [shots, estab]
    marcado = epi.any(axis=1)

    pred = stim.read_shot_data_file(
        path=str(inst.carpeta / "decoding_results" / VIA / "obs_flips_predicted.b8"),
        format="b8", num_observables=1)[:, 0]
    falla = pred != obs

    T = d.shape[2]
    en_epi = d.transpose(1, 0, 2)[epi.T]               # [n_episodios, ronda]
    return {
        "parche": inst.parche, "base": inst.base, "d": inst.distancia, "rondas": inst.rondas,
        "shots": inst.shots, "fallas": int(falla.sum()),
        "shots_marcados": int(marcado.sum()), "fallas_marcados": int(falla[marcado].sum()),
        "episodios": int(epi.sum()),
        "tasa_normal": float(conteo[~epi].sum() / ((~epi).sum() * T)),
        "tasa_epi_inicio": float(en_epi[:, :T // 3].mean()) if len(en_epi) else np.nan,
        "tasa_epi_final": float(en_epi[:, -(T // 3):].mean()) if len(en_epi) else np.nan,
        "por_tanda": [int(x) for x in marcado[:len(marcado) // TANDA * TANDA]
                      .reshape(-1, TANDA).sum(axis=1)],
        "racimos": Counter(int(x) for x in epi.sum(axis=1)[marcado]),
        "por_estab": {xs[i]: int(n) for i, n in enumerate(epi.sum(axis=0)) if n},
    }


def ajustar(filas, rng=None):
    """ε por (parche, base) con todos los shots y con los limpios → promedio por distancia."""
    grupos = defaultdict(list)
    for f in filas:
        grupos[(f["parche"], f["base"], f["d"])].append(f)
    eps = {"todos": defaultdict(list), "limpios": defaultdict(list)}
    for (_, _, d), fs in grupos.items():
        r = [f["rondas"] for f in fs]
        n_t = np.array([f["shots"] for f in fs]); e_t = np.array([f["fallas"] for f in fs])
        n_l = n_t - np.array([f["shots_marcados"] for f in fs])
        e_l = e_t - np.array([f["fallas_marcados"] for f in fs])
        if rng is not None:                              # remuestreo binomial
            e_t, e_l = rng.binomial(n_t, e_t / n_t), rng.binomial(n_l, e_l / n_l)
        eps["todos"][d].append(error_por_ciclo(r, e_t, n_t))
        eps["limpios"][d].append(error_por_ciclo(r, e_l, n_l))
    return {k: {d: float(np.mean(v)) for d, v in sorted(e.items())} for k, e in eps.items()}


def main():
    insts = [i for i in listar() if i.rondas >= MIN_RONDAS
             and (i.carpeta / "decoding_results" / VIA).exists()]
    filas = []
    for n, inst in enumerate(insts, 1):
        filas.append(procesar(inst))
        if n % 20 == 0:
            print(f"  {n}/{len(insts)} instancias")

    simples = ["parche", "base", "d", "rondas", "shots", "fallas", "shots_marcados",
               "fallas_marcados", "episodios", "tasa_normal", "tasa_epi_inicio", "tasa_epi_final"]
    with open("resultados/willow_episodios.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(simples + ["por_tanda"])
        w.writerows([[fi[k] for k in simples] + [" ".join(map(str, fi["por_tanda"]))] for fi in filas])

    for d in sorted({f["d"] for f in filas}):
        print(f"\n===== d = {d} =====")
        for base in ("X", "Z"):
            fs = [f for f in filas if f["d"] == d and f["base"] == base]
            n = sum(f["shots"] for f in fs); m = sum(f["shots_marcados"] for f in fs)
            fa = sum(f["fallas"] for f in fs); fm = sum(f["fallas_marcados"] for f in fs)
            epi = sum(f["episodios"] for f in fs)
            ini = np.nanmean([f["tasa_epi_inicio"] for f in fs]); fin = np.nanmean([f["tasa_epi_final"] for f in fs])
            print(f" base {base}: shots con episodio {m / n:.3%} | falla lógica: limpios "
                  f"{(fa - fm) / (n - m):.2%}, con episodio {fm / max(m, 1):.2%} | "
                  f"tasa detección normal {np.mean([f['tasa_normal'] for f in fs]):.1%}, "
                  f"en episodio inicio {ini:.1%} → final {fin:.1%}")
            rac = sum((f["racimos"] for f in fs), Counter())
            tot = sum(rac.values())
            print("   tamaño de racimo (estabilizadores a la vez): " + ", ".join(
                f"{k}: {v / tot:.0%}" for k, v in sorted(rac.items())[:6]) if tot else "   sin episodios")
            # ¿siempre los mismos estabilizadores? y ¿agrupados en el tiempo?
            for pa in sorted({f["parche"] for f in fs}):
                est = sum((Counter(f["por_estab"]) for f in fs if f["parche"] == pa), Counter())
                if not est:
                    continue
                top = est.most_common(3); total = sum(est.values())
                print(f"   {pa}: {total} episodios; top-3 estabilizadores = "
                      f"{sum(v for _, v in top) / total:.0%} {[k for k, _ in top]}")
            largo = [f for f in fs if f["rondas"] == 250]
            for f in largo:
                print(f"   {f['parche']} r=250, marcados por tanda de 5000: {f['por_tanda']}")

    base = ajustar(filas)
    rng = np.random.default_rng(2026)
    boots = [ajustar(filas, rng) for _ in range(N_BOOT)]
    print(f"\n===== ε por ciclo (rondas >= {MIN_RONDAS}, decodificador Libra) =====")
    for k in ("todos", "limpios"):
        txt = []
        for d, e in base[k].items():
            se = np.std([b[k][d] for b in boots])
            txt.append(f"d{d}: {e:.4%} ± {se:.4%}")
        lam = []
        for d in base[k]:
            if d + 2 in base[k]:
                v = base[k][d] / base[k][d + 2]
                se = np.std([b[k][d] / b[k][d + 2] for b in boots])
                lam.append(f"Λ{d}/{d + 2} = {v:.3f} ± {se:.3f}")
        print(f" {k:8s} " + "  ".join(txt) + "  |  " + "  ".join(lam))
    for d in base["todos"]:
        dif = 1 - base["limpios"][d] / base["todos"][d]
        se = np.std([1 - b["limpios"][d] / b["todos"][d] for b in boots])
        print(f" d{d}: los episodios aportan {dif:.1%} ± {se:.1%} del error lógico por ciclo")


if __name__ == "__main__":
    main()
