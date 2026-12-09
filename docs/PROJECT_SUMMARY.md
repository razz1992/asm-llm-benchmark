# Project Summary

## Objective

Reproduce the assembly LLM inference project at [alesha-pro/llm.asm](https://github.com/alesha-pro/llm.asm), including its Linux-hosted Phase 1 inference engine and Phase 2 bare-metal OS, then compare inference speed, memory consumption and resource efficiency with a conventional runtime such as llama.cpp.

**Status as of 2026-12-09:** The controlled Kaggle CPU comparison remains documented as an initial dataset. Phase 2 now has a successful pinned kernel build and `os-check`, independent Multiboot-header validation, and a QEMU TCG boot-chain smoke that reached the kernel's expected missing-initrd guard. The `.asmbin v2` model has not yet been loaded and no bare-metal inference has run. WHPX initialization failed on this Windows host; available host RAM was below the documented 2 GiB guest requirement. See [Phase 2 build and boot-chain report](PHASE2_BAREMETAL_BUILD.md). Resource profiling, numerical-parity investigation and full Phase 2 model boot remain outstanding.

See [PROJECT_PROGRESS.md](PROJECT_PROGRESS.md) for the full work breakdown and checklist.

## What has been completed

### Phase 1 assembly reproduction

- Pinned upstream revision: `31ec3af03ce17c3179488357e24adcf0b3db738e`.
- Inspected the Kaggle CPU runtime and confirmed AVX2, FMA and F16C support.
- Installed NASM 2.16.01 and built the optimized Phase 1 inference and math-test targets.
- Produced a statically linked x86-64 ELF executable of approximately 18 KB.
- Passed all included math/SIMD unit tests.
- Downloaded Qwen3-0.6B BF16 weights and tokenizer assets.
- Exported a 643,469,504-byte (613.66 MiB) Q8_0 `.asmbin v2` model with FP16 scales.
- Ran two successful assembly inference smoke tests using two threads.

### Numerical diagnostic

- Tokenizer prompt IDs matched.
- Assembly-vs-Python Q8_0 cosine similarity was 0.999692139.
- Greedy generated tokens matched at 21 of 52 positions; full sequences differed.
- Strict numerical parity is **not established**. The diagnostic's exit code of zero only means the diagnostic completed.

### llama.cpp CPU baseline

- Built llama.cpp CPU-only at commit `800ae7e238eb42785f97e0d83e76b728d7d4e399`.
- Converted Qwen3-0.6B to GGUF Q8_0.
- Completed one warm-up and five measured repetitions at 1, 2 and 4 threads for prefill and decode.
- Committed raw output to [results/llama_cpp_cpu_baseline.json](../results/llama_cpp_cpu_baseline.json).

Median throughput:

| Threads | Prefill (tok/s) | Decode (tok/s) |
|---:|---:|---:|
| 1 | 45.68 | 9.11 |
| 2 | 79.52 | 16.04 |
| 4 | 94.17 | 20.62 |

This is the separate llama.cpp baseline dataset, **not the notebook 08 CLI comparison**. Keep the two datasets distinct because they use different measurement methods and runtime/source histories.

### Recovered Kaggle Version 4 baseline (2026-12-06)

- llama.cpp commit: `845648f8a0a74c018feeb2209df046b16cb7522a`.
- CPU runtime: Intel Xeon @ 2.20 GHz, 4 logical CPUs, 4-CPU quota, AVX2/FMA/F16C.
- One warm-up and five measured repetitions at 1, 2 and 4 threads.
- Raw output: [llama_cpp_cpu_baseline_kaggle_v4_20261206.json](../results/llama_cpp_cpu_baseline_kaggle_v4_20261206.json).

| Threads | Prefill median (tok/s) | Decode median (tok/s) |
|---:|---:|---:|
| 1 | 45.68 | 12.11 |
| 2 | 86.68 | 21.83 |
| 4 | 99.85 | 28.08 |

This run uses a different llama.cpp commit from the earlier baseline. Keep the two raw datasets separate.

### CLI capability audit

- Assembly revision: `31ec3af03ce17c3179488357e24adcf0b3db738e`.
- llama.cpp revision: `845648f8a0a74c018feeb2209df046b16cb7522a`.
- Audit runtime: AMD EPYC 7B12, 4 logical CPUs, AVX2/FMA/F16C available.
- Assembly CLI supports `--temp 0` (greedy), `--print-tokens`, and maximum-token/thread controls; it does not advertise EOS suppression.
- `llama-cli` supports `--temp`, `--perf`, `--verbose-prompt`, `--no-warmup`, and `--ignore-eos`. The matched run does not use `--ignore-eos`, so EOS stopping remains enabled.
- Full raw help output: [controlled_cpu_cli_audit_kaggle_20261206.json](../results/controlled_cpu_cli_audit_kaggle_20261206.json).

The controlled benchmark notebook completed in Kaggle Version 3. See the next section for its throughput summary and limitations.

### Controlled assembly vs llama.cpp CPU comparison (Kaggle notebook 08, Version 3)

- Runtime: Intel Xeon @ 2.20 GHz, 4 logical CPUs, affinity 0–3, 4-CPU cgroup quota; AVX2/FMA/F16C available.
- Model: Qwen3-0.6B from the same BF16 checkpoint; assembly `.asmbin v2` Q8_0/FP16 scales (643,469,504 bytes), llama.cpp GGUF Q8_0 (804,753,248 bytes).
- Workload: one fixed prompt (SHA-256 `64686e81a92bf2fd69298c35cca2c0c6362ffbbb37ec855ef506529ec0c72313`), 90 prompt tokens, greedy decoding, max 128 output tokens, natural EOS, 1/2/4 threads, one warm-up and five measured repetitions per engine/thread.

| Engine | Threads | Prefill median (tok/s) | Decode median (tok/s) |
|---|---:|---:|---:|
| Assembly | 1 | 19.17 | 13.90 |
| Assembly | 2 | 33.95 | 24.91 |
| Assembly | 4 | 35.23 | 26.87 |
| llama.cpp | 1 | 38.78 | 10.12 |
| llama.cpp | 2 | 66.16 | 17.84 |
| llama.cpp | 4 | 83.21 | 22.76 |

Interpretation: llama.cpp has the higher median prefill rate; assembly has the higher median decode rate in this run. Prefill algorithms differ (batched vs token-by-token). Assembly reached 128 generated tokens in all measured runs; llama.cpp stopped at 127. llama.cpp token counts were derived from timing × rate because its usage counters were zero, with residuals below 0.000005 token. Prompt token counts match, but exact token IDs could not be compared because the CLI did not emit them. The 2-thread llama.cpp set has a low prefill outlier (24.32 tok/s versus 60.59–72.47 for the other four samples); repeat this condition. No peak RSS or CPU utilization/time data were collected.

Raw data:
- [Controlled comparison](../results/controlled_cpu_comparison_kaggle_v3_20261206.json)
- [Smoke evidence](../results/controlled_cpu_smoke_evidence_kaggle_v3_20261206.json)
- [CLI audit](../results/controlled_cpu_cli_audit_kaggle_v3_20261206.json)

### Phase 2 bare-metal kernel build and boot-chain smoke (2026-12-09)

- Pinned upstream revision: `31ec3af03ce17c3179488357e24adcf0b3db738e`, built in a separate sibling checkout without modifying upstream sources.
- Toolchain: NASM 3.02, GNU Make 4.4.1, LLVM LLD/Objcopy 23.1.7, QEMU 11.1.4.
- `make os FAST_Q8=1` and `make os-check` completed using explicit LLVM linker/objcopy overrides.
- Kernel artifact: 33,044-byte ELF32 Multiboot wrapper containing ELF64 kernel; SHA-256 `09DADB115EED41983E59EC030F7E78F22AE73D5369DC66F5CF079C8354C3A5BA`; no dynamic section; Multiboot header at offset 4096 with valid checksum.
- QEMU TCG boot-chain smoke: 128 MiB guest, one vCPU, deliberately no model initrd. Serial log reached `[FATAL] Missing .asmbin Multiboot module`, the expected guard after kernel entry. This validates the boot chain only; model binding, SMP and inference were not exercised.
- QEMU lists WHPX and TCG. WHPX startup failed with `No accelerator found` / `No space left on device`; the Windows optional-feature state could not be inspected because DISM required elevation.
- Full model boot not attempted: only about 1.47 GiB host RAM was free, while upstream's normal QEMU command requests 2 GiB guest RAM and loads a roughly 614 MiB model; the OS also reserves about 449 MiB for KV-cache/scratch.

Evidence and detailed next steps:
- [Phase 2 build/boot-chain report](PHASE2_BAREMETAL_BUILD.md)
- [Build evidence JSON](../results/phase2_baremetal_build_windows_20261209.json)
- [Build log](../results/phase2_baremetal_build_windows_20261209.log)
- [TCG boot serial output](../results/phase2_kernel_boot_tcg_smoke_20261209.serial.log)
- [QEMU boot transcript](../results/phase2_qemu_boot_smoke_windows_20261209.log)

### GPU inventory

- Inspected a separate Kaggle GPU runtime.
- Detected two Tesla T4 GPUs and CUDA 13.0.
- Recorded that this runtime exposes a different CPU model and does not expose F16C.
- No llama.cpp CUDA benchmark has been completed.

## What remains

1. **Resource measurements:** capture peak RSS, system memory, CPU utilization and CPU time; compare these separately from executable/model file sizes.
2. **Repeatability check:** repeat the 2-thread llama.cpp condition because one of five prefill samples is a pronounced outlier.
3. **Phase 2 bare-metal OS:** stage the `.asmbin v2` initrd, provide sufficient host RAM and a working QEMU acceleration path, complete the full boot and run inference/parity checks.
4. **Bare-metal comparison:** compare Phase 1, Phase 2 and llama.cpp only where workloads and metrics are comparable.
5. **Accuracy follow-up:** inspect full top-k/logit differences and define explicit numerical acceptance criteria.
6. **Optional GPU extension:** build llama.cpp with CUDA and measure throughput, GPU utilization and GPU memory separately.

## Key assumptions and cautions

- Phase 1 is a Linux-hosted assembly executable; it is not the bare-metal OS.
- A small kernel/executable does not represent the full system's memory footprint. Model storage and runtime memory must be measured separately.
- CPU-only and GPU-enabled Kaggle sessions are separate environments and must not be pooled as one controlled CPU experiment.
- llama.cpp batched prompt prefill differs from the assembly engine's token-by-token prefill. Report prefill with this methodology caveat.
- Both model exports are Q8_0-family artifacts, but their quantization/export paths are not guaranteed bit-identical.
- Upstream-reported sizes and performance figures must be labelled separately from our measurements.

## Repository

Public repository: [razz1992/asm-llm-benchmark](https://github.com/razz1992/asm-llm-benchmark)

- [Progress tracker](PROJECT_PROGRESS.md)
- [Detailed report](PROJECT_REPORT.md)
- [Key learnings](../LEARNINGS.md)
- [CPU assembly notebook](../notebooks/01_cpu_assembly_inference.ipynb)
- [GPU runtime inventory notebook](../notebooks/02_gpu_runtime_inventory.ipynb)
- [llama.cpp CPU baseline notebook](../notebooks/03_cpu_llamacpp_baseline.ipynb)
- [Integrated P1 CPU preparation and CLI audit notebook](../notebooks/05_p1_integrated_cpu_preparation.ipynb)
- [P1 resume CLI audit notebook (artifact mount attempt)](../notebooks/06_p1_resume_cli_audit_from_kaggle_v4.ipynb)
- [P1 fresh CPU CLI audit notebook](../notebooks/07_p1_fresh_cpu_cli_audit_pinned_revisions.ipynb)
- [P1 controlled CPU comparison notebook](../notebooks/08_p1_controlled_cpu_comparison.ipynb)
- [CLI audit evidence](../results/controlled_cpu_cli_audit_kaggle_20261206.json)
- [Original llama.cpp CPU baseline](../results/llama_cpp_cpu_baseline.json)
- [Recovered Version 4 llama.cpp CPU baseline](../results/llama_cpp_cpu_baseline_kaggle_v4_20261206.json)
- [Phase 2 build and boot-chain report](PHASE2_BAREMETAL_BUILD.md)
- [Phase 2 build evidence](../results/phase2_baremetal_build_windows_20261209.json)
- [Phase 2 build log](../results/phase2_baremetal_build_windows_20261209.log)
- [Phase 2 TCG serial smoke output](../results/phase2_kernel_boot_tcg_smoke_20261209.serial.log)
- [Phase 2 QEMU boot transcript](../results/phase2_qemu_boot_smoke_windows_20261209.log)
- [Controlled comparison results](../results/controlled_cpu_comparison_kaggle_v3_20261206.json)
- [Controlled comparison smoke evidence](../results/controlled_cpu_smoke_evidence_kaggle_v3_20261206.json)
- [Controlled comparison CLI audit](../results/controlled_cpu_cli_audit_kaggle_v3_20261206.json)
