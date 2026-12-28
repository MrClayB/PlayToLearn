"""Build the FireRed companion APK on Windows with user-supplied ROMs."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
APP = ROOT / "dual-screen-app"


def run(*command, cwd=ROOT, env=None):
    subprocess.run(command, cwd=cwd, env=env, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("korean", type=Path)
    parser.add_argument("usa", type=Path)
    parser.add_argument("--sdk", type=Path, default=Path(os.environ.get(
        "ANDROID_HOME", Path(os.environ["LOCALAPPDATA"]) / "Android" / "Sdk"
    )))
    parser.add_argument("--build-tools", default="34.0.0")
    args = parser.parse_args()

    korean, usa = args.korean.resolve(), args.usa.resolve()
    signature = bytes.fromhex("3d 72 00 3b c8 37 48 3c d8 38 ab ff")
    for path, is_korean in ((korean, True), (usa, False)):
        data = path.read_bytes()
        if (len(data) != 16 * 1024 * 1024 or data[0xac:0xb0] != b"BPRE"
                or data[0xbc] not in ((1,) if is_korean else (0, 1))
                or (data[0xa373ac:0xa373b8] == signature) != is_korean):
            parser.error(f"{path} does not match the expected FireRed {'Korean patch (v1.1 base)' if is_korean else 'USA (v1.0 or v1.1)'} ROM.")

    sdk = args.sdk.resolve()
    tools = sdk / "build-tools" / args.build_tools
    android = sdk / "platforms" / "android-34" / "android.jar"
    java_home = os.environ.get("JAVA_HOME")
    java_bin = Path(java_home) / "bin" if java_home else Path()
    java, javac, jar, keytool = (str(java_bin / (name + ".exe")) for name in
                                 ("java", "javac", "jar", "keytool"))
    for path in (android, tools / "aapt2.exe", tools / "lib" / "d8.jar",
                 tools / "lib" / "apksigner.jar", tools / "zipalign.exe"):
        if not path.is_file():
            parser.error(f"Missing Android SDK file {path}")

    env = {**os.environ, "PLAYTOLEARN_KOREAN_ROM": str(korean),
           "PLAYTOLEARN_USA_ROM": str(usa), "PYTHONUTF8": "1"}
    for script in ("kstrings.py", "kalign.py", "build_data.py", "ko_words.py"):
        run(sys.executable, script, cwd=ROOT / "firered-korean", env=env)
    run(sys.executable, "frames.py", cwd=ROOT / "emerald-french", env=env)

    out = ROOT / "build"
    classes = out / "classes"
    classes.mkdir(parents=True, exist_ok=True)
    run(javac, "-encoding", "UTF-8", "--release", "11", "-cp", android, "-d",
        classes, *sorted((APP / "src").rglob("*.java")))
    for test in ("Hangul", "PokemonText"):
        run(java, "-Dfile.encoding=UTF-8", "-Dstdout.encoding=UTF-8", "-ea",
            "-cp", classes, "local.thor.dualscreen." + test, cwd=APP)
    code = out / "classes.jar"
    run(jar, "cf", code, "-C", classes, ".")
    run(java, "-cp", tools / "lib" / "d8.jar", "com.android.tools.r8.D8", "--min-api", "30", "--lib",
        android, "--output", out, code)
    resources = out / "res.zip"
    run(tools / "aapt2.exe", "compile", "--dir", APP / "res", "-o", resources)
    unsigned = out / "unsigned.apk"
    run(tools / "aapt2.exe", "link", "-I", android, "--manifest",
        APP / "AndroidManifest.xml", "--min-sdk-version", "30", "--target-sdk-version",
        "34", "-o", unsigned, resources)
    with ZipFile(unsigned, "a") as apk:
        apk.write(out / "classes.dex", "classes.dex")
        for name in ("lines.txt", "words.txt", "frames.png"):
            relative = f"assets/firered/{name}"
            apk.write(APP / relative, relative)
    aligned = out / "aligned.apk"
    run(tools / "zipalign.exe", "-f", "4", unsigned, aligned)
    keystore = out / "debug.keystore"
    if not keystore.exists():
        run(keytool, "-genkeypair", "-keystore", keystore, "-storepass", "android",
            "-keypass", "android", "-alias", "playtolearn", "-dname", "CN=PlayToLearn",
            "-keyalg", "RSA", "-validity", "10000")
    apk = out / "PlayToLearn.apk"
    signer = tools / "lib" / "apksigner.jar"
    run(java, "-jar", signer, "sign", "--ks", keystore, "--ks-pass", "pass:android",
        "--out", apk, aligned)
    run(java, "-jar", signer, "verify", apk)
    print(apk)


if __name__ == "__main__":
    main()
