# Phase 2 Bare-Metal Build and Boot-Chain Report

**Run date:** 2026-12-09
**Status:** Kernel build and Multiboot validation completed; QEMU TCG boot-chain smoke reached the expected missing-model guard. Full model boot and inference are pending.

## 1. Source and isolation

- Upstream repository: https://github.com/alesha-pro/llm.asm
- Pinned revision: `31ec3af03ce17c3179488357e24adcf0b3db738e`
- Phase 2 source: `02-baremetal-os/`
- Local checkout: a separate sibling directory named `llm.asm-phase2`, outside this benchmark repository.
- The pinned upstream source was not modified. Build output was generated under `build-phase2/`.

Phase 2 is a bare-metal x86-64 kernel loaded by a Multiboot 1 loader. It establishes long mode, initializes its own memory arena and hardware interfaces, and loads the `.asmbin` model as a Multiboot module. This is not a Linux guest: QEMU is only the host-side machine emulator.

## 2. Host and toolchain

| Item | Observed value |
|---|---|
| Host OS | Windows 10 Home Single Language, build 26300 |
| CPU | AMD Ryzen 3 3250U |
| Cores / logical processors | 2 / 4 |
| Firmware virtualization / SLAT | Enabled / available |
| Physical RAM visible to Windows | Approximately 13.94 GiB |
| Free RAM during feasibility check | Approximately 1.47 GiB |
| NASM | 3.02 |
| GNU Make | 4.4.1 |
| LLVM LLD / llvm-objcopy | 23.1.7 |
| QEMU | 11.1.4 |

MSYS2 was installed under `E:\Tools\msys64`. MSYS2's default `ld` targets Windows PE and does not support the upstream ELF `elf_x86_64` link emulation. To preserve the upstream assembly sources, the final link and ELF32 wrapper steps used LLVM LLD and LLVM objcopy.

## 3. Build and static validation

Executed from the pinned upstream checkout:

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

Both the build and `os-check` completed successfully.

| Validation | Observed result |
|---|---|
| Kernel artifact | `build-phase2/asm-llm-os.elf` |
| File size | 33,044 bytes |
| SHA-256 | `09DADB115EED41983E59EC030F7E78F22AE73D5369DC66F5CF079C8354C3A5BA` |
| Outer ELF | ELF32 i386 Multiboot 1 wrapper |
| Inner image | ELF64 x86-64 kernel |
| Entry point | `0x00100030` |
| Linkage | Static; no dynamic section |
| Multiboot header offset | 4,096 bytes (inside first 8 KiB) |
| Multiboot flags | `0x00000007` |
| Multiboot checksum | Valid; 32-bit sum is zero |

The Multiboot header was independently scanned in the emitted ELF, and its address, alignment and checksum were verified. This validates the image format and boot header; it does not by itself prove that all runtime subsystems or model inference work.

Raw build output: [phase2_baremetal_build_windows_20261209.log](../results/phase2_baremetal_build_windows_20261209.log)
Structured build evidence: [phase2_baremetal_build_windows_20261209.json](../results/phase2_baremetal_build_windows_20261209.json)

## 4. QEMU availability and accelerator checks

QEMU 11.1.4 was installed using the MSYS2 UCRT64 package.

- QEMU reports `tcg` and `whpx` as compiled-in accelerator backends.
- A WHPX boot attempt with `-cpu host` failed with `WHPX: No accelerator found` and `failed to initialize whpx: No space left on device`.
- Repeating with `-cpu max` produced the same error.
- The Windows Hypervisor Platform optional-feature state could not be queried: DISM returned error 740 because the current shell is not elevated. Therefore, the WHPX failure cause is not conclusively diagnosed and the feature must not be assumed to be either enabled or disabled.
- The upstream Phase 2 README's normal KVM command uses a 2 GiB guest. The available host RAM in this session was below that amount, so a full model guest was not launched.

QEMU WHPX prerequisites are documented by the QEMU project: https://www.qemu.org/docs/master/system/whpx.html.

## 5. TCG boot-chain smoke test

A deliberately small, no-model boot was run to validate the boot path without allocating the model's memory footprint:

```powershell
qemu-system-x86_64.exe -accel tcg,thread=multi -cpu max `
  -machine q35 -m 128M -smp 1 `
  -kernel build-phase2/asm-llm-os.elf `
  -display none -monitor none `
  -chardev file,id=ser0,path=phase2-serial.log `
  -serial chardev:ser0 -no-reboot
```

No `-initrd` was supplied on purpose. The serial output was:

```text
[FATAL] Missing .asmbin Multiboot module (pass -initrd model.asmbin)
```

QEMU also printed `multiboot knows VBE. we don't`; it nevertheless loaded the kernel and the serial log reached the kernel's own missing-module guard.

**What this proves:** QEMU TCG accepted the Multiboot image, entered the kernel's 32-bit bootstrap, reached the 64-bit kernel entry, passed the early CPU feature gate and Multiboot magic check, then followed the expected no-initrd error path.

**What it does not prove:** the model was not loaded; the physical model arena, SMP bring-up and inference path were not exercised. No model output or Phase 2 performance result was produced.

Raw serial output: [phase2_kernel_boot_tcg_smoke_20261209.serial.log](../results/phase2_kernel_boot_tcg_smoke_20261209.serial.log)
Boot transcript: [phase2_qemu_boot_smoke_windows_20261209.log](../results/phase2_qemu_boot_smoke_windows_20261209.log)

## 6. Remaining work

1. Make at least 3 GiB of host RAM available (more headroom is preferable) or move this workload to a machine with sufficient memory.
2. Obtain the Qwen3-0.6B Q8_0 `.asmbin v2` initrd (643,469,504 bytes / approximately 613.66 MiB) in the Phase 2 checkout.
3. Resolve WHPX availability on Windows with an elevated feature check/installation and reboot if supported, or continue with TCG software emulation. TCG is expected to be much slower.
4. Run the complete 2 GiB guest with the kernel and model initrd; first validate the boot banner and SMP count.
5. Run a short batch prompt and capture prefill/decode stats, followed by the upstream verification suite:
   `python3 scripts/verify_os.py --model models/qwen3-0.6b-q8_0.asmbin --run-dir runs/os-verify`.
6. Compare generated token IDs and bytes with Phase 1. Only after a successful model run should Phase 2 be considered reproduced.
7. Capture model load time, guest memory, host QEMU RSS/CPU, kernel ready time, inference throughput and exact runtime metadata.

## 7. Current conclusion

**Phase 2 has progressed beyond source inspection:** the pinned kernel builds, its Multiboot header is valid, and QEMU TCG reached the intended kernel guard. It is still only a build and boot-chain smoke result. Full model loading, bare-metal inference, parity verification, SMP validation, and performance/resource measurements remain pending.

Do not treat the upstream README's model boot, parity or throughput figures as results of this run.
