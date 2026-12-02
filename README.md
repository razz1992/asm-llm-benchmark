# asm-llm-benchmark

Reproducible experiments for evaluating a pure x86-64 assembly LLM inference engine against reference implementations, with separate CPU and GPU runtime tracks.

## Current scope

- **CPU track:** Build and smoke-test the upstream NASM inference engine for Qwen3-0.6B on a Kaggle CPU runtime.
- **GPU track:** Inventory the Kaggle GPU runtime and document compatibility constraints before implementing the llama.cpp CUDA comparison.
- **Accuracy track:** Compare the exported Q8_0 model, the Python reference, and the assembly executable.
- **Future work:** Complete a controlled llama.cpp CPU benchmark, a separate llama.cpp GPU benchmark, and investigate the bare-metal OS phase.

> This repository records experiments actually completed. Planned work is labelled as pending; no unmeasured speedup or GPU result is claimed.

## Repository layout

```text
asm-llm-benchmark/
├── notebooks/
│   ├── 01_cpu_assembly_inference.ipynb
│   └── 02_gpu_runtime_inventory.ipynb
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

1. Open `notebooks/01_cpu_assembly_inference.ipynb` in Kaggle with a **CPU** accelerator.
2. Run the cells from top to bottom. The notebook clones the upstream project at the tested commit, inspects the runtime, builds the assembly executable, runs math tests, downloads the model files, exports Q8_0 weights, runs a smoke inference, and invokes the parity diagnostic.
3. Open `notebooks/02_gpu_runtime_inventory.ipynb` in a separate Kaggle session with a **GPU** accelerator. It records GPU and CPU capabilities. It does not yet claim to run a llama.cpp GPU benchmark.

The notebooks download model weights into the Kaggle working directory. Model files and generated binaries are intentionally excluded from Git.

## Upstream implementation

- Project: https://github.com/alesha-pro/llm.asm
- Tested revision: `31ec3af03ce17c3179488357e24adcf0b3db738e`
- Model: `Qwen/Qwen3-0.6B`
- Export format: `.asmbin v2`, Q8_0 weights, FP16 scales.

The upstream source remains the authoritative implementation. This repository contains experiment notebooks, environment inspection, methodology, observations, and learning notes; it does not vendor or claim authorship of the upstream assembly engine.

## Important interpretation notes

- The CPU-only Kaggle runtime exposed AVX2, FMA, and F16C; this supported the tested `FAST_Q8=1` build.
- The GPU-enabled Kaggle runtime exposed AVX2/FMA and AVX-512 but did **not** expose F16C. It also exposed a different CPU model. Do not treat CPU-only and GPU-enabled runtime results as a controlled CPU comparison.
- The parity script completed, but greedy token sequences differed. Its exit code of zero means the diagnostic completed, not that strict numerical parity passed.
- The observed assembly throughput is preliminary smoke-test data, not a statistically controlled benchmark and not a comparison with llama.cpp.
- The bare-metal OS phase has not been measured.

See [the detailed report](docs/PROJECT_REPORT.md), [the short summary](docs/PROJECT_SUMMARY.md), and [key learnings](LEARNINGS.md).

## Requirements

See [requirements.txt](requirements.txt). NASM and the native build tools are installed in the Kaggle notebook cells where required.
