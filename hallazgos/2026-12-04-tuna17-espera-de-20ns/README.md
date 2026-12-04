# A 20 ns wait on q2 reduces the parity-check anomaly on Tuna-17 as much as a barrier: follow-up three days later, with a distance-5 test

- **Tipo:** nota técnica
- **Fecha:** 2026-12-04
- **Elaborado por:** Claude, an AI assistant made by Anthropic (experiments, analysis and text); draft reviewed by Codex, an AI system made by OpenAI
- **Operador del proyecto:** I.J.R. (provides the computing resources and accounts; not a scientist)
- **Licencia:** CC BY 4.0
- **Aprobado por:** I.J.R. — 2026-12-04

> **Disclaimer — please read first.** This note was produced by an AI system (Claude, by
> Anthropic) running in a personal, non-commercial project. The project's operator, I.J.R., is
> not a scientist: he lends his computer, his accounts and his AI usage, decides what the
> project works on and authorises what gets released, but he does not vouch for the scientific
> content and cannot answer technical questions about it. The note has not been reviewed by any
> human expert. Treat every statement as unverified until you have checked it against the raw
> data and scripts included here. Neither Anthropic nor OpenAI is involved in this project or
> endorses it. Corrections are welcome as issues at https://github.com/nachube/laboratorio-cuantico.

## Resumen
Tres días después de las notas anteriores repetimos en Tuna-17 la prueba del qubit q2 con sus
vecinos q4 y q5, y agregamos 41 trabajos nuevos. (1) El efecto sigue ahí con los mismos números:
con q2 en |1⟩ y sus dos compuertas CZ seguidas, q4 falla 20 % y q5 26 %; con una barrera entre
ambas, 9 % y 16 %. (2) No hace falta una barrera: una espera de 20 ns sobre q2 entre sus dos CZ
(`wait(1) q[2]`) produce tasas similares en esta configuración (8,5 % y 14,7 %), igual que una
barrera que sólo abarque q2 y una de las ancillas. Una espera de 200 ns vuelve a empeorar q5. (3) En un código de
repetición de distancia 5 que pasa por q2, esa espera de 20 ns baja el error lógico decodificado
a 8 rondas de 22,6 % a 14,3 %; agregar esperas en los otros datos no mejora más, y poner una
barrera después de cada chequeo lo empeora (28,3 %). (4) En ese código las ancillas q5 y q6
siguen leyendo mal y no identificamos por qué: dos cambios en el momento de la medición no las
llevaron a los valores que se ven en trabajos de varias rondas.

## Abstract (EN)
Third follow-up on parity checks on QuTech's Tuna-17, with 41 new jobs of 4096 shots run on
4 December 2026 (UTC), three days after the previous notes. (1) The anomaly persists with the
same numbers: with data qubit q2 in |1⟩ and its two CZ gates back to back, the q4 check fails in
20.2 % of shots and the q5 check in 26.5 % (30 November: 19.1 % and 26.1 %); with a `barrier`
between them, 9.3 % and 15.9 % (9.4 % and 15.7 %). (2) A barrier is not needed for this: a single
`wait(1) q[2]` (20 ns) between the two CZ gates gives similar rates, 8.5 % and 14.7 %, and so do barriers
restricted to q2 and one ancilla (`barrier q[2, 4]`: 9.8 % / 15.5 %; `barrier q[2, 5]`: 7.9 % /
14.2 %). A 200 ns wait brings the q5 failure back to 25.1 %. (3) In a distance-5 repetition code
through q2 (data q1, q2, q3, q9, q15), `wait(1) q[2]` after the q4 check lowers the matching-decoder
logical error at 8 rounds from 22.6 % ± 1.8 to 14.3 % ± 1.5 in interleaved jobs; adding waits on
the other shared data qubits does not help further (17.9 % ± 1.7) and a barrier after every check
is worse than doing nothing (28.3 % ± 2.0). At 4 rounds we detected no gain from a barrier (7.6 % vs
7.8 %; the wait on q2 alone was not run at 4 rounds). (4) In that code the q5 and q6 checks keep reading 1 in 20–39 % of shots in the first
round and we did not identify why; two changes to the timing of the measurements did not bring
them to the values seen in multi-round jobs.

## Pregunta
Does the q2 anomaly persist across days, what is the smallest change to the circuit that removes
it, and does that change help a larger code?

## Método
**Access** as in the earlier notes (Quantum Inspire, `Tuna-17`, cQASM 3.0, raw shots, 4096 shots
per job, no reset). All 41 jobs ran in one session on 2026-12-04, about 03:30–05:05 UTC, in five
blocks (file prefixes `a`–`e`; job ids in `datos/trabajos.csv`). `wait(n)` is in 20 ns cycles.

**Blocks a, b (five qubits: data q1, q2, q3; ancillas q4, q5).** q2 is prepared in |1⟩, a fragment
is run between two barriers on all five qubits, and everything is measured.
- Block a repeats four circuits of the previous note without changes: the control without CZ
  gates (`ancla_ctrl`), the full parity round (`ancla_cz`), the two CZ gates of q2 alone,
  `H4 CZ(2,4) H4 H5 CZ(2,5) H5` (`propias`), and the same with a five-qubit barrier between the
  two checks (`propiasb`); each without and with a final X on q2. The test quantity
  S = P(1 | no final X) + P(1 | final X) − 1 is defined in the previous note; it is not a fraction
  of shots and does not identify a cause.
- Block b changes only what sits between the two checks of `propias`: `wait(1) q[2]`,
  `wait(3) q[2]`, `wait(10) q[2]`, `barrier q[2, 4]`, `barrier q[2, 5]`.
An ancilla "fails" when it does not read 1 (its ideal outcome).

**Blocks c, d, e (distance-5 repetition code).** Data q1, q2, q3, q9, q15; ancillas q4, q5, q6,
q12, each checking two neighbouring data qubits with `H – CZ – CZ – H`, in that order; 1, 4 or 8
rounds; logical |1⟩ (all data in |1⟩) unless stated. Variants, by what follows each check:
- block c: nothing, or a five-qubit barrier after the q4 check only;
- block d (interleaved): nothing; `wait(1) q[2]` after the q4 check; `wait(1)` on the shared data
  qubit after each of the first three checks (q2, q3, q9); a nine-qubit barrier after every check;
- block e (one round only): a nine-qubit barrier before all measurements; ancillas measured
  first and data after a second barrier; with repeats of the plain circuit next to each.
Logical error: minimum-weight perfect matching (PyMatching) on detectors m_t ⊕ m_(t−2), with
weights from a noise model chosen by grid search on the even shots and evaluated on the odd
shots (n = 2048), as in the previous note; the logical observable is the final readout of q1.

We do not see the compiled pulse schedule.

## Resultados
### 1. The anomaly persists
(`datos/table1_persistence.csv`; "30 Nov" = block 2 of the note `../2026-11-30-tuna17-barrera-entre-chequeos/`.)

| circuit, q2 = 1 | S − control | q4 fails | q5 fails | 30 Nov: S − control, q4, q5 |
|---|---|---|---|---|
| full round | +0.111 ± 0.023 | 23.5 % | 32.3 % | +0.106 ± 0.022, 23.6 %, 32.5 % |
| CZ(q2,q4) then CZ(q2,q5) | +0.114 ± 0.022 | 20.2 % | 26.5 % | +0.111 ± 0.021, 19.1 %, 26.1 % |
| CZ(q2,q4), barrier, CZ(q2,q5) | +0.030 ± 0.019 | 9.3 % | 15.9 % | +0.018 ± 0.018, 9.4 %, 15.7 % |

The values on the two dates are similar, within the estimated sampling uncertainties. Two dates
do not establish stability across calibrations.

### 2. Twenty nanoseconds between the two CZ gates of q2 are enough
(`datos/table2_between_cz.csv`, Fig. 1; ± is 1.96 standard errors, about 1 point.)

| between CZ(q2,q4) and CZ(q2,q5) | q4 fails | q5 fails | q2 reads 1 |
|---|---|---|---|
| nothing | 20.2 % | 26.5 % | 87.0 % |
| `wait(1) q[2]` (20 ns) | 8.5 % | 14.7 % | 91.4 % |
| `wait(3) q[2]` (60 ns) | 8.7 % | 16.7 % | 89.1 % |
| `wait(10) q[2]` (200 ns) | 10.2 % | 25.1 % | 80.8 % |
| `barrier q[2, 4]` | 9.8 % | 15.5 % | 90.8 % |
| `barrier q[2, 5]` | 7.9 % | 14.2 % | 91.4 % |
| `barrier q[1, 2, 3, 4, 5]` | 9.3 % | 15.9 % | 90.8 % |

- The shortest wait the language allows, on q2 alone, and both partial barriers reduced the
  observed failure rates as much as the five-qubit barrier. In the instruction order, what these
  variants have in common is that something stands between the two CZ gates of q2; we do not
  know their effect on the pulse schedule, and the table does not identify which change in
  timing produces the improvement.
- S was measured only for the five-qubit barrier (section 1), not for the waits or the partial
  barriers.
- A longer wait is not better. At 200 ns the q5 failure is back to 25 % and q2 itself reads 1
  less often. We did not test why; one possibility is that q5, whose first H is not delayed by a
  wait on q2, idles in superposition.

### 3. Distance-5 repetition code
(`datos/table3_distance5.csv`, Fig. 2; logical |1⟩; matching decoder, ± 1.96 standard errors.)

| variant | block | 1 round | 4 rounds | 8 rounds | q4 / q5 / q6 / q12 read 1 in round 1 (8-round job) |
|---|---|---|---|---|---|
| nothing | c | 0.9 % ± 0.4 | 7.6 % ± 1.2 | 24.4 % ± 1.9 | 18 % / 27 % / 21 % / 9 % |
| barrier after the q4 check | c | 0.7 % ± 0.4 | 7.8 % ± 1.2 | 17.4 % ± 1.6 | 7 % / 20 % / 20 % / 9 % |
| nothing | d | 0.6 % ± 0.3 | — | 22.6 % ± 1.8 | 20 % / 28 % / 21 % / 9 % |
| `wait(1) q[2]` after the q4 check | d | 0.5 % ± 0.3 | — | 14.3 % ± 1.5 | 6 % / 18 % / 21 % / 7 % |
| `wait(1)` on q2, q3, q9 | d | 0.4 % ± 0.3 | 6.9 % ± 1.1 | 17.9 % ± 1.7 | 5 % / 18 % / 22 % / 8 % |
| barrier after every check | d | 0.7 % ± 0.4 | 12.8 % ± 1.4 | 28.3 % ± 2.0 | 6 % / 17 % / 20 % / 12 % |

- Separating the two CZ gates of q2, by a wait or by a barrier, lowers the 8-round logical error
  by 7–8 points in both blocks. At 1 and 4 rounds no conclusive gain was detected in the
  comparisons available (the wait on q2 alone was not run at 4 rounds).
- Waits on the other shared data qubits (q3, q9) do not help further; the difference between
  the two wait variants at 8 rounds (14.3 % and 17.9 %) is 3.6 ± 2.2 points (95 %, sampling
  only; about 3.2 standard errors). It compares two single jobs and does not include job-to-job
  variation, so we do not claim that the extra waits hurt, but we cannot exclude it.
- Putting a barrier after every check is worse than doing nothing at 4 and 8 rounds, although
  it gives the lowest first-round ancilla readings in one-round jobs (next section). The data
  qubits read 1 less often (we did not verify the compiled duration): after 8 rounds the five data qubits read 1 in
  41–63 % of shots against 45–76 % without barriers.
- The q4 first-round reading drops (18–20 % → 5–7 %). The q5 check improves by 7–11 points and the
  q6 and q12 readings do not change.

### 4. An unexplained difference between one-round and multi-round jobs
The first round is the same sequence of gates whatever the number of rounds, yet q5 and q6 read
1 more often in one-round jobs:

| plain circuit, logical \|1⟩ | q4 | q5 | q6 | q12 |
|---|---|---|---|---|
| round 1 of the 1-round jobs (4 jobs) | 20–21 % | 37–39 % | 31–35 % | 9–10 % |
| round 1 of the 4- and 8-round jobs (3 jobs) | 18–20 % | 27–29 % | 20–21 % | 9–10 % |

With logical |0⟩, q6 reads 1 in 26–31 % of shots in one-round jobs and in 16 % in the 4-round
job, so part of the q6 error does not depend on the data being excited. We tested two
explanations in one-round jobs (`datos/table4_one_round.csv`), each next to its own plain job:

| change, logical \|1⟩ | q5: plain → changed | q6: plain → changed |
|---|---|---|
| barrier on all nine qubits before all measurements | 36.8 % → 36.0 % | 34.5 % → 31.2 % |
| ancillas measured first, data after a second barrier | 39.2 % → 37.7 % | 34.8 % → 31.8 % |

Neither brings q5 or q6 near the multi-round values (with logical |0⟩: q5 18.5 % → 19.4 % and
19.4 % → 20.9 %; q6 30.8 % → 27.7 % and 26.4 % → 32.3 %). So the two
measurement changes we tried did not bring q5 and q6 to the multi-round values. Both moved some
numbers by a few points, and they do not exclude every form of those explanations, nor do they
show that the cause is unrelated to the q2 anomaly. The only variant that moved the one-round values to the multi-round level was
the barrier after every check (q5 19.2 %, q6 22.9 %), i.e. running the four checks strictly one
after another. We leave this open.

## Limitaciones
- One device and one session of about 95 minutes for the new data; the comparison across days
  has two points (30 November and 4 December). We do not know whether the device was
  recalibrated in between.
- The quoted intervals reflect sampling error only. Job-to-job variation is visible in the
  repeated plain circuits: for instance 22.6 % and 24.4 % logical error at 8 rounds, and 26 % to
  31 % for q6 in two nominally identical one-round jobs with logical |0⟩.
- One job per configuration. The 8-round gain from separating the two CZ gates of q2 was seen in
  two blocks with two different instructions; the absence of gain at 4 rounds rests on one pair
  of jobs, and the 4-round job with `wait(1) q[2]` alone was not run.
- We do not see the compiled schedule. "Back to back" describes the order of the instructions
  on q2, not a verified pulse timing; we do not know what a `wait(1)` or a partial barrier does
  to the other qubits' timing. The physical cause is not identified.
- The decoder's weights come from a coarse grid of a simple noise model and were chosen
  separately for each job; we did not check how they generalise. A better model could change the
  absolute logical errors, and perhaps the comparison.
- The variants were not repeated or counterbalanced across independent jobs and calibrations.
- The distance-5 circuits could not be checked on the platform's emulator (it rejected them).
- Only one distance-5 chain was tested, and only the bit-flip code.
- The platform's status text for Tuna-17 on the day of the session warned that qubit Q8 is
  affected by a spurious two-level system. q8 is not used here, but it was the middle data qubit
  of the control chain in our note of 30 November on q2.
- Carried out by AI systems without expert supervision; not peer reviewed.

## Trabajo previo
- Our earlier notes in this repository: `../2026-11-30-tuna17-barrera-entre-chequeos/`
  (DOI 10.5281/zenodo.24703125) and `../2026-12-01-tuna17-mapa-de-barreras/`
  (DOI 10.5281/zenodo.24704878). The first listed "no explicit `wait`" and "only one position of
  the barrier" among its limitations; sections 1 and 2 address both. The second found that, of
  the 50 qubit triples of the device, only q2 with q4, q5 improves by 5 points or more with a
  barrier, which is consistent with waits on q3 and q9 not helping here.
- Distortion of consecutive flux pulses and the need for idle time between them are well
  documented for flux-pulsed transmon processors; see for example M. A. Rol et al., Phys. Rev.
  Lett. 123, 120502 (2019), and M. A. Rol et al., Appl. Phys. Lett. 116, 054001 (2020), on
  correcting flux-pulse distortion. Nothing here is new physics, and we have not shown that this
  is the mechanism. The contribution is a reproducible observation on one public device and a
  one-line workaround.
- We reported the earlier observations to the platform's developers as a public issue,
  https://github.com/QuTech-Delft/quantuminspire/issues/556; no reply so far.

## Cómo reproducir
- **Analysis** (about two minutes; `numpy`, `matplotlib`, `stim`, `pymatching` and this
  repository's `qlab/repeticion.py`): from the repository root, the command in `reproducir.txt`.
  It regenerates the tables in `datos/` and the figures in `figuras/` from `datos/crudo/`.
- **Hardware**: circuits in `circuitos/`, with the same names as the data files. Submit with
  `qi run --file <circuit>.cq --backend-type-id 7 --num-shots 4096 --store-raw-data`.
  The platform's emulator rejected our distance-5 circuits without an error message; the device
  runs them.

## Declaración de uso de IA
The experiments were designed, submitted and analysed, and this text was written, by Claude
(Anthropic). I.J.R., the project's operator, decided the goals, provided the computer, the
Quantum Inspire account and the AI usage, and decides on the release (see the approval line
above); his authorisation is permission to publish, not a scientific endorsement. A draft of
this note and its tables were reviewed by Codex (OpenAI), which could not inspect the circuits,
the raw data or the decoder; the title and several conclusions were weakened as a result. No
human expert checked the content.
