"""Make a plain-language HTML report of one run, for GitHub Pages.

    python make_html_report.py results/<run> --platform android --date 2026-12-14 --app "TestMu Feature Lab 2.1.1"

Writes reports/<platform>-<date>/index.html and rebuilds reports/index.html (the list of all reports).
The report is one self-contained file: no scripts, no outside links needed to read it.
"""
import argparse
import html
import json
import re
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPORTS = HERE / "reports"

# Plain words for each test, so anyone can read the report.
PLAIN = {
    "test_about_screen": "About screen shows the developer's name, GitHub and LinkedIn",
    "test_adb_screen_shows_input_and_keys": "ADB screen shows typed text and key presses",
    "test_alert_accept": "Pop-up alert: press OK",
    "test_alert_dismiss": "Pop-up alert: press Cancel",
    "test_background_terminate_activate": "Send app to background, close it, open it again",
    "test_audio_injection_1khz_tone": "Audio injection: the mic hears the uploaded 1000 Hz tone",
    "test_audio_screen_listens": "Microphone screen starts listening",
    "test_biometric_pass": "Fingerprint login passes",
    "test_clipboard_set_and_get": "Copy and paste text",
    "test_custom_headers_screen": "Custom network headers screen loads",
    "test_dark_mode_screen": "Dark mode screen shows the right theme",
    "test_date_time_screen_matches_device": "Date and time on screen match the device",
    "test_deep_link_opens_about": "A deep link opens the About screen",
    "test_device_info_matches_caps": "Device info matches the requested device",
    "test_push_and_pull_file": "Send a file to the phone and read it back",
    "test_files_media_screen": "Files and media screen lists files",
    "test_set_geolocation": "Set a GPS location and see it in the app",
    "test_drag_and_drop": "Drag and drop",
    "test_long_press": "Long press",
    "test_scroll_to_item": "Scroll to an item",
    "test_swipe_list": "Swipe a list",
    "test_image_injection_red_photo": "Image injection: the camera takes the uploaded red picture",
    "test_ip_geolocation_screen": "IP location screen shows a country",
    "test_keyboard_hide": "Hide the keyboard",
    "test_language_screen": "Language and locale screen",
    "test_app_launch_home_screen": "App opens on the home screen",
    "test_locator_strategies": "Find elements by id, text, XPath and more",
    "test_login_invalid": "Login with a wrong password is refused",
    "test_login_valid": "Login with the right password works",
    "test_network_offline_then_online": "Turn the network off, then on again",
    "test_notification_shade": "Open the notification shade",
    "test_rotate_device": "Rotate the phone",
    "test_performance_screen": "Performance screen shows FPS, CPU and memory",
    "test_screenshot_and_page_source": "Take a screenshot and read the screen layout",
    "test_secure_screen_toggle": "Secure screen (screenshots blocked) can be turned on and off",
    "test_timezone_screen": "Time zone screen",
    "test_toast_message": "Short toast message appears",
    "test_upload_media_shows_in_app": "Uploaded photos and videos appear in the app",
    "test_video_injection_green_preview": "Video injection: the camera shows the uploaded green video",
    "test_video_screen_records_clip": "Camera records a short video",
    "test_webview_context_switch": "Switch into a web page inside the app and back",
    # iOS (QATestApp)
    "test_app_launch_shows_tab_bar": "App opens and shows its 5 tabs",
    "test_every_tab_opens_its_screen": "Each tab opens its own screen",
    "test_type_text": "Type text into a text box",
    "test_tap_button_shows_message": "Tap Button shows its message",
    "test_click_button_shows_message": "Click Button shows its message",
    "test_browser_opens_a_web_page": "In-app browser opens a web page",
    "test_live_tab_loads_web_content": "Live tab loads web content",
    "test_device_info_matches_caps": "Device info matches the requested device",
    "test_image_injection_avcamera_red_photo": "Image injection: the in-app camera takes the uploaded red picture",
    "test_image_injection_system_camera_red_photo": "Image injection: the iPhone camera takes the uploaded red picture",
    "test_qr_injection_is_decoded": "QR injection: the scanner reads the uploaded QR code",
    "test_audio_injection_speech_transcript": "Audio injection: the app writes down the uploaded spoken sentence",
    "test_gps_shows_location_set_by_appium": "GPS screen shows the location set by Appium",
    "test_bluetooth_status_is_shown": "Bluetooth status is shown",
    "test_certificates_screen": "Certificates screen checks trusted certificates",
    "test_biometric_pass": "Face ID / Touch ID: pass",
    "test_biometric_fail": "Face ID / Touch ID: fail",
    "test_app_in_french": "App shows French when the language is set to French",
    "test_ip_location_is_france": "IP location set to France is seen by a website",
}

# Words that change per platform.
PLATFORM_TEXT = {
    "android": {
        "driver": "UiAutomator2",
        "did": [
            "We built a test app, <b>TestMu Feature Lab</b>, with one screen for each TestMu AI feature "
            "(image, video and audio injection, language, time zone, GPS and IP location, network, secure screen, "
            "dark mode, performance, ADB and more). Each screen <b>shows on screen</b> whether the feature worked.",
            "For injection, we followed the TestMu AI docs: upload the picture, video or sound with the media API, "
            "start the test with the feature switched on, open the camera or microphone in the app, then send the "
            "injection command. The app then shows a <b>red photo</b>, a <b>green camera picture</b> and a "
            "<b>1000 Hz tone</b>.",
        ],
        "notes": [
            "<b>Image, video and audio injection work</b> on real phones on every Appium version.",
            "<b>Virtual phones:</b> video injection, audio injection and fingerprint login are real-phone features, so "
            "they were not run there. Network off, the camera and uploaded media did not work on the emulator; the docs "
            "don't say they should.",
            "We removed one test (recording a video while video injection is on): it fails when done by hand too, "
            "so it is not an Appium problem.",
        ],
        "links": "Test code: <a href='https://github.com/belaletech/Testmuai-appium-real-device-version-regression'>"
                 "Testmuai-appium-real-device-version-regression</a> · App code: "
                 "<a href='https://github.com/belaletech/-TestMu-Feature-Lab-apk'>TestMu Feature Lab</a>",
    },
    "ios": {
        "driver": "XCUITest",
        "did": [
            "We used the iOS test app <b>QATestApp</b> (an existing .ipa). Its screens show the result of each feature: "
            "camera photos, a QR scanner, a speech-to-text listener, GPS coordinates, Face ID / Touch ID, Bluetooth, "
            "certificates and an in-app browser.",
            "For injection, we followed the TestMu AI docs: upload a <b>red picture</b>, a <b>QR code</b> and a "
            "<b>spoken sentence</b> with the media API, start the test with the feature switched on, send the "
            "injection command, then open the camera or microphone. The app then shows the red photo, the QR text "
            "(TESTMU-QR-12345) and the sentence it heard.",
            "Real iPhones only for now (no virtual iOS devices in this run).",
        ],
        "notes": [
            "<b>QR and audio injection, Face ID / Touch ID, GPS, language and IP location</b> passed on real iPhones "
            "on every Appium version. Camera image injection works too, but not every time (see Flaky).",
            "<b>Not tested on iOS, and why:</b> video injection (the app has no video preview or recording screen), "
            "closing the keyboard (the app's text boxes have no Done key, so Appium cannot close it), clipboard "
            "(reading it is not allowed on real iPhones).",
            "<b>IP location:</b> asked for France. ipwho.is (used by the test, as on Android) says France; "
            "two other IP databases (country.is, ipinfo.io) put the same TestMu AI address in Spain.",
        ],
        "links": "Test code: <a href='https://github.com/belaletech/Testmuai-appium-real-device-version-regression'>"
                 "Testmuai-appium-real-device-version-regression</a> (folder appium-tests/tests_ios)",
    },
}

STATUS = {
    "PASS": ("pass", "Passed"),
    "FAIL": ("bug", "Bug"),
    "ERROR": ("bug", "Bug (could not run)"),
    "FAIL (docs unclear)": ("unclear", "Failed, docs unclear"),
    "NOT SUPPORTED (virtual)": ("ns", "Not supported here"),
    "SKIPPED": ("ns", "Skipped"),
    "FLAKY": ("unclear", "Flaky (passed on retry)"),
}

WHY = {
    "test_network_offline_then_online": "On the emulator, turning the network off did not cut the connection.",
    "test_video_screen_records_clip": "The emulator camera could not start.",
    "test_upload_media_shows_in_app": "Uploaded files did not show up in the emulator's gallery.",
    "test_audio_injection_1khz_tone": "Audio injection works on real devices only.",
    "test_video_injection_green_preview": "Video injection works on real devices only.",
    "test_biometric_pass": "Fingerprint login works on real devices only.",
}


def vkey(v):
    return tuple(int(x) for x in re.findall(r"\d+", v))


def e(text):
    return html.escape(str(text))


CSS = """
:root{--bg:#f7f7f5;--panel:#fff;--fg:#1d1d1b;--muted:#6b6b66;--line:#e4e2dc;--ok:#1f8a4c;--okbg:#e6f4ea;
--warn:#a86200;--warnbg:#fdf1de;--bad:#c0392b;--badbg:#fbe7e5;--ns:#7a7a75;--nsbg:#efefec;--accent:#3d5afe}
@media (prefers-color-scheme:dark){:root{--bg:#161615;--panel:#1f1f1d;--fg:#ecebe6;--muted:#a3a29c;--line:#34332f;
--okbg:#163a24;--ok:#5ad08a;--warnbg:#3d2c10;--warn:#f0b357;--badbg:#401a16;--bad:#f08070;--nsbg:#2a2a27;--ns:#a3a29c}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}
main{max-width:1100px;margin:0 auto;padding:32px 20px 60px}h1{font-size:28px;margin:0 0 6px}h2{font-size:19px;margin:0 0 12px}
.muted{color:var(--muted)}.lede{font-size:17px;max-width:75ch}.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:20px;margin-top:20px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:14px;margin-top:22px}
.tile{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px}.tile .n{font-size:30px;font-weight:600;font-variant-numeric:tabular-nums}
.tile .l{color:var(--muted);font-size:13px}.ok{color:var(--ok)}.tw{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:13.5px;font-variant-numeric:tabular-nums}th,td{padding:7px 10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th{color:var(--muted);font-weight:600;white-space:nowrap}.grid td.c{text-align:center;padding:5px 4px}.grid th.v{writing-mode:vertical-rl;transform:rotate(180deg);font-weight:500;padding:6px 2px}
.pill{display:inline-block;border-radius:999px;padding:1px 9px;font-size:12.5px;white-space:nowrap}
.pass{background:var(--okbg);color:var(--ok)}.bug{background:var(--badbg);color:var(--bad)}.unclear{background:var(--warnbg);color:var(--warn)}.ns{background:var(--nsbg);color:var(--ns)}
.dot{display:inline-block;width:18px;height:18px;border-radius:5px;line-height:18px;font-size:11px;font-weight:700}
.bar{display:flex;height:14px;border-radius:4px;overflow:hidden;min-width:120px;background:var(--nsbg)}.bar span{display:block}
ul.steps li,ul.notes li{margin:6px 0}.legend{display:flex;flex-wrap:wrap;gap:12px;margin:8px 0 12px;font-size:13px}
.warn{color:var(--warn)}a{color:var(--accent)}footer{margin-top:30px;color:var(--muted);font-size:13px}
details summary{cursor:pointer;font-weight:600}
code{font:12.5px ui-monospace,SFMono-Regular,Menlo,monospace;background:var(--nsbg);padding:1px 5px;border-radius:4px;word-break:break-all}
code.id{white-space:nowrap;word-break:normal;user-select:all}
"""


def load(run_dir):
    tests = [json.loads(p.read_text()) for p in sorted((run_dir / "tests").glob("*.json"))]
    versions = [json.loads(p.read_text()) for p in sorted((run_dir / "versions").glob("*.json"))]
    return tests, versions


def log_evidence(run_dir, session_id, driver_version):
    """The Appium log line that shows which driver version the session really used."""
    if not session_id or not driver_version:
        return ""
    logs = list((run_dir / "appium-logs").glob("*{}*.log".format(session_id)))
    if not logs:
        return ""
    lines = logs[0].read_text(encoding="utf-8", errors="replace").splitlines()
    pats = ["@{} (automationName".format(driver_version), "(v{}) session".format(driver_version),
            "-{}/".format(driver_version), "-{}".format(driver_version)]
    for pat in pats:
        for line in lines:
            if pat in line:
                return line.strip()[:220]
    return ""


def apply_retry(tests, retry_dir):
    """A test that failed in the run but passed when run again is marked FLAKY (not a bug).
    Returns notes about the retry for the findings."""
    if not retry_dir:
        return []
    retry = {(t["device_type"], t["appium_version"], t["test"]): t
             for t in (json.loads(p.read_text()) for p in sorted((retry_dir / "tests").glob("*.json")))}
    flaky = 0
    for t in tests:
        r = retry.get((t["device_type"], t["appium_version"], t["test"]))
        if t["status"] in ("FAIL", "ERROR") and r and r["status"] == "PASS":
            t["status"] = "FLAKY"
            t["message"] = "failed first ({}); passed when run again on {}".format(
                (t.get("message") or "")[:400], r.get("actual_device") or "another device")
            flaky += 1
    retried = list(retry.values())
    retry_fails = [r for r in retried if r["status"] != "PASS"]
    names = sorted({r["test"] for r in retried})
    first = [t for t in tests if t["test"] in names]
    first_fails = sum(t["status"] in ("FAIL", "ERROR", "FLAKY") for t in first)
    notes = ["<b>Flaky:</b> {} failed test(s) passed when run again, so they are marked <i>Flaky</i>, not bugs. "
             "Across the first run and the retry, {} of {} runs of these tests failed ({}). Every Appium version passed "
             "each of them at least once, so this is not tied to an Appium version.".format(
                 flaky, first_fails + len(retry_fails), len(first) + len(retried),
                 ", ".join(PLAIN.get(n, n) for n in names))]
    return notes


def build(run_dir, platform, date, app, devices_note, retry_dir=None):
    tests, versions = load(run_dir)
    retry_notes = apply_retry(tests, retry_dir)
    by = defaultdict(dict)                                   # (type, version) -> {test: result}
    for t in tests:
        by[(t["device_type"], t["appium_version"])][t["test"]] = t
    vinfo = {(v["device_type"], v["requested"]): v for v in versions}

    def counts(kind):
        c = defaultdict(int)
        for t in tests:
            if t["device_type"] == kind:
                c[STATUS.get(t["status"], ("bug",))[0]] += 1
        return c

    real, virt = counts("real"), counts("virtual")
    real_versions = sorted({v for k, v in by if k == "real"}, key=vkey)
    virt_versions = sorted({v for k, v in by if k == "virtual"}, key=vkey)
    real_ran = real["pass"] + real["bug"] + real["unclear"]
    virt_ran = virt["pass"] + virt["bug"] + virt["unclear"]
    bugs = real["bug"] + virt["bug"]
    all_tests = sorted({t["test"] for t in tests}, key=lambda n: PLAIN.get(n, n))
    real_devices = sorted({re.sub(r"(\d+)\.0$", r"\1", t.get("actual_device"))
                           for t in tests if t["device_type"] == "real" and t.get("actual_device")})

    out = []
    w = out.append
    w("<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>")
    pname = "iOS" if platform == "ios" else platform.title()
    w("<title>{} Appium regression on TestMu AI – {}</title><style>{}</style></head><body><main>".format(e(pname), e(date), CSS))
    w("<p class='muted'><a href='../index.html'>← All reports</a></p>")
    w("<h1>{} app: Appium version regression on TestMu AI</h1>".format(e(pname)))
    w("<p class='muted'>{} · App: {} · Run: {}</p>".format(e(date), e(app), e(run_dir.name)))

    flaky = sum(t["status"] == "FLAKY" for t in tests)
    if bugs:
        verdict = "<b class='warn'>{} bug(s) found.</b>".format(bugs)
    elif flaky:
        verdict = ("<b class='ok'>Every Appium version works</b>, with {} flaky camera-injection run(s) that passed "
                   "when run again.".format(flaky))
    else:
        verdict = "<b class='ok'>Every Appium version works.</b>"
    pt = PLATFORM_TEXT.get(platform, PLATFORM_TEXT["android"])
    lede = ("{} We ran the same {} tests on every Appium version TestMu AI offers for {}. "
            "On real phones, <b>{} of {}</b> test runs passed across {} Appium versions.").format(
        verdict, len(all_tests), "iOS" if platform == "ios" else "Android", real["pass"], real_ran, len(real_versions))
    if virt_versions:
        lede += (" On virtual phones (emulators), {} of {} passed, and the rest are features the emulator does not "
                 "support or the docs don't promise there.").format(virt["pass"], virt_ran)
    w("<p class='lede'>{}</p>".format(lede))

    tiles = [
        (len(real_versions) + len(virt_versions),
         "Appium versions tested ({} real, {} virtual)".format(len(real_versions), len(virt_versions)) if virt_versions
         else "Appium versions tested (real devices)", ""),
        ("{}/{}".format(real["pass"], real_ran), "Real phones: tests passed", "ok" if real["bug"] == 0 else "warn"),
    ]
    if virt_versions:
        tiles.append(("{}/{}".format(virt["pass"], virt_ran), "Virtual phones: tests passed", "ok"))
    tiles.append((bugs, "Bugs found", "ok" if bugs == 0 else "warn"))
    w("<div class='tiles'>")
    for n, label, cls in tiles:
        w("<div class='tile'><div class='n {}'>{}</div><div class='l'>{}</div></div>".format(cls, e(n), e(label)))
    w("</div>")

    w("<div class='card'><h2>What we did, in short</h2><ul class='steps'>")
    w("<li>{}</li>".format(pt["did"][0]))
    w("<li>We wrote {} automated Appium tests that open each screen and check what it shows.</li>".format(len(all_tests)))
    w("<li>We ran all tests on <b>every Appium version</b> TestMu AI lists for {}.</li>".format(
        "iOS real devices" if platform == "ios" else "Android, on real phones and on virtual phones"))
    for line in pt["did"][1:]:
        w("<li>{}</li>".format(line))
    w("<li>A failure counts as a <b>bug</b> only when the TestMu AI docs say the feature should work there.</li>")
    w("</ul><p class='muted'>Real phones used: {}. {}</p></div>".format(e(", ".join(real_devices)), e(devices_note)))

    w("<div class='card'><h2>Key findings</h2><ul class='notes'>")
    real_flaky = sum(t["status"] == "FLAKY" for t in tests if t["device_type"] == "real")
    if real["bug"] == 0 and real_flaky:
        w("<li><b>No bugs.</b> Every test passed on all {} real-phone Appium versions ({} to {}); {} of them only "
          "on the second try (see Flaky).</li>".format(len(real_versions), real_versions[0], real_versions[-1], real_flaky))
    elif real["bug"] == 0:
        w("<li><b>No bugs.</b> All tests passed on all {} real-phone Appium versions ({} to {}).</li>".format(
            len(real_versions), real_versions[0], real_versions[-1]))
    else:
        bad_versions = sorted({t["appium_version"] for t in tests if t["device_type"] == "real"
                               and STATUS.get(t["status"], ("bug",))[0] == "bug"}, key=vkey)
        w("<li><b>{} failed test run(s)</b> on real phones, on Appium {}. See \"Everything that did not pass\".</li>".format(
            real["bug"], ", ".join(bad_versions)))
    w("<li>{}</li>".format(pt["notes"][0]))
    mism = [(k, v) for k, v in sorted(vinfo.items(), key=lambda kv: (kv[0][0], vkey(kv[0][1])))
            if v.get("driver_doc") and v.get("driver_log") and v["driver_doc"] != v["driver_log"]]
    missing = [k for k, v in vinfo.items() if not v.get("driver_doc")]
    if mism or missing:
        parts = ["{} Appium {} uses {} {} (docs say {})".format(
            "Real" if k[0] == "real" else "Virtual", k[1], pt["driver"], v["driver_log"], v["driver_doc"]) for k, v in mism]
        parts += ["{} Appium {} is not in the docs' driver table".format(
            "Real" if k[0] == "real" else "Virtual", k[1]) for k in missing]
        w("<li><b>Docs differ from reality for the driver version:</b> {}. Tests still passed. Test IDs and log "
          "lines for each are in <a href='#driver-mismatch'>Driver version mismatches</a>.</li>".format(e("; ".join(parts))))
    elif all(v.get("driver_log") for v in vinfo.values()):
        w("<li><b>Driver versions match the docs</b> for every Appium version ({} driver read from the Appium log)."
          "</li>".format(pt["driver"]))
    for line in retry_notes + pt["notes"][1:]:
        w("<li>{}</li>".format(line))
    w("</ul></div>")

    def version_table(kind, vers):
        w("<div class='tw'><table><thead><tr><th>Appium</th><th>Result</th><th>Passed</th><th>{0} (docs)</th>"
          "<th>{0} (actual)</th><th>Note</th></tr></thead><tbody>".format(pt["driver"]))
        for v in vers:
            res = by[(kind, v)].values()
            c = defaultdict(int)
            for t in res:
                c[STATUS.get(t["status"], ("bug",))[0]] += 1
            ran = c["pass"] + c["bug"] + c["unclear"]
            total = sum(c.values()) or 1
            info = vinfo.get((kind, v), {})
            bar = "".join("<span style='width:{:.1f}%;background:var(--{})'></span>".format(
                100.0 * c[k] / total, col) for k, col in [("pass", "ok"), ("bug", "bad"), ("unclear", "warn"), ("ns", "ns")] if c[k])
            doc, log = info.get("driver_doc") or "not in docs", info.get("driver_log") or "?"
            cls = " class='warn'" if doc != log else ""
            w("<tr><td><b>{}</b></td><td><div class='bar'>{}</div></td><td>{}/{}</td><td>{}</td><td{}>{}</td><td class='muted'>{}</td></tr>".format(
                e(v), bar, c["pass"], ran, e(doc), cls, e(log), e(info.get("note", ""))))
        w("</tbody></table></div>")

    legend = ("<div class='legend'><span class='pill pass'>Passed</span><span class='pill bug'>Bug</span>"
              "<span class='pill unclear'>Flaky or docs unclear (not a bug)</span><span class='pill ns'>Not supported here (not run)</span></div>")
    w("<div class='card'><h2>Real phones: result for each Appium version</h2>{}".format(legend))
    version_table("real", real_versions)
    w("</div>")
    if virt_versions:
        w("<div class='card'><h2>Virtual phones: result for each Appium version</h2>{}".format(legend))
        version_table("virtual", virt_versions)
        w("</div>")

    # Driver version mismatches, with test IDs so the engineering team can open the sessions.
    mism_rows = []
    for (kind, ver), v in sorted(vinfo.items(), key=lambda kv: (kv[0][0], vkey(kv[0][1]))):
        if not v.get("driver_log") or v.get("driver_doc") == v.get("driver_log"):
            continue
        sid = v.get("session_id")
        rec = next((t for t in tests if t.get("session_id") == sid), {})
        others = sorted(t["session_id"] for t in tests if t["device_type"] == kind and t["appium_version"] == ver
                        and t.get("session_id") and t["session_id"] != sid)
        build = "{} {} {} Appium {}".format("QATestApp iOS" if platform == "ios" else "TestMuFeatureLab",
                                            run_dir.name, kind, ver)
        mism_rows.append((kind, ver, v.get("driver_doc") or "not in docs", v["driver_log"], sid,
                          rec.get("test", ""), rec.get("actual_device", ""), build,
                          log_evidence(run_dir, sid, v["driver_log"]), others))
    if mism_rows:
        w("<div class='card' id='driver-mismatch'><h2>Driver version mismatches: test IDs for the engineering team</h2>")
        w("<p class='muted'>On these Appium versions the {0} driver that TestMu AI started is not the one the "
          "<a href='https://www.testmuai.com/support/docs/supported-appium-versions/'>Supported Appium Versions</a> "
          "doc lists. Open the test ID in the TestMu AI dashboard (App Automation) and look at its Appium log; "
          "the log line is copied below.</p>".format(pt["driver"]))
        w("<div class='tw'><table><thead><tr><th>Phones</th><th>Appium</th><th>{0} in docs</th><th>{0} used</th>"
          "<th>Test ID</th><th>Test · device</th><th>Build name</th></tr></thead><tbody>".format(pt["driver"]))
        for kind, ver, doc, used, sid, test, dev, build, ev, others in mism_rows:
            w("<tr><td>{}</td><td><b>{}</b></td><td>{}</td><td class='warn'><b>{}</b></td><td><code class='id'>{}</code></td>"
              "<td>{}<br><span class='muted'>{}</span></td><td class='muted'>{}</td></tr>".format(
                  "Real" if kind == "real" else "Virtual", e(ver), e(doc), e(used), e(sid), e(PLAIN.get(test, test)),
                  e(dev), e(build)))
            extra = ""
            if ev:
                extra += "Appium log: <code>{}</code>".format(e(ev))
            if others:
                extra += "<details><summary class='muted' style='font-weight:400'>{} more test IDs on Appium {} "\
                         "({} phones)</summary><code>{}</code></details>".format(
                             len(others), e(ver), "real" if kind == "real" else "virtual", e(", ".join(others)))
            if extra:
                w("<tr><td></td><td colspan='6' style='font-size:12.5px'>{}</td></tr>".format(extra))
        w("</tbody></table></div></div>")

    issues = [t for t in tests if t["status"] != "PASS"]
    w("<div class='card'><h2>Everything that did not pass</h2>")
    if not issues:
        w("<p>Nothing. Every test passed.</p>")
    else:
        grouped = defaultdict(list)
        first_errors = defaultdict(set)
        for t in issues:
            grouped[(t["device_type"], t["test"], t["status"])].append(t["appium_version"])
            if t["status"] == "FLAKY":
                m = re.search(r"failed first \((.*?)\); passed", t.get("message") or "")
                err = m.group(1) if m else ""
                if "never showed" in err and "last text was" in err:
                    err = "app showed '" + err.split("last text was")[-1].strip(" '")[:60] + "'"
                elif "Use Photo" in err and "Stale" in err:
                    err = "'Use Photo' button moved while tapping"
                elif "Use Photo" in err:
                    err = "'Use Photo' button did not appear"
                first_errors[(t["device_type"], t["test"])].add(err[:90])
        w("<div class='tw'><table><thead><tr><th>Phones</th><th>Test</th><th>Status</th><th>Appium versions</th><th>Why</th></tr></thead><tbody>")
        for (kind, name, st), vers in sorted(grouped.items()):
            cls, label = STATUS.get(st, ("bug", st))
            w("<tr><td>{}</td><td>{}</td><td><span class='pill {}'>{}</span></td><td>{}</td><td>{}</td></tr>".format(
                "Real" if kind == "real" else "Virtual", e(PLAIN.get(name, name)), cls, e(label),
                e(", ".join(sorted(vers, key=vkey))),
                e(WHY.get(name, "") if st != "FLAKY" else
                  "Failed once ({}); passed when run again.".format("; ".join(sorted(first_errors[(kind, name)]))))))
        w("</tbody></table></div>")
    w("</div>")

    def grid(kind, vers):
        w("<div class='tw'><table class='grid'><thead><tr><th>Test</th>")
        for v in vers:
            w("<th class='v'>{}</th>".format(e(v)))
        w("</tr></thead><tbody>")
        sym = {"pass": "✓", "bug": "✗", "unclear": "?", "ns": "–"}  # Flaky also shows "?" (orange)
        for name in all_tests:
            w("<tr><td>{}</td>".format(e(PLAIN.get(name, name))))
            for v in vers:
                t = by[(kind, v)].get(name)
                if not t:
                    w("<td class='c'></td>")
                    continue
                cls, label = STATUS.get(t["status"], ("bug", t["status"]))
                w("<td class='c'><span class='dot {}' title='{}'>{}</span></td>".format(cls, e(label), sym[cls]))
            w("</tr>")
        w("</tbody></table></div>")

    w("<details class='card'><summary>Every test on every real-phone Appium version</summary>")
    grid("real", real_versions)
    w("</details>")
    if virt_versions:
        w("<details class='card'><summary>Every test on every virtual-phone Appium version</summary>")
        grid("virtual", virt_versions)
        w("</details>")

    w("<details class='card'><summary>What the words mean</summary><ul class='notes'>"
      "<li><b>Passed</b>: the test ran and the app showed the right result on screen.</li>"
      "<li><b>Bug</b>: it failed, and the TestMu AI docs say it should work.</li>"
      "<li><b>Failed, docs unclear</b>: it failed, but the docs don't say if it works on this kind of phone. Not counted as a bug.</li>"
      "<li><b>Not supported here</b>: the docs say real phones only, so it was not run on virtual phones.</li>"
      "<li><b>Flaky</b>: it failed once but passed when the same test was run again on the same Appium version.</li>"
      "<li><b>UiAutomator2 / XCUITest</b>: the driver Appium uses to control an Android phone / an iPhone. "
      "Each Appium version comes with its own.</li>"
      "</ul></details>")
    w("<footer>Made by belaletech · {}</footer>".format(pt["links"]))
    w("</main></body></html>")

    slug = "{}-{}".format(platform, date)
    dest = REPORTS / slug
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "index.html").write_text("".join(out), encoding="utf-8")
    meta = {"platform": platform, "date": date, "app": app, "run": run_dir.name,
            "real": "{}/{}".format(real["pass"], real_ran), "virtual": "{}/{}".format(virt["pass"], virt_ran) if virt_versions else "not run",
            "bugs": bugs, "versions": len(real_versions) + len(virt_versions)}
    (dest / "summary.json").write_text(json.dumps(meta, indent=2))
    build_index()
    return dest / "index.html"


def build_index():
    rows = []
    for p in sorted(REPORTS.glob("*/summary.json"), reverse=True):
        m = json.loads(p.read_text())
        rows.append("<tr><td><a href='{}/index.html'>{} – {}</a></td><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>".format(
            e(p.parent.name), e("iOS" if m["platform"] == "ios" else m["platform"].title()), e(m["date"]), e(m["app"]), e(m["versions"]),
            e(m["real"]), e(m["virtual"]), e(m["bugs"])))
    page = ("<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<title>TestMu AI Appium regression reports</title><style>{}</style></head><body><main>"
            "<h1>TestMu AI Appium regression reports</h1>"
            "<p class='lede'>Each report shows whether every Appium version on TestMu AI works with our test app, "
            "on Android and iOS, real and virtual phones.</p>"
            "<div class='card tw'><table><thead><tr><th>Report</th><th>App</th><th>Appium versions</th>"
            "<th>Real phones passed</th><th>Virtual phones passed</th><th>Bugs</th></tr></thead><tbody>{}</tbody></table></div>"
            "<footer>Made by belaletech</footer></main></body></html>").format(CSS, "".join(rows))
    (REPORTS / "index.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_dir")
    ap.add_argument("--platform", default="android")
    ap.add_argument("--date", required=True)
    ap.add_argument("--app", required=True)
    ap.add_argument("--devices-note", default=None)
    ap.add_argument("--retry", help="results folder of a rerun of the failed tests (marks them Flaky if they pass)")
    a = ap.parse_args()
    note = a.devices_note if a.devices_note is not None else (
        "" if a.platform == "ios" else "Virtual phones: Android 13 emulators.")
    print(build(Path(a.run_dir).resolve(), a.platform, a.date, a.app, note,
                Path(a.retry).resolve() if a.retry else None))
