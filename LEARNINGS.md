# Key Learnings — asm-llm-benchmark

This file is a personal revision guide based on the experiment completed so far. It includes basic terminology, implementation concepts, experimental observations, and interview-ready takeaways.

## 1. Basic definitions and terminology

### Bare-metal engineering
Bare-metal engineering is the development of software that runs directly on hardware, without relying on a general-purpose operating system to manage the application environment. A bare-metal program may need to initialize the CPU, memory, devices, interrupts, and other hardware resources itself. In this project, Phase 2 explores a bootable OS/kernel-style environment; it is distinct from the Linux-hosted Phase 1 inference executable.

### LLM runtime
An LLM runtime is the software responsible for executing a trained language model and generating outputs from input tokens. It handles model loading, tensor operations, memory allocation, token generation, and often CPU/GPU execution. In this project, the assembly inference engine and llama.cpp are different runtime implementations that can execute a compatible model.

### LLM inference engine
An inference engine is the core implementation that performs the computations required to use a trained model. It executes operations such as embedding lookup, attention, normalization, feed-forward layers, and output-logit calculation. The assembly engine in this experiment implements these operations using x86-64 assembly routines.

### Model checkpoint
A model checkpoint is a saved set of trained model parameters, usually stored as tensors in files such as Safetensors. The Qwen3-0.6B BF16 checkpoint is the original model source used in this experiment before conversion to the assembly engine's binary format.

### Token and tokenizer
A token is a unit of text processed by a language model. It may represent a word, part of a word, punctuation, or another text fragment. A tokenizer converts input text into token IDs; the model processes those IDs and produces scores for possible next tokens. Tokenizer configuration, including a chat template where applicable, is part of the input contract.

### Logits
Logits are the raw, unnormalized scores produced by a language model for the possible next tokens. A decoding strategy uses these scores to select or sample the next token. Comparing logits is useful when validating whether two inference implementations are numerically close.

### Greedy decoding
Greedy decoding selects the token with the highest logit at each generation step. It is deterministic when the input, model, and computation are fixed. Even a small numerical change can alter which token has the highest score if two candidates are close.

### Greedy token mismatch
A greedy token mismatch occurs when two implementations choose different next-token IDs under greedy decoding for the same intended input and model. It can happen even when their logit vectors have high cosine similarity: a small score difference near the top-ranked candidates can reverse their order. After the first different token, the two autoregressive runs receive different contexts, so later outputs may diverge further.

### Autoregressive generation
Autoregressive generation means that a model produces one token at a time and feeds each generated token back as part of the context for predicting the next token. This is why an early token mismatch can cause the remainder of two generated sequences to differ.

### LLM prefill
Prefill is the stage where the runtime processes the input prompt and builds the model state needed for generation. It processes the prompt tokens before new output tokens are generated.

### LLM decode
Decode is the stage where the runtime generates output tokens sequentially. Decode throughput is commonly measured in generated tokens per second. Prefill and decode stress the runtime differently, so they should be measured and reported separately.

### Quantization
Quantization represents model weights or activations using lower-precision numeric formats to reduce storage and/or computation cost. It can make model files smaller and inference more efficient, but it introduces numerical approximation compared with the original higher-precision values.

### Q8_0
Q8_0 is a block-based 8-bit weight quantization format used by this project's export path. Values are represented using 8-bit quantized elements together with scale information for each block. This project exports the Qwen3-0.6B checkpoint into the assembly runtime's `.asmbin v2` format using Q8_0 weights and FP16 scales.

### LLM kernel
A kernel is a low-level computational routine that performs a focused operation, such as matrix multiplication, RMS normalization, activation, or rotary embedding. Optimizing kernels can improve overall inference speed, but passing isolated kernel tests does not by itself prove complete model correctness.

### CPU instruction-set architecture (ISA) extensions
An ISA extension is an additional set of processor instructions that software can use to accelerate certain operations. AVX2, FMA, and F16C are examples relevant to this experiment. An optimized executable must only run on a CPU that exposes the instructions it uses.

### NASM and ELF
NASM (Netwide Assembler) is an assembler that translates x86 assembly source into machine-code object files. ELF (Executable and Linkable Format) is a standard binary format used by Linux for object files and executables. The Phase 1 build produces a Linux x86-64 ELF executable.

### Bare-metal OS versus Linux-hosted executable
A Linux-hosted executable runs as a process under Linux and relies on the operating system for services such as process scheduling and memory management. A bare-metal image boots and runs without a general-purpose host OS providing those services. Phase 1 in this project is Linux-hosted; Phase 2 is the separate bare-metal exploration.

### Numerical parity
Numerical parity means that two implementations produce sufficiently close numerical results for the same model and inputs, according to explicitly defined tolerances. It does not always require bit-for-bit equality, especially when different kernels or floating-point operation orders are used. A parity claim should state the metrics and acceptance thresholds.

### Cosine similarity
Cosine similarity measures the angular similarity between two vectors. A value close to 1 indicates that the vectors point in nearly the same direction. It does not guarantee that every element is equal or that the highest-ranked token is identical.

### GEMM and GEMV
GEMM means general matrix-matrix multiplication; GEMV means general matrix-vector multiplication. GEMM can process multiple input vectors together, while GEMV multiplies a matrix by one vector. Their performance characteristics differ, which matters when comparing prompt prefill and single-token decode workloads.

### KV cache
The key-value (KV) cache stores attention keys and values from previously processed tokens so the runtime does not need to recompute them for every generated token. Cache layout and memory access patterns can significantly affect decode performance and memory use.

## 2. Native assembly build pipeline

- NASM translates x86-64 assembly source into ELF object files.
- The linker combines object files into an executable.
- A statically linked ELF can run without dynamically loading the usual shared libraries for its linked functionality.
- Building a targeted Makefile target is safer than invoking every phase of a multi-project repository.
- `file`, `ls -lh`, and unit-test scripts are useful first-level build verification tools.

## 3. CPU instruction-set compatibility

- An optimized binary may depend on CPU ISA extensions such as AVX2, FMA, and F16C.
- Runtime CPU flags matter more than the host processor's marketing name.
- Kaggle CPU and GPU sessions can expose different CPU models and feature sets.
- The optimized `FAST_Q8=1` path was built on the CPU runtime that exposed AVX2, FMA, and F16C.
- The GPU runtime did not expose F16C; never assume an optimized CPU binary is compatible with every runtime.

## 4. Quantized model export

- The source checkpoint was BF16; the assembly runtime consumes a custom `.asmbin v2` file.
- Q8_0 stores quantized weights in a compact representation with associated scale values.
- FP16 scales reduce scale-storage overhead compared with FP32 scales.
- The export process wrote 28 transformer layers and produced a 613.66 MiB artifact.
- The exporter verified that the model's embedding and language-model head tensors were exactly identical in this checkpoint.

## 5. Kernel unit tests versus end-to-end correctness

- Passing math/SIMD kernel tests proves the tested operations meet their test tolerances.
- It does not prove every transformer operation, cache update, or generation step is numerically identical to a reference implementation.
- End-to-end validation requires comparing logits and generated tokens under matched inputs.

## 6. Numerical similarity versus greedy token equality

- Cosine similarity measures the angle between vectors, not elementwise equality.
- Small logit differences can change the ordering of close candidate tokens.
- Greedy decoding chooses the maximum-logit token; a small ranking change can alter the next token.
- Once autoregressive sequences diverge, later contexts differ, and subsequent outputs can diverge substantially.
- High cosine similarity and low greedy-token agreement can coexist.

## 7. Reading verification metrics carefully

- The diagnostic's `top10_match` compares ten IDs but prints only five IDs from each list.
- A displayed top-five match does not prove full top-ten equality.
- Positional match count is not the same as consecutive greedy-prefix match.
- A process exit code of zero means the script ran successfully; it does not imply that all reported comparisons passed.
- Numerical acceptance thresholds must be explicitly defined before declaring parity.

## 8. Prefill and decode are different workloads

- Prefill processes the prompt context.
- Decode generates tokens autoregressively, generally one token at a time.
- Throughput should be reported separately for prefill and decode.
- The upstream project notes that llama-bench prefill uses batched GEMM, while the assembly implementation uses token-by-token GEMV. This methodology difference must be disclosed in comparisons.

## 9. Experimental controls

- A two-thread smoke test is appropriate as a first check on a runtime exposing two physical cores.
- It is not enough to identify the best thread count.
- A benchmark should include warm-up, repeated runs, consistent prompt/token counts, and recorded CPU quota/affinity.
- Report median and spread, not just the fastest run.
- Do not mix measurements from different Kaggle runtime classes.

## 10. Tokenizer configuration matters

- The tokenizer JSON alone was insufficient for the verification script's chat-template operation.
- The missing `tokenizer_config.json` contained the chat template.
- Once downloaded, the tokenizer's generated prompt IDs matched the assembly/Python reference IDs exactly.
- When reproducing model pipelines, tokenizer configuration is part of the model input contract.

## 11. Current project status

### Completed
- Kaggle CPU/GPU environment inspection.
- NASM installation in Kaggle.
- Phase 1 assembly build.
- Math/SIMD unit tests.
- Qwen3-0.6B Q8_0 export.
- Assembly inference smoke test.
- Reference diagnostic execution.
- llama.cpp CPU-only baseline at 1, 2 and 4 threads.
- Initial controlled assembly-versus-llama.cpp CPU CLI comparison on Kaggle Version 3 with 15 measured runs per engine across 1/2/4 threads; results and methodology caveats are documented in `docs/PROJECT_REPORT.md`.
- Phase 2 bare-metal kernel build at the pinned upstream revision; `os-check` and Multiboot-header validation passed, and a 128 MiB QEMU TCG no-initrd smoke reached the kernel's expected missing-module guard. Details are in `docs/PHASE2_BAREMETAL_BUILD.md`.

### Pending
- Full numerical-difference investigation.
- Runtime resource profiling and repeat of the 2-thread llama.cpp condition due to a low outlier.
- llama.cpp CUDA/GPU benchmark.
- Full Phase 2 `.asmbin` model boot, inference and parity/benchmarking; the current no-initrd boot smoke is not a model-inference result.

## 12. Interview-ready takeaways

1. **Why inspect CPU flags?** Optimized native code can execute unsupported instructions if the runtime lacks the required ISA extensions.
2. **Why separate prefill and decode?** They stress different execution patterns and should not be collapsed into one throughput number.
3. **Why can cosine similarity be high while generated text differs?** Greedy token selection depends on the exact ranking of the largest logits; small differences near the decision boundary can change the token.
4. **Why is a passing unit test suite insufficient?** Unit tests cover selected kernels, not every interaction in the full model inference pipeline.
5. **Why keep CPU and GPU experiments separate?** Different runtime configurations can change both the accelerator and the CPU host/feature exposure, confounding comparisons.


## 13. Controlled CPU benchmark findings (Phase 3A)

The Phase 3A comparison used Qwen/Qwen3-0.6B on a Kaggle CPU runtime with an Intel Xeon CPU at 2.20 GHz, four logical CPUs, a four-CPU cgroup quota, and AVX2/FMA/F16C support. Each engine/thread configuration had one warm-up and five measured repetitions. The prompt contained 90 tokens; temperature was zero (greedy); natural EOS stopping was used; thread counts were 1, 2 and 4.

### Decode versus prefill

- **Prefill** processes the input prompt and builds the state used by generation. In this experiment, llama.cpp had higher median prefill throughput at every thread count: 38.78 vs 19.17 tok/s (1 thread), 66.16 vs 33.95 tok/s (2 threads), and 83.21 vs 35.23 tok/s (4 threads).
- **Decode** generates output tokens autoregressively. Assembly had higher median decode throughput in all tested settings: 13.90 vs 10.12 tok/s (1 thread), 24.91 vs 17.84 tok/s (2 threads), and 26.87 vs 22.76 tok/s (4 threads).
- Do not combine prefill and decode into one throughput number. They exercise different computational paths and have different bottlenecks.
- The prefill comparison is not algorithmically equivalent: llama.cpp batches prompt tokens, while this assembly path processes prompt tokens sequentially. The throughput difference cannot be attributed solely to instruction-level efficiency.
- Decode is more directly comparable, but still needs the generated-token count, EOS behavior, quantization and runtime details alongside the throughput.

### Thread scaling

- Assembly decode throughput increased from 13.90 tok/s at one thread to 24.91 tok/s at two threads (about 1.79x), then to 26.87 tok/s at four threads (about 1.08x over two threads).
- llama.cpp decode throughput increased from 10.12 to 17.84 tok/s (about 1.76x) and then to 22.76 tok/s at four threads (about 1.28x over two threads).
- Assembly's measured 1-to-4-thread decode gain was about 1.93x; llama.cpp's was about 2.25x.
- These measurements show a weaker assembly scaling gain from two to four threads. They do not identify the cause. Memory bandwidth, synchronization, scheduling, work partitioning, cache locality and matrix-vector parallelism are profiling hypotheses, not established findings.

### Quantization and numerical behavior

- Both model exports use the Q8_0 quantization family, but the assembly `.asmbin v2` and llama.cpp GGUF export paths are not guaranteed to produce bit-identical quantized weights.
- The assembly export uses FP16 scales. The assembly artifact is 643,469,504 bytes; the GGUF artifact is 804,753,248 bytes. File size alone does not establish numerical equivalence or runtime efficiency.
- Different exporters, dequantization paths, floating-point operation order and kernels can change logits. Under greedy decoding, a small ranking change between close logits can change the selected token and cause subsequent autoregressive contexts to diverge.
- The controlled runs generated 128 tokens for assembly and 127 for llama.cpp under natural EOS behavior. Exact generated-token sequence parity was not established.

### Measurement limitations and evidence discipline

- The benchmark ran on one Kaggle CPU runtime: Intel Xeon CPU @ 2.20 GHz, four logical CPUs, cgroup quota `400000 100000`, Linux 6.18.55, AVX2/FMA/F16C enabled and AVX-512F disabled. Do not generalize these values to other CPUs or runtime classes.
- Five measured samples per engine/thread setting support median and spread reporting, but do not eliminate host scheduling or runtime noise.
- The 2-thread llama.cpp prefill samples ranged from 24.32 to 72.47 tok/s, with a median of 66.16 tok/s. The low sample materially affects the mean and should be investigated in a repeat run.
- llama.cpp's pinned CLI returned zero usage counters; generated token counts were inferred from throughput multiplied by phase duration. Treat these as derived counts, not native usage counters.
- The CLI audit verified relevant flags and behavior. The assembly CLI did not advertise an ignore-EOS option, while llama.cpp did; the controlled run used natural EOS behavior rather than forcing equal output lengths.
- The separate smoke evidence matched the prompt token count at 90, but generated 16 assembly tokens and 15 llama.cpp tokens. It is a CLI smoke check, not the repeated comparison dataset.
- Preserve the raw comparison, CLI audit and smoke evidence JSON files unchanged. Documentation should interpret them, not overwrite or normalize the source measurements.
- Kaggle-hosted Linux measurements, QEMU TCG execution and native bare-metal measurements are different experiment classes. Phase 3A does not establish native bare-metal performance.

## 14. Phase 3A takeaway

The measured assembly runtime showed a decode-throughput advantage over this pinned llama.cpp build on this specific Kaggle CPU runtime, while llama.cpp had substantially higher prefill throughput. Assembly's decode scaling flattened between two and four threads. These results justify targeted profiling and a carefully controlled follow-up; they do not establish an overall winner, numerical parity, or bare-metal performance.
