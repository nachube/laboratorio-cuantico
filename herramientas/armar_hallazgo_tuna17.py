"""Arma la carpeta del hallazgo de Tuna-17 (T11): copia los datos crudos de cada trabajo y los
circuitos enviados al chip, con nombres legibles. Se corre una sola vez; lo que queda en la
carpeta del hallazgo es autosuficiente (su analisis.py no depende del resto del proyecto).

Uso:  .\\lab.ps1 -m herramientas.armar_hallazgo_tuna17
"""
import json
import shutil
from pathlib import Path

DEST = Path("hallazgos/2026-11-30-tuna17-codigo-repeticion")

# Circuitos con reset (primera tanda, descartada): reconstruidos tal como se enviaron
RESET = """version 3.0
qubit[17] q
bit[5] b
{prep}H q[4]
CZ q[1], q[4]
CZ q[2], q[4]
H q[4]
H q[5]
CZ q[2], q[5]
CZ q[3], q[5]
H q[5]
b[0] = measure q[4]
b[1] = measure q[5]
reset q[4]
reset q[5]
b[2] = measure q[1]
b[3] = measure q[2]
b[4] = measure q[3]
"""


def main():
    crudo, circ = DEST / "datos" / "crudo", DEST / "circuitos"
    crudo.mkdir(parents=True, exist_ok=True)
    circ.mkdir(parents=True, exist_ok=True)
    (DEST / "figuras").mkdir(exist_ok=True)

    plan = {}                                                   # nombre → (json del trabajo, .cq)
    for k, v in json.loads(Path("resultados/t13_trabajos.json").read_text()).items():
        plan[f"rep_{k}_w0"] = (v, f"circuitos/t13/{k}.cq")
    for k, v in json.loads(Path("resultados/t13_espera.json").read_text()).items():
        plan[k] = (v, f"circuitos/t13/{k}.cq")
    for k, v in json.loads(Path("resultados/t13_calibracion.json").read_text()).items():
        plan[f"cal{k}_w0"] = (v, f"circuitos/t13/calibracion_{k}.cq")
    for k, v in json.loads(Path("resultados/t13_trabajos_con_reset_DESCARTADO.json").read_text()).items():
        plan[f"reset_{k}"] = (v, None)
    plan["orden_bits"] = ("resultados/qi_1774647_tuna-17.json", "circuitos/prueba_orden_bits.cq")

    indice = []
    for nombre, (arch, cq) in sorted(plan.items()):
        d = json.loads(Path(arch).read_text(encoding="utf-8"))
        salida = {"name": nombre, "job_id": d["job"], "backend": "Tuna-17 (Quantum Inspire)",
                  "date": "2026-11-30", "shots": d["shots"], "counts": d["resultados"]}
        if "crudo" in d:
            salida["raw_shots_last_char_is_b0"] = d["crudo"]
        (crudo / f"{nombre}.json").write_text(json.dumps(salida), encoding="utf-8")
        if cq:
            shutil.copyfile(cq, circ / f"{nombre}.cq")
        else:
            logico = nombre.endswith("l1")
            (circ / f"{nombre}.cq").write_text(
                RESET.format(prep="X q[1]\nX q[2]\nX q[3]\n" if logico else ""), encoding="utf-8")
        indice.append(f"{nombre},{d['job']},{d['shots']}")
    (DEST / "datos" / "trabajos.csv").write_text("name,job_id,shots\n" + "\n".join(indice) + "\n")
    print(f"{len(plan)} trabajos copiados a {DEST}")


if __name__ == "__main__":
    main()
