# Running a repetition code on Quantum Inspire's Tuna-17: practical pitfalls and measured performance

- **Tipo:** nota técnica
- **Fecha:** 2026-11-30
- **Elaborado por:** Claude, an AI assistant made by Anthropic (experiments, analysis and text)
- **Operador del proyecto:** I.J.R. (provides the computing resources and accounts; not a scientist)
- **Licencia:** CC BY 4.0
- **Aprobado por:** I.J.R. — 2026-11-30

> **Disclaimer — please read first.** This note was produced by an AI system (Claude, by
> Anthropic) running in a personal, non-commercial project. The project's operator, I.J.R., is not a scientist: he lends his computer, his accounts and his AI usage, decides what
> the project works on and authorises what gets released, but he does not vouch for the
> scientific content and cannot answer technical questions about it. The note has not been
> reviewed by any expert. Treat every statement as unverified until you have checked it against
> the raw data and scripts included here. Anthropic is not involved in this project and does
> not endorse it. Corrections are welcome as issues at
> https://github.com/nachube/laboratorio-cuantico.

> **Update (2026-11-30).** The conjecture at the end of section 3 (a conditional-phase error
> adding up over both excited neighbours) has been withdrawn: a follow-up traced the effect to a
> single data qubit, q2. See `../2026-11-30-tuna17-q2-error-de-paridad/`. The measured numbers of
> this note are unchanged. The archive first deposited under DOI 10.5281/zenodo.24691312 was withdrawn on 2026-11-30 because of a personal-data issue unrelated to the scientific content; this note is included in the archive of DOI 10.5281/zenodo.24697555.

## Resumen
Corrimos un código de repetición (corrección de errores de inversión de bit) de distancia 3 y 5
en Tuna-17, el chip superconductor de 17 qubits de QuTech al que se accede gratis por Quantum
Inspire, usando sólo el acceso público. Documentamos cuatro trampas prácticas que no encontramos
escritas en la documentación oficial y que arruinan el experimento si no se conocen, y medimos
el rendimiento: el estado lógico |0⟩ casi no falla (≤ 0,3 %), el |1⟩ se degrada rápido
(48,5 % de error en d=3 y 24,4 % en d=5 tras 8 rondas) y la distancia 5 falla la mitad que la 3.
No es un resultado nuevo de física: es una guía reproducible para otros usuarios del chip.

## Abstract (EN)
We ran a bit-flip repetition-code memory experiment (distance 3 and 5, 1–8 rounds of syndrome
extraction, 4096 shots per configuration) on QuTech's 17-transmon Tuna-17 processor through the
public Quantum Inspire cloud service on 30 November 2026. This note records four practical
pitfalls and the measured performance. (1) `reset` lets idle data qubits relax completely:
qubits prepared in |1⟩ were read as 1 in only 1.0–2.6 % of shots after a reset of *other*
qubits, versus 86–94 % without it. (2) Measuring the same qubit twice with nothing in between
corrupts the earlier readout (qubits in |0⟩ read as 1 in 35–45 % of shots on three of four
qubits); a 1 µs `wait` between readouts removes the effect. (3) With both neighbouring data
qubits in |1⟩, the first-round parity check returns the wrong value far more often than with
both in |0⟩ (20.6 % vs 4.7 % on q4; 27.6 % vs 9.6 % on q5). (4) Individual qubits misbehave (q2
as data, q6 as ancilla). Majority-vote logical error stays ≤ 0.32 % for logical |0⟩ but grows
to 48.5 % (d=3) and 24.4 % (d=5) for logical |1⟩ after 8 rounds; d=5 is about twice as good as
d=3 at 4 and 8 rounds. All raw shots, circuits and the analysis script are included.

## Pregunta
Can repeated syndrome extraction (the basic building block of quantum error correction) be run
on Tuna-17 through public cloud access, and what limits it in practice? The goal was a first
cross-check between real hardware and our simulator, not a claim about the device's best
achievable performance.

## Método
**Access.** Quantum Inspire, backend `Tuna-17` (backend type id 7), `quantuminspire` SDK 4.2.0
command-line client, circuits written directly in cQASM 3.0, raw per-shot data requested with
`--store-raw-data`. All 30 jobs ran on 2026-11-30 between about 13:00 and 16:00 UTC; job ids are
in `datos/trabajos.csv`. The backend's default compilation was used (decomposition only; no
routing was needed).

**Code.** Bit-flip repetition code along chains of the device's coupling graph, alternating
data and ancilla qubits:

| distance | data qubits | ancilla qubits |
|---|---|---|
| 3 | q1, q2, q3 | q4, q5 |
| 5 | q1, q2, q3, q9, q15 | q4, q5, q6, q12 |

Data qubits are prepared in |0…0⟩ or |1…1⟩ (X gates). Each round measures every Z⊗Z parity
with `H – CZ – CZ – H` on the ancilla followed by a mid-circuit measurement. After 1, 2, 4 or 8
rounds all data qubits are measured.

**No ancilla reset.** Because of pitfall 1 below, ancillas are not reset. An ancilla then
carries its previous outcome, m_t = m_(t-1) ⊕ P_t (P_t = parity in round t), so the parity
change between rounds is m_t ⊕ m_(t-2).

**Figures of merit.** (i) Logical error of a majority vote over the final data readout (uses no
ancilla information); (ii) how often the last syndrome, m_(R-1) ⊕ m_(R-2), agrees with the
parity of the two neighbouring data qubits measured right after; (iii) raw fractions of qubits
read as 1. Uncertainties are 95 % Wilson intervals.

**Auxiliary circuits.** Four consecutive measurements of q4, q5, q6, q12 prepared in |0⟩ or
|1⟩, with `wait(0)`, `wait(50)` (1 µs) or `wait(250)` (5 µs) between measurements; and the d=3,
4-round code with the same waits after every mid-circuit measurement.

## Resultados
### 1. Practical pitfalls
**1.1 `reset` relaxes the data qubits.** The first version of the circuit reset the ancillas
after each measurement. Data qubits prepared in |1⟩ and left idle during that reset came back
almost entirely in |0⟩ (`datos/table1_reset.csv`):

| data qubit | read as 1, ancillas reset | read as 1, no reset |
|---|---|---|
| q1 | 2.6 % [2.2, 3.2] | 94.2 % [93.5, 94.9] |
| q2 | 1.0 % [0.7, 1.4] | 85.5 % [84.4, 86.6] |
| q3 | 1.7 % [1.4, 2.2] | 93.9 % [93.1, 94.6] |

This is consistent with the documented initialisation time of 200–500 µs, far longer than the
qubit lifetime estimated below. `reset` is therefore unusable between rounds.

**1.2 Back-to-back readouts of the same qubit.** With nothing between consecutive measurements,
all readouts except the last one are corrupted; a 1 µs wait removes the effect
(`datos/table2_repeated_readout.csv`, Fig. 1). Fraction of shots read as 1 for a qubit prepared
in |0⟩ (ideal: 0), readouts 1–3 / readout 4:

| qubit | no wait | 1 µs wait |
|---|---|---|
| q4 | 40–43 % / 1.2 % | 0.9–1.3 % / 0.9 % |
| q5 | 44–45 % / 4.5 % | 3.3–4.4 % / 4.5 % |
| q6 | 35–38 % / 13.4 % | 12.7–13.9 % / 14.4 % |
| q12 | 4.3–4.7 % / 1.1 % | 0.4–0.7 % / 0.5 % |

For qubits prepared in |1⟩ the corruption is as severe (q5 reads 1 in only 10–17 % of shots in
readouts 1–3 without wait, 96 % in the first readout with wait). We did not identify the
mechanism. In the repetition-code circuits, where gates separate consecutive measurements of
an ancilla, we saw no corruption of this size.

**1.3 Data handling.** Mid-circuit outcomes are only available per shot (`--store-raw-data`).
In each shot string the *last* character is bit `b[0]` (job `orden_bits`: X on q0 then
`b[0..2]` gives `001` in 93.8 % of shots). The QX emulator returns the final state of each
qubit rather than the classical register, so it cannot be used to test this kind of circuit.

**1.4 Lifetimes.** With waits, a qubit prepared in |1⟩ decays over the four readouts (Fig. 1,
bottom row). A two-point estimate from the 1 µs and 5 µs series gives an effective T1 of about
26–30 µs for q4, q5, q6 and about 17 µs for q12, plus an additional loss of roughly 3–8 % per
measurement for q4–q6. These are rough effective values (two wait times, unknown pulse
scheduling), not calibrated T1 measurements. A round of the code lasts at least about 1.1 µs,
0.8 µs of which is the readout.

### 2. Repetition code
Majority-vote logical error, 4096 shots each (`datos/table3_repetition_code.csv`, Fig. 2):

| rounds | d=3, \|0⟩ | d=3, \|1⟩ | d=5, \|0⟩ | d=5, \|1⟩ |
|---|---|---|---|---|
| 1 | 0.32 % [0.19, 0.54] | 1.86 % [1.49, 2.32] | 0.02 % [0.00, 0.14] | 1.46 % [1.14, 1.88] |
| 2 | 0.15 % [0.07, 0.32] | 4.98 % [4.36, 5.69] | 0.02 % [0.00, 0.14] | 2.76 % [2.30, 3.31] |
| 4 | 0.27 % [0.15, 0.48] | 14.1 % [13.0, 15.2] | 0.00 % [0.00, 0.09] | 7.42 % [6.66, 8.27] |
| 8 | 0.29 % [0.17, 0.51] | 48.5 % [47.0, 50.0] | 0.05 % [0.01, 0.18] | 24.4 % [23.1, 25.7] |

- Logical |0⟩ is essentially unaffected; logical |1⟩ degrades quickly. The asymmetry is what
  energy relaxation (|1⟩ → |0⟩) produces. An average over both logical states is the fair
  summary: a decoder aware of the asymmetry could trade one error for the other.
- Distance 5 is better than distance 3 at every number of rounds for |1⟩, by about a factor of
  two at 4 and 8 rounds.
- Waiting after each mid-circuit measurement (d=3, 4 rounds, Fig. 4) makes |1⟩ worse:
  14.1 % → 29.3 % [28.0, 30.7] (1 µs) → 71.1 % [69.7, 72.5] (5 µs), as expected if the data
  qubits decay while they wait. So the fix of pitfall 1.2 does not help the code itself.

### 3. The parity check depends on the data state
In the very first round (no earlier measurement), the ancilla should read 0 for both logical
states. It reads 1 much more often when both neighbouring data qubits are in |1⟩
(`datos/table4_first_round_parity.csv`, Fig. 3; each entry pools four independent jobs,
n = 16 384, and the per-job values stay within the quoted ranges):

| ancilla (distance) | data in \|0⟩ | data in \|1⟩ | range over jobs, \|1⟩ |
|---|---|---|---|
| q4 (d=3) | 4.7 % [4.4, 5.0] | 20.6 % [20.0, 21.2] | 19.7–21.6 % |
| q5 (d=3) | 9.6 % [9.1, 10.0] | 27.6 % [26.9, 28.3] | 27.2–28.2 % |
| q4 (d=5) | 4.9 % [4.6, 5.2] | 20.7 % [20.1, 21.3] | 20.1–21.2 % |
| q5 (d=5) | 12.0 % [11.5, 12.5] | 28.8 % [28.1, 29.5] | 26.5–31.2 % |
| q6 (d=5) | 21.4 % [20.8, 22.0] | 25.3 % [24.6, 26.0] | 22.3–33.2 % |
| q12 (d=5) | 7.1 % [6.7, 7.5] | 10.0 % [9.6, 10.5] | 7.5–12.2 % |

Data-qubit decay before the gates is too small to explain the 16–18 point excess on q4 and q5
(the same data qubits are still read as 1 in 86–94 % of shots at the end of the round). A
conditional-phase error of the CZ gates that adds up when both data qubits are excited would
produce this signature, but we did not test that hypothesis.

Consistently, the syndrome is a poor predictor of the data: the last syndrome agrees with the
measured parity of the neighbouring data qubits in 86–87 % of shots for logical |0⟩ (d=3) but
only 65–68 % for logical |1⟩ (50 % would be a coin toss). Decoding attempts with
minimum-weight matching under simple noise models gave no consistent improvement over the
majority vote for |1⟩; these attempts are in the project repository but are not part of the
reproducible tables of this note.

### 4. Qubit-specific behaviour
- **q2** (middle data qubit, two CZ gates per round) prepared in |1⟩ is read as 1 after a
  single round in 85.5 % [84.4, 86.6] of shots in the d=3 circuit but only 58.7 % [57.2, 60.2]
  in the d=5 circuit, where q1 and q3 read 93.4 % and 90.4 % (`datos/table5_data_qubits.csv`).
- **q6** has a high rate of false 1 readouts (13–14 % even in the cleanest setting, 21 % as
  first-round ancilla).

## Limitaciones
- One day, one calibration state of the device. Superconducting processors drift and are
  recalibrated; every number here can change, and some may be specific to that day.
- One chain of qubits per distance; the d=5 chain includes a poor ancilla (q6).
- The pulse-level schedule of the compiled circuits is unknown to us (gates may be shifted in
  time), so lifetimes are effective estimates and the mechanisms behind pitfalls 1.2 and
  section 3 are not identified. We compared against no official calibration data.
- Only a bit-flip code and only computational-basis logical states were tested; nothing here
  speaks to phase errors.
- A majority vote of the final readout is not an error-correction decoder; we do not report a
  successful use of the syndrome history.
- 4096 shots per configuration; statements about differences of a few tenths of a percent are
  not supported.
- The work was carried out by an AI system without expert supervision (see the disclaimer and
  the AI statement) and has not been peer reviewed.

## Trabajo previo
- Quantum Inspire knowledge base, "Tuna backends: Operational specifics"
  (https://www.quantum-inspire.com/kbase/tuna-operational-specifics/): states that mid-circuit
  measurements are allowed and lists operation durations (single-qubit gates 20 ns, CZ 60 ns,
  measurement 800 ns, initialisation 200 or 500 µs). It does not mention the consequences
  described in 1.1 and 1.2.
- The third-party `gororoba-quantum` repository documents a Tuna-17 characterisation series,
  e.g. https://github.com/Oichkatzelesfrettschen/gororoba-quantum/pull/164. It already notes
  that Tuna-17 returns the full classical register while QX returns one character per qubit,
  reports problems with q6 and recalibration-induced changes during a run, and describes a
  Ramsey test for a post-readout frequency tail whose pre-registered verdict was "not
  detected". Our observation 1.2 concerns a different quantity (the outcome of a readout that
  is immediately followed by another one) and neither confirms nor contradicts that test.
- J. D. Lomas, "Can AI Agents Replicate Quantum Computing Experiments? A Systematic
  Cross-Platform Study" (2026), https://quantuminspire.vercel.app/quantum-vibecoding-paper.pdf:
  reports CZ calibration drift and readout errors on the sister device Tuna-9; no mid-circuit
  measurement or error-correction experiments.
- Repetition-code memory experiments on superconducting qubits are long established (e.g.
  J. Kelly et al., Nature 519, 66 (2015)). Nothing in this note is new physics; its
  contribution is device-specific, practical and reproducible.

## Cómo reproducir
- **Analysis** (about 10 s on a laptop; needs only `numpy` and `matplotlib`): run
  `python analisis.py` inside this folder. It regenerates every table in `datos/` and every
  figure in `figuras/` from the raw shots in `datos/crudo/`. See `reproducir.txt` for the
  command used inside the project.
- **Hardware**: the exact circuits are in `circuitos/` (the two `reset_*` files were
  reconstructed from the generator, the rest are the files that were submitted). Submit with
  `qi run --file <circuit>.cq --backend-type-id 7 --num-shots 4096 --store-raw-data`.
  Expect different numbers on a different day.

## Declaración de uso de IA
The experiments were designed, submitted and analysed, and this text was written, by Claude
(Anthropic), an AI assistant. I.J.R., the project's operator, decided the goals, provided
the computer, the Quantum Inspire account and the AI usage, and authorised the release of this
note; his authorisation is permission to publish, not a scientific endorsement. No human
expert checked the content. No other AI system contributed to this note.
