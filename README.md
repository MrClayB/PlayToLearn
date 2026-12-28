# PlayToLearn

PlayToLearn is a bottom-screen companion for Pokémon FireRed on the AYN Thor. Play in Korean on the top screen and tap **Translate** on the bottom screen to reveal the English line. Tap a Korean word for its meaning, or open **한글 Sounds** for pronunciation help. Translation runs offline.

## What you need

- An AYN Thor and **RetroArch (AArch64)** with the **Nintendo - Game Boy Advance (mGBA)** core installed.
- **Your own two uncompressed .gba ROM files**. You need the compatible Korean fan translation of Pokémon FireRed based on **USA v1.1**, and a clean **Pokémon FireRed Version (USA)** ROM (v1.0 or v1.1). Both use the game code BPRE. The repository includes neither ROM.
- A Windows PC with Python 3.11 or newer, JDK 21, and the Android SDK. In Android Studio's SDK Manager, install **Android 14 (API 34)**, **Android SDK Build-Tools 34.0.0**, and **Android SDK Platform-Tools**. Set JAVA_HOME to the JDK 21 folder if that JDK is not on PATH. Add the SDK's platform-tools folder to PATH for the adb commands below.

## 1. Build the companion

Download and extract this repository with **Code → Download ZIP**, or clone it. Open PowerShell in the extracted folder and run the following commands. Replace both example paths with the paths to your ROM files.

~~~powershell
py -m pip install numpy pillow
py build.py "C:\ROMs\FireRed Korean.gba" "C:\ROMs\FireRed USA.gba"
~~~

The APK appears at **build\PlayToLearn.apk**. The build makes the Korean and English lookup files locally. If your SDK is installed in a custom location, add --sdk "C:\path\to\Android\Sdk" to the build command. Keep build\debug.keystore if you plan to install updates over this build.

## 2. Install on the Thor

1. Enable USB debugging on the Thor, connect it to your PC, and accept the debugging prompt. Run adb devices and confirm the Thor is listed as device.
2. From the same PowerShell window, install the APK and copy the translation core into RetroArch's downloads folder.

   ~~~powershell
   adb install -r .\build\PlayToLearn.apk
   adb push .\emerald-french\emerald_text_libretro_android.so /sdcard/RetroArch/downloads/
   ~~~

3. Open RetroArch on the top screen. First install the regular **mGBA** core through **Online Updater → Core Downloader** if you do not have it. Then choose **Load Core → Install or Restore a Core** and select emerald_text_libretro_android.so from RetroArch's downloads folder.
4. Copy your **Korean** ROM to the Thor. In RetroArch, load the translation core and open that ROM. The USA ROM is only needed on the PC when building.
5. With the bottom display on, launch **PlayToLearn** there. On the tested Thor, the bottom display ID is 4.

   ~~~powershell
   adb shell am start --display 4 -n local.thor.playtolearn/local.thor.dualscreen.Main
   ~~~

   If Android reports an invalid display, use adb shell dumpsys display to find the display ID for Screen-2. If you already run the original **Dual Screen** app, close it before launching PlayToLearn. Both listen on UDP port 51867.

PlayToLearn waits for the game's next typed line. Talk to an NPC to check the setup. Dialogue, signs, and many battle messages are supported. Menus and descriptions drawn all at once are outside the text feed. Use FireRed's **Options → Frame** to change the companion's border. The default companion border uses the first selectable frame.

### Optional Cocoon setup

Import emerald-french\gba.yaml under **Settings → Library & data → Platforms → Custom players**. Set the Korean ROM's player override to **RetroArch (Pokemon translate)** and choose **PlayToLearn** as its companion app. The player preset uses the default RetroArch AArch64 core and config paths.

## Source

- dual-screen-app contains the Android companion.
- firered-korean builds the translation lookup files. It aligns Korean dialogue with the English dialogue retained in the Korean ROM and reads English names from the separate USA ROM.
- emerald-french contains the original mGBA wrapper and frame extraction code. The wrapper reads game text and sends it over localhost. It leaves game and save data untouched. The included ARM64 wrapper is independent of the ROMs and uses the separately installed mGBA core.
