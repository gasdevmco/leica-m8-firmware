@ `--lens`: the Lens page's content (third dial page; docs/LENS_PLAN.md), over the `bf_checktrans`
@ debug command (0x2B4B0-0x2B6E8, 568 bytes; only reference: its debug-shell registration).
@
@ 0x2B4B0  bf_checktrans entry, now a stub that returns 0.
@ 0x2B4B8  content_lens(this): method +0x4C of vt_lens (m8_lens.s). Draws, below the title bar:
@          the previous lens (grey), the picked lens on a red bar ("None" on grey), the next lens
@          (grey); "In use: <lens>" = the lens byte the firmware resolved (what the next shot gets);
@          the active profile's Lens Detection setting (red when Off: the pick has no effect).
@ Reads: the state byte 0x1531FC, the lens table, the settings block, the resolved lens byte
@ [[0xD421C] + 0x95EC]. Writes: the screen (Leica's fill / text routines) and its stack. Calls:
@ m8_lens.s neighbour / name_of / ctext, the dial pages' text / fill, sprintf, Leica's text routines.

    .syntax unified
    .arm
    .text

    .equ BASE,       0x0002B4B0
    .equ STATE,      0x001531FC
    .equ P_CTX,      0x000D421C
    .equ IN_USE,     0x95EC         @ body-link object 0x50D0 + resolved lens byte 0x451C
    .equ P_SETTINGS, 0x000D4230
    .equ NEIGHBOUR,  0x0002BBB8     @ m8_lens.s (checked by the test)
    .equ NAME_OF,    0x0002BC1C
    .equ CTEXT,      0x0002BC3C
    .equ TEXT_D,     0x0002C228     @ dial pages: (x, y, str, colour | font << 16)
    .equ FILL_D,     0x0002C260     @ dial pages: (x, y, w, h), ip = colour
    .equ SPRINTF,    0x000B94EC
    .equ F3,         0x30000
    .equ F4,         0x40000
    .equ WHITE,      0xFFFF
    .equ GREY,       0x94B2
    .equ BAR,        0x2945
    .equ HILITE,     0xE022         @ Leica red, as the dial pages (v0.10.0)

.macro fcall addr
    mov     lr, pc
    ldr     pc, =\addr
.endm
.macro la reg, label
    ldr     \reg, =(BASE + \label - stub)
.endm

stub:
    mov     r0, #0
    bx      lr

content_lens:                       @ (this)
    push    {r4-r8, lr}             @ 24 bytes + 64: sp stays 8-aligned (sprintf)
    sub     sp, sp, #64
    ldr     r4, =STATE
    ldrb    r4, [r4]
    mov     r4, r4, lsr #2          @ picked code, 0 = None
    mov     r0, r4                  @ previous in the list (grey)
    mvn     r1, #0
    cmp     r4, #0
    beq     1f
    fcall   NEIGHBOUR
    fcall   NAME_OF
    mov     r1, r0
    mov     r0, #36
    ldr     r2, =(GREY | F3)
    fcall   CTEXT
1:  mov     r0, #10                 @ the pick, highlighted
    mov     r1, #64
    mov     r2, #300
    mov     r3, #40
    ldr     ip, =HILITE
    cmp     r4, #0
    ldreq   ip, =BAR
    fcall   FILL_D
    mov     r0, r4
    fcall   NAME_OF
    mov     r1, r0
    mov     r0, #72
    ldr     r2, =(WHITE | F4)
    fcall   CTEXT
    mov     r0, r4                  @ next in the list (grey)
    mov     r1, #1
    fcall   NEIGHBOUR
    cmn     r0, #1
    beq     2f
    fcall   NAME_OF
    mov     r1, r0
    mov     r0, #114
    ldr     r2, =(GREY | F3)
    fcall   CTEXT
2:  ldr     r0, =P_SETTINGS         @ Lens Detection of the active profile (as m8_infoeviso.s)
    ldr     r0, [r0]
    ldrh    r1, [r0, #2]
    ldr     r2, =0xFFFF
    cmp     r1, r2
    ldrheq  r1, [r0]
    mov     r5, #0
    cmp     r1, #5
    bhi     3f
    mov     r2, #0x50
    mla     r0, r1, r2, r0
    ldrb    r5, [r0, #(0x1C + 0x4C)]
    and     r5, r5, #0xF
3:  ldr     r0, =P_CTX              @ the lens the camera uses now
    ldr     r0, [r0]
    cmp     r0, #0
    beq     4f
    add     r0, r0, #(IN_USE & 0xFF00)
    ldrb    r0, [r0, #(IN_USE & 0xFF)]
    mov     r0, r0, lsr #2
    fcall   NAME_OF
    mov     r2, r0
    la      r1, s_use
    mov     r0, sp
    fcall   SPRINTF
    mov     r0, #14
    mov     r1, #160
    mov     r2, sp
    ldr     r3, =(WHITE | F3)
    fcall   TEXT_D
4:  la      r2, s_off
    cmp     r5, #1
    ldreq   r2, =(BASE + s_auto - stub)
    cmp     r5, #2
    ldreq   r2, =(BASE + s_uvir - stub)
    mov     r0, #14
    mov     r1, #186
    ldr     r3, =(GREY | F3)
    cmp     r5, #0
    ldreq   r3, =(HILITE | F3)
    fcall   TEXT_D
    add     sp, sp, #64
    pop     {r4-r8, pc}

    .ltorg

s_use:    .asciz "In use: %s"
s_off:    .asciz "Lens detection off: no effect"
s_auto:   .asciz "Lens detection: Auto"
s_uvir:   .asciz "Lens detection: Auto + UV/IR"
    .align  2
@ size checked by the patch script (region 0x2B4B0-0x2B6E8, 568 bytes)
