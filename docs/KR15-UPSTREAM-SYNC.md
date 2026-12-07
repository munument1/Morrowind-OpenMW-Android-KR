# Android KR15 upstream integration (candidate)

- Base: KR14 release `c5df43a44c19fa6f00ceb2bd36206ec077f1cc46`.
- Upstream release tag 0.51.0-20 points to `e3796629a2e5f0f813851b3321f59e80d7efcd2a`, which is missing the two advertised v20 features. Pin actual source `4ef8fef496b09201ca2fde357bc6b5574dda4c9d`, including custom keys in menus, OSK key events and best-attack native patch.
- Upstream APK SHA-256: d8714a4bd4a31a6301250ace20fe76fd5e06750dc34dd00eccf924fb81ba7c5f.
- Preserve 19 Korean engine patches, the legacy /omw migration guard, existing app ID and release certificate, NDK r27d and 16 KiB verification. VersionCode 5120.
- Korean launcher and cheat locale updated. Update check only considers non-prerelease Korean releases with permanent APK assets.
- Windows KR13.2.3 data synchronization and device installation/save tests remain separate gates. Do not change published release metadata or publish until signed artifact, data, upgrade and functional tests have been reviewed.

## Cloud build

The KR15 workflow builds and verifies signed APK and translation data as separate Actions artifacts; no release is automatically published. The data job checks the pinned Android KR14 and Windows KR13.2.3 archives, one Bloodmoon dialogue response and three additional records, plus unchanged Android members. Device QA remains unverified.
