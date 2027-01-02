# Song database hooks (EMPRESS SLPM_552.21) for the off-disc launcher; data in `sdb` (songdb.c).
# Site list + original words: build_vdisc.py (J = jal/j site, W = word). Added songs = slots; the game sees alias
# ids 104..122 / 128..254 (sdb.slot_of: alias -> slot, bound by songdb.c when a folder opens), 123 = probe alias.
#   0x1e19a0 j rec_hook        FUN_001e19a0(ctx, id): songlist record pointer
#   0x1e1970 j gate_hook       FUN_001e1970(song): "is a song" (was song < 99) -> present[] / added
#   0x19bca0/0x19bac0/0x19b8e0 j sv_*   save record getters (save, song, style, diff) -> dummies for added songs
#   0x14cf18 j st_hook, 0x14d15c j ld_hook, 0x132080 jal mv_hook   file table lookups: fid >= 1062 -> fid_tab
#   0x229c5c.. jal rv_*        rival panel getters: no rival data for added songs
#   folders: 0x2114c4/0x2115b4 jal fb_hook (after FUN_00213550 builds the folders), 0x2115cc jal bb_hook (BEGINNER),
#   thunks 0x2113b0 (count), 0x210d70 (lamp), 0x2113c0 (open list) -> fc_hook / fl_hook / fo_hook (songdb.c),
#   folder menu loops 0x18bbc4/0x18f2e8/0x1926e0 jal next_s3/s1/s0 (id 0x2b is followed by 59),
#   visibility 0x18bb54/0x18f1d8/0x1925cc (menu build), 0x190e78/0x191c34 (saved folder) jal vis_hook,
#   0x18bcfc (current folder re-check) jal vcur_hook; saved folder getter 0x1d85c0 j saved_hook
        .set noreorder
        .set noat
#include "eighth_hud_assets.h"
#include "song_resources.h"

        .equ FIRST, 104
        .equ PROBE, 123
        .equ FID0, 1062
        .equ TAB_END, FID0 * 12
        .equ CUSTOM, 59
        .equ O_N, 4
        .equ O_RECS, 8
        .equ O_SAVES, 12
        .equ O_FIDS, 16
        .equ O_CUSTN, 20
        .equ O_PRESENT, 24
        .equ O_NEXT, 232
        .equ O_SLOT, 536
        .equ O_SUMMARY, 8476
        .equ O_TITLE_MARKS, 8564
        .equ O_FOLDN, 488
        .equ FOLD0, 59
        .equ NFOLD, 45

        .macro SQ r, off
        .word 0x7fa00000 | (\r << 16) | \off
        .endm
        .macro LQ r, off
        .word 0x7ba00000 | (\r << 16) | \off
        .endm
        # out = slot of alias id `id` (ids >= 128 arrive sign-extended from byte loads: & 0xff), 0xffff = none
        .macro SLOT out, id
        slti $at, \id, -128
        bne $at, $zero, 9f
        nop
        slti $at, \id, 255
        beq $at, $zero, 9f
        nop
        andi \out, \id, 0xff
        sltiu $at, \out, FIRST
        bne $at, $zero, 9f
        nop
        addiu $at, \out, -124
        sltiu $at, $at, 4
        bne $at, $zero, 9f
        nop
        sll \out, \out, 1
        lui $at, %hi(sdb)
        addiu $at, $at, %lo(sdb)
        addu $at, $at, \out
        lhu \out, O_SLOT($at)
        lui $at, %hi(sdb)
        addiu $at, $at, %lo(sdb)
        lw $at, O_N($at)
        sltu $at, \out, $at
        bne $at, $zero, 8f
        nop
9:      li \out, 0xffff
8:
        .endm
        .macro SDB r                    # r = &sdb
        lui \r, %hi(sdb)
        addiu \r, \r, %lo(sdb)
        .endm
        .macro SAVE
        addiu $sp, $sp, -0xb0
        SQ 16, 0x00
        SQ 17, 0x10
        SQ 18, 0x20
        SQ 19, 0x30
        SQ 20, 0x40
        SQ 21, 0x50
        SQ 22, 0x60
        SQ 23, 0x70
        SQ 30, 0x80
        SQ 31, 0x90
        sd $4, 0xa0($sp)
        .endm
        .macro RESTORE
        LQ 16, 0x00
        LQ 17, 0x10
        LQ 18, 0x20
        LQ 19, 0x30
        LQ 20, 0x40
        LQ 21, 0x50
        LQ 22, 0x60
        LQ 23, 0x70
        LQ 30, 0x80
        LQ 31, 0x90
        addiu $sp, $sp, 0xb0
        .endm

        .section .text.stubs, "ax"

        .globl rec_hook
rec_hook:
#if defined(USB_HID) || defined(PLAY_PREVIEW)
        li $at, 0x1c
        bne $a1, $at, 7f
        nop
        lui $v0, %hi(play_preview_record)
        lw $v0, %lo(play_preview_record)($v0)
        beq $v0, $zero, 7f
        nop
        jr $ra
        nop
7:
#endif                               # FUN_001e19a0(ctx, id): EMPRESS ids 0..103 -> songlist, added -> rec_added
        sltiu $at, $a1, FIRST
        beq $at, $zero, 1f
        li $v0, 0x134
0:      .word 0x00a21818                # mult v1,a1,v0 (original word at 0x1e19a4)
        lui $v0, 0x28
        addiu $v0, $v0, -0x7490
        jr $ra
        addu $v0, $v0, $v1
1:      SAVE                            # added songs: songdb.c rec_added(ctx, id), the alias's cached record
        jal rec_added                   # (read from the records file when the alias was bound since)
        nop
        RESTORE
        jr $ra
        nop

        .globl gate_hook
gate_hook:                              # song exists: EMPRESS 0..98 present, else an added song
        SDB $v0
        sltiu $at, $a0, 99
        beq $at, $zero, 1f
        addu $at, $v0, $a0
        jr $ra
        lbu $v0, O_PRESENT($at)
1:      SLOT $v0, $a0
        xori $v0, $v0, 0xffff
        jr $ra
        sltu $v0, $zero, $v0

        .globl song_level_hook          # 0x1e3860(id, dp, difficulty): an added song's level from its summary, at most
song_level_hook:                        # 12 as there: every wheel row is asked for each frame, and its record is a file's
        sltiu $at, $a0, FIRST
        beq $at, $zero, 1f
        nop
        addiu $sp, $sp, -0x40
        j 0x1e3868
        sd $ra, 0x30($sp)
1:      SLOT $v1, $a0
        li $at, 0xffff
        beq $v1, $at, 2f
        move $v0, $zero
        sltiu $at, $a2, 5
        beq $at, $zero, 2f
        lui $at, %hi(sdb+O_SUMMARY)
        lw $at, %lo(sdb+O_SUMMARY)($at)
        sll $v0, $v1, 2
        addu $v0, $v0, $v1
        sll $v0, $v0, 2                 # SUMMARY_BYTES a slot
        addu $v0, $v0, $at
        sll $at, $a1, 2
        addu $at, $at, $a1
        addu $at, $at, $a2
        addu $v0, $v0, $at
        lb $v0, 0($v0)
        slti $at, $v0, 13
        bne $at, $zero, 2f
        nop
        li $v0, 12
2:      jr $ra
        nop

        # save getters: added song -> its dummy records; else the displaced prologue
        .macro SAVE_HOOK name, back, added
        .globl \name
\name:
        sltiu $at, $a1, FIRST
        beq $at, $zero, \added
        nop
        addiu $sp, $sp, -0x50
        j \back
        sd $ra, 0x40($sp)
        .endm
        SAVE_HOOK sv_bca0, 0x19bca8, sv_dummy
        SAVE_HOOK sv_bac0, 0x19bac8, sv_primary_style
        SAVE_HOOK sv_b8e0, 0x19b8e8, resource_derived_save_hook

sv_primary_style:                       #19bac0 takes SP/DP0/1, not game mode0..5
        beq $a2, $zero, sv_dummy
        li $at, 1
        bne $a2, $at, resource_derived_save_hook
        nop
        b sv_dummy
        li $a2, 2                     #DP's earned record category

sv_dummy:                               # saves + ((id & 0xff) - FIRST)*0x230 + (mode*5 + diff)*0x1c
                                        # (per alias id; -1 = empty row -> the spare record of 255)
        sltiu $at, $a3, 5
        beq $at, $zero, resource_derived_save_hook # invalid difficulty cannot borrow BLACK's record
        nop
        SLOT $v1, $a1
        li $at, 0xffff
        bne $v1, $at, 1f
        nop
        li $a1, -1                     # invalid/unbound handles use the spare, never an old binding
1:
        li $at, 5
        bne $a2, $at, 4f
        nop
        move $a2, $zero                 # native mode5 reads primary SP records
4:      sltiu $at, $a2, 4
        bne $at, $zero, 5f
        nop
        j resource_derived_save_hook    # no native auxiliary lamp resource for imports
        nop
5:      move $v0, $a2
        move $v1, $a3
        sll $at, $v0, 2
        addu $v0, $at, $v0
        addu $v0, $v0, $v1
        sll $at, $v0, 3
        subu $at, $at, $v0
        sll $v1, $at, 2                 # v1 = chart index * 0x1c
        andi $v0, $a1, 0xff
        addiu $v0, $v0, -FIRST
        sll $at, $v0, 9
        addu $v1, $v1, $at
        sll $at, $v0, 5
        addu $v1, $v1, $at
        sll $at, $v0, 4
        addu $v1, $v1, $at              # + song * 0x230
        SDB $v0
        lw $v0, O_SAVES($v0)
        jr $ra
        addu $v0, $v0, $v1

        # An added file's entry, {offset, size}: r = fid*12 to its address; *0x15555556 makes eight of each twelve (mod 2^32)
        .macro FILE_ENTRY r, t
        addiu \r, \r, -TAB_END
        lui \t, 0x1555
        ori \t, \t, 0x5556
        multu \r, \t
        SDB \t
        lw \t, O_FIDS(\t)
        mflo \r
        addu \r, \r, \t
        .endm
        .macro SECTORS r                # bytes to sectors
        addiu \r, \r, 2047
        srl \r, \r, 11
        .endm

        # FUN_0014ced0 at 0x14cf18: a1 = fid*12, a2 = DAT base LBA, v1 = slot record
        .globl st_hook
st_hook:
        sltiu $t0, $a1, TAB_END
        bne $t0, $zero, 1f
        nop
        FILE_ENTRY $a1, $t0
        b 2f
        nop
1:      lui $a0, 0x24
        addiu $a0, $a0, -0x3d10
        addu $a1, $a1, $a0
2:      lw $a0, 0($a1)
        addu $a0, $a2, $a0
        jr $ra
        sw $a0, 0xc($v1)

        # FUN_0014d0c0 at 0x14d15c: a2 = fid*12, v1 = queue entry + 0xc; out a3 off, a1 sectors, a0 size
        .globl ld_hook
ld_hook:
        sltiu $t1, $a2, TAB_END
        bne $t1, $zero, 1f
        nop
        FILE_ENTRY $a2, $t1
        lw $a0, 4($a2)
        move $a1, $a0
        SECTORS $a1
        b 2f
        nop
1:      lui $a0, 0x24
        addiu $a0, $a0, -0x3d10
        addu $a2, $a2, $a0
        lw $a1, 4($a2)
        lw $a0, 8($a2)
2:      lw $a3, 0($a2)
        j 0x14d190
        lw $a2, 0x10($v1)

        # FUN_00132050 at 0x132080 (replaces lw v0,0(v0)): a0 = fid, v1 = fid*12, v0 = &table[fid].sectors
        .globl mv_hook
mv_hook:
        sltiu $at, $v1, TAB_END
        bne $at, $zero, 1f
        nop
        SDB $v0
        lw $v0, O_FIDS($v0)
        sll $at, $a0, 3
        addu $v0, $v0, $at
        lw $v0, 4-FID0*8($v0)
        SECTORS $v0
        jr $ra
        nop
1:      jr $ra
        lw $v0, 0($v0)

        # ---- folders ----

        # replaces jal FUN_00213550 (a0 = ctx): build the game's folders, then count the added songs
        .globl fb_hook
fb_hook:
        SAVE
        jal 0x213550
        nop
        jal fold_lists
        ld $a0, 0xa0($sp)
        RESTORE
        jr $ra
        nop

        # replaces jal FUN_00213250 (a0 = ctx): the game's BEGINNER list, then the added songs with a BEGINNER chart
        .globl bb_hook
bb_hook:
        SAVE
        jal 0x213250
        nop
        jal fold_beginner
        ld $a0, 0xa0($sp)
        RESTORE
        jr $ra
        nop

        # A hooked routine from its start: the two words the hook took, then the rest
        .macro GSM_BODY name, word0, word1, resume
        .globl \name
\name:
        .word \word0, \word1
        j \resume
        nop
        .endm

        # C call keeping the game's 128-bit s registers (the C code saves 64 bits)
        .macro CCALL name, fn
        .globl \name
\name:
        SAVE
        jal \fn
        nop
        RESTORE
        jr $ra
        nop
        .endm
        CCALL ft_hook, fold_total       # display/stat counts: complete canonical folder
        CCALL fc_hook, fold_count       # thunk 0x2113b0 (folder song count: ctx, id, diff)
        CCALL fl_hook, fold_lamp        # thunk 0x210d70 (folder lamp: ctx, id, diff)
        CCALL fl_open_hook, fold_lamp_open      # 0x190074 (the opened folder's lamp)
        CCALL records_bar_hook, records_bar     # 0x165960 (the list's bar: screen, cursor, rows)
        CCALL records_notes_hook, records_notes # 0x1e36e0 (most EX SCORE of a row: song, dp, difficulty)
        CCALL fo_hook, fold_copy        # thunk 0x2113c0 (open folder: ctx, id, diff, songs out, diffs out = t0)
        CCALL window_random_hook, song_window_random
        CCALL score_lamp_hook, score_lamp       # 0x22b1cc (record, x, y, opacity)

        # MUSIC NUMBER: s2 holds the original interpolated value, s4 the
        # animation params. Keep native <=999 rendering and its interpolation.
        .globl song_count_hook
song_count_hook:
        slti $at, $18, 1000
        bne $at, $zero, 1f
        nop
        SAVE
        move $4, $20
        jal song_count_wide
        move $5, $18
        RESTORE
        j 0x193b0c
        nop
1:      ori $3, $3, 0x851f
        j 0x193a3c
        mult $3, $18

        # Song select's variable sprites (0x190860; its second word runs as the jump's delay slot).
        GSM_BODY select_draw_body, 0x27bdffc0, 0x2403001e, 0x190868
        .globl select_draw_hook
select_draw_hook:
        SAVE
        jal select_draw
        nop
        ld $4, 0xa0($sp)
        RESTORE
        beq $2, $zero, 1f
        li $3, 0x1e
        jr $ra
        move $2, $zero
1:
        j 0x190868
        addiu $sp, $sp, -0x40

        # CUSTOMIZE, 0x15b490: what the callback $4 of the scene $19 shows; $16 is the place in the list for 152 to 311 (ch_cell, custom_choices.c),
        # 30 is the lane cover at the side, which in OMNIMIX may be an imported one (ch_cover)
        .globl list_cell_hook
list_cell_hook:
        addiu $1, $4, -152
        sltiu $1, $1, 160
        bne $1, $zero, 2f
        li $1, 30
        bne $4, $1, 1f
        lui $1, %hi(skin + 148)
        lw $1, %lo(skin + 148)($1)
        bne $1, $zero, 1f
        nop
        jal ch_cover
        move $4, $19
        j 0x15b984
        move $17, $2
2:      move $4, $19
        jal ch_cell
        move $5, $16
        move $16, $2
        lw $4, 0($18)
1:      sll $2, $4, 2
        j 0x15b498
        lui $3, 0x26

        # The variable sprites after a song was chosen (0x190180).
        GSM_BODY decide_draw_body, 0x27bdff80, 0xffbf0060, 0x190188
        .globl decide_draw_hook
decide_draw_hook:
        SAVE
        jal decide_draw
        nop
        ld $4, 0xa0($sp)
        RESTORE
        beq $2, $zero, decide_draw_body
        nop
        jr $ra
        move $2, $zero

        # The 3D background's drawing (0x14abe0): SIRIUS's club, else EMPRESS's own.
        GSM_BODY club_body, 0x27bdffd0, 0xffbf0020, 0x14abe8
        .globl club_hook
club_hook:
        SAVE
        jal club_draw
        nop
        beq $2, $zero, 1f
        nop
        RESTORE
        jr $ra
        nop
1:      RESTORE
        j club_body
        nop

        # The 3D behind mode select (0x14b0d0) and the records (0x14b540): in an arcade's look its own or none.
        .macro SIRIUS_3D name, body, resume, instead:vararg
        GSM_BODY \body, 0x27bdffd0, 0xffbf0020, \resume
        .globl \name
\name:
        lui $2, %hi(skin+140)           # menu_look
        lw $2, %lo(skin+140)($2)
        beqz $2, \body
        nop
        \instead
        nop
        .endm
        SIRIUS_3D globe_hook, globe_body, 0x14b0d8, j globe_draw
        SIRIUS_3D rings_hook, rings_body, 0x14b548, j globe_draw
globe_draw:
        SAVE
        jal club_draw
        nop
        RESTORE
        jr $ra
        nop

        .macro LIFT_STEP hidden, sudden, instead:vararg
        addiu $sp, $sp, -0x10
        sd $ra, 0($sp)
        move $4, \hidden
        jal lift_step
        move $5, \sudden
        ld $ra, 0($sp)
        bgez $2, 1f
        addiu $sp, $sp, 0x10
        jr $ra
        \instead
1:      andi \hidden, $2, 0xffff
        srl \sudden, $2, 16
        .endm
        .macro LIFT_PANEL name, chosen, back       # $17 whether it is lit
        .globl \name
\name:
        move $4, $18
        jal 0x1d9430
        li $5, 3
        beqz $2, 1f
        sltiu $19, $17, 1
        lui $1, 0x12e
        ori $1, $1, 96
        j \chosen
        addu $19, $19, $1
1:      move $4, $18
        jal 0x1d9430
        li $5, 1
        j \back
        nop
        .endm
        .macro TRAINING_COVER name, kind           # $3 four times the row
        .globl \name
\name:
        addiu $sp, $sp, -0x10
        sd $ra, 0($sp)
        srl $4, $3, 2
        jal training_cover
        li $5, \kind
        ld $ra, 0($sp)
        move $3, $0
        jr $ra
        addiu $sp, $sp, 0x10
        .endm

        # Song select's option windows slide to the middle of the screen, x 468 instead of 292, when only one is shown: where
        # the game reads their x (0x2093a0 with the record's address in v1, 0x20a0b8 in v0). ReMOD puts x back
        # to 0 as its own page comes in from the same side: then on to the other side, in front of that page. EMPRESS's stay.
        .macro WINDOW_X name, record, x
        .globl \name
\name:
        lui $8, %hi(skin + 140)
        lw $8, %lo(skin + 140)($8)
        lw $12, 0x28(\record)           # 12: it has slid in
        beqz $8, 3f
        lw \x, 0x20(\record)
        lui $8, 0x7b
        lw $9, -0x6810($8)              # 0x7a97f0: which windows are shown
        lw $10, -0x680c($8)
        beqz $9, 1f
        slti $12, $12, 12
        bnez $10, 3f
1:      sll $11, \x, 1
        bnez $12, 2f
        li $9, 618                      # 176 / 292 of 1024
        addu \x, \x, $11
        li $11, 468 + 3 * 292
        b 3f
        subu \x, $11, \x
2:      mult \x, $9
        mflo $11
        sra $11, $11, 10
        addu \x, \x, $11
3:      jr $ra
        .endm
        WINDOW_X option_window_hook, $3, $3
        nop
        WINDOW_X option_keys_hook, $2, $17
        addiu $17, $17, -292

        # The key window after its frame (0x20a60c: jal 0x1d9730, the start of the names): option_keys draws the rest up to the
        # lights of the keys held (0x20ab0c), or the game as ever.
        .globl option_names_hook
option_names_hook:
        addiu $sp, $sp, -0x10
        sd $ra, 0($sp)
        lw $4, 0xec($sp)                # 0xdc: the window
        move $5, $23
        jal option_keys
        move $6, $21
        ld $ra, 0($sp)
        bnez $2, 1f
        addiu $sp, $sp, 0x10
        j 0x1d9730
        nop
1:      move $17, $23
        j 0x20ab0c
        addiu $16, $sp, 0x150

        # LIFT among the choices (option_keys.c, lift_step to training_cover)
        .globl lift_key_hook
lift_key_hook:                          # $2 and $18 SUDDEN, $19 HIDDEN, $17 whether a cover is chosen
        move $18, $2
        LIFT_STEP $19, $18, nop
        sltu $17, $0, $2
        j 0x20ce5c
        nop
        .globl training_step_hook
training_step_hook:                     # $17 HIDDEN, $16 SUDDEN
        LIFT_STEP $17, $16, lui $6, 0x26
        j 0x1b9900
        nop

        .globl lift_cell_hook
lift_cell_hook:                         # $2 HIDDEN
        li $8, 2
        bne $2, $8, 1f
        li $8, 3
        j 0x209d84
        nop
1:      bne $2, $8, 2f
        nop
        jal lift_cell
        nop
        beqz $2, 2f
        move $5, $2
        lw $3, 0($17)
        j 0x209d90
        li $8, 2                        # the blend, as for her own
2:      j 0x209a68
        nop

        .globl lift_name_hook
lift_name_hook:                         # as lift_cell_hook; $19 points to HIDDEN
        lw $2, 0($19)
        li $8, 3
        bne $2, $8, 1f
        li $8, 2
        jal lift_name
        nop
        beqz $2, 2f
        move $5, $2
        lw $6, 0($18)
        j 0x20aabc
        li $8, 2
1:      bne $2, $8, 2f
        nop
        j 0x20aab0
        nop
2:      j 0x20a788
        nop

        LIFT_PANEL lift_panel_hook, 0x1906e8, 0x190490
        LIFT_PANEL lift_panel2_hook, 0x222bc8, 0x222970

        .globl training_row_hook
training_row_hook:                      # $16 HIDDEN; its row in the tables: 7 LIFT, 8 with SUD+
        addiu $sp, $sp, -0x10
        sd $ra, 0($sp)
        jal 0x1ce3c0
        nop
        li $1, 3
        bne $16, $1, 1f
        sltu $1, $0, $2
        addiu $17, $1, 7
1:      ld $ra, 0($sp)
        jr $ra
        addiu $sp, $sp, 0x10

        TRAINING_COVER training_wide_hook, 0
        TRAINING_COVER training_small_hook, 1
        TRAINING_COVER training_now_hook, 2

        # A chart just loaded, before the game counts its notes (0x13cdf0: jal 0x13cb50)
        .globl legacy_chart_hook
legacy_chart_hook:
        addiu $sp, $sp, -0x10
        sd $ra, 0($sp)
        jal legacy_chart
        lw $4, -0x7b2c($gp)
        ld $ra, 0($sp)
        j 0x13cb50
        addiu $sp, $sp, 0x10

        .macro LEGACY_COUNTS name, asked
        .globl \name
\name:
        addiu $sp, $sp, -0x10
        sd $ra, 0($sp)
        jal \asked
        nop
        jal legacy_counts
        move $4, $2
        ld $ra, 0($sp)
        jr $ra
        addiu $sp, $sp, 0x10
        .endm
        LEGACY_COUNTS legacy_record_hook, 0x175f30
        LEGACY_COUNTS legacy_lamp_hook, 0x178c10

        # `Was a side ($4) helped?`, which the game asks for a song's lamp and record: ASSIST CLEAR at most, no score
        .globl legacy_assist_hook
legacy_assist_hook:
        addiu $sp, $sp, -0x10
        sd $ra, 0($sp)
        jal 0x205880
        nop
        jal legacy_assist
        move $4, $2
        ld $ra, 0($sp)
        jr $ra
        addiu $sp, $sp, 0x10

        # What is chosen in song select's option windows: drawn by the game (or by ReMOD's panel), then turned by option_lit
        .macro OPTION_LIT name, draw
        .globl \name
\name:
        addiu $sp, $sp, -0x20
        sd $ra, 0x10($sp)
        lui $2, 0x2b
        lw $2, -0x2fc0($2)              # 0x2ad040: where the game's drawing list goes on
        jal \draw
        sw $2, 0($sp)
        jal option_lit
        lw $4, 0($sp)
        ld $ra, 0x10($sp)
        jr $ra
        addiu $sp, $sp, 0x20
        .endm
        OPTION_LIT option_lit_hook, 0x131270
        OPTION_LIT option_lit_panel, 0xe0400

        # The menu of FREE: SIRIUS's club behind it. Its loading (0x16c924) and every frame (0x16c6fc).
        .globl free_load_hook
free_load_hook:
        SAVE
        jal 0x155c40
        nop
        jal free_model
        nop
        RESTORE
        jr $ra
        nop
        .macro FRAME_HOOK name, first
        .globl \name
\name:
        SAVE
        move $16, $5
        move $17, $6
        jal \first
        nop
        move $5, $16
        move $6, $17
        ld $4, 0xa0($sp)
        RESTORE
        j 0x1559e0
        nop
        .endm
        FRAME_HOOK free_frame_hook, free_background
        FRAME_HOOK mode_frame_hook, mode_wheel          # 0x15abbc

        # Where mode select asks which mode is chosen (row % 13): at the sum, with the division in the delay slot, whose remainder is
        # the mode's number instead (select_badges.c)
        .globl mode_hook
mode_hook:
        mfhi $at
        lui $at, %hi(mode_now)
        lw $at, %lo(mode_now)($at)
        nop
        jr $ra
        mthi $at

        # The song wheel's two row routines (wheel, row, difficulty, ?, x, y, ...): the first has its scale in t2 and t3 and
        # its opacity on the stack, the second only an opacity, in t2.
        .macro ROW_AT y, level
        lui \y, %hi(row_at)
        lw \level, %lo(row_at + 4)(\y)
        lw \y, %lo(row_at)(\y)
        .endm
        .macro ROW_HOOK name, back, opacity, height, shown, keep
        .globl \name
\name:
        addiu $sp, $sp, -0x40
        sd $5, 0x00($sp)
        sd $6, 0x08($sp)
        sd $7, 0x10($sp)
        sd $8, 0x18($sp)
        sd $9, 0x20($sp)
        sd $10, 0x28($sp)
        sd $11, 0x30($sp)
        move $7, $8
        move $8, $9
        \opacity
        \height
        SAVE
        jal select_row
        nop
        ld $4, 0xa0($sp)
        RESTORE
        ld $5, 0x00($sp)
        ld $6, 0x08($sp)
        ld $7, 0x10($sp)
        move $8, $2                     # its x
        ld $10, 0x28($sp)
        ld $11, 0x30($sp)
        ROW_AT $9, \shown
        \keep
        addiu $sp, $sp, 0x40
        \back
        .endm
        .macro ROW_BACK_A
        addiu $sp, $sp, -0x120
        j 0x1dcd18
        move $2, $5
        .endm
        .macro ROW_BACK_B
        addiu $sp, $sp, -0xd0
        j 0x1dd2d8
        sd $ra, 0xb0($sp)
        .endm
        ROW_HOOK row_a_hook, ROW_BACK_A, "lw $9, 0x40($sp)", "move $10, $11", $3, "sd $3, 0x40($sp)"
        ROW_HOOK row_b_hook, ROW_BACK_B, "move $9, $10", "li $10, 100", $10, "nop"

        # The long bars under the wheel's rows (0x1de550: wheel, x, y, opacity, ?): where the rows are.
        .globl row_bar_hook
row_bar_hook:
        addiu $sp, $sp, -0x20
        sd $6, 0x00($sp)
        sd $7, 0x08($sp)
        sd $8, 0x10($sp)
        SAVE
        jal row_bar
        nop
        ld $4, 0xa0($sp)
        RESTORE
        move $5, $2
        ROW_AT $6, $7
        ld $8, 0x10($sp)
        addiu $sp, $sp, 0x20
        addiu $sp, $sp, -0xa0
        j 0x1de558
        li $2, 0x32

        # What the list of folders draws for a row: a bar and its name (?, x, y, ..), a lamp (?, ?, x, y, ..).
        .macro FOLDER_HOOK name, draw, x, y, level
        .globl \name
\name:
        addiu $sp, $sp, -0x40
        sd $4, 0x00($sp)
        sd $5, 0x08($sp)
        sd $6, 0x10($sp)
        sd $7, 0x18($sp)
        sd $8, 0x20($sp)
        sd $9, 0x28($sp)
        sd $10, 0x30($sp)
        sd $11, 0x38($sp)
        move $1, \level
        move $4, \x
        move $5, \y
        move $6, $31
        move $7, $1
        SAVE
        jal folder_x
        nop
        RESTORE
        ld $4, 0x00($sp)
        ld $5, 0x08($sp)
        ld $6, 0x10($sp)
        ld $7, 0x18($sp)
        ld $8, 0x20($sp)
        ld $9, 0x28($sp)
        ld $10, 0x30($sp)
        ld $11, 0x38($sp)
        move \x, $2
        ROW_AT \y, \level
        j \draw
        addiu $sp, $sp, 0x40
        .endm
        FOLDER_HOOK folder_bar_hook, 0x1df410, $5, $6, $7
        FOLDER_HOOK folder_opening_hook, 0x1df230, $5, $6, $9
        FOLDER_HOOK folder_lamp_hook, 0x1e0050, $6, $7, $8
        FOLDER_HOOK folder_lamp_opening_hook, 0x1df550, $6, $7, $10

        # The marker on the wheel's scroll bar (0x194824: jal 0x12fdd0, y in a2): on Resort Anthem's arc, 313 px, x 602 at
        # its middle, y 239.
        .globl scroll_marker_hook
scroll_marker_hook:
        lui $2, %hi(event_inside)      # PARALLEL ROTATION has no scroll bar
        lw $2, %lo(event_inside)($2)
        beq $2, $zero, 2f
        nop
        jr $ra
        nop
2:
        lui $2, %hi(skin + 148)
        lw $2, %lo(skin + 148)($2)
        li $3, 3                        # GAME_LINCLE
        bne $2, $3, 3f
        nop
        j lincle_marker                 # select_badges.c
        nop
3:
        lui $2, %hi(skin + 140)
        lw $2, %lo(skin + 140)($2)
        li $3, 2
        bne $2, $3, 1f
        addiu $2, $6, 11 - 239
        mult $2, $2
        mflo $2                         # d squared
        li $3, 105                      # 65536 / (2 * 313)
        mult $2, $3
        mflo $5
        srl $5, $5, 16
        mult $5, $5
        mflo $5
        addu $2, $2, $5
        mult $2, $3
        mflo $2
        srl $2, $2, 16
        addiu $5, $2, 602 - 8
1:      j 0x12fdd0
        nop

        # Synchronize the scene cursor before native selection/input update.
        # Original prologue: addiu sp,-0x70; sd ra,0x60(sp).
        .globl window_update_hook
window_update_hook:
        # One full-width adapter owns both modal and alias synchronization.
        j menu_update_hook
        nop

        # TRAINING's and RECORDS' screens before they are drawn: the reader of their list, then the two displaced words
        .macro LIST_SCENE name, word0, word1, resume
        .globl \name
\name:
        SAVE
        sd $5, 0xa8($sp)
        addiu $sp, $sp, -0x10
        jal list_scene
        sd $6, 0($sp)
        ld $6, 0($sp)
        addiu $sp, $sp, 0x10
        ld $4, 0xa0($sp)
        ld $5, 0xa8($sp)
        RESTORE
        .word \word0, \word1
        j \resume
        nop
        .endm
        LIST_SCENE records_scene_hook, 0x27bdffc0, 0xffbf0030, 0x1674c8
        LIST_SCENE training_scene_hook, 0x27bdffb0, 0x24020005, 0x1b5de8
        LIST_SCENE editor_scene_hook, 0x27bdffc0, 0x24020005, 0x1b26a8

        # Before drawing the music-select wheel, move the bounded byte window
        # around the current stable row. Other wheel instances pass through.
        .globl window_tick_hook
window_tick_hook:
        SAVE
        sd $5, 0xa8($sp)
        jal song_window_tick
        nop
        ld $4, 0xa0($sp)
        ld $5, 0xa8($sp)
        RESTORE
        addiu $sp, $sp, -0x60
        j 0x1db4f8
        sd $ra, 0x50($sp)
        # FUN_00135720 (draw sprite: a0 container, a1 sprite, a2 params) = `j draw_hook ; nop`: title slots
        # (containers 0x12a..0x12d) are checked by spr_draw first, then the two displaced instructions
        .globl draw_hook
draw_hook:
        addiu $at, $a0, -0x12a
        sltiu $at, $at, 4
        beq $at, $zero, 1f
        nop
        SAVE
        sd $a1, 0xa8($sp)
        addiu $sp, $sp, -0x10
        sd $a2, 0($sp)
        jal spr_draw
        sd $a3, 8($sp)
        ld $a2, 0($sp)
        ld $a3, 8($sp)
        addiu $sp, $sp, 0x10
        ld $a0, 0xa0($sp)
        ld $a1, 0xa8($sp)
        RESTORE
1:      lui $v1, 0x2b
        lw $v1, -0x2fd0($v1)            # lw v1,-0x7bc0(gp) = 0x2ad030
        j 0x135728
        lui $8, 0x35                    # $8: the game's t0 (n32 names $t0 = $12)

        # FUN_00135670 (draw sprite at a rect: a0 container, a1 sprite, a2 rect, a3 params) = `j rdraw_hook ; nop`:
        # the third draw entry, which the stage intro uses for the title, genre and artist. As in draw_hook an added
        # song's title sprite is made resident first; then, as in info_hook, a container that is not loaded draws
        # nothing (the game read its rect table through a null pointer there, every frame, and drew no title).
        # 0x1fe85c / 0x1fea64 (combo number, digits placed at position * 16) = `jal combo_step_hook`:
        # a judgement skin's digits are as wide as its art (judge_skins.py), so they are spaced by its own steps,
        # one byte per digit count (skin.combo_step byte n-1, s4 = n, 1-4 at both sites; launcher
        # judge_skin_build); 0 keeps the game's 16. The delay slot's `move a0,s1` runs first; ra is saved by the
        # native function, which calls again right after. Uses only $1, v1 and HI/LO (rewritten before use).
        .globl combo_step_hook
combo_step_hook:
        lui $1, %hi(skin+96)
        lw $1, %lo(skin+96)($1)
        bnez $1, 1f
        nop
        jr $ra
        sll $3, $3, 4
1:      lui $1, %hi(skin+95)
        addu $1, $1, $20
        lbu $1, %lo(skin+95)($1)
        mult $3, $1
        mflo $3
        jr $ra
        nop

        .globl rdraw_hook
rdraw_hook:
        addiu $at, $a0, -0x12a
        sltiu $at, $at, 4
        beq $at, $zero, 1f
        nop
        SAVE
        sd $a1, 0xa8($sp)
        addiu $sp, $sp, -0x10
        sd $a2, 0($sp)
        jal spr_draw
        sd $a3, 8($sp)
        ld $a2, 0($sp)
        ld $a3, 8($sp)
        addiu $sp, $sp, 0x10
        ld $a0, 0xa0($sp)
        ld $a1, 0xa8($sp)
        RESTORE
1:      lui $10, 0x2b
        lw $10, -0x2fd0($10)            # loaded containers: lw v1,-0x7bc0(gp) = 0x2ad030
        lui $9, 0x35
        addiu $9, $9, -0x5580           # 0x34aa80, 0x228 bytes each, +0x210 data1 index
        move $8, $zero
3:      slt $at, $8, $10
        beq $at, $zero, 4f
        nop
        lw $3, 0x210($9)
        beq $3, $4, 5f
        nop
        addiu $8, $8, 1
        addiu $9, $9, 0x228
        b 3b
        nop
5:      addiu $sp, $sp, -32             # the two displaced instructions, then the game's own search and draw
        j 0x135678
        lui $11, 0x35                   # the game's t3
4:      jr $ra
        nop

        # FUN_00135770 (sprite rect: a0 container, a1 sprite, a2 out x, y, w, h) = `j info_hook ; nop`: an added
        # song's title sprite is made resident first, as before a draw (draw_hook). The stage intro (FUN_00222640)
        # measures the big title, genre and artist once, through FUN_0012fe80, before anything draws them: with
        # the sprite not resident its rect is 0x0, so the intro showed no title, genre or artist for added songs.
        .globl info_hook
info_hook:
        addiu $at, $a0, -0x12a
        sltiu $at, $at, 4
        beq $at, $zero, 1f
        nop
        SAVE
        sd $a1, 0xa8($sp)
        addiu $sp, $sp, -0x10
        sd $a2, 0($sp)
        jal spr_draw
        sd $a3, 8($sp)
        ld $a2, 0($sp)
        ld $a3, 8($sp)
        addiu $sp, $sp, 0x10
        ld $a0, 0xa0($sp)
        ld $a1, 0xa8($sp)
        RESTORE
        # the game's search of its loaded containers (0x135770..0x1357ac), with one change: a container that is not
        # loaded gives an empty rect instead of a read through a null pointer (the game crashed there when an added
        # song started, rect of container a0, sprite a1; both are kept in info_miss for a debugger)
1:      lui $7, 0x2b
        lw $7, -0x2fd0($7)              # loaded containers: lw a3,-0x7bc0(gp) = 0x2ad030
        lui $9, 0x35
        addiu $9, $9, -0x5580           # 0x34aa80, 0x228 bytes each, +0x210 data1 index, +0x214 rect table
        move $8, $zero
3:      slt $at, $8, $7
        beq $at, $zero, 4f
        nop
        lw $3, 0x210($9)
        beq $3, $4, 5f
        nop
        addiu $8, $8, 1
        addiu $9, $9, 0x228
        b 3b
        nop
5:      j 0x1357b0                      # the game's copy of rect a1 from table v1
        lw $3, 0x214($9)
4:      lui $at, %hi(info_miss)
        sw $4, %lo(info_miss)($at)
        addiu $at, $at, %lo(info_miss)
        sw $5, 4($at)
        sh $zero, 0($6)
        sh $zero, 2($6)
        sh $zero, 4($6)
        jr $ra
        sh $zero, 6($6)

        .pushsection .data
        .globl info_miss
info_miss:
        .word -1, -1
        .popsection

        # FUN_00135540 (sprite draw of every path: a0 = loaded container entry (+0x210 data1 index, +0x214 rect
        # table), a1 = the sprite's rect, a2 params) = `j tint_hook ; nop`: lane sprites of the skins #67..#72 are
        # drawn with the Skin settings tint (cur_tint, read by FUN_00139200's colour loads) around a call of the body;
        # the skin layouts draw lanes both through their callbacks (#67) and as plain anim elements (#69)
        .globl tint_hook
tint_hook:
        lw $1, 0x210($4)
        li $3, 146
        beq $1, $3, 6f
        li $3, 183
        bne $1, $3, 7f
        nop
6:      lui $3, %hi(skin + 20)
        lw $3, %lo(skin + 20)($3)
        addiu $3, $3, -2
        bne $3, $zero, 7f
        nop
        SAVE
        jal eighth_sprite_draw
        nop
        RESTORE
        jr $ra
        nop
7:
        addiu $1, $1, -67
        sltiu $3, $1, 42
        beq $3, $zero, 8f
        lw $3, 0x214($4)
        subu $3, $5, $3
        sra $3, $3, 3                   # sprite index
        lui $2, %hi(lane_spr)
        addiu $2, $2, %lo(lane_spr)
        addu $2, $2, $1
        lbu $2, 0($2)
        bne $2, $3, 8f
        nop
        SAVE                            # lane sprite: songdb.c lane_draw(entry, rect, params, skin index)
        jal lane_draw
        move $7, $1
        RESTORE
        jr $ra
        nop
8:      addiu $sp, $sp, -0x20           # not a lane: the displaced prologue, on into the body
        j 0x135548
        sd $ra, 0($sp)
        .globl tint_body                # the original FUN_00135540 (lane_draw calls it per piece)
tint_body:
        addiu $sp, $sp, -0x20
        j 0x135548
        sd $ra, 0($sp)

        # Original geometry setup first, then apply an optional layout-specific
        # frame pack before FUN_001fac80 queues the frame container.
        .globl frame_setup_hook
frame_setup_hook:
        SAVE
        jal frame_geometry
        nop
        ld $4, 0xa0($sp)
        jal frame_select
        nop
        RESTORE
        jr $ra
        nop

        # Imported root callback100 draws original CS8 numbers/gauge/labels.
        .globl eighth_callback_hook
eighth_callback_hook:
        lw $1, 0($4)
        li $2, 100
        bne $1, $2, 1f
        nop
        SAVE
        jal eighth_hud
        nop
        RESTORE
        jr $ra
        nop
1:      j fhs_hud1_hook
        nop

        .macro EIGHTH_CHECK fallback
        lui $2, %hi(skin + 20)
        lw $2, %lo(skin + 20)($2)
        addiu $2, $2, -2
        bne $2, $zero, \fallback
        nop
        lui $2, 0x2b
        lw $2, -0x2a18($2)
        beq $2, $zero, \fallback
        nop
        lw $2, 0($2)
        addiu $2, $2, -2
        bne $2, $zero, \fallback
        nop
        .endm

        # The hit timer still runs in EMPRESS; only its requested art/time
        # changes to the original CS8 blue burst (native indices advance2/tick).
        # The judgement line (0x1fb404, 0x1fb554: `jal 0x131390`, $6 its y, $21 the side; layout 3 is 2P's alone) on LIFT's height
        .globl judge_line_hook
judge_line_hook:
        lw $7,-0x7608($28)
        lw $7,0($7)
        xori $7,$7,3
        sltiu $7,$7,1
        or $7,$7,$21
        sll $7,$7,2
        lui $1,%hi(lift_y)
        addu $1,$1,$7
        lw $7,%lo(lift_y)($1)
        j 0x131390
        subu $6,$6,$7

        .globl eighth_bomb_hook
eighth_bomb_hook:
        EIGHTH_CHECK 1f
        lui $4, 69
        ori $4, $4, E8_BOMB
        sra $5, $5, 1
1:      SAVE
        addiu $sp,$sp,-64
        sd $4,0($sp)
        sd $5,8($sp)
        sd $6,16($sp)
        sd $7,24($sp)
        sd $8,32($sp)
        sd $9,40($sp)
        sd $10,48($sp)
        sd $11,56($sp)
        move $6,$4
        move $7,$5
        move $4,$20                    # native explosion outer field
        jal ca_bomb_map
        move $5,$19                    # native explosion lane
        move $12,$2
        ld $6,16($sp)
        ld $7,24($sp)
        ld $8,32($sp)
        ld $9,40($sp)
        ld $10,48($sp)
        ld $11,56($sp)
        addiu $sp,$sp,64
        RESTORE
        sll $4,$12,0
        dsrl32 $5,$12,0
        sll $12,$20,5
        lui $1,%hi(skin + 24)
        addiu $1,$1,%lo(skin + 24)
        addu $1,$1,$12
        lw $8,28($1)                   # explosion scale, owner-routed
        move $9,$8
        srl $12,$4,16
        sltiu $12,$12,463
        bne $12,$zero,2f
        nop
        lui $1,0x2b
        lw $1,-0x2a18($1)
        lbu $1,5($1)
        beq $1,$zero,2f
        nop
        sll $12,$8,1
        addu $8,$8,$12
        sra $8,$8,2                    # native narrow effect width
2:
#ifdef PLAY_LIFT
        sll $12,$20,2
        lui $1,%hi(lift_y)
        addiu $1,$1,%lo(lift_y)
        addu $1,$1,$12
        lw $12,0($1)
        subu $7,$7,$12
#endif
        j 0x12fae0
        nop

        # RED's separately spawned particles keep the same origin/lifetime.
        # Scale their destination displacement and sprite size at creation;
        # native random generation, clipping, easing and model worker stay.
        .globl ca_particle_hook
ca_particle_hook:
#ifdef PLAY_LIFT
        lui $1,%hi(lift_particle_y)
        lw $12,%lo(lift_particle_y)($1)
        subu $7,$7,$12
        subu $9,$9,$12
#endif
        lui $1,%hi(ca_particle_scale)
        lw $12,%lo(ca_particle_scale)($1)
        addiu $13,$zero,100
        beq $12,$13,1f
        nop
        subu $14,$8,$6
        mult $14,$12
        mflo $14
        div $zero,$14,$13
        mflo $14
        addu $8,$6,$14
        subu $14,$9,$7
        mult $14,$12
        mflo $14
        div $zero,$14,$13
        mflo $14
        addu $9,$7,$14
        mult $10,$12
        mflo $14
        div $zero,$14,$13
        mflo $10
1:      j 0x20fb50
        nop

        # Suppress the EMPRESS turntable emblem; CS8's original disc is already
        # in the frame artwork; eighth_hud draws its original input ring.
        .globl eighth_turntable_hook
eighth_turntable_hook:
        lui $2, %hi(arcade_frame_on)
        lw $2, %lo(arcade_frame_on)($2)
        bne $2, $zero, 2f
        nop
        EIGHTH_CHECK 1f
2:      jr $ra
        nop
1:      j 0x1fb650
        nop

        # Its place (object, x, y; $16 = the layout): the older arcades' wide frames
        # (older_frames.py) have the turntable three pixels nearer to the keys; in double play it is where EMPRESS's is.
        .globl older_disc_hook
older_disc_hook:
        lui $2, %hi(skin + 20)
        lw $2, %lo(skin + 20)($2)
        sltiu $2, $2, 4
        bne $2, $zero, 9f
        addiu $3, $16, -2
        beq $3, $zero, 8f
        li $2, 1
        bne $3, $2, 9f
        nop
        b 9f
        addiu $5, $5, -3
8:      addiu $5, $5, 3
9:      j 0x131390
        nop

        # The native top-to-bottom timer is independent of the frame root.
        # CS8 already draws its horizontal source timer beside the gauge.
        .globl eighth_progress_hook
eighth_progress_hook:
        lui $2, %hi(arcade_frame_on)
        lw $2, %lo(arcade_frame_on)($2)
        bne $2, $zero, 2f
        nop
        EIGHTH_CHECK 1f
2:      jr $ra
        nop
1:      j 0x1ff7d0
        nop

        # Animation entry (container,animation,frame,flags,params): replace
        # native-only completion/start/fail programs with an empty program, before resolving
        # the animation graph. Beams keep native timing + launcher length.
        .globl eighth_anim_hook
eighth_anim_hook:
        li $2, 146
        bne $4, $2, 9f
        nop
        EIGHTH_CHECK 9f
        li $2, 1
        beq $5, $2, 1f
        li $2, 2
        beq $5, $2, 2f
        li $2, 3
        beq $5, $2, 3f
        li $2, 20
        bne $5, $2, 9f
        nop
        b 8f
        li $5, E8_EMPTY
1:      b 8f
        li $5, E8_EMPTY
2:      b 8f
        li $5, E8_EMPTY
3:      li $5, E8_EMPTY
8:      li $4, 69
9:      addiu $sp, $sp, -0x40
        j 0x135218
        lui $3, 0x35

        # Only reached by FUN_001f65d0's layout2 case. Keep native counter
        # strings/font/values; x420 clears the source gauge housing (ends416).
        # v0 is overwritten at the return site; all other live registers stay.
        .globl judge_pos_hook
judge_pos_hook:
        li $20, 388
        lui $2, %hi(skin + 20)
        lw $2, %lo(skin + 20)($2)
        addiu $2, $2, -2
        bne $2, $zero, 1f
        nop
        li $20, 420
1:      j 0x1f66f4
        nop

        # keybeam draws in FUN_001fe040 (`jal FUN_0012fae0` at 0x1fe284 keys / 0x1fe3ec turntable; a3 = y): the
        # beam anims grow from their top (y 0x41), so a shorter keybeam (zoomY < 100) is moved down by
        # skin.beam_dy = 256 * (1 - length) to keep its end on the judge line
        # The arcade's beams (beam_art, customize_assets.c; release/lane_beams.py) have their own length, and a held key
        # shows the third tick after its press, where EMPRESS holds the second: $19 = its counter's place, $23 = the
        # held keys, $20 = where this key's bit is. What nobody holds, auto play and the turntable, runs through.
        .globl beam_hook
beam_hook:
        li $2,4
        bne $5,$2,3f
        move $15,$0
        lw $15,0($20)
        and $15,$15,$23
3:
        andi $14,$21,1                 # key 0-6: white, blue, white ..
        addiu $14,$14,1
        b 1f
        sll $12,$fp,5                  # native key loop field
        .globl beam_scratch_hook
beam_scratch_hook:
        move $14,$0
        move $15,$0
        sll $12,$18,5                  # native scratch loop field
1:
        sll $14,$14,4
        srl $1,$12,1
        addu $14,$14,$1
        addu $14,$14,$12               # 48 for a field, 16 for a kind of lane
        lui $1,%hi(beam_art)
        addiu $1,$1,%lo(beam_art)
        addu $14,$14,$1
        lui $1,%hi(skin + 24 + 12)
        addiu $1,$1,%lo(skin + 24 + 12)
        addu $24,$1,$12                # EMPRESS's: y shift and zoomY of the field
        lw $13,0($14)
        beqz $13,2f
        nop
        move $4,$13
        lw $8,4($14)
        addiu $24,$14,8
        beqz $15,2f
        nop
        li $5,5
        sw $5,0x110($19)
2:
#ifdef PLAY_LIFT
        srl $13,$12,3
        lui $1,%hi(lift_y)
        addiu $1,$1,%lo(lift_y)
        addu $1,$1,$13
        lw $13,0($1)
        subu $7,$7,$13
#endif
        lw $12,0($24)
        lw $9,4($24)                   # independently selected zoomY
        j 0x12fae0
        addu $7,$7,$12

        # note drawer FUN_001e6f50: `jal FUN_0012fdd0` (0x1e757c; a0 handle, a2 = $6 y, t0 = $8 zoomY = 100,
        # t2 = $10 pivotY = h / 2, v0 = $2 still the sprite height h) -> note_hook: Skin settings note height for the
        # note containers #109 (SP) / #146 (wide): the game's sprites get skin.note_zoom, note skin sprites
        # (index >= skin_first) skin.note_zoom_skin, measure lines (613 / 614) stay as they are. Notes grow upwards
        # from their bottom (pivot h, y + 3 = where the game's 6-row note with pivot 3 ends: on the measure line)
        .globl note_hook
note_hook:
#ifdef PLAY_LIFT
        sll $12,$17,2
        lui $1,%hi(lift_y)
        addiu $1,$1,%lo(lift_y)
        addu $1,$1,$12
        lw $12,0($1)
        subu $6,$6,$12
#endif
#ifdef HOLDS
        # hold heads / tails: holds_note_hook draws caps and body itself and returns 1 (skip the native
        # draw, back to 0x1e7584). Here $sp is FUN_001e6f50's: its stack args are at 0($sp)..0x18($sp),
        # clip pointer at 0x10. s3 = the note, s1 = its side; v0 (sprite height) and a0..t3 are kept.
        addiu $sp,$sp,-0x60
        sd $2,0x00($sp)
        sd $4,0x08($sp)
        sd $5,0x10($sp)
        sd $6,0x18($sp)
        sd $7,0x20($sp)
        sd $8,0x28($sp)
        sd $9,0x30($sp)
        sd $10,0x38($sp)
        sd $11,0x40($sp)
        sd $31,0x48($sp)
        lw $9,0x70($sp)                 # caller's clip pointer (its 0x10($sp))
        move $7,$6                      # y
        move $6,$5                      # x
        move $5,$4                      # handle
        move $4,$19                     # note
        jal holds_note_hook
        move $8,$17                     # side
        ld $31,0x48($sp)
        beq $2,$zero,4f
        nop
        jr $31
        addiu $sp,$sp,0x60
4:      ld $2,0x00($sp)
        ld $4,0x08($sp)
        ld $5,0x10($sp)
        ld $6,0x18($sp)
        ld $7,0x20($sp)
        ld $8,0x28($sp)
        ld $9,0x30($sp)
        ld $10,0x38($sp)
        ld $11,0x40($sp)
        addiu $sp,$sp,0x60
#endif
        srl $12, $4, 16                 # container ($12-$15 are free here, $4-$11 are the arguments)
        andi $3, $4, 0xffff             # sprite
        lui $1, %hi(skin)
        addiu $1, $1, %lo(skin)
        sll $13,$17,5                  # native node side, retained in s1
        addiu $13,$13,24
        addu $13,$1,$13                # physical-field scalar block
        addiu $12, $12, -109
        beq $12, $zero, 1f
        addiu $12, $12, 109 - 146
        bne $12, $zero, 9f              # not a note container
        nop
        addiu $12, $3, -614             # wide
        beq $12, $zero, 9f
        lhu $12, 14($1)
        b 2f
        nop
1:      addiu $12, $3, -613             # SP
        beq $12, $zero, 9f
        lhu $12, 12($1)
2:      sltu $12, $3, $12
        bne $12, $zero, 3f
        lw $8, 4($13)                   # owning field, game's sprite
        lw $8, 8($13)                   # owning field, note skin sprite
3:      move $10, $2                    # pivot at the bottom
        addiu $6, $6, 3
9:      j 0x12fdd0
        nop

        .data
lane_spr:                               # #67..72: narrow, narrow battle, wide SP1/SP2, narrow DP, wide DP
        .byte 3, 2, 2, 2, 6, 5
        # Six native colour themes: narrow lanes are sprite1; wide SP bakes
        # its lane into the640x480 background sprite0.
        .rept 6
        .byte 1, 1, 0, 0, 1, 1
        .endr
        .text

        # music-select entry with no saved song (0x192018, replaces jal FUN_001dc460 = folder panel; delay slot
        # loads a0 = panel): the game opens no folder and selects -1. With the `id >= 0` checks gone (sign_nops) -1
        # reads as a song (record 0: 3y3s) -> the folder header row (125) in wheel row 0 (scene s4 +0xe4) and the
        # selection state+0x28. state+0x24 stays -1: the panel setup picks its MUSIC NUMBER label from that (125 gave
        # the BPM label); the BPM number itself is hidden for -1 by bpm_hook
        .globl entry_hook
entry_hook:
        li $2, 125                      # (v0 is free: next written at 0x192044)
        sb $2, 0xe4($20)
        lui $at, 0x2b
        lw $at, -0x2cd8($at)            # music-select state *(0x2ad328)
        j 0x1dc460
        sw $2, 0x28($at)

        CCALL stat_hook, fold_stats     # 0x1918a4: folder stats (ctx, id, diff, grades, lamps = t0, rivals = t1)

        # BPM panel FUN_00192ae0 (song s1 = $17): the game hid ids < 0 and > 98 (`bltz s1` at 0x192b3c, now
        # `j bpm_hook` with its delay slot andi s3 kept). -1 = nothing selected, 99..103 tutorials / folder rows,
        # 124.. wheel rows (RANDOM, folders); aliases 128..254 are negative here and are songs
        .globl bpm_hook
bpm_hook:
        addiu $at, $17, 1
        beq $at, $zero, 1f              # -1
        nop
        bltz $17, 2f                    # alias 128..254
        sltiu $at, $17, 99
        bne $at, $zero, 2f              # EMPRESS song
        sltiu $at, $17, 104
        bne $at, $zero, 1f              # 99..103
        sltiu $at, $17, 124
        beq $at, $zero, 1f              # 124..
        nop
2:      j 0x192b50                      # past the game's own `slti s1, 124 ; beqz`
        nop
1:      SAVE                            # no BPM: label -> MUSIC NUMBER (songdb.c mn_label)
        move $4, $16                    # scene
        jal mn_label
        move $5, $19                    # colour (the andi in the delay slot of `j bpm_hook`)
        RESTORE
        j 0x192ff4
        nop

        # FUN_0018a230 label switch (wheel row v0 = $2, -1 when the wheel is empty): the game's `bltz v0` (removed by
        # sign_nops for the negative aliases) as a -1 test. 0x18a4e0: label MUSIC NUMBER and a song row -> BPM;
        # 0x18af88: label BPM and no song row -> MUSIC NUMBER. With -1 taken as a song, a clean entry (no folder
        # opened yet) flipped the label every frame against bpm_hook / mn_label.
        .globl lbl_hook1
lbl_hook1:
        addiu $at, $2, 1
        beq $at, $zero, 1f
        nop
        j 0x18a4e8
        nop
1:      j 0x18a52c
        nop
        .globl lbl_hook2
lbl_hook2:
        addiu $at, $2, 1
        beq $at, $zero, 1f
        nop
        j 0x18af90
        nop
1:      j 0x18afbc
        nop

        CCALL vcur_hook, vis_cur        # 0x18bcfc: current folder re-check (invisible -> first menu folder)

        # FUN_001d85c0 (saved folder) = `j saved_hook ; lw v0,0x54(a0)` -> a folder that is in the menu
        .globl saved_hook
saved_hook:
        SAVE
        jal saved_folder
        move $a0, $v0
        RESTORE
        jr $ra
        nop
        CCALL song_hook, saved_song     # 0x190e1c, 0x191adc: the song a game's song select starts at
        CCALL var_hook, variant_song    # 0x1f5f18 (NO CRIME check's song getter): added songs' variants
        CCALL spr_hook_w, spr_wheel     # FUN_001e3410..: song -> title sprite handles (added songs: loaded on demand)
        CCALL spr_hook_b, spr_big
        CCALL spr_hook_g, spr_genre
        CCALL spr_hook_a, spr_artist
        CCALL spr_panel_hook_b, spr_panel_big
        CCALL spr_panel_hook_g, spr_panel_genre
        CCALL spr_panel_hook_a, spr_panel_artist

        # our folders (ids FOLD0..FOLD0+NFOLD-1: 59 CUSTOM, 60.. versions): tmp = folder index, else go to 9f
        .macro OURS id_reg, tmp
        addiu \tmp, \id_reg, -FOLD0
        sltiu $at, \tmp, NFOLD
        beq $at, $zero, 9f
        nop
        .endm

        # folder menu loops: replaces `addiu R,R,1 ; slti v0,R,0x2c` with `jal next_R ; nop`:
        # R = sdb.next[R] (the launcher's menu order), v0 = 0 at the end (0xff)
        .macro NEXT name, r
        .globl \name
\name:
        SDB $v0
        addu $v0, $v0, \r
        lbu \r, O_NEXT($v0)
        xori $v0, \r, 0xff
        jr $ra
        sltu $v0, $zero, $v0
        .endm
        NEXT next_s3, $19
        NEXT next_s1, $17
        NEXT next_s0, $16

        # folder visibility FUN_001d8e30(save, id, mode, x): OLD VERSION (2) hidden;
        # ALL VERSION (0) uses the canonical rolling window; ours = has songs
        .globl vis_hook
vis_hook:
        lui $at, %hi(event_inside)      # PARALLEL ROTATION: nothing but its folder
        lw $at, %lo(event_inside)($at)
        beq $at, $zero, 4f
        li $at, 0x2a
        bne $a1, $at, 1f
        nop
4:
        li $at, 2
        bne $a1, $at, 3f
        nop
1:      jr $ra
        move $v0, $zero
3:      OURS $a1, $t0
        SDB $v0
        addu $v0, $v0, $t0
        lbu $v0, O_FOLDN($v0)
        jr $ra
        sltu $v0, $zero, $v0
9:      j 0x1d8e30
        nop

        # FUN_0021bf60 (menu widget: set folder ids) at 0x21bf80: memcpy into the relocated id array (+0x1a8)
        .globl wcopy_hook
wcopy_hook:
        j 0x12ad48
        addiu $a0, $a0, 0x1a8

        # difficulty change with a folder open (0x18c9ec, replaces `slti at,v1,3`; v1 = folder id): at = 1 ->
        # re-open the folder with the new difficulty (game: ALL/EMPRESS/OLD; alphabet/favorites below), ours and
        # PARALLEL ROTATION's too
        .globl reo_hook
reo_hook:
        xori $at, $3, 0x2a
        bne $at, $zero, 2f
        lui $at, %hi(skin + 148)
        lw $at, %lo(skin + 148)($at)
        bne $at, $zero, 1f              # a game of its own, not EMPRESS PLACE
        nop
2:
        addiu $at, $3, -FOLD0
        sltiu $at, $at, NFOLD
        bne $at, $zero, 1f
        nop
        slti $at, $3, 3
1:      jr $ra
        nop

        # FUN_0018fd40 (open folder) at 0x18fe2c: replaces `bnez v0 ; nop ; li s1,1` (v0 = id < 0x2c, s3 = id,
        # s1 = header rows): folders past 0x2b get no RANDOM row, except ours
        .globl rnd_hook
rnd_hook:
        lui $at, %hi(event_inside)      # none in PARALLEL ROTATION
        lw $at, %lo(event_inside)($at)
        bne $at, $zero, 2f
        nop
        bne $v0, $zero, 1f
        addiu $at, $19, -FOLD0
        sltiu $at, $at, NFOLD
        bne $at, $zero, 1f
        nop
2:      li $17, 1
1:      jr $ra
        nop

# Gauge auto shift: all boundaries preserve the full EE saved-register width.
# Native original bodies start with the two displaced, independently checked words.
        GSM_BODY menu_update_body, 0x27bdff90, 0xffbf0060, 0x18a238
        GSM_BODY menu_draw_body, 0x27bdff90, 0xffbf0050, 0x1896d8
        GSM_BODY gsm_init_body, 0x27bdffc0, 0xffbf0030, 0x204d58
        GSM_BODY gsm_options_body, 0x27bdffd0, 0x3c06007a, 0x203498
        GSM_BODY gsm_retry_body, 0x27bdffc0, 0x3c02007a, 0x205208
        GSM_BODY gsm_history_body, 0x27bdffc0, 0x3083001f, 0x204998
        GSM_BODY gsm_hard_body, 0x27bdffd0, 0xffbf0020, 0x1d95b8
        GSM_BODY gsm_easy_body, 0x27bdffd0, 0xffbf0020, 0x1d9618
        GSM_BODY gsm_result_body, 0x27bdff80, 0xffbf0060, 0x17e928
        GSM_BODY gsm_segment_body, 0x27bdffa0, 0xffbf0050, 0x17eee8
        GSM_BODY gsm_end_body, 0x27bdffe0, 0xffbf0010, 0x17aaa8

        .globl gsm_update_hook
gsm_update_hook:
        SAVE
        jal gsm_update
        nop
        RESTORE
        jr $31
        nop

        .globl gsm_init_hook
gsm_init_hook:
        addiu $29,$29,-16
        sd $5,0($29)
        SAVE
        jal play_mods_reset
        nop
        ld $4,0xa0($29)
        ld $5,0xb0($29)
        jal gsm_init_body
        nop
        ld $4,0xa0($29)
        ld $5,0xb0($29)
        jal gsm_init
        nop
        RESTORE
        jr $31
        addiu $29,$29,16

        .macro GSM_RESET_HOOK name, body
        .globl \name
\name:
        SAVE
        jal play_mods_reset
        nop
        RESTORE
        j \body
        nop
        .endm
        GSM_RESET_HOOK gsm_options_hook, gsm_options_body
        GSM_RESET_HOOK gsm_retry_hook, gsm_retry_body

        .globl gsm_history_hook
gsm_history_hook:
        SAVE
        jal gsm_history_body
        nop
        jal gsm_history
        nop
        RESTORE
        jr $31
        nop

        .macro GSM_GET_HOOK name, body, calc
        .globl \name
\name:
        SAVE
        jal \calc
        nop
        ld $4,0xa0($29)
        RESTORE
        bltz $2,1f
        nop
        jr $31
        nop
1:      j \body
        nop
        .endm
        GSM_GET_HOOK gsm_hard_hook, gsm_hard_body, gsm_hard
        GSM_GET_HOOK gsm_easy_hook, gsm_easy_body, gsm_easy

        .globl gsm_segment_hook
gsm_segment_hook:
        addiu $29,$29,-16
        sd $5,0($29)
        SAVE
        jal gsm_segment
        nop
        ld $4,0xa0($29)
        ld $5,0xb0($29)
        RESTORE
        bnez $2,1f
        addiu $29,$29,16
        j gsm_segment_body
        nop
1:      jr $31
        nop

        .globl gsm_result_hook
gsm_result_hook:                        # SELECT must run before native background and curve drawing
        SAVE
        jal gsm_result_input
        nop
        ld $4,0xa0($29)
        RESTORE
        j gsm_result_body
        nop

        GSM_GET_HOOK gsm_background_hard_hook, gsm_hard_body, gsm_view_hard

        .globl gsm_end_hook
gsm_end_hook:
        addiu $29,$29,-16
        SAVE
        jal gsm_end_body
        nop
        sd $2,0xb0($29)
        jal play_mods_reset
        nop
        ld $2,0xb0($29)
        RESTORE
        jr $31
        addiu $29,$29,16

        GSM_BODY gsm_hard_raw_body, 0x27bdffd0, 0xffbf0020, 0x1d9f38
        GSM_GET_HOOK gsm_hard_raw_hook, gsm_hard_raw_body, gsm_hard

        .globl gsm_menu_hook
gsm_menu_hook:                          # original scene malloc; also covers abort-without-results
        SAVE
        jal play_mods_reset
        nop
        ld $4,0xa0($29)
        RESTORE
        j 0x1003f0
        nop

        .globl gsm_count_hook
gsm_count_hook:
        SAVE
        jal gsm_result_count
        nop
        RESTORE
        jr $31
        nop
        .globl gsm_sample_hook
gsm_sample_hook:
        SAVE
        jal gsm_result_sample
        nop
        RESTORE
        jr $31
        nop
        .globl gsm_score_sample_hook
gsm_score_sample_hook:
        SAVE
        jal gsm_result_score_sample
        nop
        RESTORE
        jr $31
        nop
        .globl gsm_rate_sample_hook
gsm_rate_sample_hook:
        SAVE
        jal gsm_result_rate_sample
        nop
        RESTORE
        jr $31
        nop

        # Native callback/call boundaries: C n32 preserves only 64-bit saved
        # registers; SAVE/RESTORE retain the EE caller's complete 128-bit values.
        # the course screens' calls (courses.c); CLASS SELECT's scene is in s2 when it opens, then in s5
        .globl course_hook
course_hook:
        SAVE
        move $5, $31
        move $6, $18
        move $7, $21
        jal course_call
        nop
        RESTORE
        jr $31
        nop

        # where a row of CLASS SELECT is (courses.c, resort_row), for the call of 0x16d5c0
        .globl resort_row_hook
resort_row_hook:
        SAVE
        jal resort_row
        nop
        RESTORE
        jr $31
        nop

        # where a row of COURSE SELECT is (courses.c, resort_course), for the call of 0x1310a0
        .globl resort_course_hook
resort_course_hook:
        SAVE
        jal resort_course
        nop
        RESTORE
        jr $31
        nop

        # .. and how opaque, for the call of 0x130d10 after it
        .globl course_fade_hook
course_fade_hook:
        SAVE
        jal course_fade
        nop
        RESTORE
        jr $31
        nop

        # CLASS MODE's result, both in courses.c: it begins, 0x15df98; its callbacks' pictures, 0x15dae8
        .globl class_result_hook
class_result_hook:
        SAVE
        jal class_result_begins
        nop
        RESTORE
        jr $31
        nop
        .globl class_ground_hook
class_ground_hook:
        SAVE
        jal class_ground
        nop
        RESTORE
        jr $31
        nop

        # 0x15db94 (scene in s1), how far that result's numbers have run up, of 15: in the later arcades (1003eb90) nothing for 120 frames
        # of the screen, then 8 % a frame; a key shows them whole (10043204)
        .globl class_counts_hook
class_counts_hook:
        lui $3, %hi(skin+140)           # menu_look
        lw $3, %lo(skin+140)($3)
        slti $3, $3, 2                  # GAME_RESORT
        bnez $3, 1f
        lw $18, 0xc($2)
        lbu $3, 0x14($2)                # a key has ended it: they are there
        bnez $3, 1f
        li $18, 15
        lw $18, 0x38($17)
        addiu $18, $18, -120
        sra $3, $18, 31
        nor $3, $3, $0
        and $18, $18, $3
        li $3, 5
        div $0, $18, $3
        mflo $3
        addu $18, $18, $3
1:      j 0x15db98
        nop

        # 0x15e5dc (scene in s3)
        .globl class_leaves_hook
class_leaves_hook:
        j class_leaves
        move $4, $19

        # The light round the chosen difficulty, a callback's answer at 0x16f870 (record in s3, scene in s4). In the later arcades'
        # it lies between the boxes: three callbacks, of which the chosen one's answers as 35.
        .globl course_light_hook
course_light_hook:
        lui $2, %hi(skin+148)           # home_game
        lw $3, %lo(skin+148)($2)
        slti $4, $3, 2                  # GAME_RESORT
        bnez $4, 2f
        lw $2, 0xa30($20)
        lw $3, 0x48($2)                 # the difficulty
        beqz $3, 1f
        li $5, 35
        sll $3, $3, 2
        addiu $5, $3, 24
1:      lw $4, 0($19)
        bne $4, $5, 3f
        lui $3, %hi(skin+148)
        lw $3, %lo(skin+148)($3)
        li $4, 3                        # GAME_LINCLE: its light moves (courses.c)
        beq $3, $4, 4f
        li $4, 35
        sw $4, 0($19)
2:      lw $4, 0x9e0($2)
        j 0x16f878
        nop
4:      SAVE
        move $4, $19
        jal course_light
        move $5, $2
        RESTORE
3:      j 0x16fb68
        nop

        # the title screen's demo list (title_demo.c), jal sites of FUN_001a2c10
        .globl demo_hook
demo_hook:
        SAVE
        lui $5, 0x1a
        ori $5, $5, 0x2b00
        sltu $5, $5, $31                # from 0x1a2bc0: it opens
        jal title_demo
        nop
        RESTORE
        jr $31
        nop

        # STANDARD's song for a ONE MORE EXTRA STAGE (event.c), for 0x173248 and 0x17324c
        .globl event_song_hook
event_song_hook:
        SAVE
        jal event_song
        nop
        RESTORE
        lui $3, 0x2b
        sw $2, -0x2da8($3)              # 0x2ad258
        j 0x172df0
        li $2, 0x20                     # it is played at once

        .macro ASSET_HOOK name, body
        .globl \name
\name:
        SAVE
        jal \body
        nop
        RESTORE
        jr $31
        nop
        .endm
        ASSET_HOOK option_cell_hook, option_cell
        ASSET_HOOK stats_black_hook, stats_black
        ASSET_HOOK training_made_hook, training_made
        ASSET_HOOK course_edited_hook, course_edited
        .globl stats_count_hook         # 0x161c10, with $31 as it was: s4 its screen
stats_count_hook:
        SAVE
        jal stats_count
        move $4, $20
        RESTORE
        j 0x161fd8
        nop
        ASSET_HOOK training_black_hook, training_black
        ASSET_HOOK gallery_open_hook, gallery_open
        ASSET_HOOK auto_set_hook, auto_set
        ASSET_HOOK auto_played_hook, auto_played
        ASSET_HOOK auto_any_hook, auto_any
        ASSET_HOOK auto_keys_hook, auto_keys
        ASSET_HOOK sort_there_hook, sort_there
        ASSET_HOOK sort_rows_hook, sort_rows
        ASSET_HOOK sort_chosen_hook, sort_chosen
        ASSET_HOOK options_keep_hook, options_keep
        ASSET_HOOK options_keep_all_hook, options_keep_all
        .globl options_block_hook       # 0x198b84, the end of 0x198b30
options_block_hook:
        SAVE
        jal options_block
        move $4, $2
        RESTORE
        jr $31
        nop
        ASSET_HOOK mode_load_hook, mode_load
        ASSET_HOOK options_back_hook, options_back
        ASSET_HOOK gallery_new_hook, gallery_new
        ASSET_HOOK customize_open_hook, customize_open
        ASSET_HOOK customize_new_hook, customize_new
        ASSET_HOOK customize_any_new_hook, customize_any_new
        ASSET_HOOK customize_chosen_hook, customize_chosen
        ASSET_HOOK gallery_place_hook, gallery_place
        ASSET_HOOK gallery_list_hook, gallery_list
        ASSET_HOOK gallery_load_hook, gallery_load
        ASSET_HOOK event_stage_hook, event_stage
        ASSET_HOOK list_load_hook, list_load

        .globl event_gate_hook          # 0x18ac84, scene in s0
event_gate_hook:
        SAVE
        jal event_gate
        move $5, $16
        RESTORE
        jr $31
        nop

        .globl event_ask_hook           # 0x18ce70, for `li v0,0x2a`: the folder that asks before it opens
event_ask_hook:
        lui $2, %hi(event_asks)
        jr $31
        lw $2, %lo(event_asks)($2)

        .globl event_open               # (scene): what follows in 0x18cd20 for one that does not
event_open:
        addiu $sp, $sp, -0x30
        sd $31, 0x20($sp)
        SQ 17, 0x10
        SQ 16, 0x00
        move $16, $4
        lw $3, -0x78c8($gp)
        j 0x18cfa8
        lw $5, 0xc($3)

        ASSET_HOOK popup_frame_hook, popup_frame
        ASSET_HOOK party_begin_flow_hook, party_flow_begin
        ASSET_HOOK party_first_hook, party_flow_first
        ASSET_HOOK party_lane_hook, party_lane
        ASSET_HOOK party_movie_hook, party_movie
        ASSET_HOOK party_sign_hook, party_sign
        ASSET_HOOK stage_sign_hook, stage_sign
        ASSET_HOOK party_total_hook, party_total
        ASSET_HOOK story_fill_hook, story_fill
        GSM_BODY party_standard_body, 0x27bdffd0, 0xffbf0020, 0x173378

        # one of PARTY MODE's screens is made
        .macro PARTY_MAKE n
        .globl party_make\n\()_hook
party_make\n\()_hook:
        SAVE
        jal party_scene
        li $4, \n
        RESTORE
        jr $31
        nop
        .endm
        PARTY_MAKE 0
        PARTY_MAKE 1
        PARTY_MAKE 5
        PARTY_MAKE 6
        PARTY_MAKE 16
        PARTY_MAKE 17
        PARTY_MAKE 18

        # 0x173340(flow, a1, answer): STANDARD's frame, after PARTY MODE has said where it goes
        .globl party_next_hook
party_next_hook:
        SAVE
        move $16, $4
        move $17, $5
        jal party_flow_next
        move $5, $6
        move $4, $16
        move $5, $17
        move $6, $2
        RESTORE
        j 0x172980
        nop

        .globl party_kind_hook
party_kind_hook:
        SAVE
        jal party_kind
        nop
        move $4, $2
        RESTORE
        j 0x1f5840
        nop

        # 0x151954(manager, scenes)
        .globl party_scenes_hook
party_scenes_hook:
        SAVE
        move $16, $4
        jal party_scenes
        move $4, $5
        move $4, $16
        move $5, $2
        RESTORE
        j 0x14f2e0
        nop

        # 0x1b1260(scene): the title screen's drawing, with the lines of launcher/title_marks.h before it in layer 3's list, as long as
        # the title itself is there: scene +0x4c 3 comes in, 4 stays, 6 goes dark; 5 START's film, which covers all from its second
        # frame (+0x48) on
        .globl title_marks_hook
title_marks_hook:
        lui $2, %hi(sdb+O_TITLE_MARKS)
        lw $2, %lo(sdb+O_TITLE_MARKS)($2)
        beqz $2, 1f
        lw $3, 0x4c($4)
        sltiu $5, $3, 7
        beqz $5, 1f
        li $5, 0x78
        srlv $5, $5, $3
        andi $5, $5, 1
        beqz $5, 1f
        xori $3, $3, 5
        bnez $3, 2f
        lw $5, 0x2c($4)
        lw $3, 0x48($4)
        sltiu $3, $3, 2
        beqz $3, 1f
        nop
2:      addiu $5, $5, -3
        bnez $5, 1f
        lui $3, 0x39
        lw $5, -0x2ccc($3)
        sw $5, 4($2)
        sw $2, -0x2ccc($3)
1:      j 0x1559d0
        nop

#ifdef USB_HID
        # 0x1559e0(scene), a frame of any scene: which one it is, for the turntable's pace (usb_hid/native.c)
        .globl scene_frame_hook
scene_frame_hook:
        lw $2, 0($4)
        lui $3, %hi(usb_input_scene)
        sw $2, %lo(usb_input_scene)($3)
        addiu $sp, $sp, -0x20
        j 0x1559e8
        sd $31, 0x10($sp)
#endif

        # 0x1558f0(scene): the scene ends, unless popup.c has something to show first
        .globl popup_hook
popup_hook:
        addiu $sp, $sp, -0x20
        sd $31, 0x10($sp)
        sd $4, 0x00($sp)
        jal popup_hold
        nop
        ld $4, 0x00($sp)
        beqz $2, 1f
        ld $31, 0x10($sp)
        jr $31
        addiu $sp, $sp, 0x20
1:      j 0x1558f8
        nop

        # A side's FULL COMBO, letters and lights ($17 = the side): on the lifted judgement line. The game's layers are the arcade's:
        # the letters in front of the lane covers, the lights behind them
        .globl full_combo_hook
full_combo_hook:
        SAVE
        move $16,$7
        jal full_combo_lift
        move $5,$17
        move $2,$16                     # its layer
        ld $4,0xa0($sp)                 # its handle
        RESTORE
        li $5,1                         # one step on, shown: both calls' own
        li $6,1
        j 0x130b30
        move $7,$2
        ASSET_HOOK event_message_hook, event_message
        ASSET_HOOK event_back_hook, event_back
        ASSET_HOOK event_screen_hook, event_screen
        ASSET_HOOK event_select_hook, event_select
        ASSET_HOOK qpro_class_hook, qpro_class
        ASSET_HOOK qpro_customize_hook, qpro_customize
        ASSET_HOOK qpro_screen_hook, qpro_screen
        ASSET_HOOK shop_random_hook, shop_random
        ASSET_HOOK shop_random_again_hook, shop_random_again
        ASSET_HOOK dellar_stage_load_hook, dellar_stage_load
        ASSET_HOOK dellar_total_load_hook, dellar_total_load
        ASSET_HOOK dellar_frame_hook, dellar_frame
        ASSET_HOOK party_begin_hook, party_scene_begin
        ASSET_HOOK party_run_hook, party_scene_run
        ASSET_HOOK credits_step_hook, credits_step
        ASSET_HOOK credits_begin_hook, credits_sky_begin
        ASSET_HOOK credits_sky_hook, credits_sky

        # Native sceOpen zero-ACK exit. The rejected operation still owns s3;
        # native's semaphore/result epilogue has not used the descriptor again.
        # Preserve complete EE saved registers, including gp, across the C
        # cleanup; resume the original epilogue and original -11 return value.
        .globl vd_fio_reject_hook
vd_fio_reject_hook:
        addiu $sp,$sp,-16
        SQ 28,0
        SAVE
        or $4,$19,$zero
        jal vd_fio_reject_cleanup
        nop
        RESTORE
        LQ 28,0
        addiu $sp,$sp,16
        j 0x1143d0
        addiu $2,$zero,-11
#ifdef USB_BOOT_TRACE
#ifdef USB_BOOT_JOURNAL
        ASSET_HOOK boot_journal_publish_hook, boot_trace_io
#endif
        ASSET_HOOK boot_kernel_hook, boot_trace_kernel
        ASSET_HOOK boot_libc_semas_hook, boot_trace_libc_semas
        ASSET_HOOK boot_libc_kernel_hook, boot_trace_libc_kernel
        ASSET_HOOK boot_kernel_timer_patch_hook, boot_trace_kernel_timer_patch
        ASSET_HOOK boot_kernel_timer_hook, boot_trace_kernel_timer
        ASSET_HOOK boot_kernel_alarm_hook, boot_trace_kernel_alarm
        ASSET_HOOK boot_kernel_threads_hook, boot_trace_kernel_threads
        ASSET_HOOK boot_kernel_osd_patch_hook, boot_trace_kernel_osd_patch
        ASSET_HOOK boot_kernel_exec_patch_hook, boot_trace_kernel_exec_patch
        ASSET_HOOK boot_constructors_hook, boot_trace_constructors
        ASSET_HOOK boot_arena_hook, boot_trace_arena
        ASSET_HOOK boot_globals_hook, boot_trace_globals
        ASSET_HOOK boot_audio_reset_hook, boot_trace_audio_reset
        ASSET_HOOK boot_rpc_first_hook, boot_trace_rpc_first
        ASSET_HOOK boot_cd_first_hook, boot_trace_cd_first
        ASSET_HOOK boot_mode_first_hook, boot_trace_mode_first
        ASSET_HOOK boot_rpc_second_hook, boot_trace_rpc_second
        ASSET_HOOK boot_loadfile_hook, boot_trace_loadfile
        ASSET_HOOK boot_fileio_hook, boot_trace_fileio
        ASSET_HOOK boot_cd_second_hook, boot_trace_cd_second
        ASSET_HOOK boot_mode_second_hook, boot_trace_mode_second
        ASSET_HOOK boot_heap_hook, boot_trace_heap
        ASSET_HOOK boot_libsd_hook, boot_trace_libsd
        ASSET_HOOK boot_sound_hook, boot_trace_sound
        ASSET_HOOK boot_sio2_hook, boot_trace_sio2
        ASSET_HOOK boot_mcman_hook, boot_trace_mcman
        ASSET_HOOK boot_mcserv_hook, boot_trace_mcserv
        ASSET_HOOK boot_padman_hook, boot_trace_padman
        ASSET_HOOK boot_cdvdstm_hook, boot_trace_cdvdstm
        ASSET_HOOK boot_filequeue_hook, boot_trace_filequeue
        ASSET_HOOK boot_audio_hook, boot_trace_audio
        ASSET_HOOK boot_graphics_hook, boot_trace_graphics
        ASSET_HOOK boot_pad_hook, boot_trace_pad
#ifdef USB_BOOT_TEXT
        ASSET_HOOK boot_init_hook, boot_trace_init
        ASSET_HOOK boot_loop_pad_hook, boot_trace_loop_pad
        ASSET_HOOK boot_loop_wait_hook, boot_trace_loop_wait
        ASSET_HOOK boot_update_hook, boot_trace_update
        ASSET_HOOK boot_submit_hook, boot_trace_submit
        ASSET_HOOK boot_flip_hook, boot_trace_flip
        ASSET_HOOK boot_render_reset_hook, boot_trace_render_reset
        ASSET_HOOK boot_system_tick_hook, boot_trace_system_tick
        ASSET_HOOK boot_service_hook, boot_trace_service
        ASSET_HOOK boot_draw_hook, boot_trace_draw
        ASSET_HOOK boot_movie_hook, boot_trace_movie
        ASSET_HOOK boot_timer_hook, boot_trace_timer
        ASSET_HOOK boot_tail_hook, boot_trace_tail
        ASSET_HOOK boot_upload_hook, boot_trace_upload
        ASSET_HOOK boot_sound_status_hook, boot_trace_sound_status
        ASSET_HOOK boot_asset_release_hook, boot_trace_asset_release
        ASSET_HOOK boot_bank_submit_hook, boot_trace_bank_submit
        ASSET_HOOK boot_fade_bank_hook, boot_trace_fade_bank
        ASSET_HOOK boot_fade_stream_hook, boot_trace_fade_stream
        ASSET_HOOK boot_stop_stream_hook, boot_trace_stop_stream
        ASSET_HOOK boot_transfer_status_hook, boot_trace_transfer_status
        ASSET_HOOK boot_voice_residency_hook, boot_trace_voice_residency
        ASSET_HOOK boot_voice_tick_hook, boot_trace_voice_tick
        ASSET_HOOK boot_stream_tick_hook, boot_trace_stream_tick
        ASSET_HOOK boot_command_build_hook, boot_trace_command_build
        ASSET_HOOK boot_command_send_hook, boot_trace_command_send
        ASSET_HOOK boot_transfer_publish_hook, boot_trace_transfer_publish
        ASSET_HOOK boot_bank_poll_first_hook, boot_trace_bank_poll_first
        ASSET_HOOK boot_bank_poll_repeat_hook, boot_trace_bank_poll_repeat
        ASSET_HOOK boot_audio_init_hook, boot_trace_audio_init
        ASSET_HOOK boot_alloc_32k_hook, boot_trace_alloc_32k
        ASSET_HOOK boot_alloc_128k_hook, boot_trace_alloc_128k
        ASSET_HOOK boot_alloc_760k_hook, boot_trace_alloc_760k
        ASSET_HOOK boot_status_bank_hook, boot_trace_status_bank
        ASSET_HOOK boot_status_stream_hook, boot_trace_status_stream
        ASSET_HOOK boot_bank_finish_hook, boot_trace_bank_finish
        ASSET_HOOK boot_rpc_before_hook, boot_trace_rpc_before
        ASSET_HOOK boot_rpc_after_hook, boot_trace_rpc_after
        ASSET_HOOK boot_queue_first_hook, boot_trace_queue_first
        ASSET_HOOK boot_queue_repeat_hook, boot_trace_queue_repeat
        ASSET_HOOK boot_upload_first_hook, boot_trace_upload_first
        ASSET_HOOK boot_upload_repeat_hook, boot_trace_upload_repeat
        ASSET_HOOK boot_stream_first_hook, boot_trace_stream_first
        ASSET_HOOK boot_stream_repeat_hook, boot_trace_stream_repeat
        ASSET_HOOK boot_stream_last_first_hook, boot_trace_stream_last_first
        ASSET_HOOK boot_stream_last_repeat_hook, boot_trace_stream_last_repeat
#endif
#endif
        GSM_BODY ranking_load_body, 0x8f848aac, 0x24020001, 0x22ce98
        GSM_BODY ranking_evaluate_body, 0x3c09007b, 0x3c07007b, 0x22ccc8
        ASSET_HOOK menu_update_hook, menu_update_call
        ASSET_HOOK menu_draw_hook, menu_draw_call
        ASSET_HOOK ranking_load_hook, ranking_load
        ASSET_HOOK ranking_evaluate_hook, ranking_evaluate

        ASSET_HOOK resource_graph_target_hook, resource_graph_target
        ASSET_HOOK resource_note_count_hook, resource_note_count
        # RESULT rate: imported charts with exact metadata use the native
        # percentage path; the call returns the native "unavailable" flag.
        .globl resource_rate_hook
resource_rate_hook:
        SAVE
        lw $a0, 0($s5)
        lw $a1, 4($s5)
        lw $a2, 8($s5)
        jal resource_rate_available
        lw $a3, 12($s5)
        RESTORE
        j 0x21d2d4
        nop
        ASSET_HOOK resource_derived_save_hook, resource_derived_save
        GSM_BODY resource_profile_rebuild_body, 0x27bdff90, 0x0000282d, 0x1e1a68
        GSM_BODY resource_profile_baseline_body, 0x27bdffb0, 0xffbf0040, 0x1e1d98
        ASSET_HOOK resource_profile_rebuild_hook, resource_profile_rebuild
        ASSET_HOOK resource_profile_baseline_hook, resource_profile_baseline

        # Personal-best graph calls: native songs keep the rival-format
        # resource; imported charts use the profile graph domain.
        .macro PERSONAL_HOOK name, native, body
        .globl \name
\name:
        sltiu $at, $a1, E16_RESOURCE_SONGS
        beq $at, $zero, 1f
        nop
        j \native
        nop
1:      SAVE
        jal \body
        nop
        RESTORE
        jr $31
        nop
        .endm
        PERSONAL_HOOK personal_best_hook, 0x177ad0, personal_best
        PERSONAL_HOOK personal_read_hook, 0x177750, personal_read
        PERSONAL_HOOK personal_write_hook, 0x1778c0, personal_write
        PERSONAL_HOOK personal_reset_hook, 0x177970, personal_reset

        # MYBEST difference: an imported chart without a graph shows only its
        # final total, never a partial difference from a missing curve.
        .globl personal_delta_hook
personal_delta_hook:
        bgez $s5, 1f
        nop
        lw $v0, -30180($gp)
        sltiu $at, $v0, FIRST
        bnez $at, 1f
        nop
        beqz $s7, 2f
        lw $v0, 16($s4)
        blez $v0, 2f
        nop
        move $s5, $v0
1:      lw $v0, 12($s4)
        j 0x1ed9cc
        slt $at, $v0, $s5
2:      j 0x1edb74
        nop

        # The two rival formats own exactly99 songs x2styles x4stored charts.
        # Every reader/writer enters here, including graph, result and reset.
        # Their first native branch is relocated explicitly, including its
        # original delay slot. A raw copied branch would target runtime bytes.
        .macro RESOURCE_RIVAL name, site, word0, cmpreg, delayword, unavailable
        .globl \name
\name:
        beq $a0, $zero, \unavailable
        nop
        sltiu $at, $a1, E16_RESOURCE_SONGS
        beq $at, $zero, \unavailable
        nop
        sltiu $at, $a2, E16_RESOURCE_STYLES
        beq $at, $zero, \unavailable
        nop
        sltiu $at, $a3, E16_RESOURCE_DIFFS
        beq $at, $zero, \unavailable
        nop
        .word \word0
        beq $a3, \cmpreg, 1f
        .word \delayword
        j \site+12
        nop
1:      j \site+0x38
        nop
        .endm
        RESOURCE_RIVAL resource_rival_graph_a, 0x177750, 0x24020004, $v0, 0x240a0005, resource_graph_a_absent
        RESOURCE_RIVAL resource_rival_graph_write, 0x1778c0, 0x24030004, $v1, 0x240a0005, resource_zero
        RESOURCE_RIVAL resource_rival_reset, 0x177970, 0x24020004, $v0, 0x24030005, resource_zero
        RESOURCE_RIVAL resource_rival_lamp_write, 0x1779f0, 0x24030004, $v1, 0x24090005, resource_zero
        RESOURCE_RIVAL resource_rival_lamp_a, 0x177a60, 0x24020004, $v0, 0x24080005, resource_zero
        RESOURCE_RIVAL resource_rival_score_a, 0x177ad0, 0x24020004, $v0, 0x24080005, resource_minus_one
        RESOURCE_RIVAL resource_rival_graph_b, 0x179c30, 0x24030004, $v1, 0x24020005, resource_graph_b_absent
        RESOURCE_RIVAL resource_rival_lamp_b, 0x179dc0, 0x24030004, $v1, 0x24020005, resource_zero
        RESOURCE_RIVAL resource_rival_score_b, 0x179e50, 0x24030004, $v1, 0x24020005, resource_minus_one

resource_graph_a_absent:
        beq $9, $zero, resource_graph_absent
        li $at, -1
        b resource_graph_absent
        sh $at, 0($9)
resource_graph_b_absent:
        beq $10, $zero, resource_graph_absent
        li $at, -1
        sh $at, 0($10)
resource_graph_absent:
        beq $8, $zero, resource_zero
        nop
        sh $zero, 0($8)
resource_zero:
        jr $ra
        move $v0, $zero
resource_minus_one:
        jr $ra
        li $v0, -1
        nop
        nop
        nop

        # Native bitmaps/history/reference flags are optional resources. Bounds
        # refer to their actual storage, including style and difficulty axes.
        .macro RESOURCE_AXIS reg, limit
        sltiu $at, \reg, \limit
        beq $at, $zero, resource_zero
        nop
        .endm
        .macro RESOURCE_RESUME site, word0, word1
        .word \word0
        j \site+8
        .word \word1
        .endm
        .globl resource_favorite_get
resource_favorite_get:
        RESOURCE_AXIS $a1, 2
        RESOURCE_AXIS $a2, E16_RESOURCE_SONGS
        RESOURCE_RESUME 0x1d88c0, 0x27bdffc0, 0xffbf0030
        .globl resource_favorite_set
resource_favorite_set:
        RESOURCE_AXIS $a1, 2
        RESOURCE_AXIS $a2, E16_RESOURCE_SONGS
        RESOURCE_RESUME 0x1d8960, 0x27bdffb0, 0xffbf0040
        .globl resource_history_prepare
resource_history_prepare:
        RESOURCE_AXIS $a1, E16_RESOURCE_SONGS
        RESOURCE_AXIS $a2, 2
        RESOURCE_AXIS $a3, 4
        RESOURCE_RESUME 0x198fe0, 0x00061940, 0x3c010001
        .globl resource_legacy_chart
resource_legacy_chart:
        RESOURCE_AXIS $a0, E16_RESOURCE_SONGS
        RESOURCE_AXIS $a1, 2
        RESOURCE_AXIS $a2, 5
        RESOURCE_RESUME 0x1e3cf0, 0x27bdffc0, 0xffbf0030
        .globl resource_cached_rival_delta
resource_cached_rival_delta:
        RESOURCE_AXIS $a1, 11
        RESOURCE_AXIS $a2, E16_RESOURCE_SONGS
        RESOURCE_AXIS $a3, 5
        RESOURCE_RESUME 0x216cb0, 0x00061080, 0x3c030002
        .globl resource_cached_grade_delta
resource_cached_grade_delta:
        RESOURCE_AXIS $a1, E16_RESOURCE_SONGS
        RESOURCE_AXIS $a2, 5
        RESOURCE_RESUME 0x216d50, 0x27bdffb0, 0xffbf0040
#ifdef PREVIEW_TRACE
        ASSET_HOOK asset_unpack_hook, pvt_unpack_call
#else
        ASSET_HOOK asset_unpack_hook, asset_unpack
#endif
        ASSET_HOOK asset_bga_bind_hook, asset_bga_bind
        ASSET_HOOK arcade_layers_hook, arcade_layers_place
        .globl asset_bga_draw_hook
asset_bga_draw_hook:                    # every sprite of every animation comes through here
        lui $1, %hi(asset_bga_owned)
        lw $1, %lo(asset_bga_owned)($1)
        beq $1, $zero, tint_hook        # 0x135540
        nop
        SAVE
        jal asset_bga_draw
        move $a3, $s0
        RESTORE
        jr $31
        nop
        ASSET_HOOK asset_release_hook, asset_release
        ASSET_HOOK asset_workspace_exit_hook, asset_workspace_exit
#ifdef ASSET_SPLIT_TEXTURE
        ASSET_HOOK asset_texture_flush_hook, asset_texture_flush
#endif

#ifdef PREP_WATCH
        GSM_BODY pw_chart_body, 0x27bdffb0, 0xffbf0040, 0x1f5df8
        ASSET_HOOK pw_chart_hook, pw_chart
        ASSET_HOOK pw_submit_hook, pw_submit
        ASSET_HOOK pw_back_hook, pw_back
        ASSET_HOOK pw_frame_hook, pw_frame
#endif

#ifdef LOAD_PROFILE
#ifdef PREP_PROBE
        ASSET_HOOK prep_workspace_allocate_hook, prep_workspace_allocate
        ASSET_HOOK prep_movie_work_allocate_hook, prep_movie_work_allocate
        ASSET_HOOK prep_movie_frame_allocate_hook, prep_movie_frame_allocate
#endif
        GSM_BODY lp_select_ctor_body, 0x27bdffb0, 0x3c030026, 0x18b1e8
        ASSET_HOOK lp_select_ctor_hook, lp_select_ctor
        GSM_BODY lp_chart_body, 0x27bdffb0, 0xffbf0040, 0x1f5df8
        GSM_BODY lp_play_body, 0x27bdffb0, 0xffbf0040, 0x1f2178
        GSM_BODY lp_result_body, 0x27bdffa0, 0x2402ffff, 0x17bd38
        GSM_BODY lp_result_draw_body, 0x27bdffe0, 0xffbf0010, 0x179fe8
        ASSET_HOOK lp_chart_hook, lp_chart
        ASSET_HOOK lp_play_hook, lp_play
        ASSET_HOOK lp_result_hook, lp_result
        ASSET_HOOK lp_result_draw_hook, lp_result_draw
        ASSET_HOOK lp_update_hook, lp_update
        ASSET_HOOK lp_draw_hook, lp_draw
        ASSET_HOOK lp_submit_hook, lp_submit
        ASSET_HOOK lp_flip_hook, lp_flip
        ASSET_HOOK lp_vblank_hook, lp_vblank
        ASSET_HOOK lp_tail_hook, lp_tail
#endif
#ifdef EXIT_TRACE
        GSM_BODY exit_play_body, 0x27bdffb0, 0xffbf0040, 0x1f2178
        GSM_BODY exit_render_body, 0x27bdfff0, 0x3c050039, 0x136c38
        GSM_BODY exit_result_create_body, 0x27bdffa0, 0x2402ffff, 0x17bd38
        GSM_BODY exit_result_draw_body, 0x27bdffe0, 0xffbf0010, 0x179fe8
        GSM_BODY exit_result_side_body, 0x27bdff50, 0xffbf0090, 0x17c578
        ASSET_HOOK exit_result_create_hook, exit_trace_result_create
        ASSET_HOOK exit_result_draw_hook, exit_trace_result_draw
        ASSET_HOOK exit_result_side_hook, exit_trace_result_side
        ASSET_HOOK exit_play_hook, exit_trace_play
        ASSET_HOOK exit_render_hook, exit_trace_render
        ASSET_HOOK exit_audio_stop_hook, exit_trace_audio_stop
        ASSET_HOOK exit_unload_hook, exit_trace_unload
        ASSET_HOOK exit_movie_tick_hook, exit_trace_movie_tick
        ASSET_HOOK exit_vblank_hook, exit_trace_vblank
        ASSET_HOOK exit_flip_hook, exit_trace_flip
        ASSET_HOOK exit_audio_tick_hook, exit_trace_audio_tick
        ASSET_HOOK exit_frame_tail_hook, exit_trace_frame_tail
        ASSET_HOOK exit_cleanup_hook, exit_trace_cleanup
        ASSET_HOOK exit_score_finish_hook, exit_trace_score_finish
        ASSET_HOOK exit_preferences_hook, exit_trace_preferences
        ASSET_HOOK exit_play_free_hook, exit_trace_play_free
        ASSET_HOOK exit_first_lamp_hook, exit_trace_first_lamp
        ASSET_HOOK exit_play_count_hook, exit_trace_play_count
        ASSET_HOOK exit_lamp_commit_hook, exit_trace_lamp_commit
        ASSET_HOOK exit_score_commit_hook, exit_trace_score_commit
        ASSET_HOOK exit_unlock_commit_hook, exit_trace_unlock_commit
        ASSET_HOOK exit_score_stats_hook, exit_trace_score_stats
        ASSET_HOOK exit_score_rank_hook, exit_trace_score_rank
        ASSET_HOOK exit_score_history_hook, exit_trace_score_history


#endif

        # Native slot resolution has already completed. A failed import can
        # leave a registered slot without metadata; reject it before touching
        # its animation table. v0 is scratch here, original prologue/epilogue
        # retain all arguments and full-width saved registers. No C call.
        .globl asset_anim_guard
asset_anim_guard:
        beqz $3,1f
        nop
        lw $2,0($3)
        beqz $2,1f
        nop
        lw $2,8($3)
        sltu $2,$5,$2
        beqz $2,1f
        nop
        lui $10,0x35
        lw $5,0x218($3)
        j 0x135278
        nop
1:      j 0x135408
        nop

        # The native length query also walks the same graph. Return a finite
        # empty clip (one frame) for an absent/failed/out-of-range animation;
        # this avoids both stale-pointer traversal and modulo-zero callers.
        .globl asset_length_guard
asset_length_guard:
        beqz $7,1f
        nop
        lw $3,0($7)
        beqz $3,1f
        nop
        lw $3,8($7)
        sltu $3,$5,$3
        beqz $3,1f
        nop
        sll $3,$5,2
        addu $2,$2,$3
        j 0x135468
        nop
1:      jr $ra
        li $2,1
        ASSET_HOOK asset_workspace_hook, asset_workspace
        ASSET_HOOK start_bpm_hook, start_bpm
        ASSET_HOOK mixed_step_hook, mixed_step
        ASSET_HOOK draw_buffer_hook, draw_buffer_alloc
        ASSET_HOOK draw_buffer_close_hook, draw_buffer_close
        ASSET_HOOK model_alloc_hook, model_alloc
        ASSET_HOOK asset_movie_alloc_hook, asset_movie_alloc
        ASSET_HOOK asset_movie_free_hook, asset_movie_free
#ifdef ASSET_FRAME_ORDER
        # Reserve the complete MPEG work/frame set before the native movie
        # starts. If it cannot be reserved, leave PLAY instead of freezing.
        .macro MOVIE_PREPARE name, native
        .globl \name
\name:
        SAVE
        jal asset_movie_prepare
        nop
        RESTORE
        beqz $v0, 1f
        nop
        j \native
        nop
1:      li $v0, 3
        j 0x1f30ac
        sw $v0, -30392($gp)
        .endm
        MOVIE_PREPARE asset_movie_prepare_hook, 0x13a520
        MOVIE_PREPARE asset_movie_prepare_song_hook, 0x1e3100
        ASSET_HOOK asset_movie_ring_hook, asset_movie_ring
        ASSET_HOOK asset_movie_frame_alloc_hook, asset_movie_frame_alloc
        ASSET_HOOK asset_movie_frame_free_hook, asset_movie_frame_free
#endif

        # Native queue s3 points at the current request. Consumed large-BGA
        # requests join the native advance block; all other requests retain
        # the original yield, read, callback and workspace accounting.
        .globl asset_queue_hook
asset_queue_hook:
        SAVE
        move $4,$19
        jal asset_queue
        nop
        RESTORE
        bnez $2,1f
        nop
        j 0x13bed0
        nop
1:      j 0x14cc50
        nop

        # Recoverable saves run only inside native menu/card controllers.
        # Physical slot routing never changes the native primary/rival role.
        # No calls or polling: preserve all128 bits of the only two scratch
        # registers, plus SP/HI/LO/SA and every argument except mapped a0.
        .macro PROFILE_PORT name, word0, word1, continuation
        .globl \name
\name:
        addiu $sp,$sp,-32
        SQ 24,0
        SQ 25,16
        bnez $a0,9f
        nop
        lui $24,%hi(save_location)
        addiu $24,$24,%lo(save_location)
        lw $25,4($24)
        beqz $25,9f
        nop
        lui $25,0x2b
        lw $25,-0x2c5c($25)         # logical native role at2ad3a4
        bnez $25,9f
        nop
        lw $a0,8($24)
9:      LQ 24,0
        LQ 25,16
        addiu $sp,$sp,32
        .word \word0
        .word \word1
        j \continuation
        nop
        .endm
        PROFILE_PORT profile_mc_open,0x27bdff70,0x3c02002b,0x11ec70
        PROFILE_PORT profile_mc_info,0x27bdff60,0xffb60070,0x11f3d0
        PROFILE_PORT profile_mc_dir,0x27bdff60,0x3c02002b,0x11f5c0
        PROFILE_PORT profile_mc_format,0x27bdffa0,0x3c02002b,0x11f8e0
        PROFILE_PORT profile_mc_delete,0x27bdff80,0x3c02002b,0x11f9b0
        PROFILE_PORT profile_mc_setinfo,0x27bdff60,0x3c02002b,0x11fb90
        PROFILE_PORT profile_mc_rename,0x27bdff70,0x3c02002b,0x11fd60
        PROFILE_PORT profile_mc_unformat,0x27bdffa0,0x3c02002b,0x11feb8
        PROFILE_PORT profile_mc_space,0x27bdff90,0x3c02002b,0x11ff88
        # Slot-number artwork lookup only. Do not mutate logical primary/rival
        # state while drawing; route its four local port loads instead.
        .macro PROFILE_DISPLAY name, continuation
        .globl \name
\name:
        addiu $sp,$sp,-32
        SQ 24,0
        SQ 25,16
        lui $24,0x2b
        lw $a0,-0x2c5c($24)
        bnez $a0,9f
        nop
        lui $24,%hi(save_location)
        addiu $24,$24,%lo(save_location)
        lw $25,4($24)
        beqz $25,9f
        nop
        lw $a0,8($24)
9:      LQ 24,0
        LQ 25,16
        addiu $sp,$sp,32
        .word 0x3c0500c6
        j \continuation
        nop
        .endm
        PROFILE_DISPLAY profile_display_0,0x1d76b8
        PROFILE_DISPLAY profile_display_1,0x1d76d4
        PROFILE_DISPLAY profile_display_2,0x1d76fc
        PROFILE_DISPLAY profile_display_3,0x1d7718
        GSM_BODY save_profile_presence_body,0x27bdffa0,0x3c060027,0x1d43e8
        GSM_BODY save_profile_startup_body,0x27bdfff0,0x3c020079,0x1d2738
        ASSET_HOOK save_profile_presence_hook,save_profile_presence
        ASSET_HOOK save_profile_startup_hook,save_profile_startup
        ASSET_HOOK save_profile_role_hook,save_profile_role
        GSM_BODY save_write_body, 0x27bdfff0, 0x3c020079, 0x1d32b8
        GSM_BODY save_load_body, 0x27bdfff0, 0x3c020079, 0x1d2eb8
        GSM_BODY save_auto_body, 0x27bdffc0, 0xffbf0030, 0x1d50e8
        GSM_BODY save_manual_body, 0x27bdffc0, 0x3c020079, 0x1d4518
#ifdef SAVE_PROFILE
        GSM_BODY save_probe_chart_body, 0x27bdffb0, 0xffbf0040, 0x1f5df8
        GSM_BODY save_probe_select_body, 0x27bdffb0, 0x3c030026, 0x18b1e8
        ASSET_HOOK save_probe_chart_hook, save_probe_chart
        ASSET_HOOK save_probe_select_hook, save_probe_select
        ASSET_HOOK save_probe_tail_hook, save_probe_tail
        GSM_BODY save_load_ui_body, 0x27bdffd0, 0x3c020079, 0x1d5f48
        GSM_BODY save_load_auto_body, 0x27bdffd0, 0x3c020079, 0x1d64e8
        ASSET_HOOK save_load_ui_hook, save_load_ui
        ASSET_HOOK save_load_auto_hook, save_load_auto
#endif
        GSM_BODY save_result_body, 0x27bdffb0, 0xffbf0040, 0x1a0bc8
        GSM_BODY save_message_body, 0x27bdff50, 0x3c020026, 0x1d6d48
        GSM_BODY save_result_exit_body, 0x27bdffa0, 0x24020005, 0x17a398
        ASSET_HOOK save_write_hook, save_write
        ASSET_HOOK save_load_hook, save_load
        ASSET_HOOK save_auto_hook, save_auto
        ASSET_HOOK save_manual_hook, save_manual
        ASSET_HOOK save_result_hook, save_result
        ASSET_HOOK save_message_hook, save_message
        ASSET_HOOK save_result_exit_hook, save_result_exit

#ifdef INPUT_LOG
        GSM_BODY input_frame_body, 0x27bdffc0, 0xffbf0030, 0x130738
        GSM_BODY input_read_body, 0x0080382d, 0x24030070, 0x11b9e0
        ASSET_HOOK input_frame_hook, input_probe_frame
        ASSET_HOOK input_read_hook, input_probe_read
        ASSET_HOOK input_start_hook, input_probe_start
        # the heap's allocate entries (vtable +0xc front, +0x14 back), lent by return_trace.c: the caller's sp and ra
        # go to rt_sp / rt_ra, then the C side calls the original with the same arguments
        .globl rt_front_hook
rt_front_hook:
        lui $1,%hi(rt_sp)
        sw $29,%lo(rt_sp)($1)
        lui $1,%hi(rt_ra)
        j rt_front
        sw $31,%lo(rt_ra)($1)
        .globl rt_back_hook
rt_back_hook:
        lui $1,%hi(rt_sp)
        sw $29,%lo(rt_sp)($1)
        lui $1,%hi(rt_ra)
        j rt_back
        sw $31,%lo(rt_ra)($1)
        # Original scePadRead stack: selected snapshot +58 sequence, +60 length.
        # Only AT and A2 scratch; restore original A2 length/A0 destination.
        # No extra cache invalidation, DMA read, pad call, or stack adjustment.
        .globl input_snapshot_hook
input_snapshot_hook:
        lui $1,%hi(input_probe_selected)
        lw $1,%lo(input_probe_selected)($1)
        beqz $1,1f
        nop
        lw $6,0x58($sp)
        sw $6,0($1)
        lw $6,0x60($sp)
        sw $6,4($1)
1:      lw $6,0x60($sp)
        move $4,$16
        j 0x11ba30
        nop
#endif

#ifdef AUDIO_PROBE
        GSM_BODY ap_render_body, 0x27bdfff0, 0x3c050039, 0x136c38
        ASSET_HOOK ap_render_hook, ap_render
        ASSET_HOOK ap_wait_hook, ap_wait
        ASSET_HOOK ap_service_hook, ap_service
        ASSET_HOOK ap_sample_hook, ap_sample
        ASSET_HOOK ap_batch_hook, ap_batch
        ASSET_HOOK ap_rpc_hook, ap_rpc
#endif

#ifdef USB_HID
        CCALL usb_setup_hook, usb_input_setup
        CCALL usb_read_hook, usb_input_read
        CCALL usb_type_hook, usb_input_type
        CCALL usb_scratch_hook, usb_input_scratch
#endif

        ASSET_HOOK ad_frame_wait_hook, ad_frame_wait
        ASSET_HOOK ad_wake_hook, ad_wake
        ASSET_HOOK ad_request_hook, ad_request
        GSM_BODY fs_ring_body, 0x8f8688f0, 0x3c07007a, 0x1ed5a8
        GSM_BODY fs_play_body, 0x27bdffc0, 0xffbf0030, 0x1fe458
        GSM_BODY fs_result_body, 0x27bdff50, 0xffbf0090, 0x17c578
        GSM_BODY fs_input_body, 0x27bdffc0, 0xffbf0030, 0x13bbf8
        ASSET_HOOK fs_ring_hook, fs_ring
#ifdef HOLDS
        # replaces jal 0x1e6bb0(tick) at 0x1e5cb8; a0 = tick (the delay slot's ld)
        ASSET_HOOK holds_frame_entry, holds_frame_hook
        ASSET_HOOK holds_spawn_entry, holds_spawn_hook
#endif
        ASSET_HOOK fs_play_hook, fs_play
        GSM_BODY fs_ghost_body,0x27bdfe10,0xffbf00a0,0x1fb958
        ASSET_HOOK fs_ghost_draw_hook,fs_ghost_call
        GSM_BODY cs_score_body,0x27bdffd0,0xffbf0020,0x204188
        GSM_BODY ca_load_body,0x27bdffb0,0x3c030028,0x1fac88
        ASSET_HOOK ca_load_hook,ca_load_call
        GSM_BODY ca_bomb_init_body,0x27bdffd0,0x0000382d,0x1ff558
        ASSET_HOOK ca_bomb_init_hook,ca_bomb_init_call
        GSM_BODY ca_bomb_hit_body,0x27bdff80,0xffbf0070,0x1ff348
        ASSET_HOOK ca_bomb_hit_hook,ca_bomb_hit_call
        GSM_BODY ca_cover_top_body,0x27bdff30,0xffbf00a0,0x1fbf18
        ASSET_HOOK ca_cover_top_hook,ca_cover_top_call
        GSM_BODY ca_cover_bottom_body,0x27bdff00,0x24020002,0x1fc198
        ASSET_HOOK ca_cover_bottom_hook,ca_cover_bottom_call
        ASSET_HOOK ca_cover_gate_hook,ca_cover_gate
        ASSET_HOOK ca_lift_hook,ca_lift_call
        ASSET_HOOK sp_music_hook,song_preview_music      # the select music start after its countdown (song_preview.c)
        .globl ca_turn_hook
ca_turn_hook:
        SAVE
        move $6,$17
        jal ca_turn_call
        nop
        RESTORE
        jr $ra
        nop
        ASSET_HOOK cs_score_hook,cs_score_call
        ASSET_HOOK cs_judge_visible_hook,cs_judge_visible_call
        ASSET_HOOK cs_judge_bad_hook,cs_judge_bad
        ASSET_HOOK cs_judge_good_hook,cs_judge_good
        ASSET_HOOK cs_judge_pgreat_hook,cs_judge_pgreat
        ASSET_HOOK fs_result_hook, fs_result
        ASSET_HOOK fs_input_hook, fs_input
        # Native text has a NINTH argument at caller SP. Reserve independent
        # outgoing slots below SAVE (never overwrite saved s0), forward that
        # word and pass the native single-breakdown side (s1) as argument10.
        .macro FS_COUNTS name, body, side
        .globl \name
\name:
        SAVE
        addiu $sp, $sp, -0x10
        ld $24,0xc0($sp)
        sd $24,0x00($sp)
        sd \side,0x08($sp)
        jal \body
        nop
        addiu $sp, $sp, 0x10
        RESTORE
        jr $31
        nop
        .endm
        FS_COUNTS fs_ghost_hook, fs_ghost_text, $21
        FS_COUNTS fs_counts_single_hook, fs_counts_single, $17
        FS_COUNTS fs_counts_battle_hook, fs_counts_battle, $zero
        .macro FS_TIMED name, side, delta
        .globl \name
\name:
        SAVE
        move $6, \side
        move $7, \delta
        jal fs_timed
        nop
        RESTORE
        jr $31
        nop
        .endm
        FS_TIMED fs_key_hook, $19, $22
        FS_TIMED fs_scratch_hook, $20, $16

#ifdef PLAY_LIFT
        ASSET_HOOK lift_hidden_hook,lift_hidden_call
        GSM_BODY lift_hidden_body,0x00041080,0x00441821,0x2059d8
#endif
# FHS: preserve original bodies and full EE saved registers.
        ASSET_HOOK fhs_restore_hook, fhs_restore_call
        GSM_BODY fhs_restore_body, 0x27bdff80, 0xffbf0070, 0x1f5858
        ASSET_HOOK fhs_commit_hook, fhs_commit_call
        GSM_BODY fhs_commit_body, 0x27bdffb0, 0x27828978, 0x1f06f8
        ASSET_HOOK fhs_speed_hook, fhs_speed_call
        GSM_BODY fhs_speed_body, 0x27bdfe40, 0x3c020026, 0x1f4238
        ASSET_HOOK covers_end_hook, covers_end_call
        GSM_BODY covers_end_body, 0x27bdffb0, 0xffbf0040, 0x1f3938
        ASSET_HOOK fhs_cover_hook, fhs_cover_call
        GSM_BODY fhs_cover_body, 0x27bdff50, 0x24030010, 0x1f3cc8
        ASSET_HOOK fhs_index_hook, fhs_index_call
        GSM_BODY fhs_index_body, 0x00041080, 0x00441821, 0x2058b8
        ASSET_HOOK fhs_index_set_hook, fhs_index_set_call
        GSM_BODY fhs_index_set_body, 0x00041880, 0x00643021, 0x2058e8
        ASSET_HOOK fhs_ab_hook, fhs_ab_call
        .globl fhs_ab_body
fhs_ab_body:
        .word 0x2ca10008
        beq $at,$zero,1f
        .word 0x24070004
        j 0x19b0dc
        nop
1:      j 0x19b10c
        nop
        ASSET_HOOK fhs_ab_set_hook, fhs_ab_set_call
        .globl fhs_ab_set_body
fhs_ab_set_body:
        .word 0x2ca10008
        beq $at,$zero,1f
        .word 0x24080004
        j 0x19b17c
        nop
1:      j 0x19b1ac
        nop
        ASSET_HOOK fhs_velocity_hook, fhs_velocity_call
        GSM_BODY fhs_velocity_body, 0x27bdffe0, 0xffbf0010, 0x1e5a98
        ASSET_HOOK fhs_ring_hook, fhs_ring_call
        GSM_BODY fhs_ring_body, 0x8c820194, 0x24420001, 0x1482f8
        ASSET_HOOK fhs_hud0_hook, fhs_hud0_call
        GSM_BODY fhs_hud0_body, 0x27bdff70, 0xffbf0060, 0x1ffee8
        ASSET_HOOK fhs_hud1_hook, fhs_hud1_call
        GSM_BODY fhs_hud1_body, 0x27bdff70, 0xffbf0060, 0x200248
        ASSET_HOOK fhs_hud2_hook, fhs_hud2_call
        GSM_BODY fhs_hud2_body, 0x27bdff10, 0xffbf00b0, 0x2005a8
        ASSET_HOOK fhs_hud3_hook, fhs_hud3_call
        GSM_BODY fhs_hud3_body, 0x27bdff10, 0xffbf00b0, 0x200ae8
        ASSET_HOOK fhs_hud4_hook, fhs_hud4_call
        GSM_BODY fhs_hud4_body, 0x27bdff10, 0xffbf00b0, 0x201028
        ASSET_HOOK fhs_hud5_hook, fhs_hud5_call
        GSM_BODY fhs_hud5_body, 0x27bdff10, 0xffbf00b0, 0x201568

        ASSET_HOOK fhs_bar_index_hook, fhs_bar_index

        ASSET_HOOK fhs_chart_hook, fhs_chart_call
        GSM_BODY fhs_chart_body, 0x27bdff70, 0xffbf0070, 0x1e65d8
        ASSET_HOOK fhs_prime_hook, fhs_prime_call
        GSM_BODY fhs_prime_body, 0x27bdff90, 0xffbf0060, 0x1e5b88

        ASSET_HOOK lq_setup_hook, lq_setup_call
        GSM_BODY lq_setup_body, 0x27bdffa0, 0xffbf0050, 0x1ea878

        ASSET_HOOK lq_hran_hook, lq_hran_call
        GSM_BODY lq_hran_body, 0x3c02007a, 0x8c4232c4, 0x205c18

        ASSET_HOOK lq_allscr_hook, lq_allscr_call
        GSM_BODY lq_allscr_body, 0x3c02007a, 0x904232c8, 0x205b88

        ASSET_HOOK lq_note_link_hook, lq_note_link
        ASSET_HOOK qr_play_hook, qr_play_call
        ASSET_HOOK qr_decision_hook, qr_decision_call
        ASSET_HOOK qr_choice_hook, qr_choice_call
        ASSET_HOOK qr_continue_hook, qr_continue_call

        .globl player_note_timing_hook
player_note_timing_hook:
        SAVE
        move $5,$18                  # native note object, side byte at +0xa
        jal player_note_timing
        nop
        RESTORE
        jr $31
        nop

#if defined(USB_HID) || defined(PLAY_PREVIEW)
        ASSET_HOOK pve_ctor_hook, pve_ctor_call
        ASSET_HOOK pve_select_init_hook, pve_select_init_call
#endif

#if defined(USB_HID) || defined(PLAY_PREVIEW)
        ASSET_HOOK pve_graph_hook,pve_graph_call
        ASSET_HOOK pve_rival_hook,pve_rival_call
        ASSET_HOOK pve_graph_save_hook,pve_graph_save_call
        ASSET_HOOK pve_cover_save_hook,pve_cover_save_call
        ASSET_HOOK pve_options_save_hook,pve_options_save_call
        ASSET_HOOK pve_options_hook,pve_options_call
#endif

#ifdef PREVIEW_TRACE
        ASSET_HOOK pvt_vblank_hook,pvt_vblank_call
        .globl pvt_set_handler
pvt_set_handler:
        li $3,14
        syscall
        jr $ra
        nop
        .globl pvt_set_tlb_handler
pvt_set_tlb_handler:
        li $3,13
        syscall
        jr $ra
        nop
        .globl pvt_gif_qword
pvt_gif_qword:
        .word 0x78820000             # lq v0,0(a0)
        lui $3,0x1000
        .word 0x7c626000             # sq v0,0x6000(v1), GIF FIFO
        jr $ra
        nop
        .globl pvt_exception_vector
pvt_exception_vector:
        nop
        nop
        # KERNEL exception vector only: reserved k0 is appropriate here.
        lui $26,%hi(spr_buf)
        addiu $26,$26,%lo(spr_buf)
        .word 0x7f400000 # sq register0
        .word 0x7f410010 # sq register1
        .word 0x7f420020 # sq register2
        .word 0x7f430030 # sq register3
        .word 0x7f440040 # sq register4
        .word 0x7f450050 # sq register5
        .word 0x7f460060 # sq register6
        .word 0x7f470070 # sq register7
        .word 0x7f480080 # sq register8
        .word 0x7f490090 # sq register9
        .word 0x7f4a00a0 # sq register10
        .word 0x7f4b00b0 # sq register11
        .word 0x7f4c00c0 # sq register12
        .word 0x7f4d00d0 # sq register13
        .word 0x7f4e00e0 # sq register14
        .word 0x7f4f00f0 # sq register15
        .word 0x7f500100 # sq register16
        .word 0x7f510110 # sq register17
        .word 0x7f520120 # sq register18
        .word 0x7f530130 # sq register19
        .word 0x7f540140 # sq register20
        .word 0x7f550150 # sq register21
        .word 0x7f560160 # sq register22
        .word 0x7f570170 # sq register23
        .word 0x7f580180 # sq register24
        .word 0x7f590190 # sq register25
        .word 0x7f5b01b0 # sq register27
        .word 0x7f5c01c0 # sq register28
        .word 0x7f5d01d0 # sq register29
        .word 0x7f5e01e0 # sq register30
        .word 0x7f5f01f0 # sq register31

        mfc0 $8,$12
        sw $8,512($26)
        mfc0 $8,$13
        sw $8,516($26)
        mfc0 $8,$14
        sw $8,520($26)
        mfc0 $8,$30
        sw $8,524($26)
        mfc0 $8,$8
        sw $8,528($26)
        lui $sp,%hi(spr_buf+18432)
        addiu $sp,$sp,%lo(spr_buf+18432)
        jal pvt_exception_capture
        nop
1:      nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        b 1b
        nop
        ASSET_HOOK pvt_release_hook,pvt_release_call
        ASSET_HOOK pvt_batch_hook,pvt_batch_call
        ASSET_HOOK pvt_idle_hook,pvt_idle_call
        ASSET_HOOK pvt_decode_hook,pvt_decode_call
        GSM_BODY pvt_decode_body, 0x27bdef50, 0x0000402d, 0x1361e8
        ASSET_HOOK pvt_register_hook,pvt_register_call
        GSM_BODY pvt_register_body, 0x8c830000, 0x8c650008, 0x135868
        ASSET_HOOK pvt_submit_hook,pvt_submit_call
        ASSET_HOOK pvt_query_hook,pvt_query_call
        GSM_BODY pvt_query_body, 0x8f878440, 0x3c090035, 0x135778
        ASSET_HOOK pvt_sprite_hook,pvt_sprite_call
        GSM_BODY pvt_sprite_body, 0x27bdffe0, 0x3c0b0035, 0x135678
#endif

# CUSTOMIZE's label under an icon, for a category that 0x15b5b0 does not know (custom_choices.c): s3 = the scene, s0 = the choice
        .globl ch_label_hook
ch_label_hook:
        move $a0, $s3
        jal ch_label
        move $a1, $s0
        j 0x15b984
        move $s1, $v0

# in place of 0x12fd20 for a cell of a hard gauge (0x1fd9bc; launcher, LINCLE PS2): s7 = side * 4, s3 = the cell, s4 = the callback
        .globl exhard_cell_hook
exhard_cell_hook:
        sll $at, $s7, 4
        lui $v0, 0x7a
        addu $v0, $v0, $at
        lw $v0, 0x3428($v0)
        addiu $at, $zero, 5
        bne $v0, $at, 1f
        nop
        move $a2, $s4
        move $a3, $s3
        move $8, $fp
        j exhard_cell
        move $9, $s5
1:      j 0x12fd20
        nop

# The game's words that the launcher changes for LIFT's choice (main.c, lift_words): where, what is there, where it jumps to, 1 more
# for a call; 0 nothing
        .section .rodata.lift_words,"a",@progbits
        .balign 4
        .globl lift_words
lift_words:
        .word 0x20cdf0, 0x0040902d, lift_key_hook + 1
        .word 0x209d78, 0x24080002, lift_cell_hook
        .word 0x209d7c, 0x1448ff3a, 0
        .word 0x20aaa0, 0x8e620000, lift_name_hook
        .word 0x190484, 0x0240202d, lift_panel_hook
        .word 0x190488, 0x0c07650c, 0
        .word 0x222964, 0x0240202d, lift_panel2_hook
        .word 0x222968, 0x0c07650c, 0
        .word 0x1b9888, 0x3c060026, training_step_hook + 1
        .word 0x1bc7ec, 0x0c0738f0, training_row_hook + 1
        .word 0x1bb460, 0x3c020026, training_wide_hook + 1
        .word 0x1bc358, 0x3c020026, training_small_hook + 1
        .word 0x1bc394, 0x3c020026, training_small_hook + 1
        .word 0x1bb330, 0x3c020026, training_now_hook + 1
        .word 0x1bb3c0, 0x3c020026, training_now_hook + 1
        .word 0
