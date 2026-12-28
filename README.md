# Tactical Transmissions on the GX4000

*Tactical Transmissions*, a 39 minute Amiga music demo by **Pattern Syndicate**, playing on an Amstrad GX4000 / Plus
through the AY chip and the ASIC sound DMA: 15.6 kHz, stereo, with a tracker screen.

The music is one giant four channel module. Amiga channels 1 and 2 are streamed straight to AY channels A and C;
channels 3 and 4 are mixed live by the Z80 into B.

| Folder | |
|---|---|
| `player/` | the Z80 player, tracker screen, converted music and the ready cartridge (`tactical_tracker.xpr`). Start with its README |
| `converter/encode/` | getting the module out of the disk image and turning its samples into AY levels |
| `converter/build/` | turning the patterns into the player's data and packing the banks |
| `bench/` | a small Plus/GX4000 test bench (sound DMA, banking, screen), the checks, and the video capture |

Build the cartridge: `cd player && rasm tracker.asm -o tactical_tracker`

`player/` builds as it is. The converter and bench scripts are working tools: they have fixed paths from the machine
they were written on, and the bench needs the timed Z80 core that comes with rasm. The original disk image is not included.

Tested on the bench only, not on real hardware.

Music and original demo: Pattern Syndicate. The converted music in `player/data` is their work.
