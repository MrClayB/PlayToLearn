"""Build the FireRed companion APK on Windows with user-supplied ROMs."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile

from setup_pack import make_pack

ROOT = Path(__file__).resolve().parent
APP = ROOT / "dual-screen-app"


def run(*command, cwd=ROOT, env=None):
    subprocess.run(command, cwd=cwd, env=env, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("korean", type=Path, nargs="?")
    parser.add_argument("usa", type=Path, nargs="?")
    parser.add_argument("--sdk", type=Path, default=Path(os.environ.get(
        "ANDROID_HOME", Path(os.environ["LOCALAPPDATA"]) / "Android" / "Sdk"
    )))
    parser.add_argument("--build-tools", default="34.0.0")
    args = parser.parse_args()

    if bool(args.korean) != bool(args.usa):
        parser.error("Provide both ROMs or omit both to build the importable APK.")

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

    out = ROOT / "build"
    classes = out / "classes"
    classes.mkdir(parents=True, exist_ok=True)
    run(javac, "-encoding", "UTF-8", "--release", "11", "-cp", android, "-d",
        classes, *sorted((APP / "src").rglob("*.java")))
    run(java, "-Dfile.encoding=UTF-8", "-ea", "-cp", classes, "local.thor.dualscreen.Hangul")
    pack = out / "local-data.zip"
    if args.korean:
        make_pack(args.korean, args.usa, pack)
        with tempfile.TemporaryDirectory() as temporary, ZipFile(pack) as data:
            data.extractall(Path(temporary) / "assets")
            run(java, "-Dfile.encoding=UTF-8", "-Dstdout.encoding=UTF-8", "-ea",
                "-cp", classes, "local.thor.dualscreen.PokemonText", cwd=temporary)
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
        if args.korean:
            with ZipFile(pack) as data:
                for name in data.namelist():
                    apk.writestr("assets/" + name, data.read(name))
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
