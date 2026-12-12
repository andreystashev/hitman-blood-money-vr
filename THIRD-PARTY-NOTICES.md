# Third-party notices

The [MIT license](LICENSE) applies to original Blood Money VR code, including the project's
shared launcher and support headers under `vendor/vr-mod-shared` and the Blood Money VR
D3D9On12 selector. The shared headers are maintained by the author across the VR mods.
The pinned revisions are documented in the [source repository](https://github.com/andreystashev/hitman-blood-money-vr/blob/main/vendor/README.md).

Blood Money VR is an unofficial modification. It requires a supported copy of the original
Windows game. Hitman: Blood Money and its game content belong to their respective owners.
Game addresses and ABI signatures identify supported executable builds. ReGlacier / ReHitman
provided a reference for engine research.

| Component | License or notice in the package |
| --- | --- |
| MinHook, including its disassembler notices | `MINHOOK-LICENSE` |
| Valve OpenVR | `OPENVR-LICENSE` |
| Khronos OpenXR loader and its JsonCpp dependency | `OPENXR-LICENSE` and `JSONCPP-LICENSE` |
| DXVK redistributable | `renderer-dxvk-x86/LICENSE` |
| Blood Money VR D3D9On12 selector | `renderer-d3d9on12-x86/NOTICE.txt` |
| LLVM-MinGW runtime code | `licenses/` |
| Oculus PC SDK interface for the native Meta connection | `OCULUS-SDK-LICENSE.txt` |
| EarTrumpet Windows audio interface references | `THIRD-PARTY-AUDIO.txt` |

The runtime notices cover the LLVM-MinGW 20261006 toolchain, including LLVM,
libc++, libc++abi, libunwind, compiler-rt and the MinGW-w64 runtime and pthreads.
The Oculus PC SDK headers come from a separate SDK installation for the native Meta build.
The D3D9On12 selector loads the installed Windows system implementation.
The shared GPU transport builds on the author's Kane & Lynch 2 VR implementation.
