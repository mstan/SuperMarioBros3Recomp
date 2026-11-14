# Experimental adaptive widescreen

This branch adds an experimental cycle-backend mod for Super Mario Bros. 3 USA
PRG0 (cartridge payload CRC32 `a0b0b742`). Fresh profiles enable it with adaptive
Fit; saved player choices are preserved. It uses the established NES host compositor, geometry and mod
lifecycle APIs without engine changes.

The owner accepted the current Windows playtest on 2026-10-04 for experimental
release `v0.1.0-experimental.1`. Acceptance
covers the tested behavior below; the remaining validation and native object
capacity limits still apply.

## Playtest

The local `Play Widescreen.lnk` shortcut starts the prepared build with adaptive
Fit and viewport enemy activation. Resize or maximize the window to change the
visible width. The world map stays at native width inside the wider canvas.

Alternatively, run this from the experiment checkout:

```powershell
.\play-widescreen.ps1
.\play-widescreen.ps1 -Aspect '16:9' -Enemies classic
```

Supply `-Rom 'path\to\Super Mario Bros. 3.nes'` if the original ROM is elsewhere.
The shortcut explicitly opts in for this session, uses a separate playtest
config and disables automatic cartridge saves. Manually saved states work.

To use the regular launcher, open
`build-wide/Release/SuperMarioBros3Recomp.exe` and enable **Adaptive Widescreen
(Experimental)** in Mods. Choose Fit, 16:9, 21:9 or 32:9 and **viewport** or
**classic** enemy activation. Viewport loads ordinary enemies in the margins
and extends horizontal culling. Classic preserves original activation and
culling; enemies can therefore appear inside the wider terrain view at their
original activation point.

The CLI equivalents are `--widescreen fit|16:9|21:9|32:9|off` and
`--widescreen-enemies viewport|classic`.

Supported horizontal levels anchor the wider playfield at the authored level
boundaries. The original game camera stays unchanged; the displayed picture
and projected enemy range follow the anchored view. The status bar remains
centered over a black background spanning the full width, independently of
the playfield position. All sixteen map pages are available to the decoder.

## Build and verification

Initialize the pinned engine/UI submodules as described in README.md, then:

```powershell
cmake -S . -B build-wide -DNESRECOMP_ROM='path\to\Super Mario Bros. 3.nes'
cmake --build build-wide --config Release --parallel 4
python tests/widescreen/validate.py --rom 'path\to\Super Mario Bros. 3.nes'
python tests/widescreen/validate_window.py --rom 'path\to\Super Mario Bros. 3.nes'
python tests/widescreen/validate_rendering.py --rom 'path\to\Super Mario Bros. 3.nes'
python tests/widescreen/validate_actors.py --rom 'path\to\Super Mario Bros. 3.nes'
python tests/widescreen/validate_paragoomba.py --rom 'path\to\Super Mario Bros. 3.nes'
```

Use `NESRECOMP_ROOT`, `NESRECOMP_RECOMP_UI` and `NESRECOMP_HOST_COMPILER` for
existing checkouts/compiler. ROMs, generated code, saves and screenshots remain
local. The tests hide native processes and SDL windows on Windows and write
their evidence beneath `wide-evidence/`.
The rendering and actor regressions require Pillow (`python -m pip install Pillow`).

Validated on Windows, 2026-10-04:

- 1,800-frame route: disabled matches the accepted cycle build; compiled and
  interpreted execution match; classic 32:9 matches stock hashes.
- Mods default off; catalog activation selects the expected width; disabling
  restores stock hashes.
- Actual 1-1 entry: four native terrain opacity comparisons, each 35,840 samples
  with zero mismatches. Wider authored activation occurs with no hook failures
  or signed sprite packet overflow.
- Traversal of roughly four screens of 1-1 with a test invincibility fixture:
  nine wider activations, no hook failure/overflow. Five of six checkpoints
  matched terrain opacity exactly; one had 60 mismatches out of 35,840 samples.
  Tile/PPU update timing is a suspected cause. This small transient discrepancy
  remains a known limitation and needs visual validation during block changes.
- 22 hidden window checks cover aspect geometry, Fit resizing down to 256,
  left/right/outside culling, CPU RAM/SRAM and composited-picture save parity,
  and activation lifetime after killing, saving/loading, and shrinking/widening.
- Synthetic ordinary-enemy plus autoscroll records sharing a column: the enemy
  activates once and the autoscroll controller remains inactive. Special events
  keep their original activation timing.
- Owner-reported vertical gaps and color seams at the original screen edges
  reproduced on the scrolling first-pipe scene. The console's masked left
  columns and scrolling attribute guard columns are now repainted from the
  live level map; native sprites are restored over those pixels using stage
  CHR banks. Twelve checks at 16:9 and 32:9 compare full RGB background colors
  in the first/last 16 native columns across six scrolling checkpoints, excluding
  actual sprite rectangles. No border mismatch remains in those checks.
- Piranha stem rendering now uses the final native OAM attributes at DMA,
  after the object's draw routine mirrors and recolors the two halves.
  Pending ordinary records are retried throughout the visible viewport,
  including positions already passed by the native column-only spawn scan.
  The native scan also honors the wide activation lifetime: it cannot spawn a
  removed wide enemy again when its authored column reaches the 4:3 edge.
- Twenty actor checks at Fit (574 logical pixels), 16:9, 21:9 and 32:9 cover
  mirrored Piranha stems, both authored Goombas' first complete visible body
  tile outside native bounds, pending-record recovery, picture-identical
  save/load, and no repeat activation at the two native spawn columns.
  Before the fix, removing this already activated pair and advancing across
  those columns respawned each Goomba. Afterward neither respawns, and the
  temporary native flags are restored at the native return hooks.
- Paragoombas use a complete native drawer that bypasses the ordinary Goomba
  drawer. It is now captured separately, including both wings. Twenty checks
  at Fit, 16:9, 21:9 and 32:9 cover first complete visibility outside native
  bounds when a normal object slot is available, full body/wings at both
  margins, outside-view removal and exact
  picture save/load. The owner's W1-1 repro checkpoint previously had an alive
  Paragoomba in the right margin with no sprite packets; it now draws there.
  Fit/16:9/21:9 traversal retains the normal population; the 32:9 case removes
  earlier enemies to free capacity. Without that fixture, the original
  five-slot limit can delay this record into native bounds at 32:9.

Opacity comparisons validate map alignment and pattern occupancy, not every
palette color or gameplay interaction. Boundary fixtures move native enemies
to test culling; this is not full-game validation.

## Implementation and remaining validation

The central native image is retained except for its first/last 16 gameplay
columns, whose clipping and attribute guards would interrupt a wide view.
Those columns and the margins decode the live SRAM level map with its tileset
layout and reconstruct stage CHR banks separately from the status-bar IRQ.
The HUD remains native at the bottom. Signed actor
packets are captured from generic sprite emitters, the special Goomba/Koopa
drawer and the complete Paragoomba drawer, latched at DMA, and persisted in
cycle saves.
Generic packets retain signed positions and unclipped Y while their attributes
are updated from final OAM, preserving object-specific changes made after the
generic emitter returns.

Projected native loader calls restore CPU, mapper and timing state, exporting
only ordinary enemy initialization fields and spawn flags. Controller/event
records are masked during these calls. A saved activation ledger prevents
repeat spawning while a defeated enemy's authored record remains in view and
allows re-entry after leaving the view, including adaptive resizing.
Spent ordinary records are masked only for each native spawn scan, with their
guest flags restored at all three ROM-verified return points. Controller/event
records keep their original flags and timing.

The native five normal-object slots remain. Dense 32:9 views can exhaust this
pool and delay later enemies. Once a slot frees, a pending visible record is
retried even if it has already entered the native screen. Viewport activation
can change difficulty.
Not every unique hazard, particle or boss projectile uses a captured drawing
routine, so some can remain clipped at the original edge. World map, pure
vertical rooms and bonus/Toad-house tilesets retain native presentation.

Final owner validation should include Fit and 16:9 through multiple rooms,
enemy kills at both margins, backtracking, shrink/widen, block changes, pipes,
death/restart, and save/load during movement. Autoscrollers, vertical rooms,
fortresses, bosses, platforms and unusual hazards still need coverage. Record
the level, aspect and save state for any pop-in, invisible actor or map seam.

Labels and layout interpretation follow Southbird's SMB3 disassembly, whose
project is documented at [SMB3Mix](http://www.sonicepoch.com/sm3mix/). Hook byte
signatures in `game.toml` were checked against the actual USA PRG0 image.

Experimental release acceptance is recorded under central Beads issue
`beads-2dw.3.1`. Further full-game coverage remains outstanding as listed above.
