# Phase 3A — Controlled CPU Benchmark: Experimental Conclusion

**Experiment date:** 6 December 2026  
**Execution environment:** Kaggle CPU runtime  
**Model:** Qwen/Qwen3-0.6B  
**Status:** Completed controlled comparison; interpretation bounded by the limitations below.

## 1. Objective

Compare the Linux-hosted x86-64 assembly inference executable with a pinned llama.cpp CLI build using a common raw prompt, greedy decoding, natural EOS behavior, and 1-, 2- and 4-thread configurations. This experiment is a controlled Kaggle CPU comparison. It is not a native bare-metal benchmark and does not combine results from the separate GPU-enabled Kaggle runtime or the Phase 2 QEMU TCG work.

## 2. Reproducibility record

| Attribute | Recorded value |
|---|---|
| Model | `Qwen/Qwen3-0.6B` |
| Assembly revision | `31ec3af03ce17c3179488357e24adcf0b3db738e` |
| llama.cpp revision | `845648f8a0a74c018feeb2209df046b16cb7522a` |
| Assembly model | `.asmbin v2`, Q8_0 weights, FP16 scales |
| llama.cpp model | GGUF Q8_0 |
| CPU | Intel(R) Xeon(R) CPU @ 2.20GHz |
| CPU capacity | 4 logical CPUs; cgroup quota `400000 100000` |
| Runtime | Linux 6.18.55, x86_64, glibc 2.39 |
| ISA | AVX2, FMA and F16C available; AVX-512F unavailable |
| Prompt | Same raw prompt; 90 prompt tokens reported for each engine |
| Decoding | Temperature 0, greedy, natural EOS termination |
| Thread settings | 1, 2 and 4 |
| Repetitions | 1 warm-up and 5 measured runs per engine/thread setting |
| Run count | 15 measured runs per engine; 30 total |

The benchmark JSON records the prompt hash, per-run values, timestamps, model artifact sizes, runtime metadata and interpretation notes.

## 3. Results

Median throughput in tokens per second:

| Engine | Threads | Prefill | Decode |
|---|---:|---:|---:|
| Assembly | 1 | 19.17 | 13.90 |
| llama.cpp | 1 | 38.78 | 10.12 |
| Assembly | 2 | 33.95 | 24.91 |
| llama.cpp | 2 | 66.16 | 17.84 |
| Assembly | 4 | 35.23 | 26.87 |
| llama.cpp | 4 | 83.21 | 22.76 |

### 3.1 Decode

Assembly's median decode throughput was approximately:

- **1 thread:** 1.37x llama.cpp (13.90 vs 10.12 tok/s).
- **2 threads:** 1.40x llama.cpp (24.91 vs 17.84 tok/s).
- **4 threads:** 1.18x llama.cpp (26.87 vs 22.76 tok/s).

Within this experiment, assembly had the higher measured decode throughput at each tested thread count. This is a bounded observation for the pinned revisions, Qwen3-0.6B Q8_0 exports, workload and Kaggle CPU runtime. It is not a general claim that the assembly runtime is faster overall.

### 3.2 Prefill

llama.cpp had higher median prefill throughput at all tested thread counts. At four threads, its median was approximately 2.36x the assembly result (83.21 vs 35.23 tok/s).

This comparison has an important algorithmic limitation: llama.cpp batches prompt tokens, while the assembly implementation processes prompt tokens sequentially. Therefore, the measured difference cannot be interpreted as a direct comparison of equivalent prefill algorithms or attributed solely to low-level instruction efficiency.

### 3.3 Thread scaling

Assembly decode throughput increased by approximately 1.79x from one to two threads, but only 1.08x from two to four threads. Its one-to-four-thread gain was approximately 1.93x.

llama.cpp decode throughput increased by approximately 1.76x from one to two threads and 1.28x from two to four threads, for a one-to-four-thread gain of approximately 2.25x.

The assembly result indicates a flattening of decode scaling beyond two threads on this runtime. The measurements do not establish the cause. Memory bandwidth, synchronization, scheduling overhead, work distribution, cache locality and matrix-vector parallelism remain hypotheses to test through profiling.

## 4. Quantization, token counts and parity

Both exports use the Q8_0 quantization family, but the assembly `.asmbin v2` exporter and llama.cpp GGUF exporter are not guaranteed to generate bit-identical quantized weights. The assembly artifact is 643,469,504 bytes and the GGUF artifact is 804,753,248 bytes. Different export/dequantization paths and floating-point kernels can affect logits and greedy token selection.

All measured assembly runs generated 128 tokens; all measured llama.cpp runs generated 127 tokens under natural EOS behavior. The pinned llama.cpp CLI's usage counters were zero, so token counts were inferred from reported throughput and phase duration. The benchmark therefore does not claim exact generated-token sequence equality or strict numerical parity.

The separate smoke evidence reported a matching prompt token count of 90, but its short generation produced 16 assembly tokens and 15 llama.cpp tokens. It is evidence that both CLIs executed successfully, not evidence of token parity.

## 5. Variability and measurement caveats

- The five 2-thread llama.cpp prefill samples ranged from 24.32 to 72.47 tok/s; the median was 66.16 tok/s. The low sample materially lowers the mean and should be investigated in a repeat.
- Five repetitions and median reporting reduce sensitivity to a single fastest run but do not remove host scheduling, CPU contention or cloud-runtime variability.
- The CPU quota was four CPUs. These results should not be extrapolated to a different core count, CPU microarchitecture, quota, affinity or ISA feature set.
- Q8_0 family labels do not guarantee bit-identical weights or numerically identical inference.
- Prefill algorithms differ, and the measured output token counts differ by one token under natural EOS behavior.
- The comparison is Linux-hosted CPU inference. It is separate from the QEMU TCG boot smoke and from future native bare-metal execution.

## 6. Experimental conclusion

For this specific Kaggle CPU experiment:

1. **Decode:** The assembly runtime achieved higher median decode throughput than the pinned llama.cpp build at 1, 2 and 4 threads.
2. **Prefill:** llama.cpp achieved higher median prefill throughput at all tested thread counts; the prefill paths are algorithmically different.
3. **Scaling:** Assembly's decode throughput improved strongly from one to two threads but flattened from two to four threads. llama.cpp scaled more effectively from two to four threads.
4. **Correctness:** The experiment does not establish strict numerical parity or identical generated token sequences.
5. **Scope:** No conclusion about native bare-metal inference performance can be drawn from this Kaggle Linux CPU dataset.

**Overall conclusion:** Phase 3A demonstrates a promising assembly decode result on the tested runtime, alongside a prefill disadvantage and a thread-scaling limitation that warrant investigation. The evidence does not support declaring an unconditional overall winner.

## 7. Recommended next experiment

Proceed with a profiling-focused Phase 3B before drawing broader performance conclusions:

1. Profile per-thread CPU utilization, CPU time, context switches and scheduling behavior.
2. Where counters are available, measure cache references/misses, memory bandwidth and cache-line behavior.
3. Inspect the assembly matrix-vector and quantized dot-product paths, including AVX2/FMA utilization, alignment and weight access patterns.
4. Investigate work partitioning and synchronization at two and four threads.
5. Repeat the 2-thread llama.cpp condition and report every sample, median and spread.
6. Preserve the same model revision, prompt hash, quantization, runtime metadata and run protocol for the next comparison.
7. Keep the later native bare-metal measurements in a separate result set from Kaggle Linux and QEMU TCG measurements.

## 8. Preserved source evidence

The following raw JSON artifacts are retained unchanged. This conclusion is a derived interpretation layer; it does not replace the source measurements.

- [Controlled CPU comparison](controlled_cpu_comparison_kaggle_v3_20261206.json)
- [CLI capability audit](controlled_cpu_cli_audit_kaggle_v3_20261206.json)
- [Smoke-test evidence](controlled_cpu_smoke_evidence_kaggle_v3_20261206.json)

Notebook used: [08_p1_controlled_cpu_comparison.ipynb](../notebooks/08_p1_controlled_cpu_comparison.ipynb).
