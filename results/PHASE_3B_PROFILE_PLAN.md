# Phase 3B — Assembly CPU profiling protocol and execution status

## Objective

Investigate the Phase 3A observations without changing the Phase 3A evidence:

- Assembly decode throughput improved strongly from 1 to 2 threads, then only modestly from 2 to 4.
- Assembly prefill was slower than llama.cpp in the controlled comparison, but the two engines use different prompt-processing algorithms. Phase 3B first investigates prefill scaling within the assembly runtime itself.

## Pinned inputs

- Assembly source: `alesha-pro/llm.asm`
- Assembly commit: `31ec3af03ce17c3179488357e24adcf0b3db738e`
- Model: `Qwen/Qwen3-0.6B`
- Assembly export: `.asmbin v2`, Q8_0, FP16 scales
- Kaggle CPU-only runtime; GPU/TPU disabled.

## Decode-scaling experiment

- Fixed Phase 3A memory-hierarchy prompt.
- Greedy decoding, temperature 0, maximum 256 generated tokens.
- Thread counts: 1, 2 and 4.
- One warm-up and three measured repetitions per thread count.
- Record phase timings, generated-token count, wall time, sampled per-thread CPU time/utilization, observed thread count, RSS and process context-switch counters where available.

## Prefill-length experiment

- Repeat a fixed sentence to create four prompt sizes (factors 1, 2, 4 and 8).
- Thread counts: 1 and 4.
- One warm-up and three measured repetitions per prompt/thread combination.
- Limit generation to one token to reduce decode contribution.
- Use the assembly CLI's reported prompt-token count as the authoritative x-axis. Fit a descriptive line to prefill milliseconds versus prompt tokens; do not treat it as a causal model.

## Hardware counters and source inspection

- Attempt `perf stat` for task-clock, context switches, CPU migrations, cycles, instructions, cache references/misses, branches and branch misses.
- If `perf` is missing, blocked by permissions or reports unsupported events, preserve the error and mark counters unavailable—not zero.
- Save source matches for prefill, decode, matrix, attention and threading terms, plus the binary symbol table where `nm` is available.

## Outputs

- `results/phase3b_profile.json`: raw runs, per-thread samples, summaries and runtime metadata.
- `results/phase3b_perf_stat.json`: optional hardware-counter evidence.
- `results/phase3b_source_hotspots.txt`: source-level search matches.
- `results/phase3b_symbols.txt`: symbol table when available.

## Execution status

The profiling harness is prepared and committed, but Phase 3B has **not** produced verified measurements. The Kaggle connector returned **“Maximum batch CPU session count of 5 reached”** when a further execution/save was requested. No Phase 3B performance conclusions are published.

A Kaggle notebook draft exists at https://www.kaggle.com/code/rajneeshaikumar/p3b-assembly-profile, but the attempt to synchronize the final per-thread/context-switch sampler was blocked by the same session limit. **The repository notebook is the authoritative, corrected source**:

- [09_phase3b_assembly_cpu_profiling.ipynb](../notebooks/09_phase3b_assembly_cpu_profiling.ipynb)

Once a Kaggle CPU session slot is available, import/synchronize this repository notebook into Kaggle and run it from top to bottom. Preserve the raw JSON outputs and update the Phase 3B conclusion only from measured evidence.

## Interpretation guardrails

- These are Kaggle virtualized CPU measurements, not native bare-metal benchmarks.
- `/proc` sampling can miss short-lived threads and transient RSS peaks.
- Prefill results are within-engine scaling diagnostics, not a direct comparison against llama.cpp.
- Do not infer a cache, memory-bandwidth, scheduling or synchronization bottleneck without supporting counters or profile evidence.
- Do not merge this run with Phase 3A or earlier Kaggle CPU environments.
