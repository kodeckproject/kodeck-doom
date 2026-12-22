# DOOM on Kodeck v0.5

A native port of classic DOOM to [Kodeck](https://kodeck.tech/), a handheld ESP32-S3 console. The game runs on the console, not over a stream. Music and sound effects play through the onboard speaker, and saves live in internal flash. No microSD card is required.

**[Download the Windows installer](https://github.com/kodeckproject/kodeck-doom/releases/download/v0.1.0/Kodeck-DOOM-ILI9341V-Windows.zip)** · [Matching source archive](https://github.com/kodeckproject/kodeck-doom/releases/download/v0.1.0/Kodeck-DOOM-ILI9341V-GitHub-source.zip) · [Release notes](https://github.com/kodeckproject/kodeck-doom/releases/tag/v0.1.0) · [Gameplay video](https://www.youtube.com/shorts/IwVsvQwuJd0)

## Hardware and display

- Kodeck v0.5, ESP32-S3-WROOM-1 N16R8: 16 MB flash, 8 MB PSRAM.
- 320 × 240 ILI9341V IPS LCD and a MAX98357A I²S speaker amplifier.
- This release uses the display module maker’s power, VCOM, refresh and gamma settings from [Kodeck library commit b090666](https://github.com/kodeckproject/kodeck-library/commit/b090666810b260cf19c25250c1b232711393e122). On the test board, no residual image was visible after switching from a bright menu to a dark scene, and highlight detail remained visible.

## Install on Windows

1. Download and **extract the Windows installer ZIP**. Do not use GitHub’s automatically generated Source code ZIP to install the firmware.
2. Install [Python for Windows](https://www.python.org/downloads/windows/) if needed. Python 3.13 is recommended. The first install needs internet access to obtain esptool and the verified shareware IWAD.
3. Close Arduino Serial Monitor and any other serial terminal. Disconnect other ESP boards. Hold **Y (BOOT)** while connecting Kodeck with a USB data cable, then release **Y**.
4. Open **Install-Kodeck-DOOM.cmd** and follow the prompt. The installer writes the bootloader, partition table, game and WAD, so it works even after the flash has been fully erased. It makes a local 16 MB backup by default. Keep backups private: they may contain your settings and other data.
5. Wait for verification to finish. If the console does not start automatically, reconnect it without holding **Y**. Keep the stick centered at power-on.

For an already erased board or one you have backed up elsewhere, you can skip the backup. Replace COM3 with the port shown by Windows. If only one supported device is detected, the port option is not needed.

~~~cmd
Install-Kodeck-DOOM.cmd --port COM3 --skip-backup
~~~

## Update without losing saves

Use this only if the console already runs the USB Edition of DOOM. The installer checks the expected partition table and IWAD header, then writes only the application. It leaves the WAD, settings and saves untouched. If it refuses the update, check the message before running a full install; do not use Erase All to update.

~~~cmd
Install-Kodeck-DOOM.cmd --port COM3 --update-only
~~~

## Controls

| Control | Action |
| --- | --- |
| Analog stick | Move and turn; navigate menus |
| A | Fire |
| B | Use / open doors |
| Y / X | Confirm / back |
| L / R | Strafe |

Music and sound effects have separate volume controls under **Options → Sound Volume**. Save and load games from the main menu.

## Troubleshooting

| What you see | What to check |
| --- | --- |
| No COM port | Use a USB data cable, connect directly to the PC, and check Windows Device Manager → Ports. Try a different cable or USB port. |
| Connecting or access denied | Close Serial Monitor and other serial terminals. Reconnect while holding **Y** and check whether Windows assigned a different COM port. |
| Python or esptool error | Try Python 3.13. The installer prepares a temporary copy of esptool; if esptool 5 is already installed in the selected Python, use the optional --installed-esptool flag. |
| Blank screen after flashing | Reset or reconnect with **Y** released, then check serial output at 115200 baud. On erased flash, an app-only binary will not boot; use the full installer. |

## Build and verify

Extract the **matching source archive** from the release. It contains the sketch, the modified Kodeck and ESP-DOOM libraries, corresponding license files, and the installer source. Use Arduino CLI, Espressif Arduino core **3.3.12** and **LovyanGFX 1.3.1**:

~~~sh
arduino-cli core install esp32:esp32@3.3.12 --additional-urls https://espressif.github.io/arduino-esp32/package_esp32_index.json
arduino-cli lib install "LovyanGFX@1.3.1"
arduino-cli compile --fqbn "esp32:esp32:esp32s3:PSRAM=opi,FlashSize=16M,CDCOnBoot=cdc,PartitionScheme=app3M_fat9M_16MB" --libraries libraries --build-property "compiler.cpp.extra_flags=-DDOOM_MUSIC_SYNTH" --output-dir out KodeckDoom
python prepare-release.py
python Install-Kodeck-DOOM.py --self-test
~~~

DOOM uses its own I²S output. Keep the patched Kodeck library supplied in the archive; replacing it with stock Kodeck changes the audio initialization API. The self-test checks image hashes, the partition layout and the shareware download without writing to USB.

| Offset | Contents |
| --- | --- |
| 0x000000 | Bootloader |
| 0x008000 | Partition table |
| 0x010000 | DOOM application |
| 0x310000 | Shareware IWAD |
| 0x810000 | LittleFS saves |

The Arduino build’s merged image by itself does not contain the WAD. The installer downloads it from a pinned URL and verifies its SHA-256 and structure before writing. There is no manual WAD copy step.

## License and credits

Based on [ESP-DOOM](https://github.com/rear16/ESP-DOOM), doomgeneric and id Software’s DOOM source. See the license texts and original notices in the [matching source archive](https://github.com/kodeckproject/kodeck-doom/releases/download/v0.1.0/Kodeck-DOOM-ILI9341V-GitHub-source.zip). The vendored Kodeck library retains its MIT license. Original DOOM assets are not included in the release archives.
