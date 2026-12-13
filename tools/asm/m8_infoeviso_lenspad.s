@ Dial EV + ISO + Lens + D-pad (`--lens --pad`, 2026-12-13, owner's request): m8_infoeviso_lens.s
@ (camera-tested in v0.13.0) plus: UP / DOWN in shooting mode open the EV page like the first dial
@ click (then they switch pages as before). LEFT / RIGHT stay stock (service-mode button sequence).
@ Hooks: 0x44EDC `b ev_key` (DOWN falls into the switch default, as the dial keys), 0x44F10 (the
@ switch-table word of `u`, stock 0x44F8C = ignore) -> ev_key, 0x44E9C `bne ev_held`, 0xEF2B4 ev_timer.
    .set    RED, 1
    .set    LENS, 1
    .set    PAD, 1
    .include "m8_infoeviso.s"
