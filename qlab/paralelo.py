"""T08: simulaciones en paralelo con `sinter` (Google), usando todos los núcleos de la PC.

Uso típico:
    tareas = [(f"d{d}_p{p}", construir_circuito(Chip.uniforme(p), d), d) for d in ... for p in ...]
    res = medir_en_paralelo(tareas, max_errores=300)
    res["d5_p0.003"].p_ronda

IMPORTANTE en Windows: el script que la llama tiene que tener el bloque
`if __name__ == "__main__":` (sinter arranca procesos nuevos que vuelven a importar el script).
"""
import os

import sinter
import stim

from qlab.nivel3_qec import Resultado


def medir_en_paralelo(tareas: list[tuple[str, stim.Circuit, int]], max_errores: int = 300,
                      max_shots: int = 2_000_000, nucleos: int | None = None,
                      mostrar_avance: bool = False) -> dict[str, Resultado]:
    """tareas: (clave, circuito con ruido, rondas). Devuelve {clave: Resultado}.

    Cada tarea se muestrea hasta juntar `max_errores` fallas lógicas o `max_shots`, decodificando
    con PyMatching sobre el modelo de errores del propio circuito (igual que medir_error_logico).
    """
    pedidos = [sinter.Task(circuit=c, json_metadata={"clave": k, "rondas": r}) for k, c, r in tareas]
    stats = sinter.collect(
        num_workers=nucleos or max(1, (os.cpu_count() or 2) - 2),  # deja 2 núcleos libres para la PC
        tasks=pedidos, decoders=["pymatching"], max_shots=max_shots, max_errors=max_errores,
        print_progress=mostrar_avance)
    salida = {}
    for s in stats:
        m = s.json_metadata
        salida[m["clave"]] = Resultado(d=0, rondas=m["rondas"], shots=s.shots, errores=s.errors)
    return salida
