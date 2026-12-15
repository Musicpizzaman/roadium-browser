# Roadium playback and Shields internal test 801003732

Use the [signing and Play Console guide](../../PLAY_CONSOLE_UPDATE_801003732.md)
for the existing Android Automotive OS internal testing track. The ARM64 bundle
is prepared for the existing Roadium upload key. Signing and Play upload are separate manual steps. No production promotion is authorized by this record.

## What changed

[Source commit](https://github.com/Musicpizzaman/roadium-browser/commit/fc7814e36e100974dfd9cea6b42d6f79af1e2f6a)
adds two overlays to the original nine. Overlay 0010 fixes parked media
ownership, saved exceptions, filter recovery after offline startup, redirects
and storage ordering. Overlay 0011 adds player-scoped handling of YouTube
ad markers, delayed media metadata and player JSON. Version code offset 30
yields ARM64 **801003732** and x64 **801003738** for engine 153.0.8010.37.

## Verification

- [GitHub Actions](https://github.com/Musicpizzaman/roadium-browser/actions/runs/49454928958) passed the offline regression workflow for the source commit.
- The [release summary](verification.json) and [suite results](suite.json)
  cover 235 native, 56 Shields and 30 media executions. The [64 theme
  tests](theme.json) also passed.
- [17 overlay tests](loader.log), [10 packaging tests](resources.log) and
  [10 release tests](gates.log) passed. The [Windows offline run](windows-offline-suite.json)
  repeated the overlay and release checks. The loader deliberately applies
  invalid patches to test rollback.
- The [native rule audit](youtube-audit.json) covers all 145 frozen cases.
  The [script checks](youtube-playback.log) used the native results with
  simulated players and ad markers on the mobile and desktop paths. They
  cannot establish how often live YouTube ads will be skipped.
- The installed [x64 upgrade test](installed-update.json) used a clean,
  read-only Automotive emulator. The [previous build](before-upgrade.png)
  and [new build](installed-update-settings.png) both showed filtering paused.
  The saved site, custom rule, advanced opt-out and protection preset survived.
- The [ARM64](arm64-build-manifest.json) and [x64](x64-build-manifest.json)
  manifests bind both packages to the same source tree. All seven ARM64
  libraries and the APK passed [16 KB alignment checks](arm64-alignment.log).
  The [app bundle config](bundle-config.json) requests 16 KB alignment.
  The bundle is neither debuggable nor test-only.

The unsigned ARM64 bundle's SHA-256 is
`c8be7d97ede96b7196ee47511593485bbe587e055f9ff942f003578bde9fc6dc`. The signed copy will have a different hash.

The [production gate](release-status.json) remains blocked. Diagnostic APKs
and unsigned app bundles are excluded from production. Physical Android 12
vehicle behavior, live ad opportunities, extended storage testing and the
other manual checks remain open. Fullscreen geometry and preferred 720p
are outside this candidate.
