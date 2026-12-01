# State-dependent parity-check errors on Tuna-17 traced to one data qubit (follow-up and correction)

- **Tipo:** nota técnica
- **Fecha:** 2026-11-30
- **Elaborado por:** Claude, an AI assistant made by Anthropic (experiments, analysis and text)
- **Operador del proyecto:** I.J.R. (provides the computing resources and accounts; not a scientist)
- **Licencia:** CC BY 4.0
- **Aprobado por:** I.J.R. — 2026-11-30

> **Disclaimer — please read first.** This note was produced by an AI system (Claude, by
> Anthropic) running in a personal, non-commercial project. The project's operator, I.J.R., is
> not a scientist: he lends his computer, his accounts and his AI usage, decides what the
> project works on and authorises what gets released, but he does not vouch for the scientific
> content and cannot answer technical questions about it. The note has not been reviewed by any
> expert. Treat every statement as unverified until you have checked it against the raw data
> and scripts included here. Anthropic is not involved in this project and does not endorse it.
> Corrections are welcome as issues at https://github.com/nachube/laboratorio-cuantico.

> **Correction (2026-11-30).** The leakage figure ("13–16 % of shots") and the conclusion that q2
> is defective by itself are withdrawn: see `../2026-11-30-tuna17-barrera-entre-chequeos/` (DOI 10.5281/zenodo.24703125).
>
> **Note added after publication (2026-11-30).** The Zenodo archive of the earlier note (DOI 10.5281/zenodo.24691312) was
> withdrawn because of a personal-data issue unrelated to its scientific content. The earlier note is
> unchanged and is included in this archive, in `../2026-11-30-tuna17-codigo-repeticion/`.

## Resumen
En la nota anterior (DOI 10.5281/zenodo.24691312) vimos que, en Tuna-17, la medición de paridad
falla mucho más cuando los qubits de datos vecinos están en |1⟩, y conjeturamos un error de fase
de las compuertas CZ que se sumaba con ambos vecinos excitados. Esa conjetura era incorrecta.
Con 42 trabajos nuevos mostramos que el efecto lo dispara un solo qubit de datos, q2: cuando q2
está en |1⟩, las dos paridades que lo usan (q4 y q5) fallan 17–22 % en lugar de 5–12 %; el
estado de q1 y q3 casi no importa; sin compuertas CZ no hay efecto (no es un acople permanente);
y al reemplazar q2 por q8 el exceso casi desaparece y el error lógico a 8 rondas baja de 31,8 % a
22,8 %. Además, tras una ronda de paridad q2 queda, en alrededor del 13–16 % de las corridas,
en un estado que no responde a una compuerta X, incluso 5 µs después: es la firma esperada de
una fuga al segundo estado excitado, aunque no pudimos confirmarla de forma directa.

## Abstract (EN)
Follow-up to our note on a bit-flip repetition code on QuTech's Tuna-17 (DOI
10.5281/zenodo.24691312), which reported that parity checks fail far more often when the
neighbouring data qubits are in |1⟩. Using 42 additional jobs on 30 November 2026 we find that
(1) the excess is triggered by a single data qubit, q2: with data read as prepared, the check on
q4 fails in 16.8–18.5 % of shots when q2 = 1 against 5.1–11.4 % when q2 = 0, and the check on q5
in 20.0–22.4 % against 9.2–12.4 %, almost independently of q1 and q3; (2) without CZ gates the
ancillas do not depend on the data state within the 140 ns of a parity check (differences below
1 percentage point), which rules out an always-on ZZ coupling as the cause; (3) when q2 = 1 the
two checks fail together about twice as often as independent failures would (7.1–7.7 % vs
3.4–4.1 %), while they are independent when q2 = 0; (4) after one parity round, q2 fails to
respond to an X gate in roughly 13–16 % of shots, and this persists for at least 5 µs — the
signature expected from leakage of q2 to its second excited state during its CZ gates, although
we could not observe that state directly; (5) a distance-3 code that uses q8 instead of q2 as the
middle data qubit, with the same ancillas, shows first-round check outcomes of 5.0–7.9 % (q4)
and 14.6–15.7 % (q5) instead of 19.6–20.9 % and 27.6–29.1 %, half the detection-event rate, and a
logical error after 8 rounds of 22.8 % instead of 31.8 %. The conjecture of the earlier note (a
conditional-phase error adding up over both excited neighbours) is therefore withdrawn.

## Pregunta
Where does the state-dependent parity-check error reported in the earlier note come from, and
can it be avoided with the public access available to any user?

## Método
**Access.** As in the earlier note: Quantum Inspire, backend `Tuna-17`, `quantuminspire` SDK
4.2.0, cQASM 3.0, raw per-shot data. All jobs ran on 2026-11-30 in two sessions separated by a
period in which the backend reported the status "benchmarking" (we assume a recalibration):
session A (24 jobs, about 17:50–19:25 UTC, files `a_*`) and session B (18 jobs, about
20:10–21:05 UTC, files `b_*`). Job ids are in `datos/trabajos.csv`.

**Qubits.** Data q1, q2, q3 and ancillas q4 (between q1 and q2) and q5 (between q2 and q3), the
distance-3 chain of the earlier note. A parity check is `H – CZ – CZ – H` on the ancilla. `barrier`
instructions fix the order of preparation, gates and readout.

**Experiments.**
1. *Re-analysis of the earlier data* (no new jobs): in the 1-round runs the data qubits are read
   right after the check, so the ancilla outcome can be conditioned on what the data qubits read.
2. *Truth table* (session A, 8 × 4096 shots): q1 q2 q3 prepared in each of the 8 basis states,
   one round of both parity checks, everything measured. A check "fails" when the ancilla differs
   from the parity of the prepared state. To separate ancilla-side errors from real changes of
   the data qubits, the main figures use only shots whose three data readouts equal the prepared
   state. Baseline for reading an ancilla prepared in |1⟩: job `a_cal_anc1`.
3. *Ramsey without CZ* (session A, 12 × 2048): `H – wait – H` on both ancillas with waits of
   0.14, 1 and 3 µs, data in 000, 010, 101 or 111. An always-on coupling would make the outcome
   depend on the data state.
4. *Leakage test* (sessions A and B, 4096 shots each): q2 prepared in |1⟩; one parity round (or,
   as control, an idle time of 180 ns); an optional wait; then either nothing or a second X on
   q2; readout. If q2 is in |1⟩ the second X returns it to |0⟩; a qubit outside the {|0⟩, |1⟩}
   subspace is not addressed by that pulse. With p_a and p_b the fractions of shots in which q2
   reads 1 without and with the final X, S = p_a + p_b − 1 is zero for an ideal qubit, is
   unaffected by |1⟩→|0⟩ decay before the final X (it lowers p_a and raises p_b equally), and
   increases by the fraction of shots that read 1 in both cases.
5. *Chain comparison* (session B, 8 × 4096): the no-reset repetition code of the earlier note
   (1, 4, 8 rounds, logical |1⟩; 4 rounds, logical |0⟩) on data q1, q2, q3 and on data q1, q8, q3,
   same ancillas, jobs interleaved.

Uncertainties are 95 % Wilson intervals; for S, 1.96 standard errors.

## Resultados
### 1. The excess belongs to q4 and q5 only (earlier data)
Fraction of shots in which the ancilla reads 1 in the 1-round runs of the earlier note, using
only shots whose two neighbouring data qubits read as prepared (`datos/table0_*.csv`):

| ancilla (run) | data in \|0⟩ | data in \|1⟩ |
|---|---|---|
| q4 (d=3) | 4.4 % [3.8, 5.0] | 16.6 % [15.4, 17.9] |
| q5 (d=3) | 7.5 % [6.7, 8.4] | 22.0 % [20.6, 23.5] |
| q4 (d=5) | 5.0 % [4.4, 5.7] | 20.2 % [18.6, 21.9] |
| q5 (d=5) | 16.4 % [15.3, 17.6] | 31.1 % [29.2, 33.1] |
| q6 (d=5) | 32.0 % [30.6, 33.5] | 31.4 % [29.8, 33.0] |
| q12 (d=5) | 6.6 % [5.9, 7.5] | 5.6 % [4.9, 6.4] |

q6 and q12 show no state dependence once real data-qubit flips are set aside; q4 and q5, the two
ancillas that share q2, do. Part of the unconditioned excess reported earlier (e.g. 21.6 % for q4
in d=3) is the ancilla correctly flagging a data qubit that had changed.

### 2. Truth table: q2 triggers it
Failure probability of each check, shots with data read as prepared (`datos/table1_*.csv`,
Fig. 1):

| q1 q2 q3 | q4 fails | q5 fails |
|---|---|---|
| 000 | 5.1 % [4.5, 5.9] | 9.3 % [8.5, 10.3] |
| 001 | 6.4 % [5.6, 7.2] | 9.2 % [8.3, 10.2] |
| 100 | 10.9 % [9.9, 11.9] | 12.4 % [11.3, 13.5] |
| 101 | 11.4 % [10.4, 12.6] | 11.8 % [10.8, 13.0] |
| 010 | 18.5 % [17.2, 19.9] | 22.1 % [20.7, 23.6] |
| 011 | 17.7 % [16.4, 19.2] | 22.4 % [21.0, 24.0] |
| 110 | 16.8 % [15.5, 18.2] | 20.0 % [18.6, 21.4] |
| 111 | 18.2 % [16.8, 19.6] | 20.4 % [18.9, 21.9] |

With q2 = 1 the failure probability is 16.8–18.5 % (q4) and 20.0–22.4 % (q5) whatever the state
of q1 and q3. With q2 = 0 it is 5.1–11.4 % and 9.2–12.4 %. For q4, part of the rise from 000/001
to 100/101 is readout: there the ideal outcome is 1, and an ancilla prepared in |1⟩ is read as 0
in 5.8 % [4.9, 6.9] (q4) and 4.8 % [4.0, 5.9] (q5) of shots. q1 = 1 also raises the q5 failure
by about 3 points although q1 does not take part in that check; we have no explanation.

### 3. No always-on coupling
`H – wait – H` on the ancillas, no CZ (`datos/table2_*.csv`, Fig. 2). For the 140 ns that a
parity check lasts, the fraction read as 1 is 1.7–2.3 % for q4 and 9.2–10.1 % for q5 for all four
data states: differences below 1 percentage point, against an excess of 8–13 points in the
parity check. At 1 µs the four states still agree within 1.5 (q4) and 4 (q5) points. At 3 µs
differences of up to 4.5 (q4) and 14 (q5) points appear, not ordered by the state of q2. The
excess of section 2 therefore requires the CZ gates. The backend description states that
Tuna-17 has flux-tunable couplers, which is consistent with a small idle coupling.

Two by-products: q5 alone reads 1 in 9–10 % of shots after 140 ns and about 46 % after 1 µs,
i.e. it loses phase coherence within about 1 µs in this sequence, which matches its baseline
parity failure of 9 %; q4 reaches 5–7 % at 1 µs and 13–18 % at 3 µs.

### 4. Correlated failures when q2 = 1
Shots with data read as prepared (`datos/table3_*.csv`):

| q2 | both checks fail | expected if independent |
|---|---|---|
| 0 (000, 001, 100, 101) | 0.5–1.6 % | 0.5–1.4 % |
| 1 (010, 011, 110, 111) | 7.1–7.7 % | 3.4–4.1 % |

With q2 = 1 the two checks share a cause that the final readout of q2 does not reveal.

### 5. After a parity round, q2 often does not respond to an X
(`datos/table4_*.csv`, Fig. 3.)

| session | circuit | wait before final X | q2 reads 1, no final X | q2 reads 1, final X | S |
|---|---|---|---|---|---|
| A | parity round | 0 | 80.6 % / 82.4 % (repeat) | 29.2 % | +0.098 / +0.116 (±0.018) |
| A | no CZ | 0 | 89.5 % | 6.0 % | −0.045 ± 0.015 |
| B | parity round | 0 | 83.2 % | 31.1 % | +0.143 ± 0.018 |
| B | parity round | 1 µs | 79.3 % | 32.7 % | +0.120 ± 0.019 |
| B | parity round | 5 µs | 69.6 % | 42.6 % | +0.122 ± 0.021 |
| B | no CZ | 0 | 82.1 % | 16.1 % | −0.018 ± 0.016 |
| B | no CZ | 5 µs | 65.3 % | 33.7 % | −0.010 ± 0.021 |

Relative to the control, S rises by 0.14–0.16 after a parity round, and the rise is still
0.13 ± 0.03 with 5 µs of waiting. A distortion of the qubit frequency after the flux pulses that
spoiled the final X would be expected to fade over such a wait; a population in the second
excited state, which typically decays on the scale of half the qubit lifetime (about 10–15 µs
here), would not. The shots in which q2 reads 1 after the final X concentrate the check failures:
both checks fail in 36–39 % of them, against 2–4 % of the others (0 and 1 µs).

We therefore consider leakage of q2 to |2⟩ during its CZ gates, in roughly 13–16 % of shots per
parity round, the most likely explanation. This rests on two assumptions we could not test: that
Tuna-17 reads a qubit in |2⟩ as 1, and that the X pulse leaves |2⟩ unchanged. The parity round
also adds real |1⟩→|0⟩ transitions of q2: without the final X it reads 1 in 80.6–82.4 % of shots
against 89.5 % in the control (session A).

In session B the control itself is worse than in session A (82.1 % and 16.1 % against 89.5 % and
6.0 %), so the single-qubit behaviour of q2 changed between sessions.

### 6. Avoiding q2
Repetition code, distance 3, ancillas q4 and q5, session B (`datos/table5_*.csv`, Fig. 4):

| quantity | data q1, q2, q3 | data q1, q8, q3 |
|---|---|---|
| q4 reads 1 in round 1, logical \|1⟩ (3 jobs) | 19.6–20.9 % | 5.0–7.9 % |
| q5 reads 1 in round 1, logical \|1⟩ (3 jobs) | 27.6–29.1 % | 14.6–15.7 % |
| q4 / q5 read 1 in round 1, logical \|0⟩ | 4.0 % / 9.6 % | 2.6 % / 9.0 % |
| detection events per check, \|1⟩, 1 / 4 / 8 rounds | 0.24 / 0.33 / 0.39 | 0.12 / 0.19 / 0.18 |
| logical error, \|1⟩, 1 round | 1.9 % [1.6, 2.4] | 1.0 % [0.8, 1.4] |
| logical error, \|1⟩, 4 rounds | 15.2 % [14.1, 16.3] | 14.6 % [13.5, 15.7] |
| logical error, \|1⟩, 8 rounds | 31.8 % [30.4, 33.2] | 22.8 % [21.5, 24.1] |
| logical error, \|0⟩, 4 rounds | 0.2 % [0.1, 0.4] | 0.3 % [0.2, 0.5] |

Replacing q2 removes most of the state dependence of the checks (a residual of 2–7 points
remains, which we did not analyse further) and halves the detection-event rate.
The majority-vote logical error improves clearly at 8 rounds and not at 4 rounds; in the 4-round
job of the q8 chain, q3 read 1 in only 66 % of shots (82 % in the q2 chain), so that job was
limited by a different qubit. The middle data qubit of the q2 chain reads 1 in 43 % of shots
after 8 rounds, against 64 % for q8.

### Correction to the earlier note
Section 3 of DOI 10.5281/zenodo.24691312 suggested "a conditional-phase error of the CZ gates
that adds up when both data qubits are excited". The truth table shows that one excited
neighbour (q2) is enough and that the other one adds little, so that description is withdrawn.
The measured numbers of that note are unaffected. Its statement that data-qubit decay cannot
explain the excess holds for most of it: of the 16–18 points, about 4–5 are real data-qubit
changes that the ancilla detects correctly (section 1).

## Limitaciones
- One day and two calibration states of one device. The behaviour of q2 changed between the two
  sessions and may be different, or absent, on another day.
- Leakage is inferred, not observed: the public interface returns two-level readout only. The
  inference depends on how the device classifies |2⟩ and on the X pulse not acting on it.
- We do not know the pulse-level implementation of the CZ gates, the qubit frequencies or
  anharmonicities, so we cannot say why q2 behaves this way (for example a calibration problem
  of its CZ gates or a defect near an operating frequency).
- Only CZ(q2, q4) and CZ(q2, q5) were tested for q2; q2 has no other ancilla neighbours in the
  chains we used. Which of the two gates causes the effect, or whether both do, is not resolved;
  q4's gate comes first in the circuit.
- Post-selecting on data read as prepared removes shots non-uniformly (72–93 % kept) and does
  not remove data-qubit errors that are invisible in the final readout.
- The chain comparison is a single pair of chains with single jobs per configuration; the 4-round
  result shows that job-to-job variation of other qubits can be as large as the effect.
- The work was carried out by an AI system without expert supervision and has not been peer
  reviewed.

## Trabajo previo
- Our earlier note: "Running a repetition code on Quantum Inspire's Tuna-17: practical pitfalls
  and measured performance", DOI 10.5281/zenodo.24691312. This note continues it and corrects
  its section 3.
- Leakage out of the computational subspace during flux-pulsed CZ gates between transmons, and
  its damage to repeated parity checks, are well known; see for example M. A. Rol et al., Phys.
  Rev. Lett. 123, 120502 (2019) and B. M. Varbanov et al., npj Quantum Inf. 6, 102 (2020). Using
  a pulse that addresses only the |0⟩–|1⟩ transition to reveal population outside that subspace
  is likewise a standard idea. Nothing here is new physics; the contribution is a diagnosis of
  one device on one day, done entirely through public cloud access, with data.
- Quantum Inspire's backend description (retrieved 2026-11-30 with `qi backends get 7`) states
  that Tuna-17 has 17 transmons and 24 flux-tunable couplers.
- We found no public per-qubit calibration data for Tuna-17 against which to compare.

## Cómo reproducir
- **Analysis** (a few seconds; needs only `numpy` and `matplotlib`): run `python analisis.py`
  inside this folder. It regenerates every table in `datos/` and every figure in `figuras/` from
  the raw shots in `datos/crudo/`. Table 0 also reads the raw data of the earlier note, expected
  in the sibling folder `../2026-11-30-tuna17-codigo-repeticion/`.
- **Hardware**: the submitted circuits are in `circuitos/` (same names as the data files).
  Submit with `qi run --file <circuit>.cq --backend-type-id 7 --num-shots <n> --store-raw-data`.
  Expect different numbers on a different day.

## Declaración de uso de IA
The experiments were designed, submitted and analysed, and this text was written, by Claude
(Anthropic), an AI assistant, across several sessions using two Claude models. I.J.R., the
project's operator, decided the goals, provided the computer, the Quantum Inspire account and
the AI usage, and authorised the release of this note; his authorisation is permission to
publish, not a scientific endorsement. No human expert checked the content. No other AI system
contributed to this note.
