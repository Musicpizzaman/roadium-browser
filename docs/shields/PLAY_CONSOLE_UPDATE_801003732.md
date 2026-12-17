# Roadium Browser · Android Automotive internal test 801003732

> **Superseded.** Play rejected this build because its XR module included an
> ARCore minimum version without the base dependency declaration. Use the
> [801003752 replacement instructions](PLAY_CONSOLE_UPDATE_801003752.md).
> The steps below are retained for the build history.

## 1. Sign the bundle locally

1. Start Docker Desktop and wait for it to be ready. Open **Roadium Bundle Signer**
   from its desktop shortcut or run
   `E:\Android Auto Projects\RoadiumBuild\RoadiumBundleSigner\RoadiumBundleSigner.exe`.
2. Click **Browse** and select the unsigned bundle in this folder.

   `E:\Android Auto Projects\RoadiumBuild\artifacts\153.0.8010.37-roadium-playback-internal-arm64`

   `Roadium-Browser-801003732-arm64-unsigned.aab`
3. Click **Save as**. Choose a new file beside the original named
   `Roadium-Browser-801003732-arm64-signed.aab`.
4. Enter your existing Roadium upload-key password in both masked fields.
   Keep it private. Click **Sign bundle** and wait for **Signed and verified**.
   If signing fails, save the exact error and keep the existing key.

## 2. Prepare the internal release

1. In [Google Play Console](https://play.google.com/console/), open **Roadium Browser**.
   Go to **Test and release → Testing → Internal testing** and select the
   existing **Android Automotive OS** track. Check the tester list.
2. Confirm that version code **801003732** is available. The previous local
   ARM64 release was **801003722**. The Play Console history has not been checked.
   If this code is taken or a higher version is active, stop and request a new
   build with a higher code.
3. Select **Create new release** or open the intended draft. Upload only
   **Roadium-Browser-801003732-arm64-signed.aab**.
   Keep the unsigned AAB, diagnostic APK and x64 files out of Play Console.
4. Verify the package is `io.github.musicpizzaman.roadium`, the version code is
   **801003732** and the version name is **153.0.8010.37**. If Google reports a
   signing, compatibility or version error, stop and save the exact message.
5. Use **Roadium playback and Shields 801003732** as the release name.
   Paste the following text in the English release notes field.

> Improved handling of YouTube ads before and during videos. Playback now stays paused when you return from Settings. Fixed saved site exceptions and filter updates after an offline start. Please test video playback and Shields while parked.

## 3. Review and update the car

1. Save and review the release. Resolve any blocking errors. Recheck **Android
   Automotive OS → Internal testing** and the tester list before starting the
   internal rollout. Keep production unchanged.
2. Once Play makes the release available, park the car and use the tester account
   to open Roadium's existing Play listing. Choose **Update**. Leave the app
   installed if the update is still pending.
3. Check saved Shields settings and exceptions. Play a video and verify the
   program starts, seeking works, and the volume stays as you set it. Check a
   pre-roll and a mid-roll if one appears. Record the video URL, approximate
   time, and which ads got through. Try switching to Settings and returning.
   Playback should stay paused until you press Play.

Live ad coverage, real vehicle behavior and extended testing remain open.
Fullscreen geometry and a preferred 720p setting are outside this update.

See the [build verification](evidence/release-801003732/README.md),
[Google's internal testing instructions](https://support.google.com/googleplay/android-developer/answer/9845334?hl=en),
[form factor tracks](https://support.google.com/googleplay/android-developer/answer/13295490?hl=en)
and [release steps](https://support.google.com/googleplay/android-developer/answer/9859348?hl=en).
