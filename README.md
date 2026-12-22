# DOOM on Kodeck v0.5

Native DOOM on a Kodeck ESP32-S3 handheld. The shareware WAD runs from internal flash, with music and sound effects, a separate LittleFS save partition, and no microSD needed.

[Download the Windows installer and corresponding source](https://github.com/kodeckproject/kodeck-doom/releases/latest) · [See it running](https://www.youtube.com/shorts/IwVsvQwuJd0) · [Kodeck project](https://kodeck.tech/)

## Install on Windows

1. Download and extract `Kodeck-DOOM-ILI9341V-Windows.zip` from Releases. Install Python 3.13 if you do not already have a compatible Python. Internet is needed to fetch esptool and the verified shareware WAD.
2. Close Serial Monitor. Hold **Y (BOOT)** while connecting the console over USB, then release **Y**.
3. Run `Install-Kodeck-DOOM.cmd`. It installs the bootloader, partition table, game and WAD. It backs up the old flash by default; only use `--skip-backup` on erased flash or if you already have a backup.

To update an existing DOOM USB installation without overwriting saves or the WAD, run `Install-Kodeck-DOOM.cmd --update-only`. If Windows does not find the device, check the USB data cable and Device Manager, then pass the actual port, e.g. `--port COM3`. More details, controls and reproducible build instructions are in the release README.

## Display and credits

Uses the ILI9341V module maker’s initialization settings ([Kodeck library change](https://github.com/kodeckproject/kodeck-library/commit/b090666810b260cf19c25250c1b232711393e122)). Tested on the v0.5 board: no visible image retention after switching scenes, and highlight details remained visible.

Based on [ESP-DOOM](https://github.com/rear16/ESP-DOOM), doomgeneric and id Software’s DOOM source. Licensing and notices are in the corresponding source archive. Original game assets are not bundled.
