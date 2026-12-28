; ============================================================================
;  Tactical Transmissions - tracker screen for tx_player.asm
;  Build:  rasm tracker.asm -o tactical_tracker        (makes the .xpr)
;
;  Cursor left / right (or joystick): previous / next pattern
;
;  Memory:  #0000 pattern ring (32 character rows, hardware scrolled)
;           #4000 header: title, 3 VU meters, CPU meter
;           #8000 this program and the player   #A000 player tables
;           #BE00 interrupt table               #C000 DMA lists, under the ROM
; ============================================================================
        buildcpr extended
TX_EXTRA equ 4                          ; font + pattern data follow the music banks
TX_WORK  equ #A000
TX_RINGS equ #C000
RING     equ #0000
HEAD     equ #4000
CACHE    equ #4400                      ; cell shown at each ring place (unused header RAM)
CENTRE   equ 5                          ; the playing row is the 6th of 12
AHEAD    equ 15                         ; rows drawn in advance

        bank 0
        org 0
        di
        ld bc,#7FA0                     ; lower ROM = cartridge bank 0 at #0000
        out (c),c
        ld bc,#7F81                     ; mode 1, lower ROM on, upper ROM on
        out (c),c
        ld bc,#F782                     ; PPI
        out (c),c
        ld sp,#BE00
        ld hl,program_rom
        ld de,#8000
        ld bc,program_end-#8000
        ldir
        ld hl,header                    ; header picture, 12 rows in each of the 8 line blocks
        ld de,HEAD
        ld a,8
.head   push de
        ld bc,64*12
        ldir
        pop de
        ex af,af'
        ld a,d
        add a,8
        ld d,a
        ex af,af'
        dec a
        jr nz,.head
        jp start
header  incbin 'header.bin'
program_rom
        org #8000,$

start   ld bc,#7F85                     ; lower ROM off from here on
        out (c),c
        ld hl,CACHE
        ld de,CACHE+1
        ld bc,255
        ld (hl),#FF
        ldir
        ld hl,RING                      ; empty pattern area
        ld de,RING+1
        ld bc,#3FFF
        ld (hl),0
        ldir
        ld hl,#BE00                     ; IM 2 table: every entry is #BFBF
        ld de,#BE01
        ld bc,256
        ld (hl),#BF
        ldir
        ld a,#C3
        ld (#BFBF),a
        ld hl,isr
        ld (#BFC0),hl
        ld a,#BE
        ld i,a
        im 2
        call tx_unlock
        ld hl,crtc
        ld b,#BC
.crtc   ld a,(hl)
        inc hl
        cp #FF
        jr z,.asic
        out (c),a
        inc b
        ld a,(hl)
        inc hl
        out (c),a
        dec b
        jr .crtc
.asic   ld bc,#7FB8                     ; --- ASIC page
        out (c),c
        ld hl,#4000                     ; sprite pixels
        ld de,#4001
        ld bc,#0FFF
        ld (hl),0
        ldir
        ld hl,#4000                     ; 8 sprites, lines 0 and 8 = the row marker
        ld c,8
.spr    ld l,0
        call .line
        ld l,8*16
        call .line
        inc h
        dec c
        jr nz,.spr
        ld hl,#6000                     ; side by side, 4x wide, 1x high
        ld de,0
        ld b,8
.pos    ld (hl),e
        inc l
        ld (hl),d
        inc l
        ld (hl),96+CENTRE*8-1
        inc l
        ld (hl),0
        inc l
        ld (hl),#0D
        inc l
        inc l
        inc l
        inc l
        ex de,hl
        push bc
        ld bc,64
        add hl,bc
        pop bc
        ex de,hl
        djnz .pos
        ld hl,colours
        ld de,#6400
        ld bc,8
        ldir
        ld hl,(colours)
        ld (#6420),hl                   ; border
        ld hl,(colours+8)
        ld (#6422),hl                   ; sprite colour 1
        xor a
        ld (#6800),a
        ld (#6804),a
        ld a,95
        ld (#6801),a                    ; split after 96 lines
        xor a
        ld (#6802),a
        ld (#6803),a
        ld bc,#7FA0
        out (c),c

        ld a,#85                        ; the player sets RMR: mode 1, lower ROM off
        ld (tx_rmr_in),a
        ld (tx_rmr_out),a
        call tx_init
        ld a,16                         ; row 0 of the song goes to ring row 16
        ld (base),a
        ld a,15
        ld (cur),a
        ld (shown),a
        ld hl,1
        ld (hpos),hl
        ld hl,0
        ld a,10
        call place
        ld hl,0
        call timing
        call show_pos                   ; 001
        call scroll
.pre    call needrow
        call c,draw_row
        call needrow
        jr c,.pre
        ei
.v0     xor a                           ; a fresh VBL, not one that was pending
        ld (vbl),a
        halt
        ld a,(vbl)
        or a
        jr z,.v0
        call tx_start
        jr main
.line   ld b,16
        ld a,1
.l      ld (hl),a
        inc l
        djnz .l
        ret

; ============================================================== main loop
main    ld a,(tx_due)
        or a
        jr nz,.frame
        call needrow                    ; spare time: draw rows in advance
        jr nc,.idle
        call draw_row
        jr main
.idle   ld de,(idle)                    ; nothing left to do: count it for the CPU meter
.i      ld a,(tx_due)                   ; 12 NOPs per turn
        or a
        jr nz,.done
        inc de
        jr .i
.done   ld (idle),de
.frame  push af
        call follow                     ; pattern position, always
        pop af
        cp 2
        jr nc,.busy                     ; the rest only when the sound is on time
        call meters
        call keys
        ld a,(pending)                  ; a jump is on its way: its rows come first
        or a
        jr z,.busy
        call needrow
        jr nc,.sound
        jr .now
.busy   ld a,(drawn)                    ; rows running out? then draw one now, as long as
        ld hl,cur                       ; the sound still has some buffer left
        sub (hl)
        cp 9
        jr nc,.sound
.now    ld a,(tx_due)
        cp 4
        call c,draw_row
.sound
upd0    call tx_update
upd1    call cpu
        jr main

isr     push af
        push bc
        ld b,#F5
        in a,(c)
        rra
        jr nc,.no
        push hl
        call tx_vbl
        pop hl
        ld a,1
        ld (vbl),a
.no     pop bc
        pop af
        ei
        ret

; ============================================================== follow the song
follow  di                              ; what is being heard now
        ld hl,(tx_songpos)
        ld de,(tx_tick)
        ld a,(tx_jumped)
        ei
        ld c,a
        ld a,h
        or l
        ret z
        ld (tick),de
        ld a,(seen)
        cp c
        jr z,.nojump
        ld a,c                          ; our jump has arrived: move to the rows drawn for it
        ld (seen),a
        xor a
        ld (pending),a
        ld (hpos),hl
        ld a,(newbase)
        ld (base),a
        jr .newpos
.nojump ld de,(hpos)
        ld a,l
        cp e
        jr nz,.next
        ld a,h
        cp d
        jr z,.rows
.next   ld (hpos),hl                    ; next position: 64 rows further
        ld a,(base)
        add a,64
        ld (base),a
.newpos dec hl
        call timing
        call show_pos
.rows   ld hl,(tick)                    ; how many rows have started?
.r      ld de,(nextrow)
        or a
        sbc hl,de
        jr c,.set
        jr z,.set
        ld hl,started
        inc (hl)
        ld a,(hl)
        rra
        ld a,(len_a)
        jr c,.a                         ; the length of the row that just started
        ld a,(len_b)
.a      ld l,a
        ld h,0
        add hl,de
        ld (nextrow),hl
        jr .rows
.set    ld a,(started)
        dec a
        ld hl,base
        add a,(hl)
        ld (cur),a
        ld hl,shown
        cp (hl)
        ret z
        ld (hl),a
scroll  ld a,(cur)                      ; first visible ring row x 32 words
        sub CENTRE
        and 31
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        di
        ld bc,#7FB8
        out (c),c
        ld a,h
        ld (#6802),a
        ld a,l
        ld (#6803),a
        ld bc,#7FA0
        out (c),c
        ei
        ret

timing  push hl                         ; HL = position 0.. : its row lengths in ticks
        ld a,TX_BANKS+1
        call tx_sel
        pop hl
        ld e,l
        ld d,h
        add hl,hl
        add hl,de
        ld de,TV_TIME
        add hl,de
        ld a,(hl)
        inc hl
        ld (nextrow),a
        ld a,(hl)
        inc hl
        ld (len_a),a
        ld a,(hl)
        ld (len_b),a
        xor a
        ld (nextrow+1),a
        ld (started),a
        ret

; ============================================================== pattern rows
needrow ld a,(pending)                  ; carry = another row can be drawn
        or a
        ld a,(cur)
        ld c,AHEAD
        jr z,.n
        ld a,(newbase)
        ld c,9
.n      ld b,a
        ld a,(drawn)
        sub b
        add a,64
        ld b,a
        ld a,c
        add a,64
        cp b
        ret z                           ; (no carry)
        ccf
        ret

place   ld (drawn),a                    ; A = ring row, HL = position: 6 empty rows, then row 0
        ld a,CENTRE+1
        ld (blank),a
        ld (dpos),hl
        xor a
        ld (drow),a
loadpos ld a,TX_BANKS+1                 ; track pointers of position dpos
        call tx_sel
        ld hl,(dpos)
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,TV_PTAB
        add hl,de
        ld de,trk
        ld b,4
.t      ld c,(hl)
        inc hl
        ld a,(hl)
        inc hl
        push af
        rlca
        rlca
        and 3
        add a,TX_BANKS+1
        ld (de),a                       ; bank
        inc de
        ld a,c
        ld (de),a
        inc de
        pop af
        or #C0
        ld (de),a
        inc de
        xor a                           ; empty rows still to come
        ld (de),a
        inc de
        djnz .t
        ret

draw_row
        ld a,(drawn)
        ld c,a
        inc a
        ld (drawn),a
        ld a,c
        and 31                          ; ring row -> address
        rrca
        rrca
        ld l,a
        and #3F
        ld h,a
        ld a,l
        and #C0
        ld l,a
        ld a,(blank)
        or a
        jr z,.text
        dec a
        ld (blank),a
        ld a,c                          ; an empty row: forget its cells
        and 31
        add a,a
        add a,a
        add a,a
        ld e,a
        ld d,hi(CACHE)
        ld a,#FF
        repeat 8
        ld (de),a
        inc e
        rend
.bl     push hl
        ld bc,8*256
        xor a
.b      repeat 8
        ld (hl),a
        inc l
        rend
        djnz .b
        pop hl
        ld bc,#800
        add hl,bc
        ld a,h
        cp #40
        jr c,.bl
        ret
.text   ld a,7
        add a,l
        ld l,a
        ld (rowadr),hl
        ld a,(drawn)                    ; cache entry of this ring row
        dec a
        and 31
        add a,a
        add a,a
        add a,a
        ld (cachepos),a
        ld ix,trk                       ; fetch the four cells
        ld iy,cel
        ld b,4
.f      ld a,(ix+3)
        or a
        jr z,.tok
        dec (ix+3)
        ld hl,0
        jr .put
.tok    push bc
        ld a,(ix+0)
        call tx_sel
        pop bc
        ld l,(ix+1)
        ld h,(ix+2)
        ld a,(hl)
        inc hl
        bit 7,a
        jr nz,.c
        ld (ix+3),a                     ; run of empty rows
        ld de,0
        jr .adv
.c      and #7F
        ld d,a
        ld e,(hl)
        inc hl
.adv    ld (ix+1),l
        ld (ix+2),h
        ex de,hl
.put    add hl,hl
        add hl,hl
        add hl,hl
        ld (iy+0),l
        ld a,h
        add a,hi(TV_CELLS)
        ld (iy+1),a
        ld de,4
        add ix,de
        inc iy
        inc iy
        djnz .f
        ld a,TX_BANKS
        call tx_sel
        ld a,(drow)                     ; row number, bright every 4 rows
        ld c,TV_DIGIT
        ld d,a
        and 3
        jr z,.hi
        ld c,TV_DIGIT+TV_DIM
.hi     ld a,d
        ld b,0
.ten    sub 10
        jr c,.one
        inc b
        jr .ten
.one    add a,10+0
        add a,c
        ld (num+1),a
        ld a,b
        add a,c
        ld (num),a
        ld hl,(rowadr)
        ld bc,num
        call char
        inc l
        call char
        inc l
        inc l
        inc l
        ld ix,cel
        ld a,(cachepos)
        ld e,a
        ld d,hi(CACHE)
        ld a,4
.cl     ld (ncell),a
        ld a,(de)                       ; same cell as 32 rows ago? then it is still there
        ld c,(ix+0)
        cp c
        jr nz,.new
        inc e
        ld a,(de)
        dec e
        cp (ix+1)
        jr z,.same
.new    ld a,c
        ld (de),a
        inc e
        ld b,(ix+1)
        ld a,b
        ld (de),a
        inc e
        push de
        call cell
        pop de
        jr .cn
.same   inc e
        inc e
        ld a,l
        add a,12
        ld l,a
.cn     inc ix
        inc ix
        ld a,(ncell)
        dec a
        jr nz,.cl
        ld hl,drow                      ; next row, next position
        ld a,(hl)
        inc a
        and 63
        ld (hl),a
        ret nz
        ld hl,(dpos)
        inc hl
        ld de,TX_POSITIONS
        or a
        sbc hl,de
        jr z,.wrap
        add hl,de
.wrap   ld (dpos),hl
        jp loadpos

cell    call char                       ; C-3 1F A04
        inc l
        call char
        inc l
        call char
        inc l
        inc l
        call char
        inc l
        call char
        inc l
        inc l
        call char
        inc l
        call char
        inc l
        call char
        inc l
        inc l
        inc l
        ret
char    ld a,(bc)                       ; BC = code, HL = screen. Lines in Gray code order
        inc bc
        ld e,a
        ld d,hi(TV_FONT)
        ld a,(de)
        ld (hl),a
        inc d
        set 3,h
        ld a,(de)
        ld (hl),a
        inc d
        set 4,h
        ld a,(de)
        ld (hl),a
        inc d
        res 3,h
        ld a,(de)
        ld (hl),a
        inc d
        set 5,h
        ld a,(de)
        ld (hl),a
        inc d
        set 3,h
        ld a,(de)
        ld (hl),a
        inc d
        res 4,h
        ld a,(de)
        ld (hl),a
        inc d
        res 3,h
        ld a,(de)
        ld (hl),a
        res 5,h
        ret

; ============================================================== meters
meters  ld a,(tx_vu)
        add a,a
        ld hl,bar_a
        call bar
        ld a,(tx_vu+2)
        add a,a
        ld hl,bar_b
        call bar
        ld a,(tx_vu+1)
        add a,a
        ld hl,bar_c
bar     ld c,a                          ; only the difference is drawn
        ld b,(hl)
        cp b
        ret z
        ld (hl),a
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        jr c,.less
.more   ld a,b                          ; b -> c : light up
        ld l,a
        ld h,0
        push de
        ld de,barcol
        add hl,de
        pop de
        ld a,(hl)
        call .seg
        inc b
        ld a,b
        cp c
        jr nz,.more
        ret
.less   dec b
        xor a
        call .seg
        ld a,b
        cp c
        jr nz,.less
        ret
.seg    ld l,b                          ; one byte wide, 6 lines
        ld h,0
        add hl,de
        repeat 5
        ld (hl),a
        ex af,af'
        ld a,h
        add a,8
        ld h,a
        ex af,af'
        rend
        ld (hl),a
        ret

cpu     ld hl,cpuframes                 ; every 8 frames
        dec (hl)
        ret nz
        ld (hl),8
        ld hl,(idle)
        ld de,0
        ld (idle),de
        ld de,133                       ; 8 frames of 19968 NOPs / 12 / 100
        ld b,100
        or a
.p      sbc hl,de
        jr c,.ok
        djnz .p
        inc b
.ok     ld a,b                          ; A = percent used
        push af
        ld c,0
.t      inc c
        sub 3
        jr nc,.t
        dec c
        ld a,c
        ld hl,bar_cpu
        call bar
        pop af
        ld l,a
        ld h,0
        ld de,HEAD+64*9+47
        ld a,TV_PERCENT
        ld (dig+3),a
        jr number

show_pos
        ld hl,(hpos)
        xor a                           ; a space
        ld (dig+3),a
        ld de,HEAD+64*5+51
number  push de                         ; HL = 0-999 at DE, three digits and a sign
        ld ix,dig
        ld de,100
        call .d
        ld de,10
        call .d
        ld a,l
        add a,TV_DIGIT
        ld (ix+0),a
        ld a,TX_BANKS
        call tx_sel
        pop hl
        ld bc,dig
        call char
        inc l
        call char
        inc l
        call char
        inc l
        jp char
.d      ld a,TV_DIGIT-1
.s      inc a
        or a
        sbc hl,de
        jr nc,.s
        add hl,de
        ld (ix+0),a
        inc ix
        ret

; ============================================================== keys
keys    ld a,(pending)                  ; one jump at a time: holding the key repeats
        or a
        ret nz
        ld a,(drawn)                    ; and not before this one is all on screen
        ld hl,cur
        sub (hl)
        cp 11
        ret c
        ld bc,#F40E
        out (c),c
        ld bc,#F6C0
        out (c),c
        ld bc,#F600
        out (c),c
        ld bc,#F792
        out (c),c
        ld bc,#F640                     ; cursor right: line 0 bit 1
        out (c),c
        ld b,#F4
        in d,(c)
        ld bc,#F641                     ; cursor left: line 1 bit 0
        out (c),c
        ld b,#F4
        in e,(c)
        ld bc,#F649                     ; joystick: line 9, left bit 2, right bit 3
        out (c),c
        ld b,#F4
        in h,(c)
        ld bc,#F782
        out (c),c
        ld bc,#F600
        out (c),c
        bit 1,d
        jr z,.right
        bit 3,h
        jr z,.right
        bit 0,e
        jr z,.left
        bit 2,h
        ret nz
.left   ld hl,(hpos)                    ; hpos counts from 1
        dec hl
        ld a,h
        or l
        jr nz,.l1
        ld hl,TX_POSITIONS
.l1     dec hl
        jr .go
.right  ld hl,(hpos)
        ld de,TX_POSITIONS
        or a
        sbc hl,de
        jr z,.go
        add hl,de
.go     push hl
        call tx_goto
        pop hl
        ld a,1
        ld (pending),a
        ld a,(cur)                      ; draw it further down the ring, out of sight
        add a,16
        ld (newbase),a
        sub CENTRE+1
        jp place

; ============================================================== data
crtc    db 0,63,1,32,2,42,3,#8E,4,38,5,0,6,24,7,30,8,0,9,7,12,#10,13,0,#FF
colours dw #0002,#0FFF,#096C,#0BF3,#0E0F ; paper, white, grey blue, amber, row marker  (#0GRB)
barcol  ds 20,#0E
        ds 7,#E0
        ds 7,#EE
bar_a   db 0
        dw HEAD+64*5+12
bar_b   db 0
        dw HEAD+64*6+12
bar_c   db 0
        dw HEAD+64*7+12
bar_cpu db 0
        dw HEAD+64*9+12
num     db 0,0
dig     db 0,0,0,0
vbl     db 0
idle    dw 0
cpuframes db 8
cur     db 0                            ; ring row (0-255) being heard
shown   db 0
base    db 0                            ; ring row of row 0 of this position
newbase db 0
pending db 0
seen    db 0
hpos    dw 0
tick    dw 0
nextrow dw 0
started db 0
len_a   db 0
len_b   db 0
drawn   db 0                            ; next ring row to draw
blank   db 0
dpos    dw 0
drow    db 0
rowadr  dw 0
cachepos db 0
ncell   db 0
trk     ds 16
cel     ds 8

        include 'data/tv_data.inc'
        include 'tx_player.asm'
program_end
        assert program_end<=TX_WORK
        assert TX_WORK+TX_WORK_SIZE<=#BD80
        print 'program to',{hex}program_end,' music banks',TX_BANKS

        include 'tx_banks.asm'
tx_j = tx_i
        repeat TX_EXTRA,tv_k,0
        if (tx_j and 31)==0
tx_j = tx_j+1
        endif
        bank tx_j
        org #C000
        incbin 'data/tv_0{tv_k}.bin'
tx_j = tx_j+1
        rend
        bank 0
