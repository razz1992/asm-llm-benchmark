# asm-llm-benchmark

Reproducible experiments for evaluating a pure x86-64 assembly LLM inference engine against reference implementations, with separate CPU and GPU runtime tracks.

## Current scope

- **CPU track:** Build and smoke-test the upstream NASM inference engine for Qwen3-0.6B on a Kaggle CPU runtime.
- **llama.cpp CPU baseline:** A dedicated notebook now builds llama.cpp with CUDA disabled, converts the same Qwen3-0.6B source checkpoint to GGUF Q8_0, and runs repeated `llama-bench` tests at 1, 2 and 4 threads. Execution and result review are pending.
- **GPU track:** Inventory the Kaggle GPU runtime and document compatibility constraints before implementing the llama.cpp CUDA comparison.
- **Accuracy track:** Compare the exported Q8_0 model, the Python reference, and the assembly executable.
- **Future work:** Complete controlled cross-engine analysis, a separate llama.cpp GPU benchmark, and investigate the bare-metal OS phase.

> This repository records experiments actually completed. Planned or not-yet-executed work is labelled as pending; no unmeasured speedup or GPU result is claimed.

## Repository layout

```text
asm-llm-benchmark/
├── notebooks/
│   ├── 01_cpu_assembly_inference.ipynb
│   ├── 02_gpu_runtime_inventory.ipynb
│   └── 03_cpu_llamacpp_baseline.ipynb
├── docs/
│   ├── PROJECT_REPORT.md
│   └── PROJECT_SUMMARY.md
├── scripts/
│   └── inspect_environment.py
├── LEARNINGS.md
├── requirements.txt
├── .gitignore
└── README.md
```

## Quick start

1. Open `notebooks/01_cpu_assembly_inference.ipynb` in Kaggle with a **CPU** accelerator and run it from top to bottom.
2. Open `notebooks/03_cpu_llamacpp_baseline.ipynb` in the **same Kaggle CPU-only environment**. It reuses the assembly notebook's source checkpoint when present, builds llama.cpp for CPU, converts the checkpoint to GGUF Q8_0, and runs warm-up plus five measured repetitions for 1, 2 and 4 threads.
3. Open `notebooks/02_gpu_runtime_inventory.ipynb` in a separate Kaggle session with a **GPU** accelerator. It records GPU and CPU capabilities. It does not yet claim to run a llama.cpp GPU benchmark.

The notebooks download model weights and generate binaries/results in the Kaggle working directory. These artifacts are intentionally excluded from Git.

## Upstream implementations

- Assembly project: https://github.com/alesha-pro/llm.asm
- Assembly tested revision: `31ec3af03ce17c3179488357e24adcf0b3db738e`
- llama.cpp: https://github.com/ggml-org/llama.cpp (the notebook records the exact checked-out commit)
- Model: `Qwen/Qwen3-0.6B`
- Assembly export: `.asmbin v2`, Q8_0 weights, FP16 scales.
- llama.cpp export: GGUF Q8_0.

The upstream sources remain the authoritative implementations. This repository contains experiment notebooks, environment inspection, methodology, observations, and learning notes; it does not vendor or claim authorship of either inference engine.

## Important interpretation notes

- The CPU-only Kaggle runtime used for assembly exposed AVX2, FMA, and F16C; this supported the tested `FAST_Q8=1` build.
- The GPU-enabled Kaggle runtime exposed AVX2/FMA and AVX-512 but did **not** expose F16C. It also exposed a different CPU model. Do not treat CPU-only and GPU-enabled runtime results as a controlled CPU comparison.
- The parity script completed, but greedy token sequences differed. Its exit code of zero means the diagnostic completed, not that strict numerical parity passed.
- The observed assembly throughput is preliminary smoke-test data, not a statistically controlled benchmark.
- llama.cpp's `llama-bench` prompt-processing path is not methodologically identical to the assembly engine's token-by-token prefill. Interpret prefill comparisons with this caveat; preserve raw output and compare decode only with clearly stated limitations.
- Both exports use the Q8_0 family, but do not assume the quantization/export implementations are numerically identical.
- The bare-metal OS phase has not been measured.

See [the detailed report](docs/PROJECT_REPORT.md), [the short summary](docs/PROJECT_SUMMARY.md), and [key learnings](LEARNINGS.md).

## Requirements

See [requirements.txt](requirements.txt). NASM, CMake and native build tools are installed in the relevant Kaggle notebook cells where required.
