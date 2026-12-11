@ Dial EV + ISO + Lens (`--lens`, 2026-12-11, docs/LENS_PLAN.md): m8_infoeviso_red.s (camera-tested
@ v0.10.0) plus a third page, Lens (UP / DOWN cycle EV -> ISO -> Lens; the dial picks the lens). The
@ page's method table, content and lens step live in m8_lens.s (bf_ldrcomp, 0x2BAE4). With LENS = 0 the
@ shared source assembles to exactly the red build's bytes (checked by m8_lenstest).
    .set    RED, 1
    .set    LENS, 1
    .include "m8_infoeviso.s"
