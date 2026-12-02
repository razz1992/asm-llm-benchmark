# Project Report: Pure Assembly LLM Inference Benchmark

## 1. Executive overview

This project reproduces the Phase 1 Linux inference engine from [alesha-pro/llm.asm](https://github.com/alesha-pro/llm.asm) using Kaggle as the execution environment. The target model is Qwen3-0.6B. The current work covers runtime inspection, assembly compilation, included kernel tests, model export, inference smoke tests, and reference diagnostics.

The Phase 1 assembly executable was built and run successfully. The included math/SIMD unit tests passed. However, strict numerical parity has not been demonstrated, and no controlled comparison with llama.cpp has been completed. The GPU runtime has been inspected but not benchmarked.

This report deliberately separates observed results from assumptions and future work.

## 2. Goals and scope

### In scope for the completed phase

- Reproduce the upstream Linux x86-64 Phase 1 build.
- Inspect CPU instruction-set support and available resources.
- Export Qwen3-0.6B to the project's Q8_0 binary format.
- Verify the assembly executable can load the model and generate text.
- Run the upstream Python/PyTorch/assembly reference diagnostic.
- Record environment differences between Kaggle CPU and GPU sessions.

### Planned but not yet completed

- Controlled assembly-versus-llama.cpp CPU benchmarking.
- llama.cpp GPU/CUDA benchmarking.
- Memory-bandwidth, peak-RAM, and energy comparisons.
- Bare-metal OS / Phase 2 execution and benchmarking.
- Root-cause analysis of all numerical differences.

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

## 6. GPU track status

The GPU-enabled Kaggle runtime exposed two Tesla T4 GPUs and CUDA 13.0. The CPU in that runtime did not expose F16C. The optimized assembly build used on the CPU-only runtime was therefore not assumed compatible with the GPU-enabled runtime.

The GPU notebook currently performs environment inventory only. A llama.cpp CUDA build, model load, and GPU throughput measurement have not yet been run. No GPU performance conclusion is available.

## 7. Conclusions

### Confirmed

1. The upstream Phase 1 assembly inference engine builds successfully on the inspected Kaggle CPU runtime.
2. The included pure-assembly math/SIMD unit tests pass.
3. Qwen3-0.6B exports successfully to the expected Q8_0 `.asmbin v2` artifact.
4. The assembly executable loads the model and generates coherent text.
5. The tokenizer prompt IDs match the Hugging Face tokenizer after adding the missing tokenizer configuration.
6. The reference diagnostic reports high cosine similarity, but also non-identical logits and greedy token sequences.

### Not established

1. Strict numerical parity.
2. Superiority over llama.cpp in speed, memory, or efficiency.
3. GPU acceleration performance.
4. Bare-metal OS performance or boot behavior.

The current defensible conclusion is that the Phase 1 assembly build and smoke-inference workflow has been reproduced, while numerical parity and comparative performance remain open validation tasks.

## 8. Next steps

1. Improve parity diagnostics to print full top-10 IDs/logits and rank positions.
2. Define acceptance thresholds for max/mean absolute error, cosine similarity, top-k agreement, and greedy prefix.
3. Investigate assembly-versus-Python Q8_0 differences before optimizing kernels.
4. Build llama.cpp in the same CPU-only Kaggle session.
5. Use matched prompts, quantization, token counts, and thread counts; warm up and run at least three measured repetitions.
6. Report prefill and decode separately, with methodology caveats.
7. Build a separate llama.cpp CUDA path on the GPU runtime.
8. Investigate the feasibility and limitations of the Phase 2 bare-metal OS on the available virtualization platform.

## 9. Reproducibility and artifact policy

- The notebooks pin the upstream repository commit used for this reproduction.
- Model weights and generated binaries are downloaded/generated at runtime and excluded from Git.
- Kaggle hardware allocations can change; record a fresh environment report for each session.
- Do not compare measurements from different Kaggle runtime classes as if they were controlled runs.
