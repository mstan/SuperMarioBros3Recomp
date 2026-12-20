# Super Mario Bros. 3 Recompiled

> [!WARNING]
> **Early preview — playtesters wanted**
>
> This game boots and appears to run well, but hasn’t been fully tested from start to finish.
>
> Build from source or [join RAID](https://discord.gg/Ad9BwSzctP) to request a playtest build.

Play *Super Mario Bros. 3* as a native PC game. Adaptive widescreen shows more
of every horizontal stage, and save states, rewind and full keyboard and
controller support come built in. You supply your own copy of the game.

<table>
  <tr>
    <td colspan="2" align="center">
      <img src="docs/screenshots/widescreen-1-1.png" width="426" alt="Mario jumping over a Goomba in World 1-1, shown in 16:9 widescreen">
      <br><strong>Adaptive widescreen</strong><br>World 1-1 with the wider 16:9 view.
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <img src="docs/screenshots/original-view.png" width="256" alt="World 1-1 in the original 4:3 view">
      <br><strong>Original view</strong><br>The same moment at the NES's original width.
    </td>
    <td width="50%" align="center">
      <img src="docs/screenshots/widescreen-view.png" width="426" alt="World 1-1 in 16:9 widescreen, showing pipes and blocks beyond the original edge">
      <br><strong>Widescreen</strong><br>Pipes, blocks and enemies that were off-screen are now visible.
    </td>
  </tr>
  <tr>
    <td colspan="2" align="center">
      <img src="docs/screenshots/world-map.png" width="426" alt="The World 1 map">
      <br><strong>World map</strong><br>Maps keep their original framing.
    </td>
  </tr>
</table>

All screenshots are captures of this build.

## Features

Checked boxes indicate available features. Optional features are in the
launcher's **Mods** page.

| Available | Feature | What it adds |
|:---------:|---------|--------------|
| &#9745; | **Adaptive widescreen** | Shows more of each horizontal stage. Choose **Fit to screen**, 16:9, 21:9 or 32:9. On by default; turn it off for the original 4:3 picture. |
| &#9745; | **Wide enemy activation** | Enemies load and stay active across the whole wide view. Choose **Original spawning and culling** to keep the NES behavior. |
| &#9745; | **Save states and rewind** | A save-state browser with preview pictures, and rewind to undo a mistake. |
| &#9745; | **Keyboard and controller support** | Remap every button for keyboard or controller in the launcher. |
| &#9745; | **Display options** | Fullscreen, VSync, and Nearest, Linear or Sharp scaling. |
| &#9745; | **Fast-forward** | Hold to speed up play. |
| &#9745; | **Replay capture** | Keeps a rolling recording of recent play on your computer, so a bug can be reproduced exactly. On by default. |

## Getting started

Build the game from source with your original cartridge image.

1. Install [Git](https://git-scm.com/), [Python 3.11 or newer](https://www.python.org/downloads/)
   and [CMake](https://cmake.org/download/). On Windows, also install
   [MSYS2](https://www.msys2.org/) with its MinGW-w64 GCC and Ninja packages
   (`pacman -S mingw-w64-x86_64-gcc mingw-w64-x86_64-ninja`). Visual Studio 2022
   also works.
2. Clone the repository with its submodules:

   ```sh
   git clone --recurse-submodules https://github.com/mstan/SuperMarioBros3Recomp.git
   cd SuperMarioBros3Recomp
   ```

3. Build with your ROM. On Windows, from PowerShell:

   ```powershell
   powershell -ExecutionPolicy Bypass -File nesrecomp\tools\build_cycle_windows.ps1 `
     -ProjectRoot . -Rom "..\Super Mario Bros. 3 (USA).nes" -BuildDir build -BuildProfile release
   ```

   The game is `build\SuperMarioBros3Recomp.exe` (`build\Release\` with Visual Studio).
4. Open the game. The launcher asks for your ROM and checks it. Set up your
   keyboard or controller in **Controls**, choose features in **Mods**, then
   select **Play**.

Linux and macOS use the same CMake project with SDL2 development files
installed. These platforms have had less testing than Windows:

```sh
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DNESRECOMP_BUILD_PROFILE=release \
  -DNESRECOMP_ROM="/path/to/Super Mario Bros. 3 (USA).nes"
cmake --build build
```

### Which ROM?

Use the original USA cartridge, first revision (PRG0). Later revisions and
other regions are not supported. The launcher checks the game data without
the 16-byte iNES header, and accepts both iNES and NES 2.0 headers.

| No-Intro name | PRG+CHR CRC32 (without header) |
|---|---|
| Super Mario Bros. 3 (USA) | `A0B0B742` |

## Controls

Change any of these in the launcher's **Controls** page.

| Action | Keyboard | Controller |
|---|---|---|
| D-pad | Arrow keys | D-pad |
| A / B | Z / X | A / X |
| Start / Select | Enter / Backslash | Start / Back |
| Menu | Esc | Right bumper |
| Fast-forward | Tab | Right trigger |
| Save-state browser | F7 | Back + left stick click |
| Rewind | F8 | Back + right stick click |
| Fullscreen | F11 | |
| Screenshot | F12 | |

## Reporting problems

[Open an issue](https://github.com/mstan/SuperMarioBros3Recomp/issues) with
the commit you built, your enabled mods, and steps to reproduce the problem.
For gameplay bugs, **Replay capture** helps most: quit the game, then zip the
newest `*-replay-*` files from the `diagnostics` folder beside the program,
together with the session `.log`. Leave your ROM out of the attachment.

<details>
<summary>Building from source and technical details</summary>

## Build details

The build reads your ROM and translates the game's 6502 code into C inside
the build folder. Nothing from the ROM is stored in this repository. The
pinned [nesrecomp](https://github.com/mstan/nesrecomp) engine provides the
recompiler, runtime and build scripts, and
[recomp-ui](https://github.com/RetroPortingToolKit/recomp-ui) provides the
launcher.

- `-BuildProfile release` is the optimized player build. Leave it out for the
  faster-compiling `quick` profile used during development.
- `tools\build.ps1 -Rom <ROM>` is a shortcut for a quick build into
  `build_release\`.
- `tools\make_release.ps1 -Rom <ROM>` builds and packages a Windows ZIP
  without the ROM. `-SkipBuild -BuildDir <dir>` packages an existing build.
- `NESRECOMP_ROOT` and `NESRECOMP_RECOMP_UI` can point CMake at other engine
  and launcher checkouts.

Widescreen behavior, limits and its test scripts are described in
[WIDESCREEN.md](WIDESCREEN.md).

## Repository layout

| Path | Purpose |
|------|---------|
| `game.toml` | Recompiler settings for this game |
| `game_widescreen.c`, `widescreen_*.h` | Widescreen rendering and enemy activation |
| `mods/` | This game's Widescreen options |
| `tests/widescreen/` | Widescreen regression scripts |
| `tools/` | Build and packaging shortcuts |
| `nesrecomp/` | Pinned engine submodule |
| `recomp-ui/` | Pinned launcher submodule |

</details>

## License

For this project's code covered by the [PolyForm Noncommercial License](LICENSE),
[PERMISSIONS.md](PERMISSIONS.md) grants standing permission for voluntary
donations, sponsorships, and advertising revenue, including support for broader
development initiatives. Payment must not buy access to the software, games
built with it, or their updates, features, or game content, including early access.

Third-party components and code explicitly licensed under other terms retain those terms.

The *Super Mario Bros. 3* ROM and any data extracted from it are **not** in
this repository and are not licensed for redistribution.

---

<p align="center">
  <sub><b>R.A.I.D. — Retro AI Development</b> · a Discord for AI-assisted retro reverse-engineering, decomp &amp; recomp</sub>
</p>

<p align="center">
  <a href="https://discord.gg/Ad9BwSzctP"><img src=".github/raid-discord.png" alt="Join the Retro AI Development (R.A.I.D.) Discord" width="200"></a>
</p>
