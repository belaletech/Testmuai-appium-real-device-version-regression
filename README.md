# TestMu AI Appium Version Regression

Check that every Appium version on **TestMu AI (formerly LambdaTest)** still runs the same Android features,
on **real devices** and on **virtual devices (emulators)**.

**Author:** Belal Ahmad (belaletech)

There are **two separate projects in two GitHub repos**. Each one has its own README.

| Project | What it is | Where |
|---|---|---|
| **TestMu Feature Lab** (Android app) | The Android test app. 25 screens, one per TestMu AI / Appium feature, and each screen shows on the UI if its feature worked. | Its own repo: [belaletech/-TestMu-Feature-Lab-apk](https://github.com/belaletech/-TestMu-Feature-Lab-apk) |
| **appium-tests** | The Appium tests (Python + pytest), the version runner and the report. | This repo: [`appium-tests/`](appium-tests/) ([README](appium-tests/README.md)) |

<p>
  <img src="https://raw.githubusercontent.com/belaletech/-TestMu-Feature-Lab-apk/main/docs/screenshots/splash.png" width="200" alt="Splash screen">
  <img src="https://raw.githubusercontent.com/belaletech/-TestMu-Feature-Lab-apk/main/docs/screenshots/home.png" width="200" alt="Home screen">
  <img src="https://raw.githubusercontent.com/belaletech/-TestMu-Feature-Lab-apk/main/docs/screenshots/about.png" width="200" alt="About screen">
</p>

## How it works

```mermaid
flowchart LR
    A["android-app<br/>build the APK"] --> B["appium-tests<br/>upload_app.py"]
    B -->|"real + virtual<br/>app URLs"| C["run_matrix.py<br/>--device-type real / virtual / both"]
    C --> D{"For each<br/>Appium version"}
    D --> E["pytest: 41 feature tests<br/>in parallel, regex devices"]
    E --> F["TestMu AI<br/>mobile hub"]
    F --> G["Read Appium log<br/>real Appium + UiAutomator2 version"]
    G --> D
    D -->|"all done"| H["report.md + report.html<br/>Real | Virtual | Real vs Virtual"]
```

1. **Get and build the app** from its own repo, cloned into an `android-app` folder next to `appium-tests` (one command to build).
2. **Upload** the APK to TestMu AI. Real and virtual devices use different upload links, so it is uploaded once for each.
3. **Run** the tests for every Appium version in the docs list. Pick real, virtual or both with `--device-type`.
4. After each version, the runner **reads the Appium log** of a session to see which Appium and UiAutomator2 versions really ran.
5. A **report** is made with three parts: Real Devices, Virtual Devices, and one table that compares the same Appium version on real vs virtual.

## Appium versions tested (from the TestMu AI docs)

| Device type | Appium versions |
|---|---|
| Real Android devices | 1.21.0, 1.22.0, 1.22.3, 2.0.0, 2.1.3, 2.2.1, 2.3.0, 2.4.1, 2.5.4, 2.6.0, 2.10.3, 2.11.2, 2.11.4, 2.12.1, 3.0.2, 3.5.2, 3.9.0 |
| Virtual Android devices (emulators) | 1.21.0, 1.22.3, 2.0.0, 2.1.3, 2.16.2 |

Source: <https://www.testmuai.com/support/docs/supported-appium-versions/>.
Appium 2.16.2 is not in the doc's driver table, so the report reads its UiAutomator2 version from the Appium log and adds the note **"driver version not listed in doc"**.

## Quick start (Windows PowerShell)

```powershell
# 1. Get the app code (its own repo) and build it
git clone https://github.com/belaletech/-TestMu-Feature-Lab-apk.git android-app
cd android-app
.\gradlew.bat assembleDebug
cd ..

# 2. Set up the tests
cd appium-tests
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 3. Your TestMu AI login (from your TestMu AI profile page)
$env:LT_USERNAME = "your_username"
$env:LT_ACCESS_KEY = "your_access_key"

# 4. Upload the app and run
python upload_app.py --device-type both
python run_matrix.py --device-type both
```

The report path is printed at the end, under `appium-tests\results\<run>\`.

## Repo layout

```text
.
├── README.md                ← you are here
├── android-app/             ← NOT in this repo: clone belaletech/-TestMu-Feature-Lab-apk here (git-ignored)
└── appium-tests/            ← Python + pytest + Appium client
    ├── README.md
    ├── config/matrix.yaml   ← Appium versions, driver table, devices, feature support
    ├── tests/               ← the test cases
    ├── framework/           ← caps, helpers, TestMu AI API, report
    ├── run_matrix.py        ← runs all versions
    └── upload_app.py        ← uploads the APK
```

## Reports

Plain-language HTML reports of every run are published on GitHub Pages:
**https://belaletech.github.io/Testmuai-appium-real-device-version-regression/**

- [Android – 14 Dec 2026](https://belaletech.github.io/Testmuai-appium-real-device-version-regression/android-2026-12-14/): 22 Appium versions, real phones 697/697 passed, 0 bugs.
- [iOS – 14 Dec 2026](https://belaletech.github.io/Testmuai-appium-real-device-version-regression/ios-2026-12-14/): 15 Appium versions on real iPhones, 322/330 passed, 0 bugs (8 flaky camera-injection runs passed on retry).

The iOS suite (QATestApp, `appium-tests/tests_ios`) runs with `python run_matrix.py --platform ios --device-type real`; see `appium-tests/README.md`.

To add a report after a run:

```powershell
cd appium-tests
python make_html_report.py results\<run> --date 2026-12-14 --app "TestMu Feature Lab 2.1.1 (Android)"
git add reports; git commit -m "Report"; git push
```

The report pages live in `appium-tests/reports/`; pushing them to `main` publishes them.
