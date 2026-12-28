; ============================================================================
;  tx_player.asm - DMA-AY player for "Tactical Transmissions" (Pattern Syndicate)
;  Amstrad Plus / GX4000, RASM syntax, 1.5 MB cartridge (.xpr / extended .cpr)
;
;  One value per scanline on each AY channel (15.6 kHz):
;     A = one Amiga voice   B = two voices mixed   C = one Amiga voice
;
;  The including source defines, BEFORE the include:
;     TX_WORK   page aligned RAM, TX_WORK_SIZE bytes (tables, buffers)
;     TX_RINGS  RAM the DMA reads, TX_RINGS_SIZE bytes, 16 byte aligned.
;               The CPU only ever writes there, so it can sit under the upper
;               ROM at #C000.
;  and assembles the player itself into RAM. Neither the code nor TX_WORK may be
;  in #4000-#7FFF (ASIC page) or above #C000 (sample banks).
;
;  Calls (all registers including the alternate set are used, IX/IY too):
;     tx_init     once: tables, DMA lists, first 7 frames. Interrupts may be on.
;     tx_start    at the start of a frame (VBL): starts the DMA
;     tx_vbl      once per 50 Hz frame, always at the same raster line. Uses AF,BC,HL
;                 (about once every 10 minutes it also opens the ASIC page briefly)
;     tx_update   renders one frame of sound if one is due. Call it once per
;                 frame from the main loop, twice if tx_due says it is behind. It may
;                 be interrupted freely and may run up to 6 frames late.
;     tx_goto     HL = song position 0..TX_POSITIONS-1: jump there. You hear it after the
;                 buffered frames (about 0.14 s); tx_jumped counts up at that moment
;     tx_stop     silence
; ============================================================================

        include 'data/tx_data.inc'

TX_DSLOTS       equ 6                   ; cached volume tables, 512 bytes each
TX_MSLOTS       equ 6                   ; cached mix tables, 512 bytes each
TX_FRAME        equ 312*2               ; bytes per frame and channel
TX_FRAMES       equ 8                   ; frames in the DMA lists: 4 or 8
TX_RINGLEN      equ TX_FRAME*TX_FRAMES
TX_RING_A       equ TX_RINGS+16
TX_RING_B       equ TX_RING_A+TX_RINGLEN+16
TX_RING_C       equ TX_RING_B+TX_RINGLEN+16
TX_RINGS_SIZE   equ TX_RINGLEN*3+48

TX_DTAB         equ TX_WORK
TX_MTAB         equ TX_DTAB+TX_DSLOTS*512
TX_DUP          equ TX_MTAB+TX_MSLOTS*512       ; nibble -> both nibbles, for slides on B
TX_FBUF         equ TX_DUP+512                  ; unpacked nibbles, for slides
TX_BMAP         equ TX_FBUF+256                 ; logical bank -> physical bank
TX_BUFN         equ TX_BMAP+256                 ; mixer source copies
TX_BUFS         equ TX_BUFN+160
TX_WORK_SIZE    equ TX_BUFS+160-TX_WORK

; voice structure
VB equ 0        ; logical bank
VP equ 1        ; pointer
VF equ 3        ; fraction (bit 7 = second nibble)
VS equ 4        ; step, 128 = one nibble per line
VT equ 5        ; volume table page
VL equ 6        ; last level sent
VI equ 7        ; volume table id

; ---------------------------------------------------------------- user settings
tx_rmr_in       db #84                  ; RMR while playing: upper ROM on, lower ROM off. Bits 0-1 = screen mode!
tx_rmr_out      db #84                  ; RMR on exit (also bits 0-1 = screen mode)
tx_exit_bank    db #80                  ; upper ROM on exit (#80 + physical bank)
tx_exit_block   db #FF                  ; 512K block on exit: #FF, #FE or #FD
tx_rmr2_out     db #A0                  ; RMR2 after an ASIC access
; ------------------------------------------------------------------ information
tx_songpos      dw 0                    ; song position, 1..TX_POSITIONS
tx_tick         dw 0                    ; ticks started in this position, from 1
tx_jumped       db 0                    ; +1 when a tx_goto is heard
tx_vu           db 0,0,0                ; A,C,B: 15 on a new note, then decays
tx_due          db 0                    ; frames waiting to be rendered
tx_playing      db 0

; ================================================================= API
tx_init
        xor a
        ld (tx_playing),a
        call tx_bankmap
        call tx_mkdup
        call tx_lists
        call tx_reset
        ld a,TX_FRAMES-1
        ld (tx_due),a
.fill   call tx_update
        ld a,(tx_due)
        or a
        jr nz,.fill
        jp tx_psg

tx_start
        xor a
        ld (tx_playpos),a
        ld (tx_due),a
        ld hl,0
        ld (tx_loops),hl
        call tx_dma_go
        ld a,1
        ld (tx_playing),a
        ret

tx_stop
        xor a
        ld (tx_playing),a
        ld bc,#7FB8
        out (c),c
        ld (#6C0F),a
        ld a,(tx_rmr2_out)
        ld c,a
        out (c),c
        jp tx_psg

tx_vbl
        ld a,(tx_playing)
        or a
        ret z
        ld hl,tx_due
        inc (hl)
        ld a,(tx_playpos)
        inc a
        and TX_FRAMES-1
        ld (tx_playpos),a
        call tx_queue
        ld a,(tx_playpos)
        or a
        ret nz
        ld hl,(tx_loops)                ; the DMA loop counter is only 12 bits:
        inc hl                          ; rewind the lists long before it ends
        ld (tx_loops),hl
        ld a,h
        cp #0F
        ret nz
        ld hl,0
        ld (tx_loops),hl
tx_dma_go
        ld bc,#7FB8                     ; ASIC page in
        out (c),c
        xor a
        ld (#6C0F),a                    ; stop, set pointers, start
        ld (#6C02),a
        ld (#6C06),a
        ld (#6C0A),a
        ld hl,TX_RING_A-2
        ld (#6C00),hl
        ld hl,TX_RING_B-2
        ld (#6C04),hl
        ld hl,TX_RING_C-2
        ld (#6C08),hl
        ld a,7
        ld (#6C0F),a
        ld a,(tx_rmr2_out)
        ld c,a
        out (c),c
        ret

tx_queue                                ; the frame that starts playing now
        ld c,a
        call tx_qaddr
        ld b,(hl)
        inc hl
        ld a,(hl)
        inc hl
        ld (tx_songpos),a
        ld a,(hl)
        inc hl
        ld (tx_songpos+1),a
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld (tx_tick),hl
        bit 7,b
        jr z,.nj
        ld hl,tx_jumped
        inc (hl)
.nj     ld hl,tx_vu
        call .one
        call .one
.one    ld a,15
        srl b
        jr c,.set
        ld a,(hl)
        or a
        jr z,.set
        dec a
.set    ld (hl),a
        inc hl
        ret
tx_qaddr                                ; C = frame, HL = its queue entry
        ld a,c
        add a,a
        add a,a
        add a,c
        add a,lo(tx_vuq)
        ld l,a
        ld a,0
        adc a,hi(tx_vuq)
        ld h,a
        ret

tx_goto ld a,h                          ; done by the next tx_update
        ld (tx_target+1),a
        ld a,l
        ld (tx_target),a
        ld a,1
        ld (tx_gorq),a
        ret
tx_dogo xor a                           ; every position restates all it needs
        ld (tx_gorq),a
        ld (tx_ev),a
        ld (tx_trem),a
        ld (tx_skip),a
        ld a,128
        ld (tx_notes),a
        ld hl,(tx_target)
        ld (tx_evpos),hl
        add hl,hl
        ld de,TX_ROOT_ADDR
        add hl,de
        ld (tx_evp),hl
        ld a,TX_ROOT_BANK
        ld (tx_evb),a
        ld hl,tx_evstack
        ld (tx_evsp),hl
        ret

; ---------------------------------------------------------- one frame of sound
tx_update
        ld a,(tx_due)
        or a
        ret z
        ld a,(tx_rmr_in)
        ld b,#7F
        ld c,a
        out (c),c
        xor a
        ld (tx_notes),a
        ld a,(tx_gorq)
        or a
        call nz,tx_dogo
        ld a,39                         ; 39 chunks of 8 lines
        ld (tx_left),a
.seg    ld a,(tx_ev)
        or a
        call z,tx_event
        ld a,(tx_ev)
        ld b,a
        ld a,(tx_left)
        cp b
        jr c,.m
        ld a,b
.m      ld (tx_n),a
        ; channel A
        ld de,(tx_wr)
        ld hl,TX_RING_A
        add hl,de
        ex de,hl
        ld ix,tx_v0
tx_goa  call tx_off
        ; channel C
        ld de,(tx_wr)
        ld hl,TX_RING_C
        add hl,de
        ex de,hl
        ld ix,tx_v1
tx_goc  call tx_off
        ; channel B
        ld de,(tx_wr)
        ld hl,TX_RING_B
        add hl,de
        ex de,hl
        ld ix,tx_v2
tx_gob  call tx_off
        ld a,(tx_n)
        ld c,a
        ld a,(tx_ev)
        sub c
        ld (tx_ev),a
        ld l,c
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,(tx_wr)
        add hl,de
        ld (tx_wr),hl
        ld a,(tx_left)
        sub c
        ld (tx_left),a
        jp nz,tx_update.seg
        ld de,TX_RINGLEN                ; end of ring: put the LOOP back
        or a
        sbc hl,de
        jr nz,tx_qput
        ld (tx_wr),hl
        ld a,1
        ld (TX_RING_A+TX_RINGLEN-2),a
        ld (TX_RING_B+TX_RINGLEN-2),a
        ld (TX_RING_C+TX_RINGLEN-2),a
tx_qput ld a,(tx_widx)                  ; notes and position of this frame, for tx_vbl
        ld c,a
        inc a
        and TX_FRAMES-1
        ld (tx_widx),a
        call tx_qaddr
        ld a,(tx_notes)
        ld (hl),a
        inc hl
        ld de,(tx_evpos)
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        ld de,(tx_evtick)
        ld (hl),e
        inc hl
        ld (hl),d
        ld hl,tx_due
        dec (hl)
        ld a,(tx_exit_block)
        call tx_block
        ld a,(tx_exit_bank)
        ld c,a
        ld b,#DF
        out (c),c
        ld a,(tx_rmr_out)
        ld b,#7F
        ld c,a
        out (c),c
        ret

; ================================================================= banking
tx_sel                                  ; A = logical bank -> visible at #C000. Keeps DE
        ld h,hi(TX_BMAP)
        ld l,a
        ld c,(hl)
        set 7,l
        ld a,(hl)
tx_cur  cp 0
        ld b,#DF
        jr z,.same
        call tx_block
.same   out (c),c
        ret
tx_block                                ; A = #FF/#FE/#FD, keeps C and DE
        ld (tx_cur+1),a
        ld l,a
        ld h,#FF
        ld a,#80
        ld b,#DF
        out (c),a                       ; cartridge bank 0 ...
        ld a,(hl)                       ; ... reading its last bytes switches the block
        ret

; ================================================================= events
tx_event
        ld a,(tx_trem)
        or a
        jr nz,.cont
        ld hl,(tx_evtick)               ; new tick
        inc hl
        ld (tx_evtick),hl
        ld a,(tx_skip)
        or a
        jr z,.parse
        dec a
        ld (tx_skip),a
        call tx_ticklen
        ld (tx_ev),a
        ret
.parse  ld a,1
.cont0  ld (tx_new),a
.next   call tx_cmd
        ld b,a
        and #F0
        jp z,.time
        ld c,a
        ld a,b
        and 7
        push hl
        add a,a                         ; IX = voice
        add a,a
        add a,a
        add a,lo(tx_v0)
        ld ixl,a
        adc a,hi(tx_v0)
        sub ixl
        ld ixh,a
        pop hl
        ld a,c
        cp #10
        jr z,.src
        cp #20
        jr z,.mode
        cp #30
        jr z,.tab
        cp #40
        jr z,.step
        xor a                           ; #50 new song position
        ld (tx_acc),a
        ld hl,(tx_evpos)
        inc hl
        ld (tx_evpos),hl
        ld hl,1
        ld (tx_evtick),hl
        jp .next
.cont   xor a
        jr .cont0
.src    ld a,(hl)
        ld (ix+VB),a
        inc hl
        ld a,(hl)
        ld (ix+VP),a
        inc hl
        ld a,(hl)
        ld (ix+VP+1),a
        ld (ix+VF),0
        bit 3,b
        jr z,.next
        ld a,b                          ; note on: remember which output
        and 3
        inc a
        cp 3                            ; A 1, C 2, B 4
        jr c,.v
        ld a,4
.v      ld hl,tx_notes
        or (hl)
        ld (hl),a
        jr .next
.step   ld a,(hl)
        ld (ix+VS),a
        jr .next
.tab    bit 3,b
        ld a,(hl)
        jr nz,.mix
        call tx_dtable
        jr .next
.mix    call tx_mtable
        jr .next
.mode   ld a,(hl)
        or a
        jp p,.ms
        ld (tx_dualmode),a              ; two voices on B
        ld hl,tx_dual
        jr .md
.ms
        add a,a
        add a,lo(tx_modes)
        ld l,a
        ld a,0
        adc a,hi(tx_modes)
        ld h,a
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
.md     ld a,b
        and 3
        jr z,.ma
        dec a
        jr z,.mc
        ld (tx_gob+1),hl
        jr .nx
.ma     ld (tx_goa+1),hl
        jr .nx
.mc     ld (tx_goc+1),hl
.nx     jp .next
.time   ld c,(hl)                       ; #01 n = run n chunks, #02 n = end of tick
        ld a,(tx_new)
        or a
        push bc
        call nz,tx_ticklen
        pop bc
        jr nz,.tl
        ld a,(tx_trem)
.tl     dec b
        jr z,.run
        ld (tx_ev),a
        xor a
        ld (tx_trem),a
        dec c
        ld a,c
        ld (tx_skip),a
        ret
.run    sub c
        ld (tx_trem),a
        ld a,c
        ld (tx_ev),a
        ret

tx_ticklen                              ; A = length of this tick, NZ
        ld a,(tx_acc)
        add a,TX_TICK_FRAC
        ld (tx_acc),a
        ld a,TX_TICK_INT
        adc a,0
        ret

tx_modes dw tx_off,tx_dirn,tx_dirs,tx_fran,tx_fras

; --- next command: A = first byte, HL = the rest, its bank is selected
tx_cmd
        ld a,(tx_evb)
        call tx_sel
        ld hl,(tx_evp)
.get    ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,d
        or e
        jr z,.pop
        ld a,d
        cp TX_CMDLIM
        jr c,.command
        ld bc,(tx_evsp)                 ; phrase: remember where we were
        ld a,(tx_evb)
        ld (bc),a
        inc bc
        ld a,l
        ld (bc),a
        inc bc
        ld a,h
        ld (bc),a
        inc bc
        ld (tx_evsp),bc
        ld a,d
        rlca
        rlca
        rlca
        and 7
        ld (tx_evb),a
        ex de,hl
        add hl,hl
        ld a,h
        or #C0
        ld h,a
        ex de,hl
        ld a,(tx_evb)
        call tx_sel
        ex de,hl
        jr .get
.pop    ld hl,(tx_evsp)
        ld a,l
        cp lo(tx_evstack)
        jr z,.restart
        dec hl
        ld d,(hl)
        dec hl
        ld e,(hl)
        dec hl
        ld (tx_evsp),hl
        ld a,(hl)
        ld (tx_evb),a
        call tx_sel
        ex de,hl
        jr .get
.restart
        call tx_songstart               ; end of the mix: play it again
        jr tx_cmd
.command
        ld (tx_evp),hl
        ex de,hl
        add hl,hl
        ld a,h
        or #C0
        ld h,a
        ex de,hl
        xor a
        call tx_sel
        ex de,hl
        ld a,(hl)
        inc hl
        ret

tx_songstart
        ld a,TX_ROOT_BANK
        ld (tx_evb),a
        ld hl,TX_ROOT_ADDR
        ld (tx_evp),hl
        ld hl,tx_evstack
        ld (tx_evsp),hl
        ld hl,0
        ld (tx_evpos),hl
        ld hl,tx_off
        ld (tx_goa+1),hl
        ld (tx_goc+1),hl
        ld (tx_gob+1),hl
        ret

tx_reset
        ld hl,tx_state
        ld de,tx_state+1
        ld bc,tx_stateend-tx_state-1
        ld (hl),0
        ldir
        ld a,#FF                        ; no table loaded
        ld hl,tx_dtags
        ld b,TX_DSLOTS+TX_MSLOTS
.t      ld (hl),a
        inc hl
        djnz .t
        jr tx_songstart

; ================================================================= tables
tx_dtable                               ; A = volume map id, IX = voice
        ld e,a
        ld hl,tx_dtags
        ld bc,TX_DSLOTS*256+hi(TX_DTAB)
.f      cp (hl)
        jp z,.hit
        inc hl
        inc c
        inc c
        djnz .f
        ; not cached: next slot nobody is using
.vic    ld a,(tx_drr)
        inc a
        cp TX_DSLOTS
        jr c,.ok
        xor a
.ok     ld (tx_drr),a
        ld b,a
        add a,a
        add a,hi(TX_DTAB)
        ld c,a
        ld a,(tx_v0+VT)
        cp c
        jr z,.vic
        ld a,(tx_v1+VT)
        cp c
        jr z,.vic
        ld a,(tx_v2+VT)
        cp c
        jr z,.vic
        ld a,b
        add a,lo(tx_dtags)
        ld l,a
        ld a,0
        adc a,hi(tx_dtags)
        ld h,a
        ld (hl),e
        ld (ix+VT),c
        ld l,e                          ; HL = 16 byte map
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,TX_MAPS
        add hl,de
        ld d,c
        inc d
        ld e,0
        push hl
        repeat 16                       ; second page: map(low nibble)
        ldi
        rend
        ld h,d
        ld l,0
        ld bc,240
.lp     repeat 16
        ldi
        rend
        jp pe,.lp
        pop de                          ; first page: map(high nibble)
        ld h,(ix+VT)
        ld l,0
.rw     ld a,(de)
        inc e
        repeat 16
        ld (hl),a
        inc l
        rend
        jr nz,.rw
        ret
.hit    ld (ix+VT),c
        ret

tx_mtable                               ; A = mix table id
        ld e,a
        ld hl,tx_mtags
        ld bc,TX_MSLOTS*256+hi(TX_MTAB)
.f      cp (hl)
        jp z,.hit
        inc hl
        inc c
        inc c
        djnz .f
.vic    ld a,(tx_mrr)
        inc a
        cp TX_MSLOTS
        jr c,.ok
        xor a
.ok     ld (tx_mrr),a
        ld b,a
        add a,a
        add a,hi(TX_MTAB)
        ld c,a
        ld a,(tx_mpage)
        cp c
        jr z,.vic
        ld a,c
        ld (tx_mpage),a
        ld a,b
        add a,lo(tx_mtags)
        ld l,a
        ld a,0
        adc a,hi(tx_mtags)
        ld h,a
        ld (hl),e
        ld d,0
        ld hl,TX_LUTDIR
        add hl,de
        add hl,de
        add hl,de
        ld a,(hl)
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        call tx_sel
        ex de,hl
        ld a,(tx_mpage)
        ld d,a
        ld e,0
        ld bc,512
.lp     repeat 16
        ldi
        rend
        jp pe,.lp
        ret
.hit    ld a,c
        ld (tx_mpage),a
        ret

; ================================================================= renderers
; DE = where in the ring (16 byte aligned), IX = voice, (tx_n) chunks of 8 lines

tx_off                                  ; fade to zero, then hold it
        ld a,(tx_n)
        ld b,a
        ld a,(ix+VL)
.c      repeat 7
        ld (de),a
        inc e
        inc e
        rend
        ld (de),a
        inc e
        inc de
        or a
        jr z,.z
        dec a
.z      djnz .c
        ld (ix+VL),a
        ret

macro TXOPEN                            ; select the bank, HL = pointer
        ld a,(ix+VB)
        call tx_sel
        ld l,(ix+VP)
        ld h,(ix+VP+1)
mend
macro TXSAVE
        ld (ix+VL),a
        ld (ix+VP),l
        ld (ix+VP+1),h
mend
macro TXENTRY p                          ; computed entry into a 4x unrolled loop, IYL = passes
        ld a,(tx_n)
        dec a
        ld c,a
        srl a
        srl a
        inc a
        ld iyl,a
        ld a,c
        and 3
        add a,a
        add a,lo({p}_tb)
        ld l,a
        ld a,0
        adc a,hi({p}_tb)
        ld h,a
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld ({p}_jp+1),hl
mend

macro TXPAIR op1,op2,last               ; two lines from one byte, 9.5 NOPs per line
        ld c,(hl)
        inc hl
        ld a,(bc)
        ld (de),a
        inc e
        inc e
        {op1} b
        ld a,(bc)
        ld (de),a
        inc e
        inc {last}
        {op2} b
mend
macro TXCHUNK op1,op2
        TXPAIR {op1},{op2},e
        TXPAIR {op1},{op2},e
        TXPAIR {op1},{op2},e
        TXPAIR {op1},{op2},de
mend
macro TXDIRECT p,op1,op2
        TXENTRY {p}
        TXOPEN
        ld b,(ix+VT)
{p}_jp  jp 0
{p}_l4  TXCHUNK {op1},{op2}
{p}_l3  TXCHUNK {op1},{op2}
{p}_l2  TXCHUNK {op1},{op2}
{p}_l1  TXCHUNK {op1},{op2}
        dec iyl
        jp nz,{p}_l4
        TXSAVE
        ret
{p}_tb  dw {p}_l1,{p}_l2,{p}_l3,{p}_l4
mend

tx_dirn TXDIRECT txn,inc,dec            ; high nibble first
tx_dirs inc (ix+VT)                     ; low nibble first: start on the second page
        call tx_dirs2
        dec (ix+VT)
        ret
tx_dirs2 TXDIRECT txs,dec,inc

; --- pitch slides and vibrato: any step below 2 nibbles per line. The nibbles of the next
;     (up to) 128 lines are unpacked to a page, then an 8.8 position walks through them.
;     About 12 + 8 x step NOPs per line
tx_fran ld a,(ix+VT)                    ; high nibble first
        ld hl,tx_expn
        jr tx_fra
tx_fras ld a,(ix+VT)                    ; low nibble first
        inc a
        ld hl,tx_exps
tx_fra  ld (tx_fpage),a
        ld (tx_fexp+1),hl
        ld hl,tx_frun
        call tx_fblocks
        ld (ix+VL),a
        ret

tx_fblocks                              ; HL = inner loop, DE = destination
        ld (tx_finner+1),hl
        ld (tx_fdst),de
        ld a,(ix+VB)
        call tx_sel
        ld a,(tx_n)
.blk    ld (tx_frem),a
        cp 17
        jr c,.s
        ld a,16
.s      ld (tx_fc),a
        ld b,a
        ld a,(ix+VS)                    ; BC = step, 8.8 nibbles
        ld l,a
        ld h,0
        add hl,hl
        ld (tx_fstep),hl
        add hl,hl
        add hl,hl
        add hl,hl
        ex de,hl                        ; DE = step per chunk
        ld l,(ix+VF)                    ; start: whole part 0 or 1
        ld h,0
        add hl,hl
        ld (tx_fpos),hl
.e      add hl,de
        djnz .e
        ld (tx_fend),hl
        ld a,h                          ; bytes to unpack
        srl a
        inc a
        ld l,(ix+VP)
        ld h,(ix+VP+1)
        ld de,TX_FBUF
        ld c,a
        ld a,(tx_fpage)
        ld b,a
        ld a,c
        add a,3
        srl a
        srl a
        ld iyl,a
tx_fexp call tx_expn
        ld bc,(tx_fstep)
        ld hl,(tx_fpos)
        ld d,hi(TX_FBUF)
        ld a,(tx_fc)
        ld iyl,a
        exx
        ld hl,(tx_fdst)
        exx
tx_finner
        call tx_frun
        exx
        ld (tx_fdst),hl
        exx
        ld hl,(tx_fend)                 ; new pointer and fraction
        srl h
        rr l
        ld (ix+VF),l
        ex af,af'
        ld a,h
        add a,(ix+VP)
        ld (ix+VP),a
        jr nc,.nc
        inc (ix+VP+1)
.nc     ld a,(tx_fc)
        ld b,a
        ld a,(tx_frem)
        sub b
        jp nz,tx_fblocks.blk
        ex af,af'
        ret

macro TXEXP p,op1,op2                   ; 8 NOPs per nibble
{p}     repeat 4
        ld c,(hl)
        inc hl
        ld a,(bc)
        ld (de),a
        inc e
        {op1} b
        ld a,(bc)
        ld (de),a
        inc e
        {op2} b
        rend
        dec iyl
        jp nz,{p}
        ret
mend
        TXEXP tx_expn,inc,dec
        TXEXP tx_exps,dec,inc

macro TXFONE last                       ; 12 NOPs per line
        ld e,h
        ld a,(de)
        exx
        ld (hl),a
        inc l
        inc {last}
        exx
        add hl,bc
mend
tx_frun repeat 7
        TXFONE l
        rend
        TXFONE hl
        dec iyl
        jp nz,tx_frun
        ret

tx_fpack                                ; same walk, two results packed in one byte
        ld e,h
        ld a,(de)
        add hl,bc
        exx
        ld c,a
        exx
        ld e,h
        ld a,(de)
        add hl,bc
        exx
        xor c
        db #E6                          ; AND n : #0F first result high, #F0 first result low
tx_fmask1 db #0F
        xor c
        ld (hl),a
        inc hl
        exx
        ld e,h
        ld a,(de)
        add hl,bc
        exx
        ld c,a
        exx
        ld e,h
        ld a,(de)
        add hl,bc
        exx
        xor c
        db #E6                          ; AND n : #0F first result high, #F0 first result low
tx_fmask2 db #0F
        xor c
        ld (hl),a
        inc hl
        exx
        ld e,h
        ld a,(de)
        add hl,bc
        exx
        ld c,a
        exx
        ld e,h
        ld a,(de)
        add hl,bc
        exx
        xor c
        db #E6                          ; AND n : #0F first result high, #F0 first result low
tx_fmask3 db #0F
        xor c
        ld (hl),a
        inc hl
        exx
        ld e,h
        ld a,(de)
        add hl,bc
        exx
        ld c,a
        exx
        ld e,h
        ld a,(de)
        add hl,bc
        exx
        xor c
        db #E6                          ; AND n : #0F first result high, #F0 first result low
tx_fmask4 db #0F
        xor c
        ld (hl),a
        inc hl
        exx
        dec iyl
        jp nz,tx_fpack
        ret

; --- channel B with two voices. One is stored high nibble first (N, voice 2), the
;     other low nibble first (S, voice 3), so two XOR merges give both table indices
tx_dual ld (tx_bdst),de
        ld a,(tx_dualmode)
        ld c,a
        and 3
        jr z,.nrom                      ; N can be read straight from ROM
        ld de,TX_BUFN
        ld ix,tx_v2
        ld b,0                          ; wanted order: high first
        call tx_convert
        ld hl,TX_BUFN
        ld (tx_nptr),hl
        ld a,(tx_dualmode)
        and #18
        jr nz,.scopy
        ld a,(tx_v3+VB)                 ; N is in RAM, so S can stay in ROM
        call tx_sel
        ld de,(tx_v3+VP)
        ld hl,(tx_nptr)
        call tx_mix
        ld (tx_v3+VP),de
        jr .done
.scopy  call .conv3
        ld hl,(tx_nptr)
        ld de,TX_BUFS
        call tx_mix
        jr .done
.nrom   ld a,c
        and #18
        jr nz,.sconv
        ld a,(tx_v2+VB)                 ; both plain: same bank needs no copy
        ld hl,tx_v3+VB
        cp (hl)
        jr nz,.sconv
        call tx_sel
        ld hl,(tx_v2+VP)
        ld de,(tx_v3+VP)
        call tx_mix
        ld (tx_v2+VP),hl
        ld (tx_v3+VP),de
        jr .done
.sconv  call .conv3
        ld a,(tx_v2+VB)
        call tx_sel
        ld hl,(tx_v2+VP)
        ld de,TX_BUFS
        call tx_mix
        ld (tx_v2+VP),hl
.done   ld (tx_v2+VL),a
        ret
.conv3  ld a,(tx_dualmode)
        rra
        rra
        rra
        ld c,a
        ld de,TX_BUFS
        ld ix,tx_v3
        ld b,1                          ; wanted order: low first
        ; falls into tx_convert

tx_convert                              ; C: bits 0-1 = 0 copy, 1 swap, 2 resample ; bit 2 = stored order
        push bc
        TXOPEN
        pop bc
        ld a,c
        and 3
        jr z,.copy
        dec a
        jr z,.swap
        ; slide: resample to 4 bytes per chunk
        ld a,b
        or a
        ld a,#0F
        jr z,.w
        ld a,#F0
.w      ld (tx_fmask1),a
        ld (tx_fmask2),a
        ld (tx_fmask3),a
        ld (tx_fmask4),a
        ld a,hi(TX_DUP)
        ld hl,tx_expn
        bit 2,c
        jr z,.o
        inc a
        ld hl,tx_exps
.o      ld (tx_fpage),a
        ld (tx_fexp+1),hl
        ld hl,tx_fpack
        jp tx_fblocks
.swap   ld a,(tx_n)
        ld b,a
.sl     repeat 4
        ld a,(hl)
        inc hl
        rrca
        rrca
        rrca
        rrca
        ld (de),a
        inc de
        rend
        djnz .sl
        jr .save
.copy   ld a,(tx_n)
        ld c,a
        ld b,0
        neg
        and 3
        add a,a
        add a,a
        add a,a                         ; skip 0-3 chunks of 4 LDI
        ld (.cj+1),a
        ld a,c
        add a,a
        add a,a
        ld c,a
.cj     jr .c0
.c0     repeat 16
        ldi
        rend
        jp pe,.c0
.save   ld (ix+VP),l
        ld (ix+VP+1),h
        ret

macro TXMIXP last                       ; two lines from two bytes, 18.5 NOPs per line
        ld a,(de)
        inc de
        ld c,a
        xor (hl)
        inc hl
        ld b,a
        and #F0
        xor c
        exx
        ld l,a
        ld a,(hl)
        ld (de),a
        inc e
        inc e
        exx
        ld a,b
        and #0F
        xor c
        exx
        inc h
        ld l,a
        ld a,(hl)
        ld (de),a
        inc e
        inc {last}
        dec h
        exx
mend
tx_mix                                  ; HL = N bytes, DE = S bytes
        exx
        ld de,(tx_bdst)
        ld a,(tx_mpage)
        ld h,a
        exx
        ld a,(tx_n)
        inc a
        srl a
        ld iyl,a
        jr c,.even                      ; n+1 odd: even number of chunks
        jp .odd
.even
.lp     repeat 3
        TXMIXP e
        rend
        TXMIXP de
.odd    repeat 3
        TXMIXP e
        rend
        TXMIXP de
        dec iyl
        jp nz,.lp
        ld ix,tx_v2
        ret                             ; A = last level sent

; ================================================================= set-up
tx_bankmap                              ; default: 3 blocks of 32 banks, see TXBANK below
        ld hl,tx_banktable
        ld de,TX_BMAP
        ld b,TX_BANKS+TX_EXTRA
.l      ld a,(hl)
        inc hl
        ld (de),a
        set 7,e
        ld a,(hl)
        inc hl
        ld (de),a
        res 7,e
        inc e
        djnz .l
        ret

tx_mkdup                                ; page 0: high nibble doubled, page 1: low nibble doubled
        ld hl,TX_DUP
.l      ld a,l
        and #F0
        ld c,a
        rrca
        rrca
        rrca
        rrca
        or c
        ld (hl),a
        inc h
        ld a,l
        and #0F
        ld c,a
        rlca
        rlca
        rlca
        rlca
        or c
        ld (hl),a
        dec h
        inc l
        jr nz,.l
        ret

tx_lists                                ; REPEAT 4095, LOADs, LOOP
        ld hl,TX_RING_A-2
        ld a,8
        call .one
        ld hl,TX_RING_B-2
        ld a,9
        call .one
        ld hl,TX_RING_C-2
        ld a,10
.one    ld (hl),#FF
        inc hl
        ld (hl),#2F
        inc hl
        ld bc,312*TX_FRAMES-1
        ld d,a
.l      ld (hl),0
        inc hl
        ld (hl),d
        inc hl
        dec bc
        ld a,b
        or c
        jr nz,.l
        ld (hl),1
        inc hl
        ld (hl),#40
        ret

tx_psg                                  ; tone and noise off, volumes 0
        ld de,#073F
        call .w
        ld de,#0800
        call .w
        ld de,#0900
        call .w
        ld de,#0A00
.w      ld b,#F4
        out (c),d
        ld bc,#F6C0
        out (c),c
        ld bc,#F600
        out (c),c
        ld b,#F4
        out (c),e
        ld bc,#F680
        out (c),c
        ld bc,#F600
        out (c),c
        ret

tx_unlock                               ; ASIC unlock, if your start-up does not do it
        ld hl,.seq
        ld bc,#BC11
.l      ld a,(hl)
        out (c),a
        inc hl
        dec c
        jr nz,.l
        ret
.seq    db #FF,#00,#FF,#77,#B3,#51,#A8,#D4,#62,#39,#9C,#46,#2B,#15,#8A,#CD,#EE

; ================================================================= variables
tx_fpage        db 0
tx_frem         db 0
tx_fc           db 0
tx_fstep        dw 0
tx_fpos         dw 0
tx_fend         dw 0
tx_fdst         dw 0
tx_state
tx_v0           ds 8                    ; A
tx_v1           ds 8                    ; C
tx_v2           ds 8                    ; B, or the N voice of the mix
tx_v3           ds 8                    ; the S voice of the mix
tx_n            db 0
tx_left         db 0
tx_ev           db 0
tx_trem         db 0
tx_skip         db 0
tx_new          db 0
tx_acc          db 0
tx_dualmode     db 0
tx_mpage        db 0
tx_drr          db 0
tx_mrr          db 0
tx_wr           dw 0
tx_widx         db 0
tx_notes        db 0
tx_evpos        dw 0
tx_evtick       dw 0
tx_target       dw 0
tx_gorq         db 0
tx_vuq          ds 5*TX_FRAMES
tx_bdst         dw 0
tx_nptr         dw 0
tx_playpos      db 0
tx_loops        dw 0
tx_stateend
tx_evb          db 0
tx_evp          dw 0
tx_evsp         dw 0
tx_evstack      ds 3*18
tx_dtags        ds TX_DSLOTS
tx_mtags        ds TX_MSLOTS

; ============================================================ where the banks are
; One "phys,block" pair per logical bank (data/tx_NN.bin). Default: physical banks
; 1-31 of block 0, then block 1, then block 2. Bank 0 of every block stays yours,
; but its last 4 bytes (#3FFC-#3FFF) must stay unused: reading them switches blocks.
; To move banks, change TX_FIRSTBANK or replace this table and your INCBINs together.
        ifndef TX_FIRSTBANK
TX_FIRSTBANK    equ 1
        endif
tx_banktable
tx_b = TX_FIRSTBANK
        ifndef TX_EXTRA
TX_EXTRA        equ 0                   ; your own banks after the music: tx_sel TX_BANKS+n
        endif
        repeat TX_BANKS+TX_EXTRA
        if (tx_b and 31)==0
tx_b = tx_b+1
        endif
        db #80+(tx_b and 31),#FF-(tx_b>>5)
tx_b = tx_b+1
        rend
