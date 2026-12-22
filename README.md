# Kodeck DOOM

Classic DOOM on [Kodeck](https://kodeck.tech), a handheld ESP32-S3 console. The game runs on the console itself, with music, sound effects and saves. No memory card is needed.

[![DOOM running on Kodeck](https://i.ytimg.com/vi/IwVsvQwuJd0/hqdefault.jpg)](https://www.youtube.com/shorts/IwVsvQwuJd0)

[Video](https://www.youtube.com/shorts/IwVsvQwuJd0) · [Download for Windows](https://github.com/kodeckproject/kodeck-doom/releases/download/v0.2.0/Kodeck-DOOM-Windows.zip) · [All releases](https://github.com/kodeckproject/kodeck-doom/releases) · [Русская версия](README_RU.md)

## Install

You need a Kodeck board v0.5, a USB data cable, Windows, [Python](https://www.python.org/downloads/windows/) 3.10 or newer, and an internet connection.

1. Download [Kodeck-DOOM-Windows.zip](https://github.com/kodeckproject/kodeck-doom/releases/download/v0.2.0/Kodeck-DOOM-Windows.zip) and unpack it.
2. Close the Arduino Serial Monitor and unplug other ESP32 boards.
3. Hold **Y**, connect the console to the computer, then let go of **Y**.
4. Run `Install-Kodeck-DOOM.cmd` and press Enter when it asks.
5. When it finishes, unplug the console and switch it on without holding **Y**. Leave the stick alone while the game starts.

The installer replaces whatever is on the console. It first saves a full 16 MB copy of the old contents to the `backups` folder. Keep that copy to yourself: it can contain your settings and Wi-Fi password.

The game levels come from the free shareware version of DOOM. They are not stored in this repository: the installer downloads the file and checks it before writing.

### Update and keep the saves

~~~cmd
Install-Kodeck-DOOM.cmd --update-only
~~~

This replaces only the program. Settings, saves and game data stay.

### Other options

| Option | What it does |
|---|---|
| `--port COM3` | Use this port instead of looking for the console |
| `--skip-backup` | Do not save the old contents |
| `--self-test` | Check the files without touching the console |
| `--installed-esptool` | Use the esptool that is already installed in Python |

## Controls

| Control | In the game | In the menu |
|---|---|---|
| Stick | Walk and turn | Choose, change a value |
| A | Fire | - |
| B | Open doors, use switches | - |
| L / R | Step left / right | - |
| Y | Hold for the combinations below | Select, answer "yes" |
| X | Open the menu | Close the menu, answer "no" |
| Y + R | Next weapon | - |
| Y + L | Previous weapon | - |
| Y + B | Open or close the map | - |

For a combination, hold Y first and then press the second button. Do not hold Y while switching the console on.

The volume of music and effects is under Options > Sound Volume. Choosing a save slot saves at once and overwrites what was there. Quit Game starts the game again from the title screen.

## If something goes wrong

| Problem | What to do |
|---|---|
| The console is not found | Try another cable (some only charge) and hold **Y** while connecting. Look for the COM port in Device Manager and pass it with `--port` |
| "Access denied" | Close the Serial Monitor and other programs that use the port |
| Black screen after installing | Switch the console off and on without holding **Y** |
| "Game data missing" | Run the full installer, not `--update-only` |
| Python error | Install Python 3.13 and run the installer again |

## Build from source

With [Arduino CLI](https://arduino.github.io/arduino-cli/), from the root of this repository:

~~~sh
arduino-cli core install esp32:esp32@3.3.13 --additional-urls https://espressif.github.io/arduino-esp32/package_esp32_index.json
arduino-cli lib install "LovyanGFX@1.3.1"
arduino-cli compile --fqbn esp32:esp32:esp32s3:PSRAM=opi,FlashSize=16M,CDCOnBoot=cdc,PartitionScheme=app3M_fat9M_16MB --libraries libraries --output-dir out KodeckDoom
python prepare-release.py
~~~

The last command copies the result to the `firmware` folder. Then run `Install-Kodeck-DOOM.cmd` as above.

Use the libraries from the `libraries` folder. They differ from the originals; see [CHANGES.md](CHANGES.md).

## What is where

| Path | Contents |
|---|---|
| `KodeckDoom/` | The sketch: links the game to the screen, buttons and speaker; flash layout |
| `libraries/ESP-DOOM/` | The DOOM engine for ESP32 |
| `libraries/Kodeck/` | The Kodeck library |
| `Install-Kodeck-DOOM.py`, `.cmd` | The installer |
| `prepare-release.py` | Collects the built files for the installer |

Flash layout: program at `0x10000` (3 MB), game data at `0x310000` (5 MB), saves at `0x810000` (1 MB).

## Licence and credits

The game is under the [GNU GPL v2](LICENSE).

- DOOM: id Software.
- [ESP-DOOM](https://github.com/rear16/ESP-DOOM), the ESP32 version of the engine, based on [doomgeneric](https://github.com/ozkl/doomgeneric).
- [Kodeck library](https://github.com/kodeckproject/kodeck-library): MIT licence, its text is in `libraries/Kodeck/LICENSE`.

DOOM is a trademark of id Software. This project is not connected with id Software.
