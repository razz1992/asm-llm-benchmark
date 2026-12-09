# Project Report: Pure Assembly LLM Inference Benchmark

> **Status update (2026-12-09):** Kaggle notebook 08 Version 3 completed successfully and its controlled CPU dataset is recorded in `results/`. Phase 2 now has a successful pinned kernel build, `os-check`, and independent Multiboot-header validation. A 128 MiB QEMU TCG boot-chain smoke reached the expected missing-initrd guard. Full `.asmbin` model boot, inference and parity checks remain pending: WHPX initialization fails on this Windows host, and current free RAM is below the upstream 2 GiB guest requirement. Detailed build and boot evidence is in [PHASE2_BAREMETAL_BUILD.md](PHASE2_BAREMETAL_BUILD.md).

## 1. Executive overview

This project reproduces the Phase 1 Linux inference engine from [alesha-pro/llm.asm](https://github.com/alesha-pro/llm.asm) using Kaggle as the execution environment. The target model is Qwen3-0.6B. The work includes runtime inspection, assembly compilation, included kernel tests, model export, inference smoke tests and reference diagnostics.

The Phase 1 assembly executable was built and run successfully, and the included math/SIMD unit tests passed. Strict numerical parity has not been demonstrated. The separate llama.cpp CPU baseline and an initial controlled assembly-versus-llama.cpp CLI dataset are complete. Phase 2 has progressed through a pinned kernel build, static checks and a QEMU TCG boot-chain smoke, but the model initrd has not been loaded and no inference has run. Peak RSS/CPU utilization/CPU time have not yet been measured. The GPU runtime has been inventoried but not benchmarked.

This report deliberately separates observed results from assumptions and future work.

## 2. Goals and scope

### In scope for the completed phase

- Reproduce the upstream Linux x86-64 Phase 1 build.
- Inspect CPU instruction-set support and available resources.
- Export Qwen3-0.6B to the project's Q8_0 binary format.
- Verify the assembly executable can load the model and generate text.
- Run the upstream Python/PyTorch/assembly reference diagnostic.
- Record environment differences between Kaggle CPU and GPU sessions.

### Completed since the initial report snapshot

- llama.cpp CPU-only build and Qwen3-0.6B GGUF Q8_0 conversion.
- Repeated `llama-bench` CPU baseline at 1, 2 and 4 threads, with one warm-up and five measured repetitions per workload/configuration.
- Raw results committed to [results/llama_cpp_cpu_baseline.json](../results/llama_cpp_cpu_baseline.json).

### Still planned / not yet completed

- Follow-up repetition of the 2-thread llama.cpp condition to investigate its outlier and improve confidence in scaling results.
- Peak RSS, CPU utilization/CPU time and other resource-efficiency comparisons.
- llama.cpp GPU/CUDA benchmarking.
- Bare-metal OS / Phase 2 build, boot, inference and benchmarking.
- Root-cause analysis and acceptance criteria for numerical differences.

## 3. Assumptions and experimental design

### 3.1 Model and artifact assumptions

- Model repository: `Qwen/Qwen3-0.6B`.
- Original checkpoint: BF16 safetensors.
- Assembly export: `.asmbin v2`.
- Quantization: Q8_0.
- Scale representation: FP16.
- The exported model is the same artifact to be used by the assembly engine and its Python `.asmbin` reference.

### 3.2 CPU feature assumptions

The upstream optimized path documents AVX2, FMA, and F16C requirements. The CPU-only Kaggle runtime exposed these features, so `FAST_Q8=1` was selected. The GPU-enabled runtime did not expose F16C; therefore, the optimized build setting must not be assumed portable to that runtime.

### 3.3 Fair-comparison assumptions for future work

A valid CPU comparison should hold constant:

- Kaggle CPU-only runtime/session type.
- Model and quantization.
- Prompt text and tokenized prompt IDs.
- Number of generated tokens and stopping rules.
- Thread counts and CPU affinity/quota where possible.
- Warm-up policy and number of measured repetitions.

Prefill and decode must be reported separately. The upstream project notes that llama-bench prefill uses batched GEMM, whereas the assembly Phase 1 implementation uses token-by-token GEMV. These are different workloads; decode throughput is a more direct comparison, while prefill results require a methodology caveat.

The Kaggle GPU session is a separate hardware/runtime experiment, not a GPU toggle on an otherwise identical CPU machine.

## 4. Environment observations

These values are from the environment inspection outputs captured during the experiment. Kaggle allocations and host hardware can change between sessions.

### 4.1 CPU-only Kaggle runtime

| Property | Observed value |
|---|---|
| OS | Linux 6.18.55 |
| Architecture | x86_64 |
| glibc | 2.39 |
| CPU | Intel Xeon, 2.20 GHz |
| CPU family/model | Family 6, model 79 |
| Logical CPUs | 4 |
| Physical cores | 2 |
| SMT | 2 threads/core |
| RAM | 31.35 GB |
| L3 cache | 55 MB |
| AVX2 | Available |
| FMA | Available |
| F16C | Available |
| NASM initially | Missing; installed later |

This runtime was used for the primary assembly build and inference smoke tests.

### 4.2 GPU-enabled Kaggle runtime

| Property | Observed value |
|---|---|
| OS | Linux 6.18.55 |
| Architecture | x86_64 |
| CPU | Intel Xeon, 2.00 GHz |
| CPU family/model | Family 6, model 85 |
| Logical CPUs | 4 |
| Physical cores | 2 |
| RAM | 31.35 GB |
| L3 cache | 38.5 MB |
| AVX2 / FMA | Available |
| AVX-512 | Available |
| F16C | Not exposed |
| GPUs | 2 × NVIDIA Tesla T4 |
| GPU memory | 15,360 MiB each as reported by PyTorch |
| Driver | 580.178.04 |
| CUDA | 13.0 |

The CPU model, clock, cache, and feature flags differ from the CPU-only runtime. Therefore, the two environments must not be pooled into one CPU performance dataset.

## 5. Reproduction procedure and observed outcomes

### 5.1 Upstream source

- Repository: `https://github.com/alesha-pro/llm.asm`
- Revision: `31ec3af03ce17c3179488357e24adcf0b3db738e`
- Phase: `01-qwen3-inference`
- NASM installed version: 2.16.01.

Only the targeted Phase 1 inference and math-test targets were built. The root `make all` target was not used.

### 5.2 Assembly build

Command:

```bash
make BUILD=build-kaggle inference test-math FAST_Q8=1
```

Observed artifacts:

| Artifact | Size / type |
|---|---|
| `build-kaggle/asm-llm` | 18 KB, statically linked x86-64 ELF, stripped |
| `build-kaggle/test_math` | 6.4 KB |

Build completed without assembler or linker errors.

### 5.3 Math/SIMD unit tests

All included tests passed:

| Kernel | Measured error | Upstream test target |
|---|---:|---:|
| `fast_expf_avx2` | max relative error 1.394e-07 | < 1e-6 |
| `fast_sincosf` sin | max absolute error 2.940e-08 | < 1e-6 |
| `fast_sincosf` cos | max absolute error 2.928e-08 | < 1e-6 |
| `init_rope_freqs` | max absolute error 4.363e-14 | < 1e-12 |
| `rmsnorm_avx2` | max absolute error 2.056e-07 | < 1e-6 |
| `silu_mul_avx2` | max relative error 6.774e-08 | < 1e-6 |
| `matmul_q8_0 v1` | max absolute error 9.537e-07 | < 1e-5 |
| `matmul_q8_0 v2` | max absolute error 2.384e-06 | < 1e-5 |

These results validate the tested math/SIMD kernels. They do not by themselves prove end-to-end numerical parity for every model layer and generated token.

### 5.4 Model download and export

Downloaded files:

- `config.json`
- `model.safetensors` (1,433.66 MB)
- `tokenizer.json` (10.89 MB)
- `tokenizer_config.json` (downloaded later to supply the chat template required by the verification script).

Model metadata reported by the exporter:

| Property | Value |
|---|---:|
| Tensors | 311 |
| Hidden dimension | 1,024 |
| Intermediate dimension | 3,072 |
| Layers | 28 |
| Attention heads | 16 |
| KV heads | 8 |
| Head dimension | 128 |
| Vocabulary size | 151,936 |
| Tokenizer merges | 151,387 |

Export command:

```bash
python3 scripts/export_weights.py \
  --model-dir models/qwen3-0.6b-bf16 \
  --out models/qwen3-0.6b-q8_0.asmbin \
  --scale-dtype fp16
```

Observed export:

- Format: `.asmbin v2`.
- Quantization: Q8_0.
- Scale dtype: FP16.
- Size: 643,469,504 bytes (613.66 MiB).
- Export duration: 10.57 seconds.
- The exporter verified `embed_tokens == lm_head` exactly (`max_diff=0.0`).
- All 28 layers were exported.

### 5.5 End-to-end assembly inference smoke test

Prompt:

> Explain how a CPU cache works in 3 concise sentences.

Settings: maximum 64 new tokens, two threads.

Two successful runs produced coherent text and exit code 0.

| Metric | Run 1 | Run 2 |
|---|---:|---:|
| Prefill tokens | 25 | 25 |
| Prefill time | 564.34 ms | 565.19 ms |
| Prefill throughput | 44.30 tok/s | 44.23 tok/s |
| Decode tokens | 53 | 53 |
| Decode time | 1,567.21 ms | 1,596.15 ms |
| Decode throughput | 33.18 tok/s | 32.58 tok/s |

These are smoke-test observations, not a formal benchmark. The requested maximum was 64 tokens; generation stopped after 53 tokens, so the engine's stopping condition also affected the output length.

### 5.6 Reference diagnostic

The first run of `scripts/verify_ref.py` failed because the downloaded tokenizer lacked `tokenizer_config.json`, and `tokenizer.chat_template` was unset. Downloading that file resolved the tokenizer setup problem.

The rerun completed with exit code 0 and reported:

#### Tokenizer

- Tokenizer check against Hugging Face: `exact_match=True`.
- Prompt token IDs matched between Python reference and assembly.

#### Python Q8_0 reference versus PyTorch FP32

| Metric | Result |
|---|---:|
| Max absolute logit difference | 0.478649 |
| Mean absolute logit difference | 0.114347 |
| Cosine similarity | 0.9997449 |
| Top-1 match | True |
| Greedy prefix | 19/52 tokens |

#### Assembly versus Python Q8_0 reference

| Metric | Result |
|---|---:|
| Max absolute logit difference | 0.5267615 |
| Mean absolute logit difference | 0.0920550 |
| Cosine similarity | 0.999692139 |
| Displayed top-five IDs | Same |
| Full top-ten match | False |
| Positional generated-token matches | 21/52 |
| Full greedy sequence match | False |

The `top10_match` diagnostic compares all ten token IDs but prints only the first five. Thus, the visible first-five IDs can match while the full top-ten comparison is false.

#### Assembly versus PyTorch FP32

| Metric | Result |
|---|---:|
| Max absolute logit difference | 0.716969 |
| Mean absolute logit difference | 0.178340 |
| Cosine similarity | 0.9993875 |
| Top-1 match | True |
| Greedy prefix | 31/53 tokens |

### 5.7 Interpretation of the parity output

High cosine similarity indicates that the compared logit vectors are directionally similar. It does not guarantee identical rankings for every token. A small difference between close competing logits can change the greedy argmax; autoregressive generation then feeds the changed token into the next step and can diverge further.

The current script calculates and prints these diagnostics but does not define numerical acceptance thresholds. Its successful process exit means the diagnostic ran to completion; it must not be interpreted as a strict parity pass.

The next accuracy step is to inspect full top-k rankings and per-token logits, define explicit tolerances, and isolate differences before modifying kernels.

## 6. llama.cpp CPU baseline (completed 2026-12-02)

The separate CPU-only Kaggle benchmark notebook built llama.cpp at commit `800ae7e238eb42785f97e0d83e76b728d7d4e399`, converted the Qwen3-0.6B BF16 checkpoint to GGUF Q8_0 and ran `llama-bench` at 1, 2 and 4 threads. Each thread configuration used one warm-up and five measured repetitions for prefill and decode. The benchmark records report CPU backend execution, with CUDA disabled.

Raw result and run metadata: [results/llama_cpp_cpu_baseline.json](../results/llama_cpp_cpu_baseline.json).

### Median throughput

| Threads | Prefill (tok/s) | Decode (tok/s) |
|---:|---:|---:|
| 1 | 45.68 | 9.11 |
| 2 | 79.52 | 16.04 |
| 4 | 94.17 | 20.62 |

The 4-thread configuration produced the highest measured throughput in this baseline. These results characterize llama.cpp CPU performance under the recorded Kaggle runtime; they do not establish a winner against the assembly engine.

### Comparison limitations

- The existing assembly measurements are two-thread smoke tests, not matched benchmark runs.
- The assembly smoke prompt used 25 input tokens and generated 53 tokens; the llama.cpp baseline used a 128-token prompt and 128-token generation workload.
- llama.cpp `llama-bench` uses batched prompt processing, while Phase 1 assembly uses token-by-token prefill. Prefill results are therefore not a direct like-for-like comparison.
- Q8_0 is the same quantization family, but the assembly `.asmbin` and llama.cpp GGUF conversion paths are not guaranteed bit-identical.
- A matched prompt/greedy decode test and matched resource measurements are still required.

## 7. Controlled assembly vs llama.cpp CPU comparison (Kaggle notebook 08, Version 3)

Notebook 08 completed its Save-and-Run-All execution on 2026-12-06. Kaggle reported a total execution duration of 1,396.3 seconds. The benchmark payload records measurements from 2026-12-06 17:28:02Z through 17:36:15Z. The notebook ran on CPU-only Kaggle and used the same raw prompt, a 128-token generation cap, greedy decoding (`temperature=0`), natural EOS behavior and 1/2/4 thread settings for both engines.

### 7.1 Runtime and source revisions

| Property | Recorded value |
|---|---|
| CPU | Intel(R) Xeon(R) CPU @ 2.20GHz |
| Logical CPUs / affinity | 4 / CPUs 0–3 |
| cgroup quota | `400000 100000` (4 CPU quota) |
| ISA | AVX2, FMA, F16C available; AVX-512F unavailable |
| OS | Linux 6.18.55, x86_64, glibc 2.39 |
| Assembly revision | `31ec3af03ce17c3179488357e24adcf0b3db738e` |
| llama.cpp revision | `845648f8a0a74c018feeb2209df046b16cb7522a` |
| Model | `Qwen/Qwen3-0.6B` from the same BF16 source checkpoint |
| Assembly artifact | `.asmbin v2`, Q8_0 weights, FP16 scales, 643,469,504 bytes |
| llama.cpp artifact | GGUF Q8_0, 804,753,248 bytes |
| Executables | assembly 18,144 bytes; `llama-cli` 1,559,176 bytes |

### 7.2 Workload controls and tokenization

- Prompt SHA-256: `64686e81a92bf2fd69298c35cca2c0c6362ffbbb37ec855ef506529ec0c72313`.
- Maximum new tokens: 128; thread counts: 1, 2 and 4.
- One warm-up per engine/thread setting; five measured repetitions per engine/thread setting; order alternated by repetition.
- Both engines used greedy decoding and natural EOS behavior. The `llama-cli` invocation did not use `--ignore-eos` and set both generation and batch threads to the selected count.
- Qwen3 chat-template kwargs set `enable_thinking=false` to align the empty thinking-block suffix with the assembly prompt builder.
- Smoke-test prompt-token count was 90 for both engines. Assembly emitted token IDs; this pinned `llama-cli` build did not emit prompt token IDs, so exact token-ID equality was not checked.
- All 15 assembly measurements generated 128 tokens (hit the configured cap); all 15 llama.cpp measurements generated 127 tokens and stopped before the cap. The token-count difference and potential generation-sequence divergence are retained as interpretation caveats.
- For llama.cpp, CLI usage counters were zero. Prompt/generated token counts were reconstructed from the reported phase rate multiplied by phase duration and rounded to the nearest integer. All 30 per-phase reconstructions were within 0.000005 token of an integer; the result JSON records the derivation method.

### 7.3 Median throughput and five-run range

Throughput in tokens/second. Each cell reports `median (minimum–maximum)` across five measured runs.

| Engine | Threads | Prefill tok/s | Decode tok/s |
|---|---:|---:|---:|
| Assembly | 1 | 19.17 (18.08–19.99) | 13.90 (12.78–14.09) |
| Assembly | 2 | 33.95 (31.53–35.92) | 24.91 (21.67–25.62) |
| Assembly | 4 | 35.23 (32.82–36.88) | 26.87 (26.31–28.04) |
| llama.cpp | 1 | 38.78 (38.40–39.08) | 10.12 (10.07–10.35) |
| llama.cpp | 2 | 66.16 (24.32–72.47) | 17.84 (14.36–18.38) |
| llama.cpp | 4 | 83.21 (82.28–85.86) | 22.76 (22.23–23.33) |

### 7.4 Interpretation and limitations

- On this run, the llama.cpp median prefill rate was higher at each thread count. The assembly median decode rate was higher at each thread count. These are measured directional outcomes, not a general or final performance-winner claim.
- Prefill is not an algorithmically identical comparison: llama.cpp batches prompt tokens, while this assembly implementation processes them sequentially. Interpret the prefill rates as implementation-specific workload results, not like-for-like kernel efficiency.
- Decode is more directly comparable, but the engines do not produce equal output lengths in this run (128 assembly tokens versus 127 llama.cpp tokens), llama.cpp's prompt/generated token IDs were not emitted, and the Q8_0 exporter paths are not guaranteed bit-identical.
- The 2-thread llama.cpp set contains a pronounced low outlier: prefill 24.32 tok/s, versus 60.59–72.47 for the other four runs. Its decode sample is also the lowest (14.36 tok/s). The median is reported, but this thread setting should be repeated before drawing scaling conclusions.
- The `--perf` SSE token usage counters were zero in this pinned CLI build. The timing/rate products produce integral token counts within <0.000005 token residual, but the derived-count method is less direct than a functioning usage counter and is explicitly recorded in the raw JSON.
- Only executable and model artifact sizes were recorded here. Peak RSS, process CPU utilization/time, memory bandwidth, energy and power were not measured; file size must not be treated as runtime memory consumption.
- Do not merge this dataset with the earlier Intel Xeon Kaggle baseline or the older llama.cpp commit's results. It is a separate run with its own source revisions and method.

Raw artifacts:
- [Controlled comparison JSON](../results/controlled_cpu_comparison_kaggle_v3_20261206.json)
- [Smoke-test evidence](../results/controlled_cpu_smoke_evidence_kaggle_v3_20261206.json)
- [Pinned CLI audit](../results/controlled_cpu_cli_audit_kaggle_v3_20261206.json)

## 8. Phase 2 bare-metal kernel build and boot-chain smoke (2026-12-09)

This is the first local Phase 2 build attempt in the project. It uses the same pinned upstream revision as Phase 1, but in a separate sibling checkout so the main benchmark repository and the upstream source remain unchanged.

### 8.1 Pinned source and build environment

- Upstream: `https://github.com/alesha-pro/llm.asm`.
- Commit: `31ec3af03ce17c3179488357e24adcf0b3db738e`.
- Phase 2 source directory: `02-baremetal-os/`.
- Host: Windows 10 Home Single Language, build 26300; AMD Ryzen 3 3250U (2 physical cores / 4 logical processors); firmware virtualization and SLAT reported enabled.
- Toolchain: MSYS2, NASM 3.02, GNU Make 4.4.1, LLVM LLD/Objcopy 23.1.7, QEMU 11.1.4.
- The default MSYS2 `ld` is a Windows PE linker and does not support the required ELF x86-64 emulation. The build therefore overrides only the linker and objcopy tools with LLVM; no upstream source changes were made.

### 8.2 Build result

Commands run from the pinned upstream checkout:

```bash
make BUILD=build-phase2 \
  OS_LD=/mingw64/bin/ld.lld.exe \
  OBJCOPY=/mingw64/bin/llvm-objcopy.exe \
  os FAST_Q8=1

make BUILD=build-phase2 \
  OS_LD=/mingw64/bin/ld.lld.exe \
  OBJCOPY=/mingw64/bin/llvm-objcopy.exe \
  os-check FAST_Q8=1
```

Both completed successfully. The resulting `build-phase2/asm-llm-os.elf` is 33,044 bytes, SHA-256 `09DADB115EED41983E59EC030F7E78F22AE73D5369DC66F5CF079C8354C3A5BA`. It is an ELF32 i386 Multiboot 1 wrapper containing the ELF64 x86-64 kernel, with entry point `0x00100030`. `os-check` reports static linkage and no dynamic section.

The Multiboot header was independently validated at offset 4096 (within the first 8 KiB): magic `0x1BADB002`, flags `0x00000007`, checksum `0xE4524FF7`, and the 32-bit sum is zero.

### 8.3 QEMU checks and boot-chain smoke

QEMU 11.1.4 lists `tcg` and `whpx` backends. WHPX attempts with both `-cpu host` and `-cpu max` failed at accelerator initialization with `WHPX: No accelerator found` / `failed to initialize whpx: No space left on device`. The Windows optional-feature state could not be queried because DISM returned error 740 (administrator elevation required); the cause is therefore not conclusively identified. See [QEMU WHPX documentation](https://www.qemu.org/docs/master/system/whpx.html).

A no-model boot was then run using QEMU TCG, one vCPU and 128 MiB guest RAM. The QEMU serial file contained:

```text
[FATAL] Missing .asmbin Multiboot module (pass -initrd model.asmbin)
```

QEMU also printed `multiboot knows VBE. we don't`, but it proceeded to load the image. The kernel reached its own expected missing-module guard. This supports that the Multiboot image loaded, the 32-bit bootstrap transitioned into the 64-bit kernel entry, and early CPU-feature and Multiboot magic checks completed. It does not show successful model binding, memory-arena allocation, SMP initialization or inference.

### 8.4 Why the full model boot was not run

The upstream Phase 2 README's normal QEMU command requests a 2 GiB guest and loads the approximately 613.66 MiB `.asmbin v2` initrd. The OS also reserves roughly 449 MiB for KV-cache and scratch memory. The Windows host had approximately 1.47 GiB of free physical RAM during the feasibility check. A full guest was therefore not launched. WHPX currently fails initialization; TCG is available but is substantially slower and still needs enough host memory.

### 8.5 Remaining Phase 2 validation

- Stage `models/qwen3-0.6b-q8_0.asmbin` in the pinned Phase 2 checkout.
- Run the full model boot on a sufficiently provisioned host, preferably with at least 3 GiB free host RAM before launching the 2 GiB guest.
- Verify the model banner, CPU ISA line and SMP-online count.
- Execute a short batch prompt and retain serial output, generated tokens and prefill/decode rates.
- Run `scripts/verify_os.py` against the Phase 1 reference and inspect exact token/byte parity.
- Capture boot-ready time, model-load time, guest/host memory, QEMU RSS/CPU and inference throughput.

Raw artifacts: [build log](../results/phase2_baremetal_build_windows_20261209.log), [structured build evidence](../results/phase2_baremetal_build_windows_20261209.json), [TCG serial output](../results/phase2_kernel_boot_tcg_smoke_20261209.serial.log), and [QEMU boot transcript](../results/phase2_qemu_boot_smoke_windows_20261209.log).

**Phase 2 conclusion:** kernel build and boot-chain smoke are complete; full model loading, bare-metal inference and performance measurements remain pending. Do not present upstream Phase 2 benchmark or parity figures as measurements from this run.

## 9. GPU track status

The GPU-enabled Kaggle runtime exposed two Tesla T4 GPUs and CUDA 13.0. The CPU in that runtime did not expose F16C. The optimized assembly build used on the CPU-only runtime was therefore not assumed compatible with the GPU-enabled runtime.

The GPU notebook currently performs environment inventory only. A llama.cpp CUDA build, model load, and GPU throughput measurement have not yet been run. No GPU performance conclusion is available.

## 10. Conclusions

### Confirmed

1. The upstream Phase 1 assembly inference engine builds successfully on the inspected Kaggle CPU runtime.
2. The included pure-assembly math/SIMD unit tests pass.
3. Qwen3-0.6B exports successfully to the expected Q8_0 `.asmbin v2` artifact.
4. The assembly executable loads the model and generates coherent text.
5. The smoke benchmark prompt count matches at 90 tokens in both engines after applying the Qwen3 chat-template setting.
6. The initial controlled CPU dataset contains 15 measured runs per engine over 1, 2 and 4 threads, with a warm-up for every setting and raw per-run records retained.
7. The observed median results show higher llama.cpp prefill throughput and higher assembly decode throughput on this CPU runtime, subject to the explicit Section 7 caveats.
8. The earlier reference diagnostic reports high cosine similarity, but also non-identical logits and greedy token sequences.
9. The separate llama.cpp CPU-only baseline completed at 1, 2 and 4 threads; raw data remains committed separately.
10. The pinned Phase 2 kernel builds and passes `os-check`; its Multiboot header validates, and a QEMU TCG no-initrd smoke reaches the expected missing-module guard.

### Not established

1. Strict numerical parity or exact prompt-token-ID parity between these two CLIs.
2. A general performance winner across runtimes, processors, models or prompt shapes.
3. Memory/resource efficiency superiority; peak RSS and CPU utilization/time were not measured.
4. GPU acceleration performance.
5. Full Phase 2 model boot, inference, parity or performance; only the kernel build and no-initrd boot-chain smoke have been observed.

The current defensible conclusion is that Phase 1 reproduction, the initial controlled CPU CLI comparison, and the Phase 2 kernel build/boot-chain smoke are complete. The Phase 2 model initrd has not been loaded, so bare-metal inference and its parity/performance remain open. Resource profiling and numerical-parity analysis also remain open.

## 11. Next steps

1. Stage the Qwen3-0.6B Q8_0 `.asmbin v2` initrd in the pinned Phase 2 checkout and boot the full guest on a host with at least 2 GiB guest RAM plus safe host headroom.
2. Verify the Phase 2 model banner, CPU ISA line and SMP-online count; execute a short batch prompt and run `scripts/verify_os.py` against Phase 1.
3. Capture Phase 2 boot-ready/model-load time, guest/host memory, QEMU RSS/CPU and inference throughput; keep upstream claims separate from measured values.
4. Measure peak RSS, system memory, process CPU utilization and CPU time for the Phase 1 engines; keep executable/model size separate from runtime memory.
5. Repeat the 2-thread llama.cpp condition to investigate the low outlier and improve confidence in thread-scaling behavior.
6. Inspect full top-10 token IDs/logits and rank positions; define numerical acceptance criteria and investigate the existing parity differences.
7. Optionally build llama.cpp with CUDA in the separate GPU runtime and capture GPU throughput/utilization/memory.
8. Update conclusions only when resource, correctness and Phase 2 evidence is available.

For the full work breakdown and status, see [PROJECT_PROGRESS.md](PROJECT_PROGRESS.md).

## 12. Reproducibility and artifact policy

- The notebooks pin the upstream repository commit used for this reproduction.
- Model weights and generated binaries are downloaded/generated at runtime and excluded from Git.
- Kaggle hardware allocations can change; record a fresh environment report for each session.
- Do not compare measurements from different Kaggle runtime classes as if they were controlled runs.
