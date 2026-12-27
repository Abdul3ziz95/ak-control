#!/usr/bin/env python3
"""Apply the Jisr identity on top of an unmodified RustDesk 1.5.5 source tree.

Usage: apply_jisr.py <rustdesk_dir>
Every edit requires its anchor text: an upstream change fails loudly instead of
being skipped silently.
"""
import os
import re
import shutil
import sys

ROOT = os.path.abspath(sys.argv[1])
OVERLAY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "overlay")
APP = "flutter/android/app"
APP_ID = "com.abdul3ziz95.jisr"


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(os.path.join(ROOT, path), "w", encoding="utf-8") as f:
        f.write(text)


def replace(path, old, new, count=1):
    text = read(path)
    found = text.count(old)
    if found != count:
        sys.exit(f"{path}: expected {count} of {old!r}, found {found}")
    write(path, text.replace(old, new))


# --- App identity -----------------------------------------------------------
replace("libs/hbb_common/src/config.rs",
        'RwLock::new("RustDesk".to_owned());',
        'RwLock::new("Jisr".to_owned());')
replace(f"{APP}/build.gradle",
        'applicationId "com.carriez.flutter_hbb"', f'applicationId "{APP_ID}"')

manifest = f"{APP}/src/main/AndroidManifest.xml"
replace(manifest, 'android:label="RustDesk"', 'android:label="@string/app_name"')
replace(manifest, 'android:label="RustDesk Input"', 'android:label="@string/input_service_label"')
replace(manifest, 'android:scheme="rustdesk"', 'android:scheme="jisr"')

kt = f"{APP}/src/main/kotlin/com/carriez/flutter_hbb"
replace(f"{kt}/MainService.kt", 'DEFAULT_NOTIFY_TITLE = "RustDesk"', 'DEFAULT_NOTIFY_TITLE = "جسر"')
replace(f"{kt}/MainService.kt", '"RustDesk Service Channel"', '"قناة خدمة جسر"')
replace(f"{kt}/MainService.kt", '"RustDesk Service"', '"خدمة جسر"')
replace(f"{kt}/BootReceiver.kt", '"RustDesk is Open"', '"جسر يعمل"')

# --- Arabic by default, English optional ------------------------------------
replace("libs/hbb_common/src/config.rs",
        "pub static ref DEFAULT_LOCAL_SETTINGS: RwLock<HashMap<String, String>> = Default::default();",
        'pub static ref DEFAULT_LOCAL_SETTINGS: RwLock<HashMap<String, String>> = '
        'RwLock::new(HashMap::from([("lang".to_owned(), "ar".to_owned())]));')

lang = read("src/lang.rs")
lang, n = re.subn(r"pub const LANGS: &\[\(&str, &str\)\] = &\[.*?\n\];",
                  'pub const LANGS: &[(&str, &str)] = &[\n    ("ar", "العربية"),\n    ("en", "English"),\n];',
                  lang, flags=re.S)
if n != 1:
    sys.exit("src/lang.rs: LANGS not found")
write("src/lang.rs", lang)

# Only translated values change; translation keys must stay as upstream.
ar = read("src/lang/ar.rs")
ar = re.sub(r'(\(\s*"(?:[^"\\]|\\.)*",\s*")((?:[^"\\]|\\.)*)(")',
            lambda m: m[1] + m[2].replace("RustDesk", "جسر") + m[3], ar)
write("src/lang/ar.rs", ar)

# Make Flutter's locale (and so RTL/LTR) follow the app setting, not the phone.
replace("flutter/lib/common.dart",
        "List<Locale> supportedLocales = const [",
        "Locale jisrLocale() =>\n"
        "    bind.mainGetLocalOption(key: kCommConfKeyLang) == 'en'\n"
        "        ? const Locale('en', 'US')\n"
        "        : const Locale('ar');\n\n"
        "List<Locale> supportedLocales = const [")
main = read("flutter/lib/main.dart")
main, n = re.subn(r"^([ \t]*)supportedLocales: supportedLocales,",
                  r"\1locale: jisrLocale(),\n\1supportedLocales: supportedLocales,", main, flags=re.M)
if n != 2:
    sys.exit(f"main.dart: expected 2 supportedLocales, found {n}")
write("flutter/lib/main.dart", main)

settings = "flutter/lib/mobile/pages/settings_page.dart"
replace(settings,
        "await bind.mainSetLocalOption(key: kCommConfKeyLang, value: v);",
        "await bind.mainSetLocalOption(key: kCommConfKeyLang, value: v);\n"
        "          Get.updateLocale(jisrLocale());")
text = read(settings)
text, n = re.subn(
    r"children: \[\n\s*getRadio\(Text\(translate\('Default'\)\), defaultOptionLang, lang,\n"
    r"\s*isOptFixed \? null : setLang\),\n\s*Divider\(color: MyTheme\.border\),\n\s*\] \+\n\s*",
    "children: ", text)
if n != 1:
    sys.exit("settings_page.dart: default language radio not found")
write(settings, text)

# The remote screen keeps left-to-right geometry so touch positions never mirror.
common = read("flutter/lib/common.dart")
for page in ("RemotePage", "ViewCameraPage"):
    common, n = re.subn(
        rf"builder: \(BuildContext context\) => {page}\((.*?forceRelay: forceRelay)\),",
        rf"builder: (BuildContext context) => Directionality(\n"
        rf"                textDirection: TextDirection.ltr,\n"
        rf"                child: {page}(\1)),",
        common, flags=re.S)
    if n != 1:
        sys.exit(f"common.dart: {page} route not found")
write("flutter/lib/common.dart", common)

# --- No source mentions or outside links in the interface --------------------
def cut(path, pattern, new):
    text, n = re.subn(pattern, lambda _: new, read(path), flags=re.S)
    if n != 1:
        sys.exit(f"{path}: expected 1 match of {pattern!r}, found {n}")
    write(path, text)


# "Powered by" line shown to renamed clients.
cut("flutter/lib/common.dart", r"Widget loadPowered\(BuildContext context\) \{.*?\n\}\n",
    "Widget loadPowered(BuildContext context) => const SizedBox.shrink();\n")
# About section: plain version row, no website, no privacy link.
cut(settings, r"SettingsTile\(\s*onPressed: \(context\) async \{\s*await launchUrl\(Uri\.parse\(url\)\);"
    r".*?leading: Icon\(Icons\.info\)\),",
    "SettingsTile(\n                title: Text('${translate('Version')}: $version'),\n"
    "                leading: Icon(Icons.info)),")
cut(settings, r"\s*SettingsTile\(\s*title: Text\(translate\(\"Privacy Statement\"\)\),.*?"
    r"leading: Icon\(Icons\.privacy_tip\),\s*\)", "")
cut(settings, r"void showAbout\(OverlayDialogManager dialogManager\) \{.*?\n\}\n",
    "void showAbout(OverlayDialogManager dialogManager) {\n"
    "  dialogManager.show((setState, close, context) {\n"
    "    return CustomAlertDialog(\n"
    "      title: Text(bind.mainGetAppNameSync()),\n"
    "      content: Text('${translate('Version')}: $version'),\n"
    "      actions: [],\n"
    "    );\n"
    "  }, clickMaskDismiss: true, backDismiss: true);\n"
    "}\n")

# --- My ID card, QR share, scan to connect ----------------------------------
pages = "flutter/lib/mobile/pages"
shutil.copytree(os.path.join(OVERLAY, "flutter"), os.path.join(ROOT, "flutter"), dirs_exist_ok=True)
shutil.copy(os.path.join(OVERLAY, "kotlin", "JisrFileProvider.kt"), os.path.join(ROOT, kt))

connection = f"{pages}/connection_page.dart"
replace(connection, "import 'home_page.dart';", "import 'home_page.dart';\nimport 'jisr_qr.dart';")
cut(connection, r"if \(!bind\.isCustomClient\(\) && !isIOS\)\s*Obx\(\(\) => _buildUpdateUI\(stateGlobal\.updateUrl\.value\)\),",
    "const JisrDeviceCard(),")
cut(connection, r"  /// UI for software update\..*?(?=  /// UI for the remote ID TextField\.)", "")
replace(connection, "import 'package:url_launcher/url_launcher.dart';\n", "")

scan = f"{pages}/scan_page.dart"
replace(scan, "import '../widgets/dialog.dart';", "import '../widgets/dialog.dart';\nimport 'jisr_qr.dart';")
replace(scan, "  StreamSubscription? scanSubscription;",
        "  StreamSubscription? scanSubscription;\n  bool _jisrHandled = false;")
replace(scan, "const Text('Scan QR')", "Text(jisrText('مسح الباركود', 'Scan QR'))")
replace(scan, "if (result.text.startsWith(bind.mainUriPrefixSync())) {",
        "if (jisrIdFromQr(result.text) != null) {\n"
        "          showServerSettingFromQr(result.text);\n"
        "        } else if (result.text.startsWith(bind.mainUriPrefixSync())) {")
# Must run before closeConnection(), which pops this page.
replace(scan, "void showServerSettingFromQr(String data) async {\n",
        "void showServerSettingFromQr(String data) async {\n"
        "    final id = jisrIdFromQr(data);\n"
        "    if (_jisrHandled) return;\n"
        "    if (id != null) {\n"
        "      _jisrHandled = true;\n"
        "      await controller?.pauseCamera();\n"
        "      if (!mounted) return;\n"
        "      Navigator.of(context).pop();\n"
        "      connect(globalKey.currentContext!, id);\n"
        "      return;\n"
        "    }\n")

replace(manifest, '<uses-permission android:name="android.permission.INTERNET" />',
        '<uses-permission android:name="android.permission.INTERNET" />\n'
        '    <uses-permission android:name="android.permission.CAMERA" />\n'
        '    <uses-feature android:name="android.hardware.camera" android:required="false" />')
replace(manifest, "    </application>",
        '        <provider\n'
        '            android:name=".JisrFileProvider"\n'
        '            android:authorities="${applicationId}.jisr.qr"\n'
        '            android:exported="false"\n'
        '            android:grantUriPermissions="true">\n'
        '            <meta-data\n'
        '                android:name="android.support.FILE_PROVIDER_PATHS"\n'
        '                android:resource="@xml/jisr_paths" />\n'
        '        </provider>\n\n'
        '    </application>')

replace(f"{kt}/MainActivity.kt", '                "init_service" -> {',
        '                "jisr_share_qr" -> {\n'
        '                    val dir = File(cacheDir, "qr").apply { mkdirs() }\n'
        '                    val file = File(dir, "jisr-qr.png")\n'
        '                    file.writeBytes(call.arguments as ByteArray)\n'
        '                    val uri = androidx.core.content.FileProvider.getUriForFile(\n'
        '                        this@MainActivity, "$packageName.jisr.qr", file)\n'
        '                    val send = Intent(Intent.ACTION_SEND).apply {\n'
        '                        type = "image/png"\n'
        '                        putExtra(Intent.EXTRA_STREAM, uri)\n'
        '                        clipData = android.content.ClipData.newRawUri("", uri)\n'
        '                        addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)\n'
        '                    }\n'
        '                    startActivity(Intent.createChooser(send, null))\n'
        '                    result.success(true)\n'
        '                }\n'
        '                "init_service" -> {')

# --- Modern look --------------------------------------------------------------
common_path = "flutter/lib/common.dart"
for name, value in (("accent", "FF4F46E5"), ("accent50", "774F46E5"), ("accent80", "AA4F46E5"),
                    ("idColor", "FF4F46E5"), ("button", "FF4F46E5"), ("grayBg", "FFF1F2F8")):
    cut(common_path, rf"static const Color {name} = Color\(0x[0-9A-F]+\);",
        f"static const Color {name} = Color(0x{value});")
replace(common_path, "primary: Colors.blue, secondary: accent, background: grayBg",
        "primary: accent, secondary: accent, background: grayBg")
# The widget type stays BottomNavigationBar: other upstream files cast to it.
replace(f"{pages}/home_page.dart", "type: BottomNavigationBarType.fixed,",
        "type: BottomNavigationBarType.fixed,\n            elevation: 12,\n"
        "            selectedFontSize: 13,")
cut(settings, r"const url = 'https://rustdesk\.com/';\n", "")

# --- Resources (strings, icons) ---------------------------------------------
shutil.copytree(os.path.join(OVERLAY, "res"), os.path.join(ROOT, APP, "src/main/res"),
                dirs_exist_ok=True)

# --- Optional private server (GitHub repository variables) ------------------
server = os.environ.get("JISR_SERVER", "").strip()
key = os.environ.get("JISR_KEY", "").strip()
if server or key:
    if not (server and key):
        sys.exit("Set both JISR_SERVER and JISR_KEY, or neither")
    if not re.fullmatch(r"[A-Za-z0-9.\-]+(:\d+)?", server) or not re.fullmatch(r"[A-Za-z0-9+/=]+", key):
        sys.exit("JISR_SERVER or JISR_KEY has unexpected characters")
    replace("libs/hbb_common/src/config.rs",
            'RENDEZVOUS_SERVERS: &[&str] = &["rs-ny.rustdesk.com"];',
            f'RENDEZVOUS_SERVERS: &[&str] = &["{server}"];')
    replace("libs/hbb_common/src/config.rs",
            'RS_PUB_KEY: &str = "OeVuKk5nlHiXp+APNn0Y3pC1Iwpwn44JGqrQCsWqmBw=";',
            f'RS_PUB_KEY: &str = "{key}";')

print("Jisr overlay applied")
