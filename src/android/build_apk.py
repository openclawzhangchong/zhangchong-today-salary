# -*- coding: utf-8 -*-
"""Build the Android APK using the Android SDK command-line tools directly."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(HERE, "app", "src", "main")
BUILD = os.path.join(HERE, "build")
OUT_DIR = "C:/Users/Administrator/WorkBuddy/2026-11-30-16-18-31/output/android"

SDK = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Android", "Sdk")
BT = os.path.join(SDK, "build-tools", "35.0.0")
AJAR = os.path.join(SDK, "platforms", "android-35", "android.jar")

AAPT2 = os.path.join(BT, "aapt2.exe")
D8 = os.path.join(BT, "d8.bat")
APKSIGNER = os.path.join(BT, "apksigner.bat")
ZIPALIGN = os.path.join(BT, "zipalign.exe")


def run(args, **kw):
    print("+", " ".join(str(a) for a in args))
    r = subprocess.run(args, shell=kw.pop("shell", False), **kw)
    if r.returncode != 0:
        sys.exit("FAILED: %s" % args[0])


def main():
    os.makedirs(BUILD, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)

    # 1. compile resources
    res_zip = os.path.join(BUILD, "res.zip")
    if os.path.exists(res_zip):
        os.remove(res_zip)
    run([AAPT2, "compile", "--dir", os.path.join(APP, "res"), "-o", res_zip])

    # 2. link resources + manifest -> base apk with R.java
    base_apk = os.path.join(BUILD, "base.apk")
    gen_dir = os.path.join(BUILD, "gen")
    os.makedirs(gen_dir, exist_ok=True)
    if os.path.exists(base_apk):
        os.remove(base_apk)
    run([AAPT2, "link", "-o", base_apk,
         "-I", AJAR,
         "--manifest", os.path.join(APP, "AndroidManifest.xml"),
         "--java", gen_dir,
         "--min-sdk-version", "21",
         "--target-sdk-version", "35",
         res_zip])

    # 3. javac
    classes = os.path.join(BUILD, "classes")
    os.makedirs(classes, exist_ok=True)
    srcs = []
    for root, _, files in os.walk(os.path.join(APP, "java")):
        for f in files:
            if f.endswith(".java"):
                srcs.append(os.path.join(root, f))
    for root, _, files in os.walk(gen_dir):
        for f in files:
            if f.endswith(".java"):
                srcs.append(os.path.join(root, f))
    cp = AJAR
    run(["javac", "-encoding", "UTF-8", "-source", "17", "-target", "17",
         "-classpath", cp, "-d", classes] + srcs)

    # 4. d8 -> classes.dex
    dex_dir = os.path.join(BUILD, "dex")
    os.makedirs(dex_dir, exist_ok=True)
    class_files = []
    for root, _, files in os.walk(classes):
        for f in files:
            if f.endswith(".class"):
                class_files.append(os.path.join(root, f))
    run([D8, "--classpath", AJAR, "--min-api", "21",
         "--output", dex_dir] + class_files, shell=True)

    # 5. add dex into base apk
    import zipfile
    with zipfile.ZipFile(base_apk, "a", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(dex_dir):
            for f in files:
                if f.endswith(".dex"):
                    z.write(os.path.join(root, f), f)

    # 6. zipalign
    aligned = os.path.join(BUILD, "aligned.apk")
    if os.path.exists(aligned):
        os.remove(aligned)
    run([ZIPALIGN, "-f", "4", base_apk, aligned])

    # 7. sign with debug keystore (generated if missing)
    ks = os.path.join(BUILD, "debug.keystore")
    if not os.path.exists(ks):
        run(["keytool", "-genkeypair", "-v", "-keystore", ks,
             "-alias", "androiddebugkey", "-keyalg", "RSA", "-keysize", "2048",
             "-validity", "10000", "-storepass", "android", "-keypass", "android",
             "-dname", "CN=Android Debug,O=Android,C=US"])

    final = os.path.join(OUT_DIR, "今日薪资.apk")
    if os.path.exists(final):
        os.remove(final)
    run([APKSIGNER, "sign", "--ks", ks, "--ks-key-alias", "androiddebugkey",
         "--ks-pass", "pass:android", "--key-pass", "pass:android",
         "--v1-signing-enabled", "true", "--v2-signing-enabled", "true",
         "--out", final, aligned], shell=True)

    run([APKSIGNER, "verify", "--print-certs", final], shell=True)
    print("APK built:", final, os.path.getsize(final), "bytes")


if __name__ == "__main__":
    main()
