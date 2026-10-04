# v0.1.0-experimental.1 — 2026-10-04

Experimental Windows x64 release of the cycle backend and opt-in adaptive
widescreen for Super Mario Bros. 3 USA PRG0. Supply your own original ROM;
the release does not include a ROM or save data.

## Try widescreen

Extract the archive, launch `SuperMarioBros3Recomp.exe`, select the original
USA PRG0 ROM, and enable **Adaptive Widescreen (Experimental)** in Mods.
Widescreen is disabled by default. Choose Fit, 16:9, 21:9 or 32:9, with viewport
enemy activation or the original spawning/culling behavior.

## Included behavior

- Horizontal stages extend terrain and ordinary enemy activation/culling into
  the viewport. The native HUD stays at the bottom.
- Native left-column clipping and right-edge color seams are repaired.
- Piranha stems preserve their final native palette and mirrored halves.
- Goombas and complete Paragoombas, including both wings, render in the margins.
- Pending visible enemies retry when an object slot becomes available. The
  native spawn scan honors the wide activation lifetime, preventing removed
  wide enemies from appearing again at the original 4:3 edge.
- Presentation and activation history persist in cycle save states. Earlier
  widescreen experiment states remain compatible.

## Validation

The owner accepted a Windows playtest on 2026-10-04. Automated verification
includes six 1,800-frame parity/catalog routes and 74 hidden SDL/TCP checks:
22 window/resize/culling/save checks, 12 full-color border checks, 20 plant and
Goomba checks, and 20 Paragoomba body/wing checks. Stock behavior is preserved
when disabled and when using classic enemy activation. Reported border,
Piranha, native-edge Goomba respawn and missing Paragoomba rendering conditions
were recorded before and after their fixes.

## Remaining limitations

- The original five normal-enemy slots remain. Dense views can delay spawning;
  at 32:9, a Paragoomba can enter native bounds before a slot frees. The 32:9
  early-drawing test frees earlier enemies to isolate rendering with capacity
  available. Fit, 16:9 and 21:9 checks retain the normal population.
- Maps, pure vertical rooms and bonus/Toad-house tilesets retain native
  presentation. Some unusual hazards, particles and boss projectiles still
  use drawing routines that have not been extended.
- Full-game completion, other platforms, autoscrollers, fortresses/bosses,
  unusual hazards and block changes need more coverage. An earlier terrain
  traversal had one small transient occupancy discrepancy, documented in
  WIDESCREEN.md.
- The cycle backend uses `.cycstate` saves; legacy backend states are not
  compatible. Preserve existing saves before changing backends.

Build instructions, test commands and implementation details are in
[WIDESCREEN.md](WIDESCREEN.md). Mega Man's separate experiment is parked and
is not included in this release.
