# asm-llm-benchmark

Reproducible experiments for evaluating a pure x86-64 assembly LLM inference engine against reference implementations, with separate CPU, GPU and bare-metal exploration tracks.

## Current project status

- **Phase 1 assembly reproduction:** Completed build, math/SIMD tests, Qwen3-0.6B Q8_0 export and successful inference smoke tests on Kaggle CPU.
- **Numerical parity:** Diagnostic completed, but strict numerical parity is not established; greedy token sequences differed.
- **llama.cpp CPU baseline:** Completed CPU-only build and repeated `llama-bench` measurements at 1, 2 and 4 threads. Original raw results are in [results/llama_cpp_cpu_baseline.json](results/llama_cpp_cpu_baseline.json); a separate Version 4 run at llama.cpp commit `845648f` is in [results/llama_cpp_cpu_baseline_kaggle_v4_20261206.json](results/llama_cpp_cpu_baseline_kaggle_v4_20261206.json).
- **P1 controlled CPU comparison:** Notebook 08 Version 3 completed on Kaggle on 6 December 2026. It captured five measured repetitions per engine/thread setting (15 measured runs per engine) at 1, 2 and 4 threads. The comparison, CLI audit and smoke evidence are preserved as three separate JSON artifacts under `results/`. See [Phase 3A experimental conclusion](results/PHASE_3A_CONCLUSION.md) and the [controlled comparison report](docs/PROJECT_REPORT.md#7-controlled-assembly-vs-llamacpp-cpu-comparison).
- **GPU track:** Kaggle GPU runtime inventory completed; llama.cpp CUDA benchmarking has not been run.
- **Bare-metal OS / Phase 2:** The pinned kernel builds and passes `os-check`; its Multiboot header is independently validated. A 128 MiB QEMU TCG boot-chain smoke reaches the expected missing-initrd guard. Full `.asmbin` model boot and inference remain pending. See [Phase 2 build and boot-chain report](docs/PHASE2_BAREMETAL_BUILD.md).

> The [project progress tracker](docs/PROJECT_PROGRESS.md) is the source of truth for completed, partial, pending and optional work. Kaggle-hosted Linux CPU measurements, QEMU TCG measurements and native bare-metal measurements are separate experiment classes and must not be combined.

## Controlled CPU benchmark — Phase 3A

The following are median throughput values from five measured runs for each engine and thread count. The runtime was a Kaggle CPU session exposing an Intel Xeon CPU at 2.20 GHz, four logical CPUs and a four-CPU cgroup quota. The exact runtime, commits, workload and raw samples are recorded in the comparison JSON.

| Engine | Threads | Prefill median (tok/s) | Decode median (tok/s) |
|---|---:|---:|---:|
| Assembly | 1 | 19.17 | 13.90 |
| llama.cpp | 1 | 38.78 | 10.12 |
| Assembly | 2 | 33.95 | 24.91 |
| llama.cpp | 2 | 66.16 | 17.84 |
| Assembly | 4 | 35.23 | 26.87 |
| llama.cpp | 4 | 83.21 | 22.76 |

**Interpretation:** Assembly decode throughput was higher in all three tested settings (approximately 1.37x, 1.40x and 1.18x at 1, 2 and 4 threads). llama.cpp prefill throughput was higher in all settings; at four threads it was approximately 2.36x the assembly result. These are workload- and runtime-specific observations, not a universal ranking of the engines.

Prefill is not an equivalent algorithmic comparison: llama.cpp batches prompt tokens, whereas this assembly implementation processes prompt tokens sequentially. Both model exports use Q8_0, but the exporters are not guaranteed to produce bit-identical weights. In the controlled run, all assembly samples generated 128 tokens and all llama.cpp samples generated 127 tokens under natural EOS behavior. The 2-thread llama.cpp prefill samples include a low outlier (24.32 tok/s versus a median of 66.16 tok/s), so the spread must be considered alongside the median.

The assembly decode rate improves substantially from one to two threads, then only modestly from two to four threads. llama.cpp decode continues to scale more strongly over the same range. The data identifies a scaling question for profiling; it does not identify the cause.

### Preserved Phase 3A evidence

These three files are the raw evidence set and are intentionally retained separately and unchanged:

- [Controlled comparison — raw runs and summary](results/controlled_cpu_comparison_kaggle_v3_20261206.json)
- [CLI capability audit](results/controlled_cpu_cli_audit_kaggle_v3_20261206.json)
- [Smoke-test evidence](results/controlled_cpu_smoke_evidence_kaggle_v3_20261206.json)

The smoke test is a CLI validation artifact, not a substitute for the repeated controlled comparison. Its prompt token count matched at 90, while its short smoke generation produced 16 assembly tokens and 15 llama.cpp tokens; exact token-ID parity is not established.

## Phase 3B profiling — execution pending

A CPU-only profiling harness is prepared in [notebook 09](notebooks/09_phase3b_assembly_cpu_profiling.ipynb). It profiles assembly decode scaling at 1/2/4 threads, sweeps prompt lengths at 1/4 threads, samples per-thread CPU time and process memory/context-switch data, attempts `perf stat` counters, and records source-level hot-path matches. The protocol and current execution status are documented in [PHASE_3B_PROFILE_PLAN.md](results/PHASE_3B_PROFILE_PLAN.md).

**Execution is pending:** Kaggle reported that its maximum batch CPU session count of five had been reached when another run was requested. No Phase 3B measurements or performance conclusions are published yet. Do not infer a bottleneck until the notebook completes and raw evidence is reviewed.

## Repository layout

```text
asm-llm-benchmark/
├── notebooks/
│   ├── 01_cpu_assembly_inference.ipynb
│   ├── 02_gpu_runtime_inventory.ipynb
│   ├── 03_cpu_llamacpp_baseline.ipynb
│   ├── 04_controlled_cpu_cli_audit.ipynb
│   ├── 05_p1_integrated_cpu_preparation.ipynb
│   ├── 06_p1_resume_cli_audit_from_kaggle_v4.ipynb
│   ├── 07_p1_fresh_cpu_cli_audit_pinned_revisions.ipynb
│   ├── 08_p1_controlled_cpu_comparison.ipynb
│   └── 09_phase3b_assembly_cpu_profiling.ipynb
├── docs/
│   ├── PHASE2_BAREMETAL_BUILD.md
│   ├── PROJECT_PROGRESS.md
│   ├── PROJECT_REPORT.md
│   └── PROJECT_SUMMARY.md
├── results/
│   ├── controlled_cpu_comparison_kaggle_v3_20261206.json
│   ├── controlled_cpu_cli_audit_kaggle_v3_20261206.json
│   ├── controlled_cpu_smoke_evidence_kaggle_v3_20261206.json
│   ├── PHASE_3A_CONCLUSION.md
│   └── PHASE_3B_PROFILE_PLAN.md
│   ├── llama_cpp_cpu_baseline.json
│   ├── llama_cpp_cpu_baseline_kaggle_v4_20261206.json
│   └── Phase 2 build and QEMU smoke evidence
├── scripts/
│   └── inspect_environment.py
├── LEARNINGS.md
├── requirements.txt
└── README.md
```

## Quick start

1. Open `notebooks/01_cpu_assembly_inference.ipynb` in Kaggle with a **CPU** accelerator and run it from top to bottom.
2. Open `notebooks/03_cpu_llamacpp_baseline.ipynb` in the **same Kaggle CPU-only environment**. It reuses the assembly notebook's source checkpoint when present, builds llama.cpp for CPU, converts the checkpoint to GGUF Q8_0, and runs warm-up plus five measured repetitions for 1, 2 and 4 threads.
3. Open `notebooks/02_gpu_runtime_inventory.ipynb` in a separate Kaggle session with a **GPU** accelerator. It records GPU and CPU capabilities. It does not yet claim to run a llama.cpp GPU benchmark.
4. Run `notebooks/07_p1_fresh_cpu_cli_audit_pinned_revisions.ipynb` to verify the exact pinned CLI capabilities. Then run `notebooks/08_p1_controlled_cpu_comparison.ipynb` for a matched raw prompt, greedy decoding, natural EOS stopping and repeated 1/2/4-thread measurements.
5. For the Phase 2 bare-metal kernel, follow [docs/PHASE2_BAREMETAL_BUILD.md](docs/PHASE2_BAREMETAL_BUILD.md). The recorded Windows build uses MSYS2 NASM plus LLVM LLD/Objcopy overrides; full model boot requires the `.asmbin` initrd and sufficient host memory.

The notebooks download model weights and generate binaries/results in the Kaggle working directory. Large model and executable artifacts are intentionally excluded from Git. The three small JSON evidence files listed above are tracked.

## Upstream implementations and model

- Assembly project: https://github.com/alesha-pro/llm.asm
- Assembly tested revision: `31ec3af03ce17c3179488357e24adcf0b3db738e`
- llama.cpp: https://github.com/ggml-org/llama.cpp
- llama.cpp tested revision: `845648f8a0a74c018feeb2209df046b16cb7522a`
- Model: `Qwen/Qwen3-0.6B`
- Assembly export: `.asmbin v2`, Q8_0 weights, FP16 scales.
- llama.cpp export: GGUF Q8_0.

The upstream sources remain the authoritative implementations. This repository contains experiment notebooks, environment inspection, methodology, observations and learning notes; it does not vendor or claim authorship of either inference engine.

## Important interpretation notes

- The controlled CPU runtime exposed AVX2, FMA and F16C, but not AVX-512F. It had four logical CPUs and a cgroup CPU quota of four CPUs.
- The GPU-enabled Kaggle runtime exposed a different CPU model and feature set. Do not treat CPU-only and GPU-enabled runtime results as a controlled CPU comparison.
- The parity diagnostic completed, but greedy token sequences differed. A zero process exit code means the diagnostic ran; it does not prove numerical parity.
- The controlled comparison matches the raw prompt, thread count, temperature and natural-EOS policy. It does not prove exact token-ID parity; llama.cpp usage counters were zero in the pinned CLI build, so token counts were inferred from reported throughput and phase time.
- Prefill comparisons have a material algorithmic limitation (batched prompt processing in llama.cpp versus sequential prompt processing in assembly). Decode is more directly comparable, but generated-token counts and EOS outcomes still differ.
- Both exports use the Q8_0 family, but their exporters and floating-point kernels may differ. Do not assume bit-identical quantized weights or identical logits.
- The 2-thread llama.cpp prefill samples contain a substantial low outlier. Report median and spread; do not rely on a single run or only on the mean.
- Phase 2 is a separate track. The kernel build and Multiboot checks passed, and QEMU TCG reached the expected no-initrd guard. No model inference or native bare-metal performance has been measured.

See the [project progress tracker](docs/PROJECT_PROGRESS.md), [detailed report](docs/PROJECT_REPORT.md), [short summary](docs/PROJECT_SUMMARY.md), [Phase 2 report](docs/PHASE2_BAREMETAL_BUILD.md), [Phase 3A conclusion](results/PHASE_3A_CONCLUSION.md) and [key learnings](LEARNINGS.md).

## Requirements

See [requirements.txt](requirements.txt). NASM, CMake and native build tools are installed in the relevant Kaggle notebook cells where required.
