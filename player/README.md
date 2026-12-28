# Tactical Transmissions: DMA-AY player and tracker screen (Amstrad Plus / GX4000)

The complete 39:13 mix, one value per scanline (15.6 kHz) on each AY channel, stereo. Loops at the end.
A = Amiga channel 1, C = channel 2, B = channels 3 + 4 mixed. In 36 of the 484 positions, where channel 3 or 4
has long pitch slides, that channel swaps places with 1 or 2, because slides are expensive inside the mix.

Levels: A and C play at 85%, each voice in B at 100%. Where two loud notes on B would add up past full scale (about
18% of the time) that pair is stored 1.9 or 3.8 dB lower, so B does not clip.

| File | |
|---|---|
| `tactical_tracker.xpr` | the tracker screen, ready to run |
| `tracker.asm`, `header.bin` | its source and header picture |
| `tx_player.asm`, `tx_banks.asm` | the player, usable on its own |
| `data/tx_*.bin` | the music, 89 banks of 16 KB |
| `data/tv_*.bin` | font and pattern text for the tracker, 4 banks |

Build: `rasm tracker.asm -o tactical_tracker`

## The tracker screen

Cursor left / right, or the joystick: previous / next pattern (hold to repeat). A jump is heard after about 0.12 s.
Shown: 12 pattern rows with the playing row marked, 3 VU meters (AY channels A, B, C), song position, CPU meter.

The CPU meter counts everything: sound, screen and interrupts, averaged over 8 frames. It works by timing the idle
loop, so if you add work to the main loop it shows up by itself.

How it stays cheap: the pattern area is a 32 row ring scrolled with the Plus split screen, only one new row is drawn
per step (in idle time, ahead of need), cells that already show the right text are skipped, and the marker is made of
hardware sprites.

RAM: #0000-#3FFF pattern ring, #4000-#7FFF header (free from character row 12 on, except #4400-#44FF),
#8000-#93E5 program, #A000-#BD3F player tables, #BE00-#BFFF interrupt table and vector, #C000-#FAAF DMA lists.

## Cartridge space

| | |
|---|---|
| Player and music only | 89 banks, 7 left including the three bank 0s |
| With the tracker screen | 93 banks: only bank 0 of each block is left (blocks 2 and 3 are empty, block 1 holds this program) |

The last 4 bytes of bank 0 in every block (#3FFC-#3FFF) must stay unused: reading them switches blocks.

## Using the player on its own

    TX_WORK  equ #A000                   ; 7,488 bytes, page aligned
    TX_RINGS equ #C000                   ; 15,024 bytes, only written: can hide under the upper ROM
            include 'tx_player.asm'      ; in RAM, about 3.5 KB
            ...
            include 'tx_banks.asm'       ; at the end of your source

    ; set-up
            call tx_unlock               ; if you have not unlocked the ASIC yet
            ld a,#85                     ; RMR: lower ROM off, upper on, + YOUR screen mode in bits 0-1
            ld (tx_rmr_in),a
            ld (tx_rmr_out),a
            call tx_init
            ; wait for a VBL, then
            call tx_start

    ; 50 Hz interrupt, always at the same line (saves AF,BC,HL)
            call tx_vbl

    ; main loop
    main    ld a,(tx_due)                ; frames of sound waiting: this is your frame sync
            or a
            jr z,main
            call tx_update
            ld a,(tx_due)                ; behind? skip the drawing this time
            cp 2
            jr nc,main
            ; ... your screen ...
            jr main

Player code and `TX_WORK` must be in #0000-#3FFF or #8000-#BFFF. `tx_update` uses every register including the
alternate set; interrupts must not use EXX or EX AF,AF' without saving. It leaves the upper ROM on
`tx_exit_bank` / `tx_exit_block`.

| Variable / call | |
|---|---|
| `tx_vu` | 3 bytes, A, C, B: 15 on a note, then decays |
| `tx_songpos` | word, 1-484 |
| `tx_tick` | word, ticks started in this position |
| `tx_goto` | HL = position 0-483: jump there. `tx_jumped` counts up when it is heard |
| `TX_EXTRA` | define it to put your own banks after the music, then `ld a,TX_BANKS+n : call tx_sel` |

These variables follow what is heard, not what is being rendered.

## CPU time of the sound, in NOPs (one frame = 19,968)

Typical frame 13,300. 95% of frames under 17,600. Worst single frame 30,900 (absorbed by the 8 frame buffer).

## Tested

On a purpose-made bench only (Z80 with CPC NOP timing, cartridge banking, ASIC DMA, split and sprites): the whole mix
with the tracker running, plus a long random session on the skip keys. Not yet run on ACE-DL or a real GX4000.
If the pattern area sits one line too high or low, change the 95 written to #6801 in `tracker.asm`.
