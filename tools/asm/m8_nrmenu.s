@ Private JPEG NR menu trial. Unused tail of the reclaimed bufstat handler.
@ ldimg filename buffer: lens selection owns 0x1531fc, NR uses 0x153210..17.
    .syntax unified
    .arm
    .text
    .equ STATE, 0x153210
    .equ BASE, 0x2a4c0
start:
@ 0x214a0, JPEG-producing modes only. Low byte of sharpening remains intact.
nr_shot:
    ldr r3, =STATE
    ldrb r3, [r3, #4]
    bx lr

@ 0x524b0, called with (menu, committed item) under the original menu lock.
nr_commit:
    ldr ip, =STATE
    ldr r2, [ip]
    cmp r2, #0
    ldreq pc, =0x508ac
    cmp r2, r1
    ldrne pc, =0x508ac
    ldr r3, [r1, #0x44]
    cmp r3, #1
    strbls r3, [ip, #4]
    bx lr

@ 0x52fd0, last store of generalMenu load. Allocate one native row plus
@ its popup once on first menu use, never in the application constructor.
nr_load:
    strb r2, [r7, #0x99]
    push {r0-r8,lr}
    ldr r4, =STATE
    ldr r5, [r4]
    add r6, r7, #0x750
    add r6, r6, #8               @ contrast
    mov r8, #0
    cmp r5, #0
    bne sync
    ldr r0, [r6, #0x20]
    tst r0, #0x20
    bne done
    ldr r8, [r6, #0x3c]         @ require intact links before attaching
    cmp r8, #0
    beq done
    ldr r0, [r8, #0x40]
    cmp r0, r6
    bne done
    mov r0, #0xe0
    mov lr, pc
    ldr pc, =0xb8880
    cmp r0, #0
    beq done
    mov r5, r0
    mov r1, #0
    mov r2, #0xe0
zero:
    subs r2, r2, #4
    str r1, [r5, r2]
    bne zero
    mov r0, #1
    ldrh r1, [r6, #0x50]
    mov r2, #0
    mov r3, #0
    push {r0-r3}
    mov r0, r5
    adr r1, label
    mov r2, r7
    adr r3, options
    mov lr, pc
    ldr pc, =0x5631c
    add sp, sp, #16
    @ The constructor appends the item AND its hidden popup to the parent.
    @ Move that pair together, preserving the child count and other links.
    ldr r0, [r5, #0x40]
    mov r1, #0
    str r1, [r0, #0x3c]
    str r5, [r6, #0x3c]
    str r6, [r5, #0x40]
    add r0, r5, #0x58
    str r8, [r0, #0x3c]
    str r0, [r8, #0x40]
    str r5, [r4]
    mov r8, #0x20
sync:
    ldrb r0, [r4, #4]
    str r0, [r5, #0x44]
    ldr r0, [r6, #0x20]
    ldr r1, [r5, #0x20]
    eor r2, r0, r1
    orr r8, r8, r2
    and r0, r0, #0x30
    bic r1, r1, #0x30
    orr r1, r1, r0
    str r1, [r5, #0x20]
    tst r8, #0x20
    beq done
    adr lr, done
    b layout
done:
    pop {r0-r8,pc}
@ Reuse generalMenu's alternating row colors and layout pass. Match
@ 0x530f8's stack frame for the return via its 0x5347c epilogue.
layout:
    mov ip, sp
    .word 0xe92dd870     @ stmdb sp!, {r4-r6,fp,ip,lr,pc}
    sub fp, ip, #4
    mov r5, r7
    mov r6, #0x9c00
    ldr pc, =0x533f8
options:
    .word 0xdf6a8, 0xdf6a0, 0  @ Off, On
label:
    .asciz "Noise Reduction"
    .balign 4
    .ltorg
