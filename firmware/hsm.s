@ Thumb-2 hooks that connect the official V2.2 firmware to the functions in hsm.c.
@ Assembled together with hsm.c by assemble.py (no need to do it by hand).
@
@ build.py puts a 4 byte branch (or an "ldr.w pc") over each hooked spot. The
@ instructions it covers are redone here before going back.

        .syntax unified
        .thumb

        .equ FLAGS, 0x8009F000          @ u16 CTRL 2, u16 CTRL 3 (their new home)

        .macro addr reg, value
        movw \reg, #((\value) & 0xFFFF)
        movt \reg, #((\value) >> 16)
        .endm

        .macro jump target              @ absolute jump; keeps the flags
        ldr.w pc, .Ljump\@
        .balign 4
.Ljump\@:
        .word \target
        .endm

        .macro hook name
        .global \name
        .type \name, %function
        .thumb_func
\name:
        .endm

        .text

@ ------------------------------------------------------------ LATCH mode ----
@ External switch scan (ROM 0x185DE). r0 = event, [sp] = jack mode;
@ r5/r6 = type and number of the key the firmware is going to send.
        hook amp_key
        ldrh.w r1, [sp]
        cmp r1, #3
        bhs 1f
        movs r1, #2                     @ replaced instructions
        cmp.w r1, r0, lsr #4
        jump 0x000185E5
1:      bl amp_event                    @ r0 = event, r1 = mode
        cbz r0, 2f
        lsrs r6, r0, #4
        movs r5, #4
        jump 0x00018613                 @ send as "pressed"
2:      jump 0x0001862B                 @ ignore

@ Ampero Editor only knows jack modes 0 to 2: LATCH mode shows up as Single FS.
        hook exp_report                 @ end of SetEXP2ConnectType: r0 = mode
        cmp r0, #3
        it hs
        movhs r0, #1
        jump 0x000239AD

        hook exp_dump                   @ in place of GetEXP2ConnectType(r0)
        addr r1, 0x20008928
        ldrh r1, [r1]
        cmp r1, #3
        it hs
        movhs r1, #1
        strh r1, [r0]
        bx lr

@ ------------------------------------------------------------- HSM theme ----

        hook theme_apply                @ start of ChangeSkin (0x7158)
        push {r0, r1, r2, r3, r4, lr}
        bl theme_images                 @ paint or unpaint the pictures
        pop {r0, r1, r2, r3, r4, lr}
        push {r4, r5, lr}               @ replaced instructions
        sub sp, #0x4C
        movs r1, #2
        mov r0, sp
        jump 0x00007161

        hook theme_name                 @ name on GLOBAL > Display (0x179F8), r0 = theme
        cmp r0, #7
        beq 1f
        adds r0, #0xC9                  @ replaced instructions
        addr r12, 0x0001BCDD            @ LoadString
        blx r12
        mov r1, r0
        jump 0x00017A01
1:      movw r1, #:lower16:theme_hsm_name
        movt r1, #:upper16:theme_hsm_name
        jump 0x00017A01

        hook theme_paint_bg             @ background of a hand drawn control (0x39ED4)
        movs r0, #0
        bl theme_color
        addr r12, 0x000115E3            @ GUI_SetColor
        blx r12
        adds r4, #0x10                  @ replaced instruction
        jump 0x00039EDD

        hook theme_paint_inner          @ inside of the same control (0x39FEC)
        movs r0, #1
        bl theme_color
        addr r12, 0x000115E3
        blx r12
        str r6, [sp]                    @ replaced instruction
        jump 0x00039FF5

        hook theme_looper_bg            @ looper screen background (0x445F6)
        movs r0, #2
        bl theme_color
        mov r1, r0
        ldr r0, [r4, #4]
        addr r12, 0x00031C7D            @ WINDOW_SetBkColor
        blx r12
        ldr r0, [r4, #4]                @ replaced instruction
        jump 0x00044601

        hook theme_dialog_bg            @ background of a message box (0x42B6C)
        movs r0, #3
        bl theme_color
        mov r1, r0
        ldr r0, [r4, #4]
        addr r12, 0x00031C7D
        blx r12
        jump 0x00042B75

        hook theme_home                 @ home screen paint (0x47154)
        bl theme_home_paint
        cbz r0, 1f
        jump 0x0004714B                 @ end of the message handler
1:      movs r0, #0x14                  @ replaced instructions
        addr r12, 0x00028F69            @ SetUserColor
        blx r12
        addr r12, 0x000115E3            @ GUI_SetColor
        blx r12
        jump 0x0004715F

        hook theme_slider               @ preset slider skin (0x3A1E0), r0 = item
        push {r0, lr}
        bl theme_slider_thumb
        mov r12, r0
        pop {r0, lr}
        cmp.w r12, #0
        beq 1f
        movs r0, #0
        bx lr
1:      push {r4, lr}                   @ replaced instructions
        mov r4, r0
        ldr r0, [r0, #4]
        sub sp, #0x20
        jump 0x0003A1E9

@ ------------------------------------------------------ global tap tempo ----
@ Start of SetTapTempoVal (ROM 0x28AB8): r0 = time in ms.
        hook tap_entry
        push {r4, lr}
        mov r1, lr
        bl tap_filter
        pop {r4, lr}
        cbz r0, 1f
        push.w {r4, r5, r6, r7, r8, lr} @ replaced instruction
        jump 0x00028ABD
1:      bx lr

@ -------------------------------------------------------- GLOBAL screens ----
@ Each of the five below is called with "bl" from the stock screen code and,
@ when it does not handle the case, does what the replaced instructions did.

        hook hook_tap                   @ tap on a row (0x45F26): r0 = row, r1 = side
        push {r0, r1, r4, lr}
        bl ui_tap
        cmp r0, #0
        pop {r0, r1, r4, lr}
        it ne
        bxne lr
        jump 0x000167D9                 @ the stock row handler

        hook hook_io                    @ drawing of the I/O tab (0x1726A)
        push {r4, lr}
        bl ui_draw_io
        pop {r4, lr}
        cbz r0, 1f
        addr lr, 0x00017A71             @ end of the drawing
        bx lr
1:      add r0, sp, #4                  @ page 1: the stock one goes on
        jump 0x00013EB1

        hook hook_next                  @ ">" button (0x45E7E): r6 = screen state
        ldrb r0, [r6, #2]
        cmp r0, #2
        beq 2f                          @ EXP/FS: pages 1 to 4
        cbnz r0, 1f                     @ another tab
2:      ldrb r0, [r6, #3]
        cmp r0, #3                      @ I/O (pages 1 to 4) and EXP/FS: one forward
        bhs 1f
        adds r0, #1
        strb r0, [r6, #3]
        addr lr, 0x00045EC1             @ leave the button handler
        bx lr
1:      ldrb r0, [r6, #2]               @ replaced instructions
        cmp r0, #1
        bx lr

        hook hook_exp                   @ drawing of the EXP/FS tab (0x1763A): r5 = state
        push {r4, lr}
        bl ui_draw_exp                  @ LATCH mode and page 2 are drawn there
        cbz r0, 1f
        pop {r4, lr}
        addr lr, 0x00017A71             @ end of the drawing
        bx lr
1:      pop {r4, lr}
        ldrb r0, [r5, #3]               @ replaced instructions
        cmp r0, #0
        bx lr

        hook exp_arrow                  @ the stock ">" text of the EXP/FS tab (0x1765E)
        adr r1, 1f
        bx lr
        .balign 4
1:      .asciz ">"
        .balign 4

        hook hook_drag                  @ drag (0x45F72): r0 = msg, r4 = data, r7 = tab
        push {r0, r1, r2, r3, r4, lr}
        mov r1, r4
        mov r2, r5
        mov r3, r7
        bl ui_drag
        cmp r0, #0
        pop {r0, r1, r2, r3, r4, lr}
        bne 1f
        addr r10, 0x51EB851F            @ replaced instruction
        bx lr
1:      addr lr, 0x00046063             @ leave the touch handler
        bx lr

@ ----------------------------------------------------------- CTRL 2 / 3 -----
@ CTRL 2 and CTRL 3 go back to off every time a preset is loaded (0x22E9C),
@ and the scenes learn about it before the preset goes to the audio processor.
        hook preset_reset               @ r0 = preset about to be sent
        push {r0, r1, r2, r3, r4, lr}
        addr r1, FLAGS
        movs r2, #0
        str r2, [r1]
        mov r1, r5                      @ r5 = preset number
        bl scene_loaded
        pop {r0, r1, r2, r3, r4, lr}
        jump 0x000213A9                 @ the replaced call goes on

@ ---------------------------------------------------------------- FS2 HOLD ---
@ A click on FS2 in the layer that holding it opens (0x267A2, which was
@ "b.w 0x2B0FC", the tap tempo). r0 and r1 are the tap's arguments; the CTRL
@ routines ignore them. lr is already the caller's.
        hook fs2_layer
        push {r0, r1, r2, lr}
        bl fs2_layer_target
        mov r2, r0
        pop {r0, r1, r3, lr}
        bx r2

@ The LED scan (0x19B2C, once per millisecond, from the timer interrupt): the
@ pulsing LEDs (state 3) are drawn first; the scan itself ignores that state.
        hook led_scan
        push {r0, r1, r2, r3, r4, lr}
        bl pulse_scan
        pop {r0, r1, r2, r3, r4, lr}
        push.w {r4, r5, r6, r7, r8, r9, r10, r11, r12, lr}   @ replaced instruction
        jump 0x00019B31

@ ----------------------------------------------------------------- scenes ----
        hook fs_entry                   @ start of FS_Process (0xD3B4): r0 = key message
        push {r0, r1, r4, lr}
        bl scene_footswitch
        mov r12, r0
        pop {r0, r1, r4, lr}
        cmp.w r12, #0
        beq 1f
        movs r0, #0
        bx lr
1:      push.w {r4, r5, r6, r7, r8, lr} @ replaced instruction
        jump 0x0000D3B9

        hook save_entry                 @ start of SavePara (0x26234): r0 = preset number
        push {r0, r1, r2, r3, r4, lr}
        bl scene_saving
        pop {r0, r1, r2, r3, r4, lr}
        push.w {r4, r5, r6, r7, r8, r9, r10, r11, r12, lr}   @ replaced instruction
        jump 0x00026239

        hook led_entry                  @ LED routine, normal screens (0x1968A)
        bl scene_leds
        cmp r0, #0
        beq 1f
        jump 0x00019755                 @ end of the routine
1:      addr r4, 0x20009700             @ replaced instructions
        ldrh r0, [r5]
        jump 0x0001968F

        hook home_entry                 @ start of the home screen callback (0x46928)
        push {r0, r1, r4, lr}
        bl scene_home                   @ r0 = message
        mov r12, r0
        pop {r0, r1, r4, lr}
        cmp.w r12, #0
        it ne
        bxne lr
        .global home_original           @ falls through; also called from scenes.c
        .type home_original, %function
        .thumb_func
home_original:
        push.w {r4, r5, r6, r7, r8, r9, r10, r11, lr}        @ replaced instruction
        jump 0x0004692D

        .balign 4
