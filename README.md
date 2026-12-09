# asm-llm-benchmark

Reproducible experiments for evaluating a pure x86-64 assembly LLM inference engine against reference implementations, with separate CPU and GPU runtime tracks.

## Current project status

- **Phase 1 assembly reproduction:** Completed build, math/SIMD tests, Qwen3-0.6B Q8_0 export and successful inference smoke tests on Kaggle CPU.
- **Numerical parity:** Diagnostic completed, but strict numerical parity is not established; greedy token sequences differed.
- **llama.cpp CPU baseline:** Completed CPU-only build and repeated `llama-bench` measurements at 1, 2 and 4 threads. The original raw results are in [results/llama_cpp_cpu_baseline.json](results/llama_cpp_cpu_baseline.json); a separate Version 4 run at llama.cpp commit `845648f` is in [results/llama_cpp_cpu_baseline_kaggle_v4_20261206.json](results/llama_cpp_cpu_baseline_kaggle_v4_20261206.json).
- **GPU track:** Kaggle GPU runtime inventory completed; llama.cpp CUDA benchmarking has not been run.
- **Bare-metal OS / Phase 2:** The pinned kernel builds and passes `os-check`; its Multiboot header is independently validated. A 128 MiB QEMU TCG boot-chain smoke reaches the expected missing-initrd guard. Full `.asmbin` model boot and inference remain pending because the host has insufficient RAM headroom for the upstream 2 GiB guest and WHPX initialization currently fails. See [Phase 2 build and boot-chain report](docs/PHASE2_BAREMETAL_BUILD.md).
- **P1 controlled CPU comparison:** Notebook 08 Version 3 completed successfully on Kaggle. It captured 15 measured runs per engine across 1, 2 and 4 threads, with one warm-up per engine/thread setting. The raw JSON, smoke evidence and CLI audit are stored in `results/controlled_cpu_*_kaggle_v3_20261206.json`. The 90-token prompt count matched; llama.cpp token IDs were not emitted, so exact token-ID parity is not claimed. See the [controlled comparison report](docs/PROJECT_REPORT.md#7-controlled-assembly-vs-llamacpp-cpu-comparison).

> The [project progress tracker](docs/PROJECT_PROGRESS.md) is the source of truth for completed, partial, pending and optional work. Smoke-test results are not presented as controlled comparative benchmarks.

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
│   └── 08_p1_controlled_cpu_comparison.ipynb
├── docs/
│   ├── PROJECT_PROGRESS.md
│   ├── PROJECT_REPORT.md
│   ├── PROJECT_SUMMARY.md
│   └── PHASE2_BAREMETAL_BUILD.md
├── results/
│   ├── llama_cpp_cpu_baseline.json
│   ├── llama_cpp_cpu_baseline_kaggle_v4_20261206.json
│   ├── controlled_cpu_cli_audit_kaggle_20261206.json
│   ├── phase2_baremetal_build_windows_20261209.json
│   ├── phase2_baremetal_build_windows_20261209.log
│   ├── phase2_kernel_boot_tcg_smoke_20261209.serial.log
│   └── phase2_qemu_boot_smoke_windows_20261209.log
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
4. Run `notebooks/07_p1_fresh_cpu_cli_audit_pinned_revisions.ipynb` to verify the exact pinned CLI capabilities. Then run `notebooks/08_p1_controlled_cpu_comparison.ipynb` for a matched prompt, greedy decoding, natural EOS stopping and 1/2/4-thread repeated measurements. Notebook 08 tries to reuse notebook 07's output artifacts where Kaggle mounts them; otherwise it reconstructs the pinned prerequisites.
5. For the Phase 2 bare-metal kernel, follow [docs/PHASE2_BAREMETAL_BUILD.md](docs/PHASE2_BAREMETAL_BUILD.md). The recorded Windows build uses MSYS2 NASM plus LLVM LLD/Objcopy overrides; the full model boot requires the `.asmbin` initrd and enough host memory.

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
- Notebook 08 now provides a repeated controlled CPU dataset, but interpret it with the recorded caveats: llama.cpp uses batched prefill while assembly uses token-by-token prefill; model exporters are not guaranteed bit-identical; llama.cpp token IDs were not emitted; and its runs generated 127 tokens versus 128 for assembly under natural EOS behavior. The 2-thread llama.cpp samples contain a substantial outlier. These results do not establish an unconditional winner.
- llama.cpp's `llama-bench` prompt-processing path is not methodologically identical to the assembly engine's token-by-token prefill. Interpret prefill comparisons with this caveat; preserve raw output and compare decode only with clearly stated limitations.
- Both exports use the Q8_0 family, but do not assume the quantization/export implementations are numerically identical.
- Phase 2 is partially reproduced: the kernel build and Multiboot checks passed, and QEMU TCG reached the expected no-initrd guard. No model inference or bare-metal performance has been measured; the full model boot requires adequate host memory and a working accelerator path.

See the [project progress tracker](docs/PROJECT_PROGRESS.md) for the complete done/to-do checklist, [detailed report](docs/PROJECT_REPORT.md), [short summary](docs/PROJECT_SUMMARY.md), and [key learnings](LEARNINGS.md).

## Requirements

See [requirements.txt](requirements.txt). NASM, CMake and native build tools are installed in the relevant Kaggle notebook cells where required.
