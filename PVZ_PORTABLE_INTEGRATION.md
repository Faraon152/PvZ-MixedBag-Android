# PvZ-Portable integration experiment

This branch is an isolated build experiment. It pins the upstream project as a Git submodule at the exact commit corresponding to upstream release 0.3.2:

- Upstream: https://github.com/wszqkzqk/PvZ-Portable
- Pinned commit: `e8c1431375c41d269badfdbfa0aee2d4f97a77ec`
- Upstream license: LGPL-3.0-or-later
- Submodule path: `third_party/PvZ-Portable`

## Why a submodule

The upstream project already contains a mature C++20 game runtime and Android SDL3/OpenGL ES application. Keeping it as a pinned submodule preserves upstream attribution, license notices, and a clear update boundary. It avoids copying a large third-party codebase into this repository or silently forking it.

## Build

The workflow `.github/workflows/pvz-portable-eval.yml` checks out the pinned submodule, installs the Android toolchain and vcpkg dependencies, builds the upstream Android arm64 APK, verifies that the APK exists, and uploads it as a CI artifact.

The workflow output is an **upstream base PvZ-Portable APK**, not a Mixed Bag build. It is only a baseline smoke-test candidate.

## Mixed Bag status

Compatibility is unverified. The upstream engine targets official PvZ GOTY resources. Mixed Bag may include both resource changes and executable-level gameplay patches. The submodule alone does not implement those patches.

The Mixed Bag resource archive must be inspected and tested against the upstream importer/runtime before claiming compatibility. No proprietary game assets are copied into this repository.

## Licensing

The upstream source remains in its own LGPL-3.0-or-later repository and is referenced at a fixed commit. Any later combined distribution must preserve its license/copyright notices and meet the applicable LGPL source and relinking requirements. Dependencies retain their own licenses.

## Decision gate

Do not merge this experiment into `main` and do not replace the existing Android project until:
1. the upstream Android build succeeds in CI;
2. the APK is installed and smoke-tested on an ARM64 Android device;
3. the user's legally obtained resource set imports and loads;
4. Mixed Bag-specific gameplay differences are inventoried and their implementation cost is understood.
