"""T08: el cálculo en paralelo tiene que dar lo mismo que el secuencial (dentro del azar)."""
from qlab.chip import Chip
from qlab.nivel3_qec import construir_circuito, medir_error_logico
from qlab.paralelo import medir_en_paralelo


def test_paralelo_coincide_con_secuencial():
    chip = Chip.uniforme(0.005)
    par = medir_en_paralelo([("d3", construir_circuito(chip, 3), 3)], max_errores=2000, nucleos=2)["d3"]
    sec = medir_error_logico(chip, 3, min_errores=2000, semilla=1)
    lo1, hi1 = par.intervalo_ronda()
    lo2, hi2 = sec.intervalo_ronda()
    assert lo1 < hi2 and lo2 < hi1      # los intervalos de 95 % se superponen
