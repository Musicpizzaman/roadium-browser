# Android Automotive internal test 801003742

Play rejected 801003742 because its base application lacked the ARCore
minimum version. The earlier checks below allowed the value in XR alone.
Use the [801003752 replacement](../../PLAY_CONSOLE_UPDATE_801003752.md).

## Why the previous upload failed

Play rejected 801003732 even though the file passed local signing checks and
bundletool validation. Its XR module declared a minimum ARCore version.
The base application omitted the dependency type when AR support was off.
The draft therefore had no new bundle to serve. The previous 26-car count
needs to be checked again after Play processes the replacement.

Overlay 0012 declares ARCore optional in the base application while leaving
ARCore and OpenXR disabled in the build. No AR camera is required. The
artifact verifier checks all module manifests together. It rejected the
original 801003732 bundle and passed the rebuilt 801003742 bundle.

## Verification

- The [compiler record](arm64-build-manifest.json) identifies the pinned
  engine, 12 overlays and ARM64 outputs. The full build completed with two
  local jobs. The [unsigned AAB comparison](verification.json) records the
  release digest, native alignment, bundled filters and changed entries.
- The only changes across 3,978 ZIP entries were five module manifests and
  five DEX files. Parsed manifests differed only by version code and the
  optional ARCore tag. DEX bytes matched after normalizing version codes
  and excluding the checksum and signature fields in the DEX header.
- [17 overlay tests](loader.log), [14 release tests](gates.log) and
  [10 resource tests](resources.log) passed. The overlay tests deliberately
  exercise invalid patch application and rollback.
- The [Android 12 ARM64 car simulation](car-api31.json) used bundletool to
  generate and extract a device-specific APK set. The delivered base APK
  contained the optional declaration. XR was excluded. The diagnostic APK
  and extracted splits passed ZIP alignment checks. This simulation does
  not predict the exact Play device catalog.
- Static checks found no advertising ID permission or common advertising ID
  API markers. The developer still needs to complete any requested Play
  declaration for the app and its SDKs.

The [playback and upgrade tests](../release-801003732/README.md) apply to
the earlier build. They were not repeated on a vehicle for this packaging
change. This record covers the unsigned file, before manual signing.
