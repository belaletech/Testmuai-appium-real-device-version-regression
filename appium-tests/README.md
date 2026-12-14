# Appium tests: TestMu AI version regression

Python + pytest tests for the **TestMu Feature Lab** app. They run the same feature tests on every
Appium version that TestMu AI (formerly LambdaTest) supports, on **real devices**, **virtual devices
(emulators)** or both, and then make one report.

**Author:** Belal Ahmad (belaletech)

## Flow

```mermaid
flowchart TD
    A["run_matrix.py --device-type real | virtual | both"] --> B["Read config/matrix.yaml<br/>versions, device, feature support"]
    B --> C{"Next device type<br/>+ Appium version"}
    C --> D["pytest runs each test<br/>(new session each test)"]
    D --> E{"Feature works on<br/>this device type?<br/>(docs)"}
    E -->|"no (virtual)"| F["NOT SUPPORTED (virtual)<br/>no session opened"]
    E -->|"yes / unclear"| G["Open session on TestMu AI<br/>isRealMobile true / false<br/>appiumVersion = X"]
    G --> H["Run test, mark lambda-status"]
    H --> I["Save result JSON"]
    F --> I
    I --> C
    C -->|"after each version"| J["GET Appium log of one session<br/>read Appium + UiAutomator2 version"]
    J --> C
    C -->|"all done"| K["report.md + report.html"]
```

## Setup (Windows PowerShell)

```powershell
cd appium-tests
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# TestMu AI login (Profile > Account Settings). Never commit these.
$env:LT_USERNAME = "your_username"
$env:LT_ACCESS_KEY = "your_access_key"
```

Build the app first. Its code is in its own repo, [belaletech/-TestMu-Feature-Lab-apk](https://github.com/belaletech/-TestMu-Feature-Lab-apk); clone it into `..\android-app` (see its README), then upload it. Real and virtual devices
have different upload links, so `both` uploads it twice and saves the two `lt://APP...` URLs in
`.lt_apps.json` (this file is git-ignored):

```powershell
python upload_app.py --device-type both
```

## Run

```powershell
# Everything: all real versions + all virtual versions + compare table
python run_matrix.py --device-type both

# Only real devices, or only emulators
python run_matrix.py --device-type real
python run_matrix.py --device-type virtual

# Some versions only
python run_matrix.py --device-type virtual --versions 2.1.3,2.16.2

# Some tests only (pytest -k)
python run_matrix.py --device-type real -k "login or about"

# Parallel: 4 Appium versions at a time x 5 tests at a time (the default)
python run_matrix.py --device-type both --workers 5 --parallel-versions 4

# Rebuild a report from an old run
python run_matrix.py --report-only results\20261211-210000

# See TestMu AI device names
python run_matrix.py --list-devices
```

| Option | Meaning |
|---|---|
| `--device-type` | `real`, `virtual`, `both` (default) or `local` |
| `--versions` | Comma list. Default: all versions for that device type in `config/matrix.yaml` |
| `-k` | pytest filter by test name |
| `--workers` | Tests at the same time inside one version (pytest-xdist). Default 5 |
| `--parallel-versions` | Appium versions at the same time. Default 4. Total sessions = workers x parallel-versions |
| `--app-real`, `--app-virtual` | App URLs. Default: `$env:LT_APP_URL_REAL` / `$env:LT_APP_URL_VIRTUAL`, then `.lt_apps.json` |
| `--run-name` | Folder name under `results\` (default: time stamp) |

### Image, video and audio injection, and uploaded media

These tests follow the TestMu AI docs step by step:

1. **Upload the media with the media API** and get a `lt://MEDIA...` id.
   (`POST https://api.lambdatest.com/mfs/v1.0/media/upload` with `media_file`, `type` and `custom_id`.)
2. **Start the session** with the feature's capability on (`enableImageInjection`, `enableVideoInjection` or
   `enableAudioInjection`) and the uploaded id in the **`media`** capability, so the session shows its media id.
3. **Open the camera (or mic) in the app, then trigger the injection hook with the same id right there**
   (`lambda-image-injection=<id>`, `lambda-video-injection=<id>`, `lambda-audio-injection=<id>` + `lambda-audio-start`).
   Video: the test then taps "Restart camera", because the docs say the camera must be triggered after injection.
4. **The app shows what it really received**, and the test checks it on screen.

`run_matrix.py` uploads the media at the start of every run (ids in `results\<run>\media_ids.json`).
Use `--no-media-upload` to reuse the ids in `.lt_apps.json` instead.

The test media is in `media\`. Each file is easy to recognise on screen:

| File | Type | Used by | What the app shows |
|---|---|---|---|
| `testmu_red.png` | image | `enableImageInjection` + `lambda-image-injection=<id>` | Camera screen: photo main colour **Red** |
| `testmu_green.mp4` | video | `enableVideoInjection` + `lambda-video-injection=<id>` | Video screen: "Camera sees" **Green** |
| `testmu_tone_1khz.wav` | audio | `enableAudioInjection` + `lambda-audio-injection=<id>`, `lambda-audio-start`, `lambda-audio-stop` | Audio screen: "Sound heard: Yes", pitch **about 1000 Hz** |
| `testmu_red.png`, `testmu_green.mp4`, `testmu_sample.pdf`, `testmu_sample.txt` | image, video, doc | `uploadMedia: [ids]` | Files & Media screen: the uploaded names in "Newest files" |

To upload them by hand (the ids are saved in `.lt_apps.json`):

```powershell
python upload_app.py --media-kit
```

With no media ids, these tests are `SKIPPED`.

Notes from the docs and from our runs:
- **Audio injection** works only on some real devices with the Real Device Plus plan. The test asks for
  `Galaxy S23|Galaxy S24|Pixel 8` on Android `14`. A version regex is refused for audio
  ("only supported for platform version 13 and above").
- **The first session after an app upload** with injection caps gets "It will take a few seconds to update the app".
  The runner waits and tries again.
- **Video and audio injection are not supported on virtual devices**, so they are never run there.
- **Uploaded documents** (PDF, TXT) go to the Download folder. Android 11+ hides other apps' documents from the app,
  so only the image and video are checked on screen.

### Local check (your own emulator)

Use this to check the tests before using cloud minutes. You need Appium 2 or 3 with the
UiAutomator2 driver, and an emulator running.

```powershell
$env:ANDROID_HOME = "$env:LOCALAPPDATA\Android\Sdk"
appium --allow-insecure "uiautomator2:chromedriver_autodownload"   # in a second window
python run_matrix.py --device-type local
```

The 3 cloud-only tests (camera injection, biometric, network throttling) are skipped locally.

## What the tests cover (41 tests)

| File | Tests |
|---|---|
| `tests/test_basics.py` | app launch, 5 locator strategies, login valid/invalid, keyboard hide, toast, alert accept/dismiss, **About screen** |
| `tests/test_gestures.py` | scroll to item, swipe, long press, drag and drop (W3C actions) |
| `tests/test_device.py` | WebView context switch, set location, clipboard, notification shade, rotation, background/terminate/activate app, push/pull file, deep link, device info, screenshot + page source |
| `tests/test_cloud.py` | biometric injection, network offline/online |
| `tests/test_injection.py` | image injection (red photo), video injection (green preview), audio injection (1000 Hz tone), uploadMedia (files shown in the app) |
| `tests/test_screens.py` | the TestMu AI feature screens show correct values on the UI: language, timezone, date and time (matches the device clock), IP geolocation, custom headers, dark mode, secure screen switch, app performance numbers, ADB typed text and keys, files and media scan, video recording, audio level meter |

## Parallel runs and the queue

Everything runs in parallel: several Appium versions at once, and several tests inside each version.
If you start more sessions than your TestMu AI plan allows, the extra ones wait in the TestMu AI queue.
If the queue itself is full, the test waits and tries again (up to 20 minutes) instead of failing.
Each version writes its pytest output to `results\<run>\pytest-logs\`.

## Devices (regex)

`deviceName` and `platformVersion` in `config/matrix.yaml` are **regex**, so TestMu AI can give any
free device that matches. This means less waiting in the queue:

| Device type | deviceName | platformVersion |
|---|---|---|
| Real | `Galaxy S2[2-4].*\|Pixel [6-8].*` | `1[34]` (Android 13 or 14) |
| Virtual | `Galaxy.*` | `13` |

Each result saves the device TestMu AI really gave (for example `SM-S921B 14`), and the report lists them.
To see all device names: `python run_matrix.py --list-devices`.

## Real vs virtual devices

Emulator capabilities follow the TestMu AI emulator doc:
hub `https://mobile-hub.lambdatest.com/wd/hub`, `isRealMobile: false` in `lt:options`,
and the app uploaded to `.../app/upload/virtualDevice`. Real devices use `isRealMobile: true`
and `.../app/upload/realDevice`. `appiumVersion` is sent inside `lt:options`. The report shows the
Appium version **read from the log**, so you can see if the requested version was really used.

Feature support on emulators (from `config/matrix.yaml`):

| Feature | Virtual devices | Doc |
|---|---|---|
| Camera image injection | Supported, so a fail is a bug | [camera-image-injection](https://www.testmuai.com/support/docs/camera-image-injection/): "For virtual devices this feature is available on Android App Automation" |
| Video injection | **NOT SUPPORTED (virtual)**: never run on emulators | [video-injection](https://www.testmuai.com/support/docs/video-injection/) speaks of real devices only (confirmed) |
| Audio injection | **NOT SUPPORTED (virtual)** | [audio-injection](https://www.testmuai.com/support/docs/audio-injection/): real devices only |
| uploadMedia | Unclear: `FAIL (docs unclear)` | [upload-media](https://www.testmuai.com/support/docs/upload-media/) does not mention emulators |
| Video screen without injection | Unclear: `FAIL (docs unclear)` | Emulators without an injection cap report "Device reporting less cameras than anticipated" |
| Biometric injection | **NOT SUPPORTED (virtual)**: not run, not a fail | [biometric-authentication](https://www.testmuai.com/support/docs/biometric-authentication.md): "for real devices (iOS and android)" |
| Network throttling | Unclear: a fail shows as `FAIL (docs unclear)`, not a bug | [app-auto-network-throttling](https://www.testmuai.com/support/docs/app-auto-network-throttling.md) does not mention emulators |
| All other tests | Plain Appium, so a fail is a bug | - |

## The report

Each run makes `results\<run>\report.md` and `report.html`:

1. **Summary**: counts per device type.
2. **Real Devices**: version table (Appium asked, Appium in log, UiAutomator2 from doc, UiAutomator2 from log, note), result grid (test × version), and the failures with session IDs.
3. **Virtual Devices**: the same. Appium 2.16.2 gets the note **"driver version not listed in doc"**.
4. **Real vs Virtual**: one row per Appium version that ran on both, with pass counts and every test that differs.

| Status | Meaning | Counted as a bug? |
|---|---|---|
| PASS | Worked | No |
| FAIL | Docs say it should work, and it did not | **Yes** |
| ERROR | Session or setup broke (for example, the version did not start) | **Yes** |
| FAIL (docs unclear) | Failed, but the docs do not say if it works here | No, check it by hand |
| NOT SUPPORTED (virtual) | Docs say real devices only | No |
| SKIPPED | Not run (for example, no media ids, or a hook refused with 403 because the plan lacks the feature) | No |

The Appium log for each version is saved in `results\<run>\appium-logs\`.

## Add a test for a new feature

1. Add the screen to the app (see the [app README](https://github.com/belaletech/-TestMu-Feature-Lab-apk#add-a-new-feature-3-steps)).
2. Add the feature to `config/matrix.yaml` under `features:` and say whether it works on virtual devices.
3. Write the test:
   ```python
   @pytest.mark.feature("your_id")
   def test_your_feature(driver):
       app.open_tile(driver, "your_id")
       app.el(driver, "btn_something").click()
       app.wait_text(driver, "feature_status", "expected text")
   ```
   For extra TestMu AI caps, add `@pytest.mark.lt_caps(capName=value)`.

## Files

```text
appium-tests/
├── config/matrix.yaml       versions, driver table, devices, feature support
├── conftest.py              session per test, support checks, result JSON
├── framework/
│   ├── settings.py          reads config + env
│   ├── driver_factory.py    capabilities + session start
│   ├── app.py               helpers: el(), acc(), open_tile(), wait_text()
│   ├── lt_api.py            TestMu AI API: upload, Appium log, device list
│   └── report.py            report.md + report.html
├── tests/                   test cases
├── run_matrix.py            runs the version matrix
└── upload_app.py            uploads the APK (real / virtual)
```

## iOS (QATestApp, real iPhones)

The same framework runs an iOS suite with `--platform ios`. The tests are in `tests_ios/` (22 tests) and the app is
**QATestApp** (an existing `.ipa`, bundle id `QATestApp`). The `.ipa` is not stored in this repo.

```powershell
# 1. Upload the .ipa (saves ios_real in .lt_apps.json)
python upload_app.py --platform ios --device-type real --ipa C:\path\to\QATestApp08Oct26.ipa

# 2. Run every iOS Appium version from the docs on real iPhones (iPhone 13-16, iOS 17-18)
python run_matrix.py --platform ios --device-type real

# 3. Report (add --retry results\<rerun> to mark tests that passed on a second run as Flaky)
python make_html_report.py results\<run> --platform ios --date 2026-12-14 --app "QATestApp 2026.10.08 (iOS, .ipa)"
```

At the start of a run the iOS media is uploaded with the media API: `media/testmu_red.png` (camera image injection),
`media/ios/testmu_qr.png` (QR code `TESTMU-QR-12345`) and `media/ios/testmu_speech.wav` (spoken sentence for audio
injection).

| Test file | What it checks on screen |
|---|---|
| `test_ios_basics.py` | 5 tabs, each tab's screen, typing, Tap / Click buttons, in-app browser, Live web tab, background / terminate / activate, screenshot + page source, rotation, device info |
| `test_ios_screens.py` | GPS shows the location set by Appium, Bluetooth status, Certificates, Face ID / Touch ID pass and fail (`enableBiometricsAuthentication` + `lambda-biometric-injection`), French language (`language`/`locale`), IP location France (`geoLocation`, checked on ipwho.is) |
| `test_ios_injection.py` | Image injection on the in-app camera and on the iPhone camera (photo is red), QR injection (scanner reads `TESTMU-QR-12345`), audio injection (speech-to-text shows the uploaded sentence) |

Notes:
- Appium versions and XCUITest driver versions come from the docs' iOS tables (`ios:` in `config/matrix.yaml`).
- Pop-ups are accepted by the tests (`mobile: alert`), because TestMu AI refuses `autoAcceptAlerts` together with biometric.
- Not tested on iOS: video injection (the app has no video screen), closing the keyboard (the app's text boxes
  have no Done key), clipboard (not readable on real iPhones).

## Reports

Plain-language HTML reports of every run are published on GitHub Pages:
**https://belaletech.github.io/Testmuai-appium-real-device-version-regression/**

- [Android – 14 Dec 2026](https://belaletech.github.io/Testmuai-appium-real-device-version-regression/android-2026-12-14/): 22 Appium versions, real phones 697/697 passed, 0 bugs.
- [iOS – 14 Dec 2026](https://belaletech.github.io/Testmuai-appium-real-device-version-regression/ios-2026-12-14/): 15 Appium versions on real iPhones, 322/330 passed, 0 bugs (8 flaky camera-injection runs passed on retry).

To add a report after a run:

```powershell
cd appium-tests
python make_html_report.py results\<run> --date 2026-12-14 --app "TestMu Feature Lab 2.1.1 (Android)"
git add reports; git commit -m "Report"; git push
```

The report pages live in `appium-tests/reports/`; pushing them to `main` publishes them.
