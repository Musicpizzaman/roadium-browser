# Roadium 801003752 for Android Automotive internal testing

[Sign and upload the new ARM64 bundle](../../PLAY_CONSOLE_UPDATE_801003752.md)
using the existing upload key. Google Play acceptance and physical car
testing are still pending.

## Cause and change

The 801003732 upload supplied a minimum ARCore version in XR but no
dependency declaration. Build 801003742 declared ARCore optional in base
but still left the minimum in XR. Play rejected both. The signer preserved
every original ZIP entry in 801003742. Both rejected files used the same
upload certificate.

Overlay 0013 merges Chromium's `arcore_base_manifest_java` dependency into
base even with AR runtime support disabled. The SDK supplies both its
package query and the minimum version. The base application now contains
`com.google.ar.core=optional` and `com.google.ar.core.min_apk_version=240920000`.
No AR camera is required.

## Checks

- The [ARM64 compiler record](arm64-build-manifest.json) identifies the
  complete source and unsigned release. The [bundle checks](verification.json)
  include both signed negative controls. The verifier compares the base
  minimum against the pinned SDK. Both prior layouts fail this check.
- Of 3,978 entries, the five manifests changed only in version code and ARCore
  metadata or query placement. The five DEX files matched after normalizing
  version codes and excluding header checksums and signatures. All other
  payloads matched 801003742.
- [17 overlay tests](loader.log), [18 release tests](gates.log) and
  [10 packaging tests](resources.log) passed. The loader exercises failed
  patch application and rollback. The installed Windows signer passed
  74 fixture checks.
- The signing script embedded in the installed signer matched the source.
  Signing a separate copy with a disposable key passed strict verification
  and bundletool validation. Every original entry was byte-identical after
  signing. The copy signed for testing is excluded from the release.
- For [Android 12](car-api31.json) and [Android 16](car-api36.json),
  bundletool extracted the APKs from the test-signed bundle for an ARM64
  Automotive profile without hand tracking. Both base APKs carried both
  metadata values. Neither required XR. These simulations do not establish
  the number of eligible vehicles on Google Play.
- [Earlier playback tests](../release-801003732/README.md) cover the browser
  functionality. Live video and physical-car checks were not repeated for
  this packaging change.
