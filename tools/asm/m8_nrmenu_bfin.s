// Four separate in-place snippets for both cores. See BF in m8_nrmenutest.py.
// First 28 bytes: keep the original review entry at +14. DNG mode stays 0.
.text
R1 = B[P5 + 0x1b] (Z);
R0 = B[P5 + 0x1a] (Z);
R1 <<= 8;
R1 += 5;
NOP;
CC = R7 == -1;
[P3 + 0x3c] = R0;
R0 = 0;
IF CC JUMP out;
CC = R7 == 2;
NOP;
IF !CC R0 = R1;
out:
// Next 12 bytes at the start of positive-mode setup. Keep NR in R4.
R4 = [P5 + 0x34];
CC = R4 <= 0;
IF CC JUMP exit;
NOP;
R0 = R4.B (Z);
[P5 + 0x34] = R0;
// Padding models the original branch distance only. The next four bytes
// replace the mode load before the bit 9 decision at a separate site.
.space 20
exit:
R0 = R4 >>> 8;
// Separate zero-mode override. Clear the saved flag along with the mode.
R4 = 0;
[P5 + 0x3c] = R4;
[P5 + 0x34] = R4;
