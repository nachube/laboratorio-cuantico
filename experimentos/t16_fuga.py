"""T16: ¿q2 se fuga a |2⟩ durante sus CZ? (circuitos fuga_* de experimentos/t16_correr.py)

q2 se prepara en |1⟩; al final se le aplica (o no) un segundo X y se mide:
  sin X final:  se espera leer 1      con X final: se espera leer 0
Un q2 fugado a |2⟩ no responde al X: sigue leyéndose igual en los dos casos. Entonces
  S = P(leer 1 | sin X) + P(leer 1 | con X) − 1
vale ≈ 0 sin fuga y crece con la fuga (si |2⟩ se lee como 1; decrece si se lee como 0).
Se compara S con CZ contra S sin CZ (control).

Correr: .\\lab.ps1 -m experimentos.t16_fuga
"""
from experimentos.t16_analizar import cargar


def p_q2(nombre):
    m = cargar(nombre)
    return m[:, 3].mean(), m


def main():
    a_cz = [p_q2(n)[0] for n in ("tabla_010", "tabla_010_bis")]
    b_cz, m = p_q2("fuga_cz")
    a_ct, _ = p_q2("ramsey_010_w7")      # sin CZ, sin X final (ancillas hacen H–espera–H)
    b_ct, _ = p_q2("fuga_control")
    print(f"con CZ : P(q2=1) sin X final = {a_cz[0]:.3f} / {a_cz[1]:.3f} (repetición) ; con X final = {b_cz:.3f}"
          f"  →  S = {sum(a_cz) / 2 + b_cz - 1:+.3f}")
    print(f"control: P(q2=1) sin X final = {a_ct:.3f} ; con X final = {b_ct:.3f}  →  S = {a_ct + b_ct - 1:+.3f}")
    # ¿Los shots donde q2 "no bajó" con el X concentran las fallas de las ancillas? (ideal: q4=q5=1)
    f4, f5, q2 = ~m[:, 0], ~m[:, 1], m[:, 3]
    for nombre, sel in (("q2 leído 0 tras el X (normal)   ", ~q2), ("q2 leído 1 tras el X (sospechoso)", q2)):
        print(f"  {nombre}: n = {sel.sum():4d}  falla q4 {f4[sel].mean():.3f}  falla q5 {f5[sel].mean():.3f}  "
              f"ambas {(f4 & f5)[sel].mean():.3f}")


if __name__ == "__main__":
    main()
