# Key Learnings — asm-llm-benchmark

This file is a personal revision guide based on the experiment completed so far.

## 1. Native assembly build pipeline

- NASM translates x86-64 assembly source into ELF object files.
- The linker combines object files into an executable.
- A statically linked ELF can run without dynamically loading the usual shared libraries for its linked functionality.
- Building a targeted Makefile target is safer than invoking every phase of a multi-project repository.
- `file`, `ls -lh`, and unit-test scripts are useful first-level build verification tools.

## 2. CPU instruction-set compatibility

- An optimized binary may depend on CPU ISA extensions such as AVX2, FMA, and F16C.
- Runtime CPU flags matter more than the host processor's marketing name.
- Kaggle CPU and GPU sessions can expose different CPU models and feature sets.
- The optimized `FAST_Q8=1` path was built on the CPU runtime that exposed AVX2, FMA, and F16C.
- The GPU runtime did not expose F16C; never assume an optimized CPU binary is compatible with every runtime.

## 3. Quantized model export

- The source checkpoint was BF16; the assembly runtime consumes a custom `.asmbin v2` file.
- Q8_0 stores quantized weights in a compact representation with associated scale values.
- FP16 scales reduce scale-storage overhead compared with FP32 scales.
- The export process wrote 28 transformer layers and produced a 613.66 MiB artifact.
- The exporter verified that the model's embedding and language-model head tensors were exactly identical in this checkpoint.

## 4. Kernel unit tests versus end-to-end correctness

- Passing math/SIMD kernel tests proves the tested operations meet their test tolerances.
- It does not prove every transformer operation, cache update, or generation step is numerically identical to a reference implementation.
- End-to-end validation requires comparing logits and generated tokens under matched inputs.

## 5. Numerical similarity versus greedy token equality

- Cosine similarity measures the angle between vectors, not elementwise equality.
- Small logit differences can change the ordering of close candidate tokens.
- Greedy decoding chooses the maximum-logit token; a small ranking change can alter the next token.
- Once autoregressive sequences diverge, later contexts differ, and subsequent outputs can diverge substantially.
- High cosine similarity and low greedy-token agreement can coexist.

## 6. Reading verification metrics carefully

- The diagnostic's `top10_match` compares ten IDs but prints only five IDs from each list.
- A displayed top-five match does not prove full top-ten equality.
- Positional match count is not the same as consecutive greedy-prefix match.
- A process exit code of zero means the script ran successfully; it does not imply that all reported comparisons passed.
- Numerical acceptance thresholds must be explicitly defined before declaring parity.

## 7. Prefill and decode are different workloads

- Prefill processes the prompt context.
- Decode generates tokens autoregressively, generally one token at a time.
- Throughput should be reported separately for prefill and decode.
- The upstream project notes that llama-bench prefill uses batched GEMM, while the assembly implementation uses token-by-token GEMV. This methodology difference must be disclosed in comparisons.

## 8. Experimental controls

- A two-thread smoke test is appropriate as a first check on a runtime exposing two physical cores.
- It is not enough to identify the best thread count.
- A benchmark should include warm-up, repeated runs, consistent prompt/token counts, and recorded CPU quota/affinity.
- Report median and spread, not just the fastest run.
- Do not mix measurements from different Kaggle runtime classes.

## 9. Tokenizer configuration matters

- The tokenizer JSON alone was insufficient for the verification script's chat-template operation.
- The missing `tokenizer_config.json` contained the chat template.
- Once downloaded, the tokenizer's generated prompt IDs matched the assembly/Python reference IDs exactly.
- When reproducing model pipelines, tokenizer configuration is part of the model input contract.

## 10. Current project status

### Completed
- Kaggle CPU/GPU environment inspection.
- NASM installation in Kaggle.
- Phase 1 assembly build.
- Math/SIMD unit tests.
- Qwen3-0.6B Q8_0 export.
- Assembly inference smoke test.
- Reference diagnostic execution.

### Pending
- Full numerical-difference investigation.
- llama.cpp CPU baseline.
- Controlled CPU comparison.
- llama.cpp CUDA/GPU benchmark.
- Bare-metal OS feasibility and benchmarking.

## 11. Interview-ready takeaways

1. **Why inspect CPU flags?** Optimized native code can execute unsupported instructions if the runtime lacks the required ISA extensions.
2. **Why separate prefill and decode?** They stress different execution patterns and should not be collapsed into one throughput number.
3. **Why can cosine similarity be high while generated text differs?** Greedy token selection depends on the exact ranking of the largest logits; small differences near the decision boundary can change the token.
4. **Why is a passing unit test suite insufficient?** Unit tests cover selected kernels, not every interaction in the full model inference pipeline.
5. **Why keep CPU and GPU experiments separate?** Different runtime configurations can change both the accelerator and the CPU host/feature exposure, confounding comparisons.
