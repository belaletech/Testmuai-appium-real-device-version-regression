# AppiumFeatureLab (Android app)

A small Android app made for testing Appium. Each feature has its own screen, and every element has a
clear `resource-id` or `content-desc`, so tests are easy to write.

**Author:** Belal Ahmad (belaletech) · Built for TestMu AI (formerly LambdaTest) Appium version regression

<p>
  <img src="docs/screenshots/splash.png" width="190" alt="Splash">
  <img src="docs/screenshots/home.png" width="190" alt="Home">
  <img src="docs/screenshots/gestures.png" width="190" alt="Gestures">
  <img src="docs/screenshots/about.png" width="190" alt="About">
</p>

## Features

| Card (content-desc) | Category | What it lets you test |
|---|---|---|
| `tile_login` | Basics | Typing, buttons, keyboard. User `admin`, password `admin123` |
| `tile_toast` | Basics | Reading a toast message |
| `tile_alert` | Basics | Accept or dismiss a dialog |
| `tile_gestures` | Gestures | Scroll to "Item 80", swipe, long press, drag and drop |
| `tile_webview` | Web | Switch to the WebView context (local HTML page) |
| `tile_geolocation` | Device | Mock GPS location |
| `tile_device_info` | Device | Android version, model, rotation, timezone, locale |
| `tile_clipboard` | System | Set and read the clipboard |
| `tile_notification` | System | Post a notification and open the notification shade |
| `tile_camera` | Cloud | In-app camera (CameraX) for TestMu AI image injection |
| `tile_biometric` | Cloud | Fingerprint prompt for TestMu AI biometric injection |
| `tile_network` | Cloud | Network check for TestMu AI throttling / offline mode |
| `tile_about` | Info | App, version and developer info |

Deep link: `appiumfeaturelab://about` opens the About screen.

## App flow

```mermaid
flowchart TD
    S["Splash<br/>(1.2 s)"] --> H["Home<br/>search + category chips + feature cards"]
    H -->|"tap card tile_&lt;id&gt;"| F["Feature screen<br/>buttons + result box"]
    F -->|"back"| H
    H -->|"bottom bar: About"| A["About"]
    D["Deep link<br/>appiumfeaturelab://about"] --> A
    R["FeatureRegistry.kt<br/>one line per feature"] -.->|"builds the cards"| H
```

## Build (Windows PowerShell)

You need JDK 17 or newer and the Android SDK (Android Studio installs both).

```powershell
cd android-app
.\gradlew.bat assembleDebug
# APK: app\build\outputs\apk\debug\app-debug.apk
```

Install it on a connected device or emulator:

```powershell
adb install -r -g app\build\outputs\apk\debug\app-debug.apk
```

## Add a new feature (3 steps)

The home screen is built from **one list**: `app/src/main/java/com/belaletech/appiumfeaturelab/FeatureRegistry.kt`.
The card, search and category filter appear automatically.

1. **Make the screen.** Copy a small one (for example `ToastActivity.kt` + `res/layout/activity_toast.xml`).
   Extend `BaseActivity` and call `setupScreen(R.layout.your_layout, "Title")`.
   Give every view a clear `android:id` and the same `android:contentDescription`.
2. **Register the screen** in `AndroidManifest.xml`:
   `<activity android:name=".YourActivity" android:exported="false" />`
3. **Add one line** to `FeatureRegistry.all`:
   ```kotlin
   Feature("your_id", "Your Title", "Short description", Category.DEVICE,
       android.R.drawable.ic_menu_view, YourActivity::class.java),
   ```
   The card gets content-desc `tile_your_id`. Tests open it with `app.open_tile(driver, "your_id")`.

Then add a test in `appium-tests/tests/` and a line in `appium-tests/config/matrix.yaml` under `features:`.

## Locator rules

- Feature screens: `resource-id` = `com.belaletech.appiumfeaturelab:id/<name>`, and `content-desc` = `<name>`.
- Home cards: `content-desc` = `tile_<feature id>` (they share the resource-id `feature_card`).
- Category chips: `content-desc` = `chip_all`, `chip_basics`, `chip_gestures`, ...
- About rows: `content-desc` = `about_developer`, `about_github`, `about_repo`, `about_linkedin`.

## Tech

Kotlin, Android Views + Material Components, CameraX, AndroidX Biometric.
`minSdk 24` (Android 7), `targetSdk 34`, `compileSdk 35`. Package `com.belaletech.appiumfeaturelab`.
`targetSdk 34` keeps the normal layout on Android 15+ (no forced edge-to-edge).
