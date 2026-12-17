# Roadium Browser 801003742 for Automotive internal testing

Use this build to replace the rejected 801003732 upload in the existing
Roadium Browser draft. The XR module specifies a minimum ARCore version.
The base manifest now marks ARCore optional. Google Play must accept the
new file before it can count devices for this update.

## 1. Sign the replacement

1. Start Docker Desktop and open **Roadium Bundle Signer**.
2. Click **Browse** and select this unsigned input.

   `E:\Android Auto Projects\RoadiumBuild\artifacts\153.0.8010.37-roadium-play-fix-801003742-arm64\Roadium-Browser-801003742-arm64.aab`

3. Keep the default output name **Roadium-Browser-801003742-arm64-signed.aab**.
   Enter your existing Roadium upload-key password in both masked fields.
   Keep it private. Click **Sign bundle** and wait for **Signed and verified**.

## 2. Replace the failed upload

1. In [Play Console](https://play.google.com/console/), return to the existing
   **Roadium Browser → Android Automotive OS → Internal testing** draft.
   From **Preview and confirm**, go back to **Create release**. Keep the draft.
2. Click the **×** on the failed 801003732 file if it is still listed.
   Leave 801003722 under **Not included**. Keep that version installed on the car.
3. Click **Upload** and choose only **Roadium-Browser-801003742-arm64-signed.aab**.
   Wait for processing. Look for version **801003742** (153.0.8010.37) under
   the new app bundles. If the filename has a red error or no version appears,
   stay on this page and save the exact upload error.
4. The existing English notes can stay. A suggested release name is
   **Roadium playback and Shields 801003742**. If you need the notes again,
   paste this text into the English field.

```text
<en-US>
Improved handling of YouTube ads before and during videos. Playback now stays paused when you return from Settings. Fixed saved site exceptions and filter updates after an offline start. Please test video playback and Shields while parked.
</en-US>
```

## 3. Check the draft before rollout

- If the advertising ID warning remains, save the draft and open **App content →
  Advertising ID**. Answer for the app and all included SDKs. This build has
  no Google Play services advertising ID permission. Choose **No** if the app
  and its SDKs do not use the advertising ID. Save and return to the draft.
- Click **Next** only after the new bundle has processed. Check for **801003742**
  under **New app bundles** and confirm that the car count has recovered.
  The previous release supported 26 cars. If any are lost, open the device
  comparison and review the exclusions before proceeding.
- Once there are no blocking errors, review the tester list and confirm
  **Android Automotive OS → Internal testing** before starting the rollout.
  Keep production unchanged.
- When the update is available, park the car and use the tester account to
  choose **Update**. Check saved Shields settings, pre-roll and mid-roll
  behavior, and whether playback stays paused after a trip to Settings.

See [Google’s ARCore configuration](https://developers.google.com/ar/develop/java/enable-arcore),
[advertising ID guidance](https://developer.android.com/about/versions/13/behavior-changes-13#advertising-id)
and [release instructions](https://support.google.com/googleplay/android-developer/answer/9859348?hl=en).
