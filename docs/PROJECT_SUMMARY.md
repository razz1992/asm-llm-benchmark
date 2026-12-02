# Project Summary

## Objective

Reproduce the Linux x86-64 assembly inference phase of `alesha-pro/llm.asm` on Kaggle, validate its basic correctness, and prepare a controlled comparison against llama.cpp. A separate GPU runtime track is maintained so CPU-only and GPU-enabled environments are not mixed.

## What we assumed

1. The upstream Phase 1 implementation can be built on a Kaggle Linux x86-64 CPU runtime.
2. The optimized `FAST_Q8=1` path requires the exposed CPU features documented upstream (AVX2, FMA, F16C).
3. A Qwen3-0.6B BF16 checkpoint can be exported to the project's Q8_0 `.asmbin v2` format.
4. CPU and GPU runtime results must be treated as separate experiments because the runtime CPU model and feature flags differ.
5. A fair future llama.cpp comparison must use the same model quantization, prompt, token count, runtime, and controlled thread settings.

## What we did

- Inspected Kaggle CPU and GPU runtime capabilities.
- Cloned upstream revision `31ec3af03ce17c3179488357e24adcf0b3db738e`.
- Installed NASM 2.16.01 in Kaggle.
- Built the optimized Phase 1 executable and math test binary.
- Passed all reported pure-assembly math/SIMD unit tests.
- Downloaded Qwen3-0.6B model and tokenizer files.
- Exported a 643,469,504-byte Q8_0 `.asmbin v2` model with FP16 scales.
- Ran two successful assembly inference smoke tests with two threads.
- Ran the upstream reference diagnostic after adding `tokenizer_config.json`.

## What we observed

- Assembly executable: statically linked x86-64 ELF, approximately 18 KB.
- Math/SIMD tests: all passed.
- Export: 613.66 MiB, completed in 10.57 seconds.
- Two smoke runs: decode throughput 33.18 and 32.58 tokens/sec; prefill 44.30 and 44.23 tokens/sec.
- Parity diagnostic: tokenizer prompt IDs matched; assembly vs Python Q8_0 cosine similarity was 0.999692139, but greedy generation matched at only 21 of 52 positions and the full sequences differed.
- Python Q8_0 vs PyTorch FP32 cosine similarity was 0.9997449; greedy prefix was 19/52.
- The verification script returned exit code zero despite reported token mismatches. It has no explicit numerical acceptance thresholds.

## Conclusion

The assembly engine builds, passes its included math/SIMD tests, loads the exported model, and generates coherent text. This is a successful reproduction of the current Phase 1 build-and-smoke-inference workflow.

Strict numerical parity is **not established**. The current diagnostic shows high cosine similarity but non-identical logits and greedy token sequences. Its reporting logic also compares all ten top-token IDs while displaying only the first five, which explains why the shown top-five IDs can match while `top10_match` is false.

No conclusion can yet be made about whether the assembly engine is faster or more efficient than llama.cpp. A controlled llama.cpp CPU benchmark has not been run. The GPU notebook currently records environment capabilities only; no llama.cpp CUDA benchmark has been completed. The bare-metal OS phase is also pending.

## Next work (not yet completed)

1. Inspect the full top-10 token rankings and logit differences.
2. Define explicit numerical acceptance criteria before changing kernels.
3. Build and benchmark llama.cpp on the same CPU-only Kaggle runtime.
4. Run repeated measurements with warm-up and report median/dispersion for prefill and decode separately.
5. Run a separate llama.cpp CUDA experiment on the GPU runtime.
6. Investigate whether QEMU/KVM and the Phase 2 bare-metal path are feasible in the Kaggle environment.
