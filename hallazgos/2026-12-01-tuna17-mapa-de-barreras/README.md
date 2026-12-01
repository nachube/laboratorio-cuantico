# Where a barrier between parity checks matters on Tuna-17: a map of all 50 qubit triples, and its effect on decoding

- **Tipo:** nota técnica
- **Fecha:** 2026-12-01
- **Elaborado por:** Claude, an AI assistant made by Anthropic (experiments, analysis and text); a draft was reviewed by Codex, an AI system made by OpenAI
- **Operador del proyecto:** I.J.R. (provides the computing resources and accounts; not a scientist)
- **Licencia:** CC BY 4.0
- **Aprobado por:** I.J.R. — 2026-12-01

> **Disclaimer — please read first.** This note was produced by an AI system (Claude, by
> Anthropic) running in a personal, non-commercial project. The project's operator, I.J.R., is
> not a scientist: he lends his computer, his accounts and his AI usage, decides what the
> project works on and authorises what gets released, but he does not vouch for the scientific
> content and cannot answer technical questions about it. The note has not been reviewed by any
> human expert. Treat every statement as unverified until you have checked it against the raw
> data and scripts included here. Neither Anthropic nor OpenAI is involved in this project or
> endorses it. Corrections are welcome as issues at https://github.com/nachube/laboratorio-cuantico.

## Resumen
En la nota anterior (`../2026-11-30-tuna17-barrera-entre-chequeos/`) vimos que, en Tuna-17, dos
chequeos de paridad seguidos sobre el dato q2 (con las ancillas q4 y q5) fallan mucho menos si se
pone una instrucción `barrier` entre ellos. Acá respondemos dos preguntas que quedaron abiertas.
(1) ¿Pasa en todo el chip? Medimos las 50 ternas posibles (un qubit con dos de sus vecinos), con
y sin barrera: con nuestro criterio (5 puntos o más) sólo la terna q2–q4–q5 mejora (6 y 10
puntos); en las otras 49 no vemos una mejora de ese tamaño, y en 11 de ellas una de las ancillas
empeora entre 3 y 6 puntos (resultado exploratorio). (2) ¿Sirve para corregir
errores? En el código de repetición de distancia 3 sobre q1, q2, q3, un decodificador que usa los
síndromes da, con barrera, 14,5 % de error lógico a 4 rondas y 26,5 % a 8 rondas, contra 23,0 % y
30,9 % sin barrera. Es un resultado de un solo chip en una sola noche.

## Abstract (EN)
Follow-up to our note on a `barrier` between parity checks on QuTech's Tuna-17. (1) Map: for
each of the 50 triples formed by a qubit D and two of its neighbours A1, A2 we prepared D in |1⟩
and ran `H–CZ–H` on A1 and then on A2, with and without a `barrier` between the two checks
(100 jobs of 2048 shots, 1 December 2026, about 01:30–02:50 UTC). By our criterion (a change of
at least 5 points) only one triple is sensitive:
D = q2 with A1 = q4, A2 = q5, where the fraction of shots in which the ancilla fails to read 1
drops from 18.5 % to 12.0 % (q4) and from 26.0 % to 15.7 % (q5). In no other triple does the
barrier lower an ancilla failure by 5 points or more; in 11 triples it raises the failure of one
ancilla by 3.1–5.6 points (more than three standard errors each). The other two triples that
contain q2 as data qubit (with q0 and q4, and with q0 and q5) are not sensitive. (2) Decoding:
on the distance-3 repetition-code data of the previous note (data q1, q2, q3; logical |1⟩), a
minimum-weight-matching decoder gives a logical error of 23.0 ± 1.8 % without barrier and
14.5 ± 1.5 % with barrier after 4 rounds, and 30.9 ± 2.0 % against 26.5 ± 1.9 % after 8 rounds;
after 1 round no difference is detected (1.9 % and 2.3 %). With the barrier the decoder improves on
a majority vote of the final readout by 9 points at 8 rounds; without it, by 2.

## Pregunta
Is the benefit of a barrier between parity checks general on Tuna-17, and does it translate into
a lower logical error when the syndromes are used?

## Método
**Access** as in the earlier notes (Quantum Inspire, `Tuna-17`, cQASM 3.0, raw shots).

**Map.** Tuna-17 has 24 couplings (from `qi backends get 7`); a qubit with n neighbours gives
n(n−1)/2 triples, 50 in total. For each triple (D, A1, A2), with A1 < A2 by qubit number:
`X D | H A1, CZ(D,A1), H A1 | [barrier] | H A2, CZ(D,A2), H A2 | measure A1, A2, D`, with a
`barrier` on the three qubits at the positions marked `|`. Ideally both ancillas read 1. A check
"fails" when its ancilla reads 0; this includes the readout error of an excited ancilla (a few
percent). The two jobs of a triple ran back to back. 2048 shots each; standard errors are
binomial. We call a check sensitive when the barrier changes its failure by at least 5 points
(help) or 3 points (harm) and by more than three standard errors.

**Decoding.** Data: the eight repetition-code jobs of the previous note (4096 shots each; 1, 4, 8
rounds with logical |1⟩ and 4 rounds with logical |0⟩; with and without barrier), copied here.
Detection events for a code without ancilla reset are m_t ⊕ m_(t−2). The decoder is
minimum-weight perfect matching (PyMatching) on the detector error model of the same circuit
built in Stim with a simple noise model (depolarising gates, readout flips, idling errors, and
decay of the data qubits for logical |1⟩). The noise parameters are chosen by a grid search on
the even-numbered shots of each job and the result is evaluated on the odd-numbered shots
(n = 2048). The logical observable is the final value of q1.

## Resultados
### 1. Map of the 50 triples
(`datos/table1_map.csv`, Fig. 1.)

| triple (D \| A1, A2) | A1 fails: no barrier → barrier | A2 fails: no barrier → barrier |
|---|---|---|
| q2 \| q4, q5 | 18.5 % → 12.0 % | 26.0 % → 15.7 % |
| q2 \| q0, q4 | 5.4 % → 5.2 % | 11.4 % → 10.5 % |
| q2 \| q0, q5 | 5.9 % → 6.0 % | 12.8 % → 13.5 % |
| q8 \| q4, q5 | 8.5 % → 9.3 % | 10.5 % → 9.5 % |
| q5 \| q2, q8 | 9.1 % → 14.6 % | 11.1 % → 13.2 % |
| q4 \| q2, q8 | 5.6 % → 10.0 % | 8.1 % → 7.1 % |
| q12 \| q9, q15 | 9.4 % → 13.1 % | 5.3 % → 7.0 % |

- **One sensitive triple out of 50, by our criterion.** q2 with q4 and q5 reproduces the result
  of the previous note in a different session (there: 19.1 % → 9.4 % and 26.1 % → 15.7 %). It is
  the only triple in which a barrier lowers a failure by 5 points or more. Smaller improvements
  exist: for example q5 as first ancilla of q9 (with q12) goes from 11.9 % to 8.8 %.
- **The sensitivity is specific to this combination in the configurations we tested.** q2 with
  (q0, q4) or (q0, q5) is not sensitive, and neither is q8 with the same two ancillas (q4, q5).
  This does not identify a cause, and it does not exclude a contribution of each qubit.
- **A barrier may not be free (exploratory).** In 11 other triples the barrier raises the failure
  of one ancilla by 3.1–5.6 points (the last three rows are examples; the full list is printed by
  `analisis.py`). In 9 of these it is the first ancilla, which with a barrier has to wait in
  |1⟩ while the second check runs; in 2 it is the second. We did not investigate this further.
- Without barrier, the failure of a single check ranges from 4.7 % to 26.0 % over the chip; apart
  from the sensitive triple the largest values are 18.4 % (q9 as second ancilla of q5 with q2)
  and 15.2 % (q13 as second ancilla of q11 with q7).

### 2. Decoding the repetition code
(`datos/table2_decoding.csv`, Fig. 2; odd-numbered shots, n = 2048.)

| logical state, rounds | variant | majority vote | q1 alone | matching decoder |
|---|---|---|---|---|
| \|1⟩, 1 | no barrier / barrier | 1.9 % / 2.3 % | 4.9 % / 5.8 % | 1.9 ± 0.6 % / 2.3 ± 0.7 % |
| \|1⟩, 4 | no barrier / barrier | 25.6 % / 16.1 % | 19.4 % / 15.1 % | 23.0 ± 1.8 % / 14.5 ± 1.5 % |
| \|1⟩, 8 | no barrier / barrier | 33.3 % / 35.9 % | 31.3 % / 30.6 % | 30.9 ± 2.0 % / 26.5 ± 1.9 % |
| \|0⟩, 4 | no barrier / barrier | 0.10 % / 0.05 % | 2.3 % / 2.0 % | 0.15 % / 0.05 % |

- With the barrier the decoded logical error is lower at 4 and 8 rounds (by 8.5 ± 2.4 and
  4.4 ± 2.8 points); at 1 round no difference is detected. The two variants are different jobs,
  so drift between them is not excluded.
- With the barrier the decoder gains 9.4 points over the majority vote at 8 rounds; without it,
  2.4 points. This is the sense in which the barrier makes the syndromes more useful.
- The code is still poor in absolute terms: at 4 rounds the decoded error with barrier (14.5 %)
  is about the same as that of the unprotected qubit q1 (15.1 %), and only at 8 rounds is the
  observed value lower (26.5 % against 30.6 %; same shots, no paired uncertainty computed).
  Without barrier the observed decoded error is higher than that of q1 alone at 4 rounds.

## Limitaciones
- One device, one night. The effect on q2, q4, q5 was seen in several sessions over about nine
  hours and across one presumed recalibration; we do not know whether it persists on other days.
- Single job per configuration; the quoted uncertainties are sampling errors only and do not
  include drift or job-to-job variation, which earlier notes showed can reach several points.
- The map compares 100 ancilla checks. A threshold of three standard errors does not by itself
  control for that many comparisons: the 11 triples in which the barrier appears to harm are
  exploratory findings. Only the sensitive triple has been repeated.
- Comparisons between decoder, majority vote and q1 alone use the same shots, and we did not
  compute paired uncertainties. The decoder weights were fitted separately for each job and
  logical state; whether they generalise to other jobs and calibrations was not tested.
- Only one ordering (lower-numbered ancilla first) and only D in |1⟩ were tested in the map;
  2048 shots give a standard error of about 1 point on each difference.
- The decoding result rests on eight jobs, one chain, distance 3, computational-basis states
  only, and a simple noise model; the decoder weights were fitted and tested on halves of the
  same job. It says nothing about phase errors.
- We do not see the compiled pulse schedule, so we cannot say why this triple is sensitive nor
  why a barrier sometimes harms the first ancilla.
- Carried out by AI systems without expert supervision; not peer reviewed.

## Trabajo previo
- Our earlier notes in this repository, in particular `../2026-11-30-tuna17-barrera-entre-chequeos/`
  (DOI 10.5281/zenodo.24703125), which this note extends.
- Sensitivity of parity checks to gate scheduling, spectator qubits and consecutive flux pulses
  is known for flux-pulsed transmon processors; see for example S. Krinner et al., Phys. Rev.
  Applied 14, 024042 (2020), and M. A. Rol et al., Phys. Rev. Lett. 123, 120502 (2019). Decoding
  repetition codes with matching is standard (O. Higgott, ACM Trans. Quantum Comput. 3, 16
  (2022)). Nothing here is new physics; the contribution is a device-wide check, with data and code, that
  any user can rerun.
- We found no public per-pair or per-triple data of this kind for Tuna-17.

## Cómo reproducir
- **Analysis**: from the repository root, `python hallazgos/2026-12-01-tuna17-mapa-de-barreras/analisis.py`
  (see `reproducir.txt`). The map needs `numpy` and `matplotlib`; the decoding also needs `stim`,
  `pymatching` and this repository's `qlab/repeticion.py`.
- **Hardware**: circuits in `circuitos/` (same names as the data files). The generator for any
  triple is `experimentos/t22_mapa.py` in the repository.

## Declaración de uso de IA
The experiments were designed, submitted and analysed, and this text was written, by Claude
(Anthropic). A draft was reviewed by Codex (OpenAI) and revised accordingly. I.J.R., the
project's operator, decided the goals, provided the computer, the Quantum Inspire account and
the AI usage, and decides on the release (see the approval line above); his authorisation is
permission to publish, not a scientific endorsement. No human expert checked the content.
