# SuperMarioBros3Recomp

The experimental adaptive widescreen release and playtest instructions are in
[WIDESCREEN.md](WIDESCREEN.md). See [RELEASE_NOTES.md](RELEASE_NOTES.md) for
validated behavior and remaining limitations.

## Windows experimental release

Download and extract the Windows x64 prerelease, then open
`SuperMarioBros3Recomp.exe` and select your original Super Mario Bros. 3 USA PRG0
ROM. The ROM is not included. Fresh profiles start with **Adaptive Widescreen
(Experimental)** enabled and **Fit** selected; saved player choices are preserved.
Fit adapts to the window, and fixed 16:9, 21:9 and 32:9 options are available in Mods.

## Cycle backend

Windows x64 builds default to the shared HLE PPU event service. A bounded
4,200-frame route through the World 1 map into 1-1 gained 8.5% FPS and reduced
process CPU time by 7.95%, with SDL rendering and audio work retained. Focused
contract checks passed and the owner accepted normal-paced adaptive play.
Use `-DNESRECOMP_PPU_IMPL=LLE` for the fixed reference implementation. Other
platforms retain LLE until measured there; native save states are build-specific.

The October 2026 USA PRG0 coverage pass additionally checked all eight original
world-map entries and 81 authored map-node stage entries in 32:9 using this HLE
default. Original ROM pointers identify each level and object set. Native and
interpreter runs matched machine hashes, final pictures and complete states.
Fixtures assist map selection and player form; these checks cover level entry
and short movement routes, rather than boss victories or full-game completion.

Default cycle controls: arrows move, Z is A, X is B, Enter is Start and
Backslash is Select. Escape opens the menu, Tab fast-forwards, and F8/F9
save/load the cycle state. Use Controls to remap inputs in `config.ini`.
Older `keybinds.ini` and F5/F6/F7 instructions apply to the legacy host.

The normal build now uses the cycle CPU backend. Code is generated from the
original ROM during configure and stays in the build directory. Run `setup.bat`
or `setup.sh` to initialize the pinned engine/UI submodules, then configure:

```sh
cmake -S . -B build-cycle -DNESRECOMP_ROM="/path/to/Game.nes"
cmake --build build-cycle --config Release --parallel 4
```

Run the executable with that same ROM path. The launcher verifies the image;
the runtime also verifies cartridge metadata and PRG identity. `NESRECOMP_ROOT`
and `NESRECOMP_RECOMP_UI` can name other checkouts, and cross builds accept
`NESRECOMP_HOST_COMPILER` pointing to a runnable host compiler.

Keep the old generated sources and select them explicitly with
`-DNESRECOMP_BACKEND=legacy` in a separate build directory. Legacy save states
cannot be loaded by the cycle backend; its cartridge shortcut slot uses
`saves/<ROM stem>.cycstate`. Preserve existing saves and settings during rollout.
Cycle-native comparisons use `nesrecomp/tools/cyc/cyc_verify.py`; `--interp-only`
runs the cycle interpreter for diagnosis. Earlier `--verify` / `--emulated`
Nestopia entry points remain in the legacy build.

The owner accepted the Windows playtest on 2026-10-04 for an experimental
release. Desktop checks cover a short gameplay route, runtime menu/input/save
behavior, and the widescreen regressions documented in WIDESCREEN.md. Other
platforms and full-game completion have not been validated.

Cycle Windows builds use `tools/build.ps1 -Rom <original-ROM>`. Create a ROM-free
ZIP with `tools/make_release.ps1 -Rom <original-ROM>`; `-SkipBuild -BuildDir
build-cycle` packages an existing production cycle build. Legacy C remains
available through explicit CMake selection.

## License

For this project's code covered by the [PolyForm Noncommercial License](LICENSE),
[PERMISSIONS.md](PERMISSIONS.md) grants standing permission for voluntary
donations, sponsorships, and advertising revenue, including support for broader
development initiatives. Payment must not buy access to the software, games
built with it, or their updates, features, or game content, including early access.

Matthew Stanley has authority from the relevant copyright holders to grant
these permissions for the project's PolyForm-covered code. Third-party
components and code explicitly licensed under other terms retain those terms.
