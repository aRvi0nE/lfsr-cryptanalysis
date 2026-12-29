# Algebraic Cryptanalysis of a Single-LFSR Stream Cipher

A computational study of linear complexity, partial known-plaintext reconstruction, and constrained solution-space search over GF(2).

## Abstract

A linear feedback shift register (LFSR) can generate long deterministic binary sequences from a small internal state, but its linear structure makes it unsuitable as a standalone cryptographic keystream generator. This project investigates that weakness by implementing a configurable LFSR cipher, reconstructing feedback recurrences using Gaussian elimination over GF(2), and measuring recovery when the available observations do not uniquely determine the recurrence.

Two main experiments were performed. The first evaluated **145,332 register/state configurations** at nominal lengths of 2–20 bits to study their effective linear complexity. The observations agree with an exact counting model: approximately half of sufficiently large randomly configured registers have a lower effective complexity than their physical size, with a mean deficit approaching one bit. The second evaluated **1,800 independently sampled cipher configurations** at lengths of 21–32 bits using a fixed candidate budget and a public PDF as a controlled test case. All 900 configurations at lengths 21–26 were recovered at a keyword threshold of two; recovery decreased to 47.33% at length 27 and 0% at length 32. Raising the threshold from one to two eliminated all 55 observed false acceptances, with only a modest increase in measured mean search time.

The study demonstrates the difference between nominal register size, effective sequence complexity, uncertainty after partial observation, and practical recovery under a finite computational budget. This is an educational investigation of a deliberately insecure cipher, not an attack on AES or a modern production cryptosystem.

## Contents

- [1. Objectives and experimental model](#1-objectives-and-experimental-model)
- [2. Mathematical foundations](#2-mathematical-foundations)
- [3. Implementation](#3-implementation)
- [4. Experiment I — linear complexity](#4-experiment-i--linear-complexity)
- [5. Experiment II — threshold pilot](#5-experiment-ii--threshold-pilot)
- [6. Experiment III — register length and threshold](#6-experiment-iii--register-length-and-threshold)
- [7. Discussion and limitations](#7-discussion-and-limitations)
- [8. Conclusions](#8-conclusions)
- [9. Repository structure and reproduction](#9-repository-structure-and-reproduction)
- [References](#references)

## 1. Objectives and experimental model

The project addresses four questions:

1. How often does a nominally $`n`$-bit LFSR generate a sequence with linear complexity $`L\lt n`$?
2. What can be determined from the finite keystream prefix associated with a predictable file header?
3. When the recurrence equations admit multiple solutions, how do register size and a fixed search budget affect exact plaintext recovery?
4. How does a heuristic acceptance threshold affect erroneous acceptance and search time?

### Threat model

The implementation assumes a single binary LFSR that is XORed directly with a file. The file type is known, but the original file contents and true cipher configuration are not provided to the reconstruction methods. The Gaussian demonstration attempts to infer a recurrence length; in the underdetermined experiments the nominal register length is supplied.

The test file is a public PDF, whose first five bytes are the predictable signature `%PDF-`. This provides a **partial known-plaintext assumption**, rather than a strictly ciphertext-only model. Only those five bytes are assumed known at fixed positions. Additional PDF structural keywords are used as a plausibility score, not as known plaintext at preassigned offsets.

The original file is available to the simulation harness solely to create controlled ciphertext instances and to assess accepted candidates by exact byte-for-byte comparison. A candidate is not selected by comparing it against the original file.

## 2. Mathematical foundations

### 2.1 Linear feedback shift registers

Consider a binary register of nominal length $`n`$, with initial state

```math
\mathbf{s}_0=(s_0,s_1,\ldots,s_{n-1})
```

and feedback coefficients $`\mathbf{c}=(c_0,\ldots,c_{n-1})`$. All entries belong to $`\mathrm{GF}(2)=\lbrace 0,1\rbrace`$, where addition is XOR and multiplication of individual bits is AND.

With the convention used in this implementation, the first state bit is emitted at each clock, the state shifts, and the next bit is the linear feedback:

```math
s_{t+n}=\bigoplus_{j=0}^{n-1} c_j s_{t+j}.
```

The corresponding characteristic polynomial is

```math
f(x)=x^n+\sum_{j=0}^{n-1}c_jx^j.
```

This project allows all binary coefficient configurations, including those with zero constant term. The initial state, however, must be nonzero. The illustrative cipher is not restricted to primitive polynomials or maximal-period sequences.

For encryption, the output bits are packed into bytes, most significant bit first. If $`P`$ is the plaintext, $`K`$ the keystream and $`C`$ the ciphertext, then

```math
C=P\oplus K,\qquad P=C\oplus K.
```

Applying the same keystream twice therefore recovers the original data. Correct implementation of that operation does not imply cryptographic security.

### 2.2 Linear complexity and finite observations

The **linear complexity** $`L`$ of an infinite binary sequence is the length of the shortest LFSR capable of producing it. It is a property of the sequence, not necessarily of its generating hardware configuration.

For a sequence produced by an $`n`$-bit register, $`L\le n`$. Classical shift-register synthesis theory establishes that a sufficient prefix of a sequence of complexity $`L`$ determines its minimal recurrence; $`2L`$ consecutive bits suffice under the noiseless sequence model [1].

The implementation constructs a system of linear recurrence equations from consecutive inferred keystream bits and solves it over GF(2). Gaussian elimination determines the rank and, where unique, the recurrence coefficients. If the true complexity does not exceed 20, the 40-bit header prefix contains enough bits for minimal recurrence reconstruction in principle. A recurrence fitted to a finite prefix does not by itself prove that it extrapolates correctly when the true complexity is unknown and may exceed this bound.

### 2.3 Underdetermined systems

Let $`A\mathbf{c}=\mathbf{b}`$ be a consistent recurrence system over GF(2). If $`r=\mathrm{rank}(A)`$, then the rank–nullity theorem gives

```math
d=\dim\ker(A)=n-r.
```

The solutions form an affine space:

```math
\left\lbrace \mathbf{c}_p+\mathbf{v}:\mathbf{v}\in\ker(A)\right\rbrace,
```

where $`\mathbf{c}_p`$ is one particular solution. Its cardinality is

```math
M=2^d.
```

This distinguishes **information determined by the observations** from the remaining uncertainty. In the 40-bit experiment, there are $`40-n`$ recurrence equations at a given nominal register length. In the full-row-rank case, their nullity is $`2n-40`$ for $`n\gt 20`$. Rank deficiencies can increase it further.

The project studies the empirical behavior of this solution space under bounded sampling and heuristic PDF validation. It does not claim that a compatible coefficient vector is necessarily the original vector: distinct feedback configurations may generate identical sequences.

## 3. Implementation

The project contains separate reusable components and experimental drivers.

| Component | Purpose |
| --- | --- |
| [cipher.py](src/lfsr_breaker/cipher.py) | Reference bit-by-bit LFSR and an optimized Numba-backed XOR implementation. |
| [gf2.py](src/lfsr_breaker/gf2.py) | Gaussian elimination, batched rank calculation, reduced row echelon form, particular solutions and nullspace bases over GF(2). |
| [gaussian_attack.py](src/lfsr_breaker/attacks/gaussian_attack.py) | Reconstruction from the finite header-derived observations and recurrence validation. |
| [nullspace_attack.py](src/lfsr_breaker/attacks/nullspace_attack.py) | Underdetermined reconstruction demonstration and PDF keyword scoring. |
| [complexity_study.py](experiments/complexity_study.py) | Vectorized complexity experiment using NumPy. |
| [threshold_study.py](experiments/threshold_study.py) | Single-register-length threshold pilot and shared threshold evaluation. |
| [parallel_threshold_study.py](experiments/parallel_threshold_study.py) | Parallel controlled experiments, bounded candidate sampling and incremental CSV output. |
| [report_plots.py](reporting/report_plots.py) | Generates the five report figures from the recorded CSVs without rerunning the experiments. |

The initial implementation was kept readable as a reference. For file-scale simulations, the optimized cipher packs the register state and feedback coefficients into machine integers and uses Numba to avoid the overhead of Python's per-bit loops. Its output was checked against the reference implementation and by a byte-for-byte encryption/decryption round trip.

On the reported 1,184,436-byte PDF, the warmed implementation processed an encryption in approximately 0.045 s (26.60 MB/s) and a decryption in approximately 0.046 s (25.51 MB/s). These are demonstration measurements, not controlled throughput benchmarks across machines.

The linear-complexity experiment operates on batches of register configurations. The larger file-recovery experiment distributes trials across six worker processes, streams result rows to disk and caps candidates per trial to limit runtime and memory use. Each trial evaluates all thresholds on the same candidate sequence; it does not perform 27 independent searches.

## 4. Experiment I — linear complexity

### 4.1 Methodology

The first experiment isolates the sequence properties of the LFSR without encrypting a file.

- Register lengths: $`n=2,3,\ldots,20`$.
- Coefficients: uniformly sampled from the $`2^n`$ possible vectors.
- Initial states: uniformly sampled from the $`2^n-1`$ nonzero vectors.
- For $`n=2`$–$`6`$, all coefficient/state pairs are enumerated.
- For $`n=7`$–$`20`$, 10,000 independent draws per length are made, with replacement.
- Random-number generator seed: 42.
- Observations per configuration: 40 generated bits.
- Total configurations evaluated: **145,332**.

The batched recurrence matrix has $`n`$ columns and $`40-n`$ rows. Because at least $`2n`$ bits are observed for every tested $`n`$, its rank determines the effective sequence complexity $`L`$. Unique solutions are also checked against the generating coefficients.

Three statistics summarize the results:

```math
D=n-L,\qquad R=\frac{n-L}{n},\qquad I=\mathbf{1}_{L\lt n}.
```

Here $`D`$ is the absolute complexity deficit, $`R`$ the fractional reduction and $`I`$ an indicator of any reduction.

### 4.2 Exact distribution for the sampling model

The observed behavior can be explained by counting recurrence representations. The number of nominal order-$`n`$ configurations considered by the experiment is

```math
N_n=2^n(2^n-1).
```

Let $`S_\ell`$ denote the number of distinct nonzero infinite binary sequences of minimal linear complexity $`\ell`$. Every such sequence has a unique minimal monic recurrence polynomial. It can be represented at order $`n\ge\ell`$ by any monic multiple of that polynomial of degree $`n`$, giving $`2^{n-\ell}`$ representations; its first $`n`$ bits fix the corresponding initial state.

Therefore,

```math
2^n(2^n-1)=\sum_{\ell=1}^{n} S_\ell\,2^{n-\ell}.
```

Dividing by $`2^n`$ and subtracting the analogous equation at order $`n-1`$ yields $`S_\ell=2^{2\ell-1}`$. The probability distribution induced by uniform coefficient/state configurations is thus

```math
\boxed{\Pr(L=\ell\mid n)=\frac{2^{\ell-1}}{2^n-1},\qquad 1\le\ell\le n.}
```

The probability of reduced complexity is

```math
\Pr(L\lt n\mid n)=\frac{2^{n-1}-1}{2^n-1}\xrightarrow[n\to\infty]{}\frac{1}{2}.
```

The mean absolute deficit is

```math
\mathbb{E}[n-L\mid n]=1-\frac{n}{2^n-1}\xrightarrow[n\to\infty]{}1,
```

and the expected fractional reduction is $`\mathbb{E}[n-L\mid n]/n`$, approaching $`1/n`$.

These expressions apply specifically to the unrestricted coefficient and nonzero-state distribution defined above. They are not the complexity distribution of a uniformly random binary string, nor the distribution obtained by restricting the polynomial to primitive choices.

### 4.3 Results

![Figure 1 — mean complexity deficit and probability of reduced complexity versus nominal register length](figures/01_linear_complexity.svg)

*Figure 1. The black points are measured values; the gray curves are the exact expectations for the experiment's sampling model. The left panel gives absolute complexity loss in bits; the right panel gives the fraction of configurations with any reduction.*

| Register length $`n`$ | Configurations | Mean $`L`$ | $`L\lt n`$ | Mean relative reduction |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 12 | 1.667 | 33.33% | 16.67% |
| 3 | 56 | 2.429 | 42.86% | 19.05% |
| 4 | 240 | 3.267 | 46.67% | 18.33% |
| 5 | 992 | 4.161 | 48.39% | 16.77% |
| 6 | 4,032 | 5.095 | 49.21% | 15.08% |
| 7 | 10,000 | 6.034 | 50.23% | 13.80% |
| 8 | 10,000 | 7.031 | 49.11% | 12.11% |
| 9 | 10,000 | 8.021 | 50.43% | 10.88% |
| 10 | 10,000 | 9.001 | 50.75% | 9.99% |
| 11 | 10,000 | 10.015 | 49.48% | 8.96% |
| 12 | 10,000 | 10.987 | 50.49% | 8.44% |
| 13 | 10,000 | 11.989 | 50.63% | 7.78% |
| 14 | 10,000 | 13.007 | 49.89% | 7.09% |
| 15 | 10,000 | 14.004 | 50.66% | 6.64% |
| 16 | 10,000 | 15.011 | 49.67% | 6.18% |
| 17 | 10,000 | 16.004 | 49.54% | 5.86% |
| 18 | 10,000 | 16.955 | 51.74% | 5.81% |
| 19 | 10,000 | 18.000 | 49.33% | 5.26% |
| 20 | 10,000 | 19.001 | 49.49% | 5.00% |

*Values are rounded from the recorded complexity-study output. The underlying data are in [complexity_study.csv](results/complexity_study.csv).*

Two distinct conclusions follow:

- Roughly half of large randomly configured registers have **some** reduction in effective complexity.
- This does **not** mean that their complexity is reduced by half. The unconditional average reduction approaches one bit, so a nominal 20-bit register has a mean complexity of approximately 19 bits, a relative reduction of 5%.

The exhaustive small configurations agree with the counting model, while the larger samples fluctuate around it. The decline in relative reduction with nominal length is consistent with the theory, not evidence that the underlying linearity is disappearing.

## 5. Experiment II — threshold pilot

The second experiment investigates whether structural validation of candidate plaintext is sufficiently selective when a finite set of observations does not determine a unique feedback vector.

The recorded public test PDF was the 2023 update of NIST FIPS 197, *Advanced Encryption Standard (AES)* [3]. It is used solely as a file-format test specimen; the LFSR implementation does not implement AES.

Candidate plaintext is assigned a score equal to the number of distinct matching strings in a 35-entry dictionary of raw PDF structural keywords. The acceptance threshold $`T`$ specifies the minimum score. The original test PDF contains 27 of the dictionary entries. The score is a heuristic rather than a PDF parser or integrity test.

The pilot used $`n=24`$, 100 independently sampled configurations, thresholds 1–27 and randomized candidate order. All 100 configurations had nullity 8 (256 candidates). Every recovered file was validated by exact comparison with the original.

| Threshold | Correct | False acceptance | No acceptance | Mean attempts | Mean search time |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 96/100 | 4/100 | 0/100 | 95.53 | 5.340 s |
| 2–27 (each) | 100/100 | 0/100 | 0/100 | 97.36 | 5.442 s |

The first 10-trial preliminary run and the expanded 100-trial run used the same deterministic configuration sequence for their common prefix; they are not pooled as separate observations. The expanded run is the reported pilot.

A preceding single-instance demonstration at nominal length 24 had rank 16 and nullity 8. At threshold 3, it recovered the original file after 33 of the 256 candidates in approximately 1.846 s, accepting a score of 27. This was an illustrative development run, not a population estimate.

The results motivate studying larger register lengths and introducing a finite search budget. The pilot alone establishes neither a universal threshold nor recovery performance at larger lengths.

Data: [threshold_study.csv](results/threshold_study.csv).

## 6. Experiment III — register length and threshold

### 6.1 Methodology

A new controlled dataset was generated using the same public PDF, with a different simulated encryption configuration for each trial.

| Setting | Value |
| --- | --- |
| Nominal register lengths | 21–32 |
| Independent trials per length | 150 |
| Total trial configurations | 1,800 |
| Candidate cap per trial | 4,096 |
| Thresholds | Integers 1–27 |
| Recorded threshold rows | 48,600 |
| Worker processes | 6 |
| Base seed | 123 |
| CPU | AMD Ryzen 7 2700X, 8 physical cores / 16 threads |
| Environment | WSL, approximately 7.7 GiB available to the environment in total |

Candidate order is randomized, with sampling without replacement bounded by the candidate cap. Independent trial seeds are derived from the base seed, nominal length and trial index. The same candidate order is used for every threshold of a particular trial. The thresholds are paired observations, not independent samples.

The recorded search elapsed time is measured inside the threshold evaluator. It includes candidate decryption and keyword scoring, but excludes PDF loading, ciphertext construction, reconstruction-system preparation and candidate generation. The parallel implementation warms Numba before running the trials.

For any fixed $`n`$ and $`T`$, let $`N`$ be the number of trials, $`N_c`$ correct recoveries and $`N_f`$ incorrect acceptances. The metrics are

```math
\text{Recovery rate}=\frac{N_c}{N},\qquad
\text{Failure rate}=1-\frac{N_c}{N},
```

```math
\text{False acceptance per trial}=\frac{N_f}{N},\qquad
\text{False discovery proportion}=\frac{N_f}{N_c+N_f}.
```

The final quantity is undefined when no candidate is accepted. A failed trial includes either false acceptance or no acceptance within the candidate budget; it must not be interpreted as proof that no correct solution exists.

### 6.2 Recovery probability

![Figure 2 — measured recovery probability, 95% Wilson intervals and single-valid-candidate model](figures/02_recovery_probability.svg)

*Figure 2. Recovery at threshold 2 versus nominal register length. Black markers show the measured rates; the shaded region gives pointwise 95% Wilson binomial confidence intervals; the dashed curve shows a hypothetical single-valid-candidate model averaged over the actual trial budgets and solution-space sizes.*

If a trial has exactly one valid coefficient vector among $`M`$ candidates and samples $`B`$ of them uniformly without replacement, the probability of including it is $`B/M`$ (with $`B\le M`$). This is the reference model in the figure, not an assertion that every trial has a unique plaintext-equivalent representation.

For all lengths 23–32, the recorded recurrence matrices have full row rank. Some configurations at lengths 21 and 22 exhibit lower rank. Consequently the reference curve is computed from each trial's actual candidate budget and solution-space size, rather than assuming full row rank for every trial.

| Length | Correct / 150, $`T=2`$ | Recovery rate | Single-candidate model | Mean search time, $`T=2`$ |
| ---: | ---: | ---: | ---: | ---: |
| 21 | 150 | 100.00% | 99.50% | 0.098 s |
| 22 | 150 | 100.00% | 100.00% | 0.390 s |
| 23 | 150 | 100.00% | 100.00% | 1.478 s |
| 24 | 150 | 100.00% | 100.00% | 6.191 s |
| 25 | 150 | 100.00% | 100.00% | 23.508 s |
| 26 | 150 | 100.00% | 100.00% | 93.981 s |
| 27 | 71 | 47.33% | 25.00% | 182.053 s |
| 28 | 25 | 16.67% | 6.25% | 215.858 s |
| 29 | 8 | 5.33% | 1.56% | 224.370 s |
| 30 | 1 | 0.67% | 0.39% | 226.700 s |
| 31 | 1 | 0.67% | 0.10% | 230.249 s |
| 32 | 0 | 0.00% | 0.02% | 230.031 s |

All 900 trials at lengths 21–26 recovered the correct file. Recovery decreased sharply thereafter under the 4,096-candidate limit. The fully ranked nominal solution space increases fourfold with each additional register bit in this setup.

The observed recovery rates at lengths 27–29 exceed the single-candidate reference. A plausible explanation is the presence of multiple feedback vectors generating the correct sequence, consistent with the linear-complexity finding in Experiment I. The experiment measures exact plaintext recovery rather than counting all equivalent feedback vectors, so this explanation is not directly verified.

At length 32, no recovery was observed in 150 trials. This is not a proof of impossibility: a 95% Wilson interval for zero successes out of 150 extends to approximately 2.50%.

### 6.3 Computational performance

![Figure 3 — mean and median search time, interquartile range and successful-only mean](figures/03_computational_performance.svg)

*Figure 3. Search time at threshold 2, using a logarithmic vertical scale. The shaded band is the interquartile range (25th–75th percentile), not a confidence interval. The dashed square-marker line is the mean for successful trials only.*

Mean search time rises from approximately 0.10 s at length 21 to 93.98 s at length 26. Early in the range, each additional register bit increases the mean search time by roughly a factor of four, consistent with the growth of the full-row-rank solution space.

Beyond length 26, the mean time approaches a plateau of approximately 230 s per trial. This is a consequence of the fixed candidate cap and the increasing prevalence of unsuccessful trials; it does not mean that the unrestricted computational problem stops growing.

The successful-only means must be interpreted with care. At lengths 30 and 31 there is only one successful trial in each group, and at length 32 there are none. Conditional means with such small sample sizes cannot establish a typical time to successful recovery.

There were 3,769,881 candidate evaluations reported at the highest threshold over the entire experiment. Summing the per-trial search durations gives 215,236 s, or approximately 59.79 hours of **accumulated trial wall time**. The six workers overlap in time, so that sum is neither the actual elapsed duration of the entire experiment nor a CPU-time measurement.

### 6.4 False acceptance

![Figure 4 — false acceptances per all trials and per accepted trials](figures/04_false_acceptance.svg)

*Figure 4. Left: fraction of all trials that incorrectly accepted a candidate. Right: fraction of accepted trials that were incorrect. Thresholds 1 and 2 are compared; thresholds 2–27 have identical measured outcomes. The right-hand threshold-2 curve has no point at length 32 because no candidate was accepted there.*

The two denominators answer different questions. At large register lengths, correct recovery becomes uncommon, so even relatively few false acceptances can constitute a large fraction of all accepted results.

| Length | Correct at $`T=1`$ | False acceptances at $`T=1`$ | False acceptance / all trials | False discovery / accepted trials |
| ---: | ---: | ---: | ---: | ---: |
| 21 | 150 | 0 | 0.00% | 0.00% |
| 22 | 150 | 0 | 0.00% | 0.00% |
| 23 | 149 | 1 | 0.67% | 0.67% |
| 24 | 147 | 3 | 2.00% | 2.00% |
| 25 | 148 | 2 | 1.33% | 1.33% |
| 26 | 144 | 6 | 4.00% | 4.00% |
| 27 | 67 | 9 | 6.00% | 11.84% |
| 28 | 25 | 9 | 6.00% | 26.47% |
| 29 | 7 | 12 | 8.00% | 63.16% |
| 30 | 1 | 5 | 3.33% | 83.33% |
| 31 | 1 | 3 | 2.00% | 75.00% |
| 32 | 0 | 5 | 3.33% | 100.00% |

*All rows have 150 trials. Counts at $`T=2`$ are in the recovery table above; there were no observed false acceptances at that threshold.*

For example, at length 29 the threshold of one incorrectly accepts 12 of 150 trials (8%). However, only 19 trials accept any candidate, of which 12 are wrong (63.16%). At length 32, all five acceptances at threshold one are false. This distinction is crucial: a low unconditional false-acceptance rate does not necessarily mean that an accepted result is trustworthy.

### 6.5 Joint effect of register length and threshold

![Figure 5 — grayscale failure-rate and mean search-time heatmaps over register length and acceptance threshold](figures/05_parameter_heatmaps.svg)

*Figure 5. Each cell represents 150 trials at a fixed nominal register length and threshold. The left heatmap uses a linear failure-rate scale; the right uses a logarithmic time scale. Darker cells represent higher failure rates or longer mean search times.*

The heatmaps are dominated by horizontal bands because register length has a much stronger effect than threshold in this particular dataset. This lack of fine structure is an empirical finding rather than an interpolation artifact.

Every observed incorrectly accepted candidate had a score of exactly one, while every correctly accepted plaintext had a score of 27. For every recorded trial, thresholds 2–27 produced identical outcomes, attempt counts and elapsed times. The evaluator records the time at which each threshold is first satisfied on the same candidate sequence, explaining the identical higher-threshold measurements.

| Outcome | Threshold 1 | Threshold 2–27 (each) |
| --- | ---: | ---: |
| Correct recovery | 989 (54.94%) | 1,006 (55.89%) |
| False acceptance | 55 (3.06%) | 0 (0.00%) |
| Candidate budget exhausted | 756 (42.00%) | 794 (44.11%) |
| Full solution space exhausted with no acceptance | 0 | 0 |
| False discovery among accepted trials | 55/1,044 (5.27%) | 0/1,006 (0.00%) |
| Mean search time across all 1,800 trials | 115.774 s | 119.576 s |

The mean search time increases by approximately 3.28% when moving from threshold one to two. The stricter threshold eliminates every observed false acceptance and permits 17 additional exact recoveries by avoiding premature acceptance of incorrect candidates. Some formerly false-accepting trials instead exhaust their candidate budgets.

Threshold two is a useful descriptive choice for the tested PDF and dictionary. There is no evidence in this dataset that raising it further improves outcomes, but the experiment does not justify generalizing this threshold to arbitrary PDF files.

Data: [parallel_threshold_study.csv](results/parallel_threshold_study.csv).

## 7. Discussion and limitations

### What the experiments establish

The results distinguish three separate quantities: nominal register length, effective recurrence complexity and residual uncertainty under limited observation. The complexity experiment verifies a distribution for the chosen coefficient/state sampling model. The recovery experiment shows how the finite candidate cap degrades recovery as the affine solution space grows. The acceptance experiment demonstrates how prior knowledge of file format affects the reliability of the recovered output.

This is related to the broader field of algebraic cryptanalysis: cryptanalytic observations are represented by equations, and algebraic structure reduces uncertainty about a cipher's internal parameters. Research on more sophisticated LFSR-based constructions has examined nonlinear filtering and algebraic attacks [2]. The present study is much simpler, because the single register has unfiltered linear output.

### Limitations

- **Deliberately insecure model.** The conclusions apply to the implemented single-LFSR design, not AES, ChaCha20 or modern cryptographic constructions.
- **Partial known plaintext.** The five-byte file signature is assumed known; the underdetermined study also supplies the nominal register length.
- **Coefficient sampling.** Feedback vectors are unrestricted and initial states are nonzero. Using primitive polynomials or a different sampling distribution can change the complexity statistics.
- **One PDF specimen.** Algebraic constraints depend on the predictable header, whereas keyword scores and false acceptances depend on file contents, size, dictionary entries and PDF structure. Runtime also depends strongly on file size.
- **Heuristic score.** A match is a raw-byte substring test, not a syntax check, and dictionary entries can be correlated. An accepted candidate is not cryptographically authenticated.
- **Recovery definition.** Correct recovery means byte-for-byte equality of the entire test file. It is not necessarily recovery of the original feedback coefficients.
- **Finite search budget.** An unsuccessful trial can simply mean that no correct candidate was examined before the cap. A longer register is not demonstrated to be secure.
- **Finite sample sizes.** A zero observed count does not establish zero probability. The confidence bands in Figure 2 are pointwise, and the 27 thresholds are dependent within each trial.
- **Timing reproducibility.** CPU, memory, process contention, Python/library versions and file bytes affect runtime; timing and parallel row order can change on reruns. Exact package versions and the test-file hash were not recorded in the supplied materials.
- **Scope.** The project reproduces established algebraic principles and investigates their behavior in a controlled simulation. It does not claim a new general cryptanalytic algorithm.

Possible follow-up work includes evaluating the same validation metrics across additional public PDF specimens and comparing the complexity distribution under different polynomial selection rules. Neither is required to interpret the experiments performed here.

## 8. Conclusions

1. A single LFSR used directly as a keystream generator has exploitable linear structure; using a longer physical register does not necessarily give an equally complex sequence.
2. The exact counting model predicts approximately 50% of random configurations exhibit reduced complexity, with an unconditional average deficit approaching one bit. The measurements across 145,332 configurations agree with this model.
3. Under the fixed observation and candidate-budget conditions, exact recovery was consistently achieved through length 26 in the recorded trials, declining rapidly at larger lengths.
4. A keyword threshold of two eliminated all observed false acceptances in this experiment at a relatively small measured time cost. The result is conditional on the selected PDF, score and candidate distribution.
5. The plateau in computational time is explained by the finite candidate budget. It is not a bound on the difficulty of unrestricted recovery.

These experiments connect finite-field linear algebra, deterministic sequence generation, statistical estimation and controlled computational evaluation. Their value is in quantifying the behavior and limitations of a textbook cipher rather than presenting it as a production encryption system.

## 9. Repository structure and reproduction

### 9.1 Layout

```text
src/lfsr_breaker/
    cipher.py
    gf2.py
    paths.py
    attacks/
        gaussian_attack.py
        nullspace_attack.py
experiments/
    complexity_study.py
    threshold_study.py
    parallel_threshold_study.py
reporting/
    report_plots.py
data/
results/
figures/
docs/
    PROGRESS.md
    MIGRATION.md
pyproject.toml
requirements.txt
README.md
```

The reusable package is under `src/`. Experiment drivers and report generation are separate. The original and decrypted PDFs, encrypted binary, caches and virtual environment are excluded from version control. The recorded CSVs and figures should be retained to make the findings inspectable without repeating the overnight run.

### 9.2 Installation

The project was developed with Python 3.12 on WSL. Run all commands from the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

The editable installation exposes the `lfsr_breaker` package and installs NumPy, pandas, Numba and Matplotlib. For a reproducible timing environment, record the installed versions with `python -m pip freeze`.

### 9.3 Input and demonstration

Obtain the public NIST FIPS 197 (2023 update) PDF from the [official publication](https://doi.org/10.6028/NIST.FIPS.197-upd1), and place it at `data/original.pdf`. The specific specimen used for the recorded study had 1,184,436 bytes; differences in downloaded file bytes may change the score and timings.

```bash
python -m lfsr_breaker.gf2
python -m lfsr_breaker.cipher
python -m lfsr_breaker.attacks.gaussian_attack
python -m lfsr_breaker.attacks.nullspace_attack
```

These demonstration modules operate on the local teaching cipher. The cipher writes `data/encrypted.bin` and `data/decrypted.pdf` and verifies the round trip. The Gaussian demonstration reports a finite-prefix reconstruction if one is identified; the nullspace demonstration uses nominal length 24 and reports whether an accepted candidate matches the known original for verification.

### 9.4 Reproduce the figures from saved results

No PDF and no new cipher simulation are required for figure generation if the recorded complexity and parallel threshold CSVs are already available:

```bash
python -m reporting.report_plots
```

This writes the five PNG/SVG figure pairs shown throughout this report. Existing figures of the same name are overwritten.

### 9.5 Rerun the experiments (optional)

Only rerun the experiments if new data are required. The source retains the settings reported in Sections 4–6.

| Command | Output |
| --- | --- |
| `python -m experiments.complexity_study` | `results/complexity_study.csv` |
| `python -m experiments.threshold_study` | `results/threshold_study.csv` |
| `python -m experiments.parallel_threshold_study` | `results/parallel_threshold_study.csv` |

**These commands overwrite the corresponding CSVs.** The last experiment is computationally expensive under the recorded settings. Prior to rerunning it, back up the original data and check the settings and available resources.

The CSVs contain the per-configuration complexity measures or per-trial threshold outcomes. The parallel CSV additionally records the rank, nullity, total solution-space size, candidate budget, number of attempts, coverage and elapsed seconds. The reporting script aggregates these rows to produce the measures in the figures.

See [PROGRESS.md](docs/PROGRESS.md) for the development checkpoint and [MIGRATION.md](docs/MIGRATION.md) for the transition from the original flat repository.

## References

1. J. L. Massey, “Shift-Register Synthesis and BCH Decoding,” *IEEE Transactions on Information Theory*, 15(1), 122–127, 1969. [DOI: 10.1109/TIT.1969.1054260](https://doi.org/10.1109/TIT.1969.1054260).
2. N. T. Courtois and W. Meier, “Algebraic Attacks on Stream Ciphers with Linear Feedback,” *Advances in Cryptology — EUROCRYPT 2003*. [IACR conference paper](https://www.iacr.org/archive/eurocrypt2003/26560345/26560345.pdf).
3. National Institute of Standards and Technology, *Advanced Encryption Standard (AES)*, FIPS 197, updated May 9, 2023. [DOI: 10.6028/NIST.FIPS.197-upd1](https://doi.org/10.6028/NIST.FIPS.197-upd1). Public test document, not the cipher under study.

---

**Educational use only.** A single unfiltered LFSR is not suitable for protecting sensitive information.
