# PlayToLearn

Play Pokémon FireRed in Korean on the AYN Thor's top screen. On the bottom screen, tap **Translate** to reveal English, tap a Korean word for its meaning, or open **한글 Sounds** to explore syllables. Translation works offline.

**[Download PlayToLearn for AYN Thor](https://github.com/MrClayB/PlayToLearn/releases/latest/download/PlayToLearn-Windows-Setup.zip)**

## Install

You need an AYN Thor, a Windows PC, **RetroArch (AArch64)**, and **your own two uncompressed .gba files**:

- The compatible **Korean FireRed fan translation**, based on USA v1.1.
- **Pokémon FireRed Version (USA)**, v1.0 or v1.1.

### 1. Make your data pack on Windows

Extract the download and open **PlayToLearn-Setup.exe**. Choose your Korean ROM and USA ROM, then click **Create data pack**. Save **PlayToLearn-Data.zip** and leave it zipped. The USA ROM stays on the PC.

### 2. Install PlayToLearn on the Thor

Copy **PlayToLearn.apk**, **PlayToLearn-Data.zip**, **emerald_text_libretro_android.so**, and your **Korean ROM** to the Thor. USB file transfer, an SD card, or any file-sharing method works.

Open the APK in the Thor's Files app and install it. If Android asks, allow app installs from the Files app. Open **PlayToLearn**, tap **Import data pack**, and select **PlayToLearn-Data.zip**.

### 3. Set up RetroArch once

1. In RetroArch, go to **Online Updater → Core Downloader** and install **Nintendo - Game Boy Advance (mGBA)** if needed.
2. Put the included **emerald_text_libretro_android.so** in **Internal storage → RetroArch → downloads**. In RetroArch, choose **Load Core → Install or Restore a Core** and select that file.
3. On the Thor launcher, long-press **PlayToLearn**, choose **Screen Launch → Bottom Screen**, and launch it. On the top screen, open RetroArch, select the translation core, and load your Korean ROM. Talk to a character and tap **Translate**.

The setup tool and APK are ready to use. Android Studio, Python, command-line tools, and USB debugging are optional for developers. The download contains no ROMs or prebuilt translation data.

## Troubleshooting

- **Waiting for Korean FireRed dialogue** means the app is ready. Check that RetroArch is using the translation core, that you loaded the Korean ROM, and that someone in the game is speaking. Menus and item descriptions do not send dialogue.
- The translation core expects **RetroArch AArch64** with the package name **com.retroarch.aarch64**.
- If the older **Dual Screen** companion is running, close it before starting PlayToLearn. Both use the same local feed. If you already have a working setup, you can keep using it.
- **Cocoon users** can import the included **gba.yaml** via **Settings → Library & data → Platforms → Custom players**. Set the Korean ROM to **RetroArch (Pokemon translate)** and select **PlayToLearn** as its companion.
- To replace an imported pack, clear PlayToLearn's app storage in Android Settings and reopen the app to import the new pack.

## macOS or Linux

Use the APK and translation core from the same download. To make the data pack, clone this repository or download its source, install Python 3.11+, and run the following from the source folder. Replace the example paths with your ROM files.

~~~sh
python3 -m pip install numpy pillow
python3 setup_pack.py --create "FireRed Korean.gba" "FireRed USA.gba" "PlayToLearn-Data.zip"
~~~

Then continue from step 2.

## Build from source

On Windows, install Python 3.11+, JDK 21, Android SDK Platform 34, and Android SDK Build-Tools 34.0.0. Set **ANDROID_HOME** or pass **--sdk** to point at your SDK.

~~~powershell
py -m pip install numpy pillow
py build.py
~~~

**build/PlayToLearn.apk** is the importable APK. Run **py setup_pack.py** to open the pack maker from source. To make a private APK with your data built in, pass your Korean and USA ROM paths to **build.py** in that order. Keep **build/debug.keystore** to sign future updates to your own APK.

To package the Windows wizard, run the following commands from the checkout root.

~~~powershell
py -m pip install pyinstaller
py -m PyInstaller --onefile --windowed --name PlayToLearn-Setup --hidden-import numpy --hidden-import PIL.Image --add-data "firered-korean;firered-korean" --add-data "emerald-french/rom.py;emerald-french" --add-data "emerald-french/frames.py;emerald-french" setup_pack.py
~~~

The Android app lives in **dual-screen-app**, the local data generator in **firered-korean**, and the mGBA wrapper and launcher preset in **emerald-french**.

[AYN Thor screen launch guide](https://retrohandhelds.gg/ayn-thor-setup-guide/)
