# Project Progress Tracker

**Last updated:** 2026-12-09
**Repository:** https://github.com/razz1992/asm-llm-benchmark  
**Upstream project:** https://github.com/alesha-pro/llm.asm  
**Tracked upstream revision for the Phase 1 reproduction:** `31ec3af03ce17c3179488357e24adcf0b3db738e`

This file is the current source of truth for project status. It separates completed experiments from diagnostics, pending work and optional extensions. A completed baseline does not mean that a controlled cross-engine comparison is complete.

## 1. Original objective

Reproduce the small assembly-based LLM system from `alesha-pro/llm.asm`, including its bare-metal OS path, and compare it with a conventional inference runtime such as llama.cpp. Evaluate:

- Inference performance: prompt prefill and token decode throughput.
- Memory consumption: executable/model footprint and peak runtime memory.
- Resource efficiency: CPU use, thread scaling and, where measurable, memory bandwidth and energy.
- Correctness/reproducibility: model compatibility, output behavior and repeatable measurements.

**Important distinction:** Phase 1 is a Linux-hosted x86-64 assembly inference executable. It is not the bare-metal OS. A successful Phase 1 run does not establish that the OS boots or runs inference without Linux/Windows.

## 2. Overall status

| Workstream | Status | Current assessment |
|---|---|---|
| Phase 1 assembly reproduction | **Completed** | Build, math tests, model export and inference smoke tests succeeded |
| Numerical parity validation | **Partially complete** | Diagnostic ran; strict parity was not established |
| llama.cpp CPU baseline | **Completed** | CPU-only benchmark at 1, 2 and 4 threads; raw JSON committed |
| Controlled assembly vs llama.cpp comparison | **Completed (initial dataset)** | Notebook 08 Version 3 completed; 15 measured runs per engine across 1/2/4 threads. Prompt token counts matched; raw results and caveats are recorded |
| Memory/resource comparison | **Pending** | No matched peak-RAM/CPU/resource dataset yet |
| Phase 2 bare-metal OS reproduction | **Partially complete** | Pinned kernel build and `os-check` pass; Multiboot header validated; QEMU TCG boot-chain smoke reaches the expected missing-initrd guard. Full model boot/inference pending |
| Bare-metal vs conventional runtime comparison | **Pending** | Requires full Phase 2 model boot/inference and matched measurements |
| llama.cpp CUDA/GPU experiment | **Optional / pending** | GPU runtime inventory only; no CUDA benchmark |
| Final consolidated report | **Partially updated** | Initial controlled CPU results and caveats documented; resource profiling, numerical-parity investigation and Phase 2 evidence remain outstanding |

## 3. Completed work

### 3.1 Project setup and source control

- [x] Created public GitHub repository: [razz1992/asm-llm-benchmark](https://github.com/razz1992/asm-llm-benchmark).
- [x] Created an organized local project with notebooks, documentation, scripts and learning notes.
- [x] Cloned and pinned the upstream `llm.asm` revision `31ec3af03ce17c3179488357e24adcf0b3db738e` for the Phase 1 reproduction.
- [x] Added a project README, requirements file and `.gitignore`.
- [x] Added a separate [LEARNINGS.md](../LEARNINGS.md) with foundational LLM, inference and bare-metal terminology.
- [x] Added CPU, GPU-inventory and llama.cpp CPU notebooks.
- [x] Added `notebooks/04_controlled_cpu_cli_audit.ipynb` to inspect the exact pinned assembly and llama.cpp CLI controls.
- [x] Added `notebooks/05_p1_integrated_cpu_preparation.ipynb`, combining assembly setup, llama.cpp CPU baseline setup and CLI audit for a fresh Kaggle CPU session.
- [x] Added `notebooks/06_p1_resume_cli_audit_from_kaggle_v4.ipynb` as an artifact-resume experiment; Kaggle MCP did not mount its input source.
- [x] Added `notebooks/07_p1_fresh_cpu_cli_audit_pinned_revisions.ipynb` to rebuild the audit prerequisites at pinned source revisions without repeating `llama-bench`.
- [x] Kaggle notebook 07 completed successfully and saved `results/controlled_cpu_cli_audit.json`.
- [x] Retrieved and stored the complete CLI audit locally as [controlled_cpu_cli_audit_kaggle_20261206.json](../results/controlled_cpu_cli_audit_kaggle_20261206.json).
- [x] Confirmed assembly CLI controls: `-m`, `-p`, `-n`, `-t`, `--raw`, `--temp` (default 0.0/greedy), `--topp`, and `--print-tokens`; no EOS-ignore option is advertised.
- [x] Confirmed llama-cli controls: thread and batch-thread settings, prediction cap, temperature, seed, `--ignore-eos`, `--perf`, `--verbose-prompt`, `--no-warmup`, `--simple-io`, and `--single-turn`. The comparison leaves `--ignore-eos` unset so both engines use natural EOS stopping.
- [x] Recorded the audit runtime as AMD EPYC 7B12, 4 logical CPUs, AVX2/FMA/F16C available, assembly commit `31ec3af...738e` and llama.cpp commit `845648f...5222a`.
- [x] Added `notebooks/08_p1_controlled_cpu_comparison.ipynb`; JSON and Python code-cell syntax validated. It contains a prompt-token alignment smoke test and a 1/2/4-thread matrix with one warm-up and five measured repetitions.
- [x] Submitted notebook 08 as private Kaggle kernel `rajneeshaikumar/p1-controlled-cpu-comparison` (kernel ID `150065496`, CPU-only, Internet enabled).
- [x] Verified the Version 3 smoke test: both CLIs exited successfully and the shared prompt was 90 tokens in both engines. Assembly token IDs were captured; the pinned llama.cpp CLI did not emit token IDs, so only token-count equality is asserted.
- [x] Completed 15 measured runs per engine (five each at 1, 2 and 4 threads), plus three warm-ups per engine. Run order alternated by repetition.
- [x] Downloaded and retained the raw comparison JSON, raw smoke evidence and CLI audit for Kaggle Version 3 in `results/`.
- [x] Validated all run counts, prompt counts, source revisions and the llama.cpp rate/time-derived token-count residuals.
- [x] Verified notebook 08 Version 3 completed successfully on 2026-12-06 (Kaggle reported 1,396.3 seconds). The notebook generated the controlled comparison JSON and supporting smoke/audit artifacts.
- [x] Verified Kaggle MCP bridge connectivity and created private Kaggle notebook `rajneeshaikumar/asm-llm-benchmark-p1-controlled-cpu` (kernel ID `150048716`, version 4; CPU-only, Internet enabled, GPU/TPU disabled).
- [x] Submitted a Kaggle Save-and-Run-All request for the integrated notebook.
- [x] Inspected Version 4 execution logs: the failure occurred at the assembly commit assertion in notebook cell `In [19]`, not during build, model download or inference.
- [x] Identified the typo: the expected hash in notebook 04 was missing the character `7` after `835`; notebook 01 and the actual checkout use `31ec3af03ce17c3179488357e24adcf0b3db738e`.
- [x] Corrected the assertion in notebooks 04 and 05.
- [x] Recovered Version 4's completed llama.cpp CPU baseline to `results/llama_cpp_cpu_baseline_kaggle_v4_20261206.json`.
- [x] Added `notebooks/06_p1_resume_cli_audit_from_kaggle_v4.ipynb` to reuse archived Version 4 outputs and run only the remaining CLI audit.
- [x] Created private Kaggle resume notebook `rajneeshaikumar/p1-resume-cli-audit-from-kaggle-version-4-outputs` (kernel ID `150060338`, CPU-only, Internet enabled) with Version 4 notebook output configured as a kernel data source.
- [x] Verified that the archived Version 4 artifact-mount attempt did not expose prior output files through the Kaggle connector; notebook 07 used a fresh pinned-source build instead.
- [x] Validated the new notebook's JSON structure and Python code-cell syntax.
- [x] Pushed project changes to the public `main` branch.

### 3.2 Kaggle CPU runtime and Phase 1 assembly engine

- [x] Inspected the CPU-only Kaggle runtime: Linux x86-64, Intel Xeon at 2.20 GHz, 4 logical CPUs, 2 physical cores, 31.35 GB RAM and 55 MB L3 cache (as observed in that session).
- [x] Confirmed AVX2, FMA and F16C support for the optimized assembly build.
- [x] Installed NASM 2.16.01.
- [x] Built the targeted Phase 1 inference and math-test targets using `FAST_Q8=1`.
- [x] Produced a statically linked, stripped x86-64 ELF assembly executable of approximately 18 KB.
- [x] Ran the included math/SIMD unit tests; all reported tests passed.
- [x] Downloaded the Qwen3-0.6B BF16 checkpoint and tokenizer assets.
- [x] Exported Qwen3-0.6B to `.asmbin v2`, Q8_0 weights with FP16 scales: 643,469,504 bytes (613.66 MiB).
- [x] Ran two successful two-thread inference smoke tests and obtained coherent text.
- [x] Recorded smoke-test throughput: prefill 44.30/44.23 tok/s and decode 33.18/32.58 tok/s.

**Interpretation:** these assembly figures are preliminary smoke-test observations. They are not yet suitable for a direct speed claim against llama.cpp.

### 3.3 Numerical/reference diagnostic

- [x] Ran the upstream Python/reference diagnostic after adding the required `tokenizer_config.json`.
- [x] Confirmed tokenizer prompt IDs matched.
- [x] Captured logit differences, cosine similarity, top-token agreement and greedy-sequence agreement.
- [x] Documented that the diagnostic exits successfully even when token sequences differ.

**Current result:** strict numerical parity is **not established**. Assembly vs Python Q8_0 cosine similarity was 0.999692139, while positional generated-token matches were 21/52 and full greedy sequences differed. High cosine similarity alone is not proof of identical generation.

### 3.4 Kaggle GPU runtime inventory

- [x] Inspected a separate GPU-enabled Kaggle runtime.
- [x] Detected 2 Tesla T4 GPUs, 15,360 MiB each as reported by PyTorch, NVIDIA driver 580.178.04 and CUDA 13.0.
- [x] Recorded CPU model/ISA differences from the CPU-only session, including F16C not exposed in the GPU-enabled runtime.
- [x] Kept GPU runtime observations separate from CPU benchmark data.

**Interpretation:** this is environment inventory only. No llama.cpp CUDA throughput or GPU memory benchmark has been completed.

### 3.5 llama.cpp CPU baseline

- [x] Added `notebooks/03_cpu_llamacpp_baseline.ipynb`.
- [x] Cloned and recorded llama.cpp commit `800ae7e238eb42785f97e0d83e76b728d7d4e399`.
- [x] Built llama.cpp Release with native CPU support and CUDA disabled.
- [x] Converted the Qwen3-0.6B BF16 checkpoint to GGUF Q8_0.
- [x] Ran `llama-bench` with 1, 2 and 4 threads.
- [x] Per thread configuration, performed one warm-up and five measured repetitions for prefill and decode.
- [x] Captured CPU model, affinity, CPU quota and ISA details in the result metadata.
- [x] Saved raw benchmark output as [llama_cpp_cpu_baseline.json](../results/llama_cpp_cpu_baseline.json).
- [x] Committed and pushed the raw JSON in commit `56406270b112a4557c686a9ad61eac24047587bc`.

#### llama.cpp CPU baseline results

Median throughput, tokens/second, across five measured samples:

| Threads | Prefill | Decode |
|---:|---:|---:|
| 1 | 45.68 | 9.11 |
| 2 | 79.52 | 16.04 |
| 4 | 94.17 | 20.62 |

- [x] Confirmed CPU-only execution: CUDA disabled, backend reported CPU and no GPU information in benchmark records.
- [x] Confirmed 4-CPU cgroup quota and affinity to CPUs 0-3 for the recorded baseline.
- [x] Recorded the llama.cpp and model metadata in the JSON.

**Interpretation:** this completes the llama.cpp CPU baseline, not the assembly-vs-llama.cpp comparison.

### 3.6 Kaggle Version 4 run — failure diagnosis and recovered baseline (2026-12-06)

The integrated Kaggle run completed the following work before failing:

- [x] Confirmed AVX2, FMA and F16C on the CPU-only runtime.
- [x] Built the pinned Phase 1 assembly executable and ran all included math/SIMD tests successfully.
- [x] Downloaded Qwen3-0.6B and exported the 613.66 MiB Q8_0 `.asmbin v2` model.
- [x] Ran the assembly smoke inference with exit code 0.
- [x] Ran the reference diagnostic. It reported cosine similarities of 0.9997449 (Python Q8_0 vs PyTorch FP32), 0.999692132 (assembly vs Python Q8_0) and 0.9993875 (assembly vs PyTorch FP32). This does not establish strict numerical parity.
- [x] Built llama.cpp and completed its CPU `llama-bench` baseline at 1, 2 and 4 threads, with one warm-up and five measured samples for prefill and decode.
- [x] Recovered and committed the raw run as [llama_cpp_cpu_baseline_kaggle_v4_20261206.json](../results/llama_cpp_cpu_baseline_kaggle_v4_20261206.json).

**Failure root cause:** the CLI audit in notebook 04 compared the actual assembly checkout against a malformed expected hash. Notebook 01 correctly pins `31ec3af03ce17c3179488357e24adcf0b3db738e` (40 characters), and the runtime printed that same commit. Notebook 04 accidentally expected `31ec3af03ce17c317948835e24adcf0b3db738e` (39 characters; missing the `7` after `835`). The assertion failed at Papermill cell `In [19]`. This was a deterministic validation typo, not an assembly build failure, model download failure, inference crash, out-of-memory error or CPU benchmark failure.

#### Recovered llama.cpp baseline from Version 4

The run used Intel Xeon @ 2.20 GHz, 4 logical CPUs, a 4-CPU cgroup quota, and AVX2/FMA/F16C. Its llama.cpp revision was `845648f8a0a74c018feeb2209df046b16cb7522a`.

| Threads | Prefill median (tok/s) | Decode median (tok/s) |
|---:|---:|---:|
| 1 | 45.68 | 12.11 |
| 2 | 86.68 | 21.83 |
| 4 | 99.85 | 28.08 |

This is a separate run from the earlier baseline, which used llama.cpp commit `800ae7e238eb42785f97e0d83e76b728d7d4e399`. Keep the raw files separate; do not merge their repetitions or treat them as a same-version comparison.

### 3.7 Recovery path

- [x] Corrected the expected assembly hash in notebooks 04 and 05.
- [x] Added notebook 06 as an attempted artifact-resume path. Kaggle versions 1–3 were tested with the source slug, both kernel data-source fields, and the `/code/...` reference; all three runs reported an empty `/kaggle/input`, so the archived Version 4 workspace did not mount through this connector.
- [x] Added `notebooks/07_p1_fresh_cpu_cli_audit_pinned_revisions.ipynb`. It starts a fresh CPU session, pins assembly revision `31ec3af...738e` and llama.cpp revision `845648f...5222a` (the recovered baseline's revision), builds `llama-cli`, and skips rerunning `llama-bench`.
- [x] Submitted notebook 07 as private Kaggle kernel `rajneeshaikumar/p1-cpu-cli-audit-pinned-revisions` (kernel ID `150061459`, CPU-only, Internet enabled).
- [x] Verified notebook 07 completed and downloaded its CLI audit JSON. (This replaces the earlier running-status note.)

### 3.8 Phase 2 bare-metal kernel build and QEMU boot-chain smoke (2026-12-09)

- [x] Checked out the pinned upstream Phase 2 source at `31ec3af03ce17c3179488357e24adcf0b3db738e` in a separate sibling directory; no upstream source files were modified.
- [x] Set up MSYS2 toolchain on the local Windows host: NASM 3.02, GNU Make 4.4.1, LLVM LLD/Objcopy 23.1.7, and QEMU 11.1.4.
- [x] Built `02-baremetal-os` with `FAST_Q8=1` using LLVM LLD/Objcopy overrides and passed `os-check`.
- [x] Independently validated the ELF32 Multiboot 1 wrapper, ELF64 kernel payload, entry point, dynamic-section absence, Multiboot header position and checksum.
- [x] Ran a 128 MiB / one-vCPU QEMU TCG boot-chain smoke without an initrd. The serial output reached the expected missing-`.asmbin` module guard; this is not a model boot or inference result.
- [x] Recorded raw build/QEMU evidence and host constraints in `results/phase2_*` and [PHASE2_BAREMETAL_BUILD.md](PHASE2_BAREMETAL_BUILD.md).
- [ ] Complete WHPX setup/diagnosis or move to a host with working KVM/WHPX and sufficient free RAM.
- [ ] Stage the Qwen3-0.6B Q8_0 `.asmbin v2` initrd, boot the full 2 GiB guest, verify SMP/model banner, run inference and parity tests.

## 4. Work remaining — required to meet the original objective

### 4.1 Phase 1 controlled CPU comparison

- [x] Create and syntax-validate the CLI capability-audit notebook.
- [x] Execute the CLI audit on Kaggle and capture actual assembly and llama.cpp help output in `results/controlled_cpu_cli_audit_kaggle_20261206.json`.
- [x] Confirmed greedy decoding (`--temp 0`) and natural EOS policy: assembly has no EOS-ignore flag, and `llama-cli` is not passed `--ignore-eos`.
- [x] Verify notebook 08 smoke-test prompt-token alignment and the full matched benchmark matrix.
- [x] Define one benchmark prompt and verify its token count; both engines processed 90 prompt tokens. Assembly token IDs were captured, but llama.cpp token IDs were not emitted by the pinned CLI, so exact token-ID parity is not claimed.
- [x] Run assembly inference at 1, 2 and 4 threads with fixed prompt and generation conditions.
- [x] Run a matched llama.cpp CLI workload with the same raw prompt, 128-token cap, greedy sampling, natural EOS policy and thread counts. Retain the existing `llama-bench` results as the standardized runtime baseline.
- [x] Use one warm-up and five measured repetitions per engine/thread configuration.
- [x] Record per-run raw measurements and the supporting smoke/audit evidence.
- [x] Report prefill and decode separately, with medians, five-sample ranges and sample counts.
- [x] Caveat prefill comparisons because llama.cpp batches prompt tokens while assembly processes prompt tokens sequentially.
- [x] Document quantization/export, token-ID visibility, natural stopping and actual generated-token-count differences.
- [x] Complete the initial matched dataset without making an unconditional performance-winner claim.

### 4.2 Memory and resource-efficiency measurements

- [ ] Record executable size for each engine and OS/kernel artifact separately.
- [ ] Record model artifact size and format separately (`.asmbin` vs GGUF).
- [ ] Measure peak resident memory (RSS) for host processes during inference.
- [ ] Record total/available system memory before and during each run.
- [ ] Capture CPU utilization and CPU time per run.
- [ ] Record thread count, affinity and cgroup quota for every benchmark.
- [ ] Where feasible, measure memory bandwidth and energy/power; if unavailable, explicitly mark them unavailable rather than estimating.
- [ ] Compare throughput per CPU thread and throughput relative to peak memory footprint, with definitions stated.

### 4.3 Phase 2 bare-metal OS reproduction

- [x] Inspect the pinned upstream Phase 2 source, build instructions, Multiboot boot protocol and model/runtime requirements.
- [x] Inventory the local Windows host, CPU virtualization flags, available RAM and QEMU acceleration options. WHPX is listed by QEMU but currently fails initialization; Windows optional-feature state could not be queried without elevation.
- [x] Build the pinned Phase 2 kernel in a separate sibling checkout using NASM and LLVM LLD/Objcopy, without modifying upstream sources.
- [x] Run the Phase 2 `os-check` target.
- [x] Independently validate the Multiboot 1 header location, flags and checksum in the emitted ELF.
- [x] Run a 128 MiB QEMU TCG boot-chain smoke with no initrd; serial output reaches the kernel's expected `[FATAL] Missing .asmbin Multiboot module` guard.
- [x] Record the kernel artifact size/hash, build log, QEMU output and host memory/accelerator findings.
- [ ] Obtain the Qwen3-0.6B `.asmbin v2` initrd in the Phase 2 checkout.
- [ ] Run the full 2 GiB model boot when sufficient host RAM is available; capture the boot banner, CPU feature line and SMP-online count.
- [ ] Execute a batch inference prompt and retain serial output, generated tokens and prefill/decode statistics.
- [ ] Run `scripts/verify_os.py` against the Phase 1 reference and check exact token/byte parity.
- [ ] Record full boot-ready/model-load time, guest/host RAM, QEMU RSS/CPU and inference throughput; do not equate the kernel file size with total system memory.
- [ ] Resolve WHPX or use a sufficiently provisioned Linux/KVM or Windows/TCG host for the full boot. The current host had only about 1.47 GiB free, less than the documented 2 GiB guest requirement; no full model boot was attempted.

### 4.4 Phase 2 vs Phase 1 vs llama.cpp

- [ ] Run comparable workloads where the implementations permit it.
- [ ] Document differences in model format, kernels, tokenization, execution mode and virtualization overhead.
- [ ] Compare executable/kernel size, model size, peak memory, prefill/decode throughput and CPU utilization.
- [ ] Separate bare-metal guest memory from host emulator process memory.
- [ ] Publish conclusions only for metrics actually measured.

### 4.5 Accuracy and correctness follow-up

- [ ] Inspect full top-10 token IDs/ranks and per-token logit differences.
- [ ] Define explicit numerical acceptance criteria before making kernel changes.
- [ ] Investigate assembly-vs-Python Q8_0 differences and identify whether they arise from quantization, implementation arithmetic or other causes.
- [ ] Repeat correctness checks after any code or build configuration changes.

## 5. Optional extension — GPU acceleration

This is a separate experiment and must not be mixed with the CPU/bare-metal comparison.

- [ ] Build llama.cpp with CUDA enabled in the Kaggle GPU runtime.
- [ ] Verify model placement and GPU layer offload.
- [ ] Benchmark prefill/decode at documented GPU layer settings.
- [ ] Capture GPU utilization and peak GPU memory.
- [ ] Record host CPU/RAM use alongside GPU metrics.
- [ ] Compare GPU results only against appropriately labelled CPU baselines; do not describe the different Kaggle CPU models as a controlled CPU on/off test.

## 6. Reporting and release tasks

- [x] Public repository and reproducible notebook structure created.
- [x] Raw llama.cpp CPU baseline JSON committed.
- [x] Update the detailed report with the controlled comparison and its methodology caveats.
- [x] Update the project summary after the controlled CPU comparison.
- [x] Update this progress tracker with the Version 3 result and remaining work.
- [x] Add raw comparison, smoke and CLI audit JSON files with environment metadata.
- [x] Add median/range tables and explicit methodology/correctness limitations.
- [x] State which claims were reproduced, which were not, and how the results differ from upstream claims.
- [x] Add the Phase 2 kernel build, Multiboot validation and QEMU TCG boot-chain smoke report with raw evidence and explicit full-boot limitations.

## 7. Benchmark interpretation rules

1. Do not compare assembly smoke-test throughput directly with llama.cpp benchmark throughput.
2. Do not combine CPU-only and GPU-enabled Kaggle sessions into one controlled CPU dataset; their CPU models and ISA exposure differ.
3. Do not treat a successful parity-script exit code as proof of numerical parity.
4. Do not equate a small kernel/OS executable with the memory footprint of the complete LLM system.
5. Keep model storage, executable size, runtime RSS, guest RAM and emulator/host RAM as distinct measurements.
6. Preserve raw results and exact source revisions for reproducibility.
7. Label upstream-reported numbers separately from measurements produced by this project.

## 8. Recommended next action

**Current next action: complete the Phase 2 model boot.** Stage the `.asmbin v2` initrd in the pinned Phase 2 checkout and use a host with at least 2 GiB guest RAM plus safe host headroom, then validate the model banner, SMP and first inference output. On this Windows host, WHPX currently fails initialization and only about 1.47 GiB RAM was free, so the full model guest was not started. Separately, keep the runtime-resource profiling, the 2-thread llama.cpp outlier repeat and numerical-parity investigation on the backlog.
