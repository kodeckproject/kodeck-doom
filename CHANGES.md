# Changes to the libraries

Changes by Kodeck, December 2026.

## ESP-DOOM

Based on [rear16/ESP-DOOM](https://github.com/rear16/ESP-DOOM/tree/92bd5c3968197683041e7917e5f9e709164ba1fd), commit `92bd5c3`.

- Game data is read from its own flash partition instead of a memory card (`w_file_esp32.cpp`, `w_file_esp32.h`).
- Two more buttons, for stepping left and right (`IDoomInput.h`, `DoomGlue.cpp`).
- Music and the sound mixer no longer use the same data at the same time (`DoomSound.cpp`).
- The volume scale reaches the real maximum and shows a percentage (`d_main.c`, `m_menu.c`).
- Saves get a name by themselves, because the console has no keyboard (`m_menu.c`).
- Hold Start (Y) and press L, R or B to change weapons or open the map (`DoomGlue.cpp`, `m_controls.c`).
- The select button answers "yes" to questions that expect a keyboard (`m_menu.c`).
- Quit Game restarts the game (`i_system.c`, `doomgeneric.h`, `DoomGlue.cpp`).
- The path of the save folder is corrected (`m_config.c`).
- Diagnostic messages of the music synthesizer are off by default (`mus_synth.cpp`).

## Kodeck library

Based on [kodeck-library](https://github.com/kodeckproject/kodeck-library), with the display settings of commit `b090666`.

- `kodeck.begin(false)` starts the console without the library's own sound, because DOOM uses the speaker itself (`Kodeck.h`, `Kodeck.cpp`).
