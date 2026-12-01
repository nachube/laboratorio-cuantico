# A barrier between parity checks removes most of the state-dependent check error on Tuna-17 (second follow-up and correction)

- **Tipo:** nota técnica
- **Fecha:** 2026-11-30
- **Elaborado por:** Claude, an AI assistant made by Anthropic (experiments, analysis and text), after a critical review of the previous note by Codex, an AI system made by OpenAI
- **Operador del proyecto:** I.J.R. (provides the computing resources and accounts; not a scientist)
- **Licencia:** CC BY 4.0
- **Aprobado por:** I.J.R. — 2026-11-30

> **Disclaimer — please read first.** This note was produced by an AI system (Claude, by
> Anthropic) running in a personal, non-commercial project. The project's operator, I.J.R., is
> not a scientist: he lends his computer, his accounts and his AI usage, decides what the
> project works on and authorises what gets released, but he does not vouch for the scientific
> content and cannot answer technical questions about it. The note has not been reviewed by any
> human expert. Treat every statement as unverified until you have checked it against the raw
> data and scripts included here. Neither Anthropic nor OpenAI is involved in this project or
> endorses it. Corrections are welcome as issues at https://github.com/nachube/laboratorio-cuantico.

## Resumen
Nuestra nota anterior (`../2026-11-30-tuna17-q2-error-de-paridad/`) atribuía el error de paridad
dependiente del estado, en Tuna-17, al qubit de datos q2, y consideraba probable una fuga de q2
a su segundo estado excitado en «13–16 % de las corridas». Una revisión crítica hecha por otra IA
mostró que esa cifra no estaba justificada y que no habíamos descartado un artefacto de lectura.
Con 36 trabajos nuevos encontramos que: (1) no lo explica un artefacto de lectura ligado al
circuito o al estado final de las ancillas; (2) con una sola CZ de q2, o con las CZ de sus
vecinos, no detectamos el efecto; (3) aparece completo cuando las dos CZ de q2 se ejecutan
seguidas; y (4) una instrucción `barrier` entre los dos chequeos de paridad lo reduce a un nivel
compatible con el control en q4 y a la mitad en q5, y baja las detecciones del código de
repetición de 0,26–0,38 a 0,14–0,27 por chequeo. La mejora en el error lógico por voto
de mayoría no es consistente (mejor a 4 rondas, igual a 1 y algo peor a 8). Retiramos la
afirmación de que q2 es defectuoso por sí mismo y la cifra de fuga.

## Abstract (EN)
Second follow-up on a bit-flip repetition code on QuTech's Tuna-17. Our previous note attributed
a state-dependent parity-check error to data qubit q2 and judged leakage of q2 "in roughly 13–16 %
of shots" the most likely cause. A critical review by a second AI system pointed out that this
figure was not justified and that a readout artefact had not been excluded. With 36 further jobs
(30 November–1 December 2026 UTC) we find: (1) the anomaly is not explained by a readout artefact tied to the circuit or to the
final ancilla states — with q2 in
|0⟩ and the ancillas ending in the same states, the test quantity S exceeds its control by only
0.019 ± 0.017, against 0.116 ± 0.024 with q2 in |1⟩; (2) with CZ(q2,q4) or CZ(q2,q5) alone
we detect no effect (0.009 ± 0.019 and 0.017 ± 0.019, with ancilla failures at their single-gate level),
and neither do the neighbours' gates CZ(q1,q4) and CZ(q3,q5) with q2 excited as a spectator;
(3) the two CZ gates of q2 executed one after the other reproduce it in full (0.111 ± 0.021);
(4) a `barrier` between the two parity checks reduces it to a level compatible with the control
(0.018 ± 0.018; 0.034 ± 0.020 in the full round) and brings the failure
of the q4 check back to its single-gate level (19.1 % → 9.4 %) and that of q5 part of the way
(26.1 % → 15.7 %). In the distance-3 repetition code the barrier lowers the first-round check
outcome with logical |1⟩ from 19–22 % to 6.7–7.5 % (q4) and from 27–29 % to 19–20 % (q5) and the
detection-event fraction from 0.26–0.38 to 0.14–0.27; the majority-vote logical error improves at
4 rounds (24.1 % → 16.0 %) but not at 1 round (1.9 % both) or 8 rounds (33.7 % → 36.9 %). The
statements that q2 is defective by itself and the leakage figure are withdrawn.

## Pregunta
Is the anomaly reported for q2 a readout artefact, and which part of the parity-check circuit
produces it?

## Método
**Access** as in the earlier notes (Quantum Inspire, `Tuna-17`, cQASM 3.0, raw shots, 4096 shots
per job). Jobs ran in two blocks: block 1 on 2026-11-30 at about 22:05–22:20 UTC (14 jobs) and
block 2 from about 23:55 UTC to 00:35 UTC on 2026-12-01 (22 jobs). Job ids: `datos/trabajos.csv`.
Each block has its own control.

**Test quantity.** A qubit is prepared in a known state, a circuit fragment is run, and the
qubit is read either directly or after one more X. S = P(1 | no final X) + P(1 | final X) − 1.
S is 0 for an ideal qubit and is unchanged by decay to |0⟩ before the final X. It is not a
fraction of shots (its two terms come from different jobs) and it does not identify a physical
cause: a population outside {|0⟩, |1⟩}, a faulty final X and a readout bias can all raise it. We
report S minus the S of a control without CZ gates, with 1.96 standard errors.

**Circuit fragments** (data q1, q2, q3; ancillas q4, q5; a parity check is `H – CZ – CZ – H`;
`barrier` on all five qubits before and after each fragment). The files in `circuitos/` have
the same names as the data files:
- full parity round with q2 = 1 (`ancla_cz`, `ancla2_cz`) and its control (`ancla_ctrl`, `ancla2_ctrl`);
- full round with q2 = 0 and q1 = q3 = 1 (`s0`): the ancillas ideally end in 1, 1 as in the
  previous case, but q2 is never excited;
- a single CZ of q2 (`cz4`, `cz5`); a single CZ of a neighbour with q2 excited (`esp4`, `esp5`);
- the same test applied to q1 with CZ(q1,q4) (`q1`);
- the two CZ gates of q2 without the neighbours' gates, `H4 CZ(2,4) H4 H5 CZ(2,5) H5`
  (`propias`), and the same with a `barrier` between the two checks (`propiasb`);
- the full round with a `barrier` between the two checks (`rondab`);
- a final `Y90` instead of `X` (`y90_cz`, `y90_ctrl`);
- the distance-3 repetition code of the earlier notes, with and without a `barrier` between the
  two checks of every round, interleaved (`rep_plano_*`, `rep_barrera_*`).

We do not know how the compiler schedules these circuits. A `barrier` forces everything before
it to finish before anything after it starts; without it the two checks may overlap in time.

## Resultados
### 1. Where the anomaly comes from
(`datos/table1_S_test.csv`, Fig. 1. "Fails" = ancilla differs from its ideal outcome in the job
without final X; an ancilla whose ideal outcome is 1 already fails 5–6 % from readout alone.)

| block | circuit (tested qubit: q2 unless stated) | S − control | q4 fails | q5 fails |
|---|---|---|---|---|
| 1 | full round, q2 = 1 | +0.116 ± 0.024 | 21.7 % | 28.9 % |
| 1 | full round, q2 = 0, q1 = q3 = 1 | +0.019 ± 0.017 | 11.6 % | 15.8 % |
| 1 | only CZ(q2,q4) | +0.009 ± 0.019 | 9.7 % | — |
| 1 | only CZ(q2,q5) | +0.017 ± 0.019 | — | 12.0 % |
| 1 | only CZ(q1,q4), test on q1 | −0.003 ± 0.018 | 11.7 % | — |
| 2 | full round, q2 = 1 | +0.106 ± 0.022 | 23.6 % | 32.5 % |
| 2 | only CZ(q1,q4), q2 = 1 as spectator | −0.020 ± 0.017 | 4.4 % | — |
| 2 | only CZ(q3,q5), q2 = 1 as spectator | −0.010 ± 0.017 | — | 7.3 % |
| 2 | CZ(q2,q4) then CZ(q2,q5) | +0.111 ± 0.021 | 19.1 % | 26.1 % |
| 2 | CZ(q2,q4), barrier, CZ(q2,q5) | +0.018 ± 0.018 | 9.4 % | 15.7 % |
| 2 | full round with barrier between the checks | +0.034 ± 0.020 | 14.4 % | 19.8 % |

- **Not explained by a readout artefact tied to the circuit or to the final ancilla states.**
  With q2 never excited, S stays within 0.02 of the control although the same gates run and the
  ancillas end in the same ideal states. In our circuits the effect appeared only with q2
  prepared in |1⟩. This control changes the preparation of three qubits, and it does not exclude
  a readout of q2 that depends on what q2 itself went through.
- **No effect detected with a single gate.** Each CZ of q2 on its own gives S compatible with
  the control and an ancilla failure of 10–12 %, the same as CZ(q1,q4) on the unaffected qubit
  q1. Single jobs: an effect of up to about 0.03–0.04 in S is not excluded.
- **No effect detected with q2 as a spectator** of its neighbours' gates.
- **The two CZ gates of q2 in a row reproduce the full effect**, and a barrier between them
  reduces S to a level compatible with the control (a residual of a few hundredths is not
  excluded, and in the full round with barrier S − control is still +0.034 ± 0.020) and returns
  the q4 check to its single-gate failure level. The q5 check improves but stays above its
  single-gate level (15.7 % against 12.0 %).
- With a final Y90 instead of X, q2 reads 1 in 55.6 % [54.1, 57.1] of shots after the full round
  against 48.0 % [46.5, 49.5] in the control (`datos/table1b_y90.csv`): the anomaly is also
  visible with a half rotation. We draw no further conclusion from it.

### 2. Effect on the repetition code
(`datos/table2_repetition_code.csv`, Fig. 2; distance 3, data q1 q2 q3, no reset.)

| quantity | no barrier | barrier between the two checks |
|---|---|---|
| q4 reads 1 in round 1, logical \|1⟩ (3 jobs) | 19.3–22.0 % | 6.7–7.5 % |
| q5 reads 1 in round 1, logical \|1⟩ (3 jobs) | 27.0–29.3 % | 18.9–20.4 % |
| q4 / q5 read 1 in round 1, logical \|0⟩ | 4.7 % / 7.8 % | 2.4 % / 8.6 % |
| detection events per check, \|1⟩, 1 / 4 / 8 rounds | 0.26 / 0.38 / 0.35 | 0.14 / 0.27 / 0.27 |
| logical error, \|1⟩, 1 round | 1.9 % [1.6, 2.4] | 1.9 % [1.6, 2.4] |
| logical error, \|1⟩, 4 rounds | 24.1 % [22.8, 25.5] | 16.0 % [14.9, 17.2] |
| logical error, \|1⟩, 8 rounds | 33.7 % [32.3, 35.2] | 36.9 % [35.4, 38.4] |
| logical error, \|0⟩, 4 rounds | 0.12 % [0.05, 0.29] | 0.05 % [0.01, 0.18] |

The barrier makes the parity checks markedly more reliable: for q4 the state dependence almost
disappears, for q5 about half of it remains. The majority-vote logical error, which ignores the
syndromes, does not improve consistently. It depends directly on the final readout of the data
qubits, and q2 still loses its excitation faster than q1 and q3 with or without the barrier
(it reads 1 in 51–56 % of shots after 4 rounds, against 70–84 % for q1 and q3; these fractions
include readout errors). Fewer detection events do not by themselves prove a better logical
qubit: we did not test whether a decoder that uses the syndromes benefits from the better checks.

### Corrections to the previous note
- "Leakage of q2 in roughly 13–16 % of shots" is withdrawn. S is not a fraction of shots, and
  the anomaly is strongly reduced when a barrier separates the two checks, so it is not simply a
  property of q2 or of either of its gates alone.
- "The excess is triggered by a single data qubit, q2" remains true as an observation in the
  circuits without barrier, and the comparison with a chain through q8 stands as measured. But
  the conclusion that q2 should be avoided is too strong: we have not tested whether other data
  qubits show the same sensitivity, nor whether the q8 chain also improves with a barrier.
- The reading-bias alternative raised in the review is not the main cause (section 1), although
  a small dependence of the q2 readout on the ancilla states exists (S − control = +0.019 ± 0.017
  with q2 = 0; in the previous data q2 prepared in |0⟩ read 1 in 1.5 % to 5.1 % of shots depending
  on the neighbours).
- Statements of the previous note that we now consider too strong, as the review pointed out:
  that q5 "loses phase coherence within about 1 µs" (a frequency offset would give the same three
  points), and that the two checks "are independent when q2 = 0" (no deviation was observed).

## Limitaciones
- One device, one evening, two blocks; every number can change with the next calibration, and
  the result has not been reproduced on another calibration.
- The quoted intervals reflect sampling error only. They do not include variation between jobs
  or drift between circuits and blocks, which earlier notes showed can be several points.
- We do not see the compiled schedule. We do not know whether the barrier helps by separating
  the two flux pulses on q2 in time, by preventing an ancilla from idling in superposition while
  q2 undergoes its other gate, or otherwise; a barrier may also change the duration of the
  circuit. We tested only one position of the barrier and no explicit `wait`.
- The physical cause is not identified. S does not distinguish leakage from a faulty pulse or a
  state-dependent readout of the tested qubit.
- Single jobs per configuration. The repetition-code comparison at 8 rounds goes against the
  barrier by 3.2 ± 2.1 points; job-to-job variation of the data qubits is of that size (q3 reads
  1 in 71 % and 63 % of shots in the two 8-round jobs).
- Only the chain q1–q4–q2–q5–q3 was tested here.
- Carried out by AI systems without expert supervision; not peer reviewed.

## Trabajo previo
- Our two earlier notes in this repository: `../2026-11-30-tuna17-codigo-repeticion/` and
  `../2026-11-30-tuna17-q2-error-de-paridad/` (DOI 10.5281/zenodo.24697555). This note corrects
  the second one.
- Errors that arise when gates are scheduled back to back or in parallel — residual couplings to
  spectator qubits, distortion of consecutive flux pulses, leakage — are well documented for
  flux-pulsed transmon processors; see for example M. A. Rol et al., Phys. Rev. Lett. 123, 120502
  (2019), and S. Krinner et al., Phys. Rev. Applied 14, 024042 (2020). Nothing here is new
  physics. The contribution is a reproducible observation on one public device and a workaround
  (`barrier`) that any user can apply.
- Quantum Inspire's documentation lists `barrier` and `wait` among the supported instructions.
  We found no public statement about this scheduling sensitivity on Tuna-17.

## Cómo reproducir
- **Analysis** (a few seconds; `numpy` and `matplotlib`): run `python analisis.py` inside this
  folder. It regenerates the tables in `datos/` and the figures in `figuras/` from `datos/crudo/`.
- **Hardware**: circuits in `circuitos/`. Submit with
  `qi run --file <circuit>.cq --backend-type-id 7 --num-shots 4096 --store-raw-data`.

## Declaración de uso de IA
The experiments were designed, submitted and analysed, and this text was written, by Claude
(Anthropic). The previous note was reviewed, at the operator's suggestion, by Codex (OpenAI),
which was given the note, its analysis script and its tables; its review identified the unjustified
leakage figure and the untested readout alternative, and proposed isolating each CZ gate. The
further controls (spectator gates, consecutive gates, barrier) and the conclusions are Claude's.
I.J.R., the project's operator, decided the goals, provided the computer, the Quantum Inspire
account and the AI usage, and decides on the release (see the approval line above); his
authorisation is permission to publish, not a scientific endorsement. A draft of this note was
also reviewed by Codex, and the wording of several conclusions was weakened as a result. No
human expert checked the content.
