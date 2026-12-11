@ PLAY skips `.BIA` dark frames as it skips `.RAW` files (issue #8, FINDINGS "`.BIA` in PLAY").
@ Code placed over the `bufstat` debug command (0x2A488-0x2A75C, prints the Blackfin image buffers).
@
@ 0x2A488  bufstat handler entry, now a stub that returns 0. The boot-time registration of the
@          command is untouched; the shell can still call it, it just does nothing.
@ 0x2A490  skip_raw(name, suffix): reached by `bl` from the five places that ask 0x884A4 whether a
@          playback-list entry's name ends in "RAW" (r1 = 0xD6590 there): the four PLAY list walkers
@          0x38AAC, 0x38C00, 0x38D5C, 0x38EE8 and the image counter 0x69930. Returns 0x884A4's
@          answer for "RAW", or else its answer for "BIA" (0xD7CD8, the store routine's own name).
@
@ Files written while the camera is on enter the playback list whatever their type (0x3A410); only
@ these five checks tell a .RAW apart, every other check asks for JPG or DNG. With skip_raw a .BIA
@ takes exactly the paths a .RAW takes. Writes: its stack (8 bytes). Calls: only 0x884A4.

    .syntax unified
    .arm
    .text

    .equ ENDS_WITH,  0x000884A4     @ (string, suffix) -> 1 if the string ends in suffix
    .equ BIA,        0x000D7CD8     @ "BIA"

stub:
    mov     r0, #0
    bx      lr

skip_raw:
    stmfd   sp!, {r4, lr}
    mov     r4, r0
    mov     lr, pc                  @ pc reads as this + 8 = the instruction after the ldr
    ldr     pc, =ENDS_WITH          @ r1 = "RAW" from the caller
    tst     r0, #0xFF
    ldmfdne sp!, {r4, pc}           @ ends in RAW
    mov     r0, r4
    ldr     r1, =BIA
    ldmfd   sp!, {r4, lr}
    ldr     pc, =ENDS_WITH          @ tail call: its answer for "BIA" goes to the caller

    .ltorg
