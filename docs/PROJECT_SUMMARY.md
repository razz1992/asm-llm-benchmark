# Project Summary

## Objective

Reproduce the assembly LLM inference project at [alesha-pro/llm.asm](https://github.com/alesha-pro/llm.asm), including its Linux-hosted Phase 1 inference engine and Phase 2 bare-metal OS, then compare inference speed, memory consumption and resource efficiency with a conventional runtime such as llama.cpp.

**Status as of 2026-12-06:** Kaggle Version 4 completed the assembly build, math/SIMD tests, model export, smoke inference and llama.cpp CPU baseline, then failed at a malformed commit-hash assertion. The typo was corrected. Notebook 07 completed the pinned CLI audit on AMD EPYC 7B12 and confirmed greedy decoding and natural EOS controls. The full audit is saved as `results/controlled_cpu_cli_audit_kaggle_20261206.json`. Notebook 08 has been submitted for the matched 1/2/4-thread comparison; execution is still in progress. Resource-efficiency measurements and Phase 2 bare-metal reproduction remain outstanding.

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

This is a completed llama.cpp baseline, **not yet a controlled comparison** with the assembly engine. The assembly figures currently available are smoke-test observations with different run conditions.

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

The controlled benchmark notebook uses a prompt-alignment smoke test before 1/2/4-thread repeated measurements. Its results are not yet available.

### GPU inventory

- Inspected a separate Kaggle GPU runtime.
- Detected two Tesla T4 GPUs and CUDA 13.0.
- Recorded that this runtime exposes a different CPU model and does not expose F16C.
- No llama.cpp CUDA benchmark has been completed.

## What remains

1. **Controlled CPU comparison:** matched prompts, generation length, stopping behavior, thread counts, warm-up and repeated measurements for assembly and llama.cpp.
2. **Resource measurements:** peak RSS, system memory, CPU utilization/CPU time, executable size and model size; memory bandwidth and energy only if measurable.
3. **Phase 2 bare-metal OS:** inspect build/boot requirements, verify virtualization feasibility, build, boot, load the model and attempt inference.
4. **Bare-metal comparison:** compare Phase 1, Phase 2 and llama.cpp only where workloads and metrics are comparable.
5. **Accuracy follow-up:** inspect full top-k/logit differences and define explicit numerical acceptance criteria.
6. **Optional GPU extension:** build llama.cpp with CUDA and measure throughput, GPU utilization and GPU memory separately.
7. **Final reporting:** update the detailed report with baseline data and later publish controlled benchmark results and limitations.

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
