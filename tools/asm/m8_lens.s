@ `--lens`: manual lens selection for uncoded lenses (docs/LENS_PLAN.md, FINDINGS "Lens byte path in
@ the PXA"). Code placed over the `bf_ldrcomp` debug command (0x2BAE4-0x2BE20, 828 bytes); the dial
@ pages (m8_infoeviso.s with LENS = 1) reach the Lens page through vt_lens and lens_step.
@
@ 0x2BAE4  bf_ldrcomp handler entry, now a stub that returns 0 (registration untouched).
@ 0x2BAEC  lens_resolve(L, byte): reached by `bl` from the four calls of Leica's resolve 0x3E56C
@          (0x3F088, 0x3F274, 0x3FB5C, 0x401C4). If the byte's mount code is 0 (uncoded) and a lens
@          is picked, it passes the picked byte instead; otherwise the byte unchanged. Then it
@          branches to 0x3E56C, so Leica's code does everything else (Lens Detection Off -> 0, the
@          frame-line check, storing and notifying the result).
@          Runs at startup (the body controller's lens message): the owner's exception of 2026-12-11.
@          The pick is 0 after every start (.bss), so then only r1's code bits, ip and the flags are
@          looked at and r1 is passed unchanged; ip and the flags are scratch for resolve (its first
@          instruction is `mov ip, sp`). Reads: the state byte. Writes: nothing.
@ 0x2BB24  vt_lens: the dial pages' method table with the Lens content (copy of vt_iso otherwise).
@ 0x2BB7C  lens_step(key): `w` next lens, `c` previous, in table order, "None" before the first;
@          clamped at both ends. Writes only the state byte; on a change it makes Camera stats' body
@          request (command 0x33, a read) so that Leica's resolve applies the pick at once.
@ 0x2BBB8  neighbour(code, dir), name_of(code), ctext(y, str, colour | font): used by the Lens page
@          (m8_lenspage.s, in bf_checktrans 0x2B4B0), which draws the list around the pick, the lens in
@          use and Lens Detection.
@
@ State (0x1531FC, `ldimg`'s filename buffer, zero at start-up): byte 0 = picked lens byte =
@ code x 4 + the lens's own frame-line bits; 0 = none. Lens table 0xD7D90: 0x48-byte entries by code,
@ +0x18 frame-line pair (0 = no such lens), +0x1D name. Lens in use: the resolved byte at
@ [[0xD421C] + 0x50D0 + 0x451C] (body-link object; FINDINGS). Lens Detection: active profile +0x4C,
@ low 4 bits (0 Off, 1 Auto, 2 Auto + UV/IR).

    .syntax unified
    .arm
    .text

    .equ BASE,       0x0002BAE4     @ load address of `stub` (the `bf_ldrcomp` entry)
    .equ RESOLVE,    0x0003E56C     @ Leica: (L, byte) -> lens byte used by the firmware
    .equ STATE,      0x001531FC
    .equ TABLE,      0x000D7D90
    .equ ENT,        0x48
    .equ CODES,      63             @ codes 1..63 (6-bit mount code)
    .equ ON_KEY,     0x0002C560     @ dial pages (m8_infoeviso.s): on_key, title, text (checked by the test)
    .equ TITLE,      0x0002C2FC
    .equ TEXT_D,     0x0002C228     @ (x, y, str, colour | font << 16)
    .equ CONTENT,    0x0002B4B8     @ m8_lenspage.s: content_lens
    .equ TWIDTH,     0x00099C0C     @ (str, font) -> width + 1
    .equ F3,         0x30000
    .equ BODY_DATA,  0x0003E238     @ (body link, dest) -> 0 = ok: command 0x33 (as m8_infostats.s)
    .equ P_CTX2,     0x000D421C

.macro fcall addr
    mov     lr, pc
    ldr     pc, =\addr
.endm
.macro la reg, label
    ldr     \reg, =(BASE + \label - stub)
.endm
.macro lcall label
    mov     lr, pc
    b       \label
.endm

stub:
    mov     r0, #0
    bx      lr

lens_resolve:
    tst     r1, #0xFC               @ a mount code: coded lens (or a stored result), as is
    bne     1f
    ldr     ip, =STATE
    ldrb    ip, [ip]                @ picked byte, 0 = none
    cmp     ip, #0
    beq     1f
    tst     r1, #3                  @ the mount reports frame-line bits: keep them, so resolve's
    moveq   r1, ip                  @ frame-line check compares them with the picked lens
    bicne   ip, ip, #3              @ (no bits reported: the lens's own bits, check passes)
    orrne   r1, r1, ip
1:  ldr     pc, =RESOLVE

    .ltorg

    .org    0x40                    @ = 0x2BB24
vt_lens:                            @ vt_iso with the Lens content
    .word   0xCD34C, 0xCD354, 0xCD35C, 0xCD364, 0x9A8D0, 0xD1E6C, 0xD1EB4, 0x9A47C
    .word   0xCD36C, 0x605AC, 0x9A8F0, ON_KEY, 0x9ACD8, 0x9AD68, 0x9AD6C, 0x40360
    .word   0xCD370, 0xCD374, TITLE, CONTENT, 0, 0

    .org    0x98                    @ = 0x2BB7C
lens_step:                          @ (key): fixed address for the dial code; the body is step_full
    b       step_full

    .org    0xD4                    @ = 0x2BBB8 (neighbour, name_of, ctext: fixed for the Lens page)
neighbour:                          @ (code, dir +1/-1) -> next valid code that way, 0 (None) below the
    mov     r2, r0                  @ first, -1 past the last
1:  add     r2, r2, r1
    cmp     r2, #0
    movle   r0, #0
    bxle    lr
    cmp     r2, #CODES
    mvnhi   r0, #0
    bxhi    lr
    mov     r3, #ENT
    ldr     ip, =TABLE
    mla     r3, r2, r3, ip
    ldr     r3, [r3, #0x18]
    cmp     r3, #0
    beq     1b
    mov     r0, r2
    bx      lr

pick_byte:                          @ (code) -> code x 4 + its own frame-line bits; 0 -> 0
    movs    r1, r0
    bxeq    lr
    mov     r3, #ENT
    ldr     ip, =TABLE
    mla     r3, r1, r3, ip
    ldr     r3, [r3, #0x18]
    and     r3, r3, #3
    orr     r0, r3, r1, lsl #2
    bx      lr

name_of:                            @ (code) -> Leica's name, "None" for 0
    cmp     r0, #0
    ldreq   r0, =(BASE + s_none - stub)
    bxeq    lr
    mov     r3, #ENT
    ldr     ip, =TABLE
    mla     r0, r3, r0, ip
    add     r0, r0, #0x1D
    bx      lr

ctext:                              @ (y, str, colour | font << 16): centred; font 4 too wide -> font 3
    push    {r4-r6, lr}
    mov     r4, r0
    mov     r5, r1
    mov     r6, r2
    mov     r0, r5
    mov     r1, r6, lsr #16
    fcall   TWIDTH
    cmp     r0, #300
    bls     1f
    bic     r6, r6, #0xFF0000
    orr     r6, r6, #F3
    mov     r0, r5
    mov     r1, #3
    fcall   TWIDTH
1:  rsb     r0, r0, #320
    mov     r0, r0, asr #1
    cmp     r0, #0
    movlt   r0, #0
    mov     r1, r4
    mov     r2, r5
    mov     r3, r6
    fcall   TEXT_D
    pop     {r4-r6, pc}

step_full:                          @ (key) `w` next lens, `c` previous
    push    {r4, r5, r6, lr}
    sub     sp, sp, #64             @ reply buffer for the body request (0x3FFE4 writes up to +0x3C)
    ldr     r4, =STATE
    cmp     r0, #'w'
    movne   r1, #-1
    moveq   r1, #1
    ldrb    r5, [r4]
    mov     r0, r5, lsr #2
    lcall   neighbour
    cmn     r0, #1
    beq     9f                      @ no lens that way: stays
    lcall   pick_byte
    strb    r0, [r4]
    cmp     r0, r5
    beq     9f                      @ unchanged (None, `c`): no request
    @ Apply the pick now. The status message re-resolves only when the stored code differs from the
    @ mount's (0x3F250), so with an uncoded lens and nothing picked yet a new pick would wait for the
    @ next resolve. Camera stats' body request (command 0x33, a read; as INFO, 0x60FC0) ends in Leica's
    @ resolve on the reply's lens code (0x401C4), which our wrapper turns into the pick.
    ldr     r0, =P_CTX2
    ldr     r0, [r0]
    add     r0, r0, #0x5000
    add     r0, r0, #0xC0
    mov     r1, sp
    fcall   BODY_DATA               @ result ignored (busy / no reply: applied at the next resolve)
9:  add     sp, sp, #64
    pop     {r4, r5, r6, pc}

    .ltorg

s_none:   .asciz "None"
    .align  2
@ size checked by the patch script (region 0x2BAE4-0x2BE20, 828 bytes)
