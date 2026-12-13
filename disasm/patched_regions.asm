; =============================================================================
; ASUS ROG Swift OLED PG32UCDM — Firmware MCM112 Hook-Site Excerpts (MIPS16e)
; Image size: 2031616 bytes (0x1F0000)
; SHA-256   : 6f0836809f9b5ca6ad71482295d60babc9c236a7b7d6386cb9fb92a15fd00d24
; Header    : b'MCM112\xffPG32UCDM\xff' @ 0x00F800
; CRC-8     : stored=0xE0, hardware_computed=0xE0 @ 0x1EFFFF
; =============================================================================

; -----------------------------------------------------------------------------
; Region 1: Executable .text Code Cave (0x86000700..0x86000870)
; Stock: 368 bytes of unused 0xFF padding between boot vectors and main .text.
; Patched: 6 MIPS16e O32-compliant helper routines (362 bytes).
; -----------------------------------------------------------------------------

<Helper_PopupKeyHook>:
0x86000700 (+0x000700): 42a8      lhu v0, 4(s0)
0x86000702 (+0x000702): fff7106c  li a0, 0xfff0 (65520)
0x86000706 (+0x000706): 93e2      subu a0, v0, a0
0x86000708 (+0x000708): 035c      sltiu a0, 3
0x8600070a (+0x00070a): 1360      bteqz 0x86000732
0x8600070c (+0x00070c): fd63      addiu sp, -24
0x8600070e (+0x00070e): 0562      sw ra, 20(sp)
0x86000710 (+0x000710): 04d1      sw s1, 16(sp)
0x86000712 (+0x000712): 2367      move s1, v1
0x86000714 (+0x000714): 0c18db83  jal 0x86020f6c (off 0x020f6c)
0x86000718 (+0x000718): 0b6c      li a0, 11 (0x0b)
0x8600071a (+0x00071a): 8c18dc74  jal 0x8611d370 (off 0x11d370)
0x8600071e (+0x00071e): 0c6c      li a0, 12 (0x0c)
0x86000720 (+0x000720): 8c18dc74  jal 0x8611d370 (off 0x11d370)
0x86000724 (+0x000724): 7167      move v1, s1
0x86000726 (+0x000726): 0491      lw s1, 16(sp)
0x86000728 (+0x000728): 0597      lw a3, 20(sp)
0x8600072a (+0x00072a): ff65      move ra, a3
0x8600072c (+0x00072c): 0363      addiu sp, 24
0x8600072e (+0x00072e): 42a8      lhu v0, 4(s0)
0x86000730 (+0x000730): ff6d      li a1, 255 (0xff)
0x86000732 (+0x000732): 012b      bnez v1, 0x86000736
0x86000734 (+0x000734): 20e8      jr ra
0x86000736 (+0x000736): 10f6246c  lui a0, 0x8604
0x8600073a (+0x00073a): 09f5074c  addiu a0, 19719 (0x4d07)
0x8600073e (+0x00073e): 00ec      jr a0

<Helper_InstantInputSelect>:
0x86000740 (+0x000740): fd63      addiu sp, -24
0x86000742 (+0x000742): 0562      sw ra, 20(sp)
0x86000744 (+0x000744): 04d0      sw s0, 16(sp)
0x86000746 (+0x000746): 046c      li a0, 4 (0x04)
0x86000748 (+0x000748): 8c18671b  jal 0x86106d9c (off 0x106d9c)
0x8600074c (+0x00074c): 342a      bnez v0, 0x860007b6
0x8600074e (+0x00074e): 14f03068  lui s0, 0xa010
0x86000752 (+0x000752): a5f448a0  lbu v0, 11432(s0)
0x86000756 (+0x000756): 016b      li v1, 1 (0x01)
0x86000758 (+0x000758): 6cea      and v0, v1
0x8600075a (+0x00075a): 2d2a      bnez v0, 0x860007b6
0x8600075c (+0x00075c): c6f044a8  lhu v0, 12484(s0)
0x86000760 (+0x000760): 804a      addiu v0, -128
0x86000762 (+0x000762): a94a      addiu v0, -87
0x86000764 (+0x000764): 1b5a      sltiu v0, 27
0x86000766 (+0x000766): 2761      btnez 0x860007b6
0x86000768 (+0x000768): 006c      li a0, 0 (0x00)
0x8600076a (+0x00076a): 2c18250c  jal 0x86043094 (off 0x043094)
0x8600076e (+0x00076e): 8c18c618  jal 0x86106318 (off 0x106318)
0x86000772 (+0x000772): 0372      cmpi v0, 3 (0x03)
0x86000774 (+0x000774): 0a61      btnez 0x8600078a
0x86000776 (+0x000776): c6f040a0  lbu v0, 12480(s0)
0x8600077a (+0x00077a): 026b      li v1, 2 (0x02)
0x8600077c (+0x00077c): 6dea      or v0, v1
0x8600077e (+0x00077e): c6f040c0  sb v0, 12480(s0)
0x86000782 (+0x000782): 026c      li a0, 2 (0x02)
0x86000784 (+0x000784): 8c18cd19  jal 0x86106734 (off 0x106734)
0x86000788 (+0x000788): 1610      b 0x860007b6
0x8600078a (+0x00078a): c6f040a0  lbu v0, 12480(s0)
0x8600078e (+0x00078e): 036b      li v1, 3 (0x03)
0x86000790 (+0x000790): 6beb      neg v1, v1
0x86000792 (+0x000792): 6cea      and v0, v1
0x86000794 (+0x000794): c6f040c0  sb v0, 12480(s0)
0x86000798 (+0x000798): 0b6c      li a0, 11 (0x0b)
0x8600079a (+0x00079a): 8c18dc74  jal 0x8611d370 (off 0x11d370)
0x8600079e (+0x00079e): 0c6c      li a0, 12 (0x0c)
0x860007a0 (+0x0007a0): 8c18dc74  jal 0x8611d370 (off 0x11d370)
0x860007a4 (+0x0007a4): 0d6c      li a0, 13 (0x0d)
0x860007a6 (+0x0007a6): 8c18dc74  jal 0x8611d370 (off 0x11d370)
0x860007aa (+0x0007aa): 0e6c      li a0, 14 (0x0e)
0x860007ac (+0x0007ac): 8c18dc74  jal 0x8611d370 (off 0x11d370)
0x860007b0 (+0x0007b0): 0c6a      li v0, 12 (0x0c)
0x860007b2 (+0x0007b2): c6f046c0  sb v0, 12486(s0)
0x860007b6 (+0x0007b6): 0597      lw a3, 20(sp)
0x860007b8 (+0x0007b8): 0490      lw s0, 16(sp)
0x860007ba (+0x0007ba): 0363      addiu sp, 24
0x860007bc (+0x0007bc): 00ef      jr a3
0x860007be (+0x0007be): 0065      nop

<Helper_KeyPreProcessHook>:
0x860007c0 (+0x0007c0): 42a8      lhu v0, 4(s0)
0x860007c2 (+0x0007c2): 092a      bnez v0, 0x860007d6
0x860007c4 (+0x0007c4): fd63      addiu sp, -24
0x860007c6 (+0x0007c6): 0562      sw ra, 20(sp)
0x860007c8 (+0x0007c8): 046c      li a0, 4 (0x04)
0x860007ca (+0x0007ca): 8c18671b  jal 0x86106d9c (off 0x106d9c)
0x860007ce (+0x0007ce): 0822      beqz v0, 0x860007e0
0x860007d0 (+0x0007d0): 0597      lw a3, 20(sp)
0x860007d2 (+0x0007d2): ff65      move ra, a3
0x860007d4 (+0x0007d4): 0363      addiu sp, 24
0x860007d6 (+0x0007d6): 10f6216c  lui a0, 0x8601
0x860007da (+0x0007da): f7f4054c  addiu a0, -17179 (0xbce5)
0x860007de (+0x0007de): 00ec      jr a0
0x860007e0 (+0x0007e0): 47a0      lbu v0, 7(s0)
0x860007e2 (+0x0007e2): 0672      cmpi v0, 6 (0x06)
0x860007e4 (+0x0007e4): 0660      bteqz 0x860007f2
0x860007e6 (+0x0007e6): 0872      cmpi v0, 8 (0x08)
0x860007e8 (+0x0007e8): 0460      bteqz 0x860007f2
0x860007ea (+0x0007ea): 0972      cmpi v0, 9 (0x09)
0x860007ec (+0x0007ec): 0260      bteqz 0x860007f2
0x860007ee (+0x0007ee): 0c18d001  jal 0x86000740 (off 0x000740)
0x860007f2 (+0x0007f2): 016a      li v0, 1 (0x01)
0x860007f4 (+0x0007f4): 0597      lw a3, 20(sp)
0x860007f6 (+0x0007f6): 0363      addiu sp, 24
0x860007f8 (+0x0007f8): 00ef      jr a3
0x860007fa (+0x0007fa): 0065      nop

<Helper_SafeNoSigTimer5>:
0x860007fc (+0x0007fc): 14f0306a  lui v0, 0xa010
0x86000800 (+0x000800): c6f044aa  lhu v0, 12484(v0)
0x86000804 (+0x000804): 804a      addiu v0, -128
0x86000806 (+0x000806): a84a      addiu v0, -88
0x86000808 (+0x000808): 1a5a      sltiu v0, 26
0x8600080a (+0x00080a): 0160      bteqz 0x8600080e
0x8600080c (+0x00080c): 20e8      jr ra
0x8600080e (+0x00080e): 10f6326a  lui v0, 0x8612
0x86000812 (+0x000812): 7af3014a  addiu v0, -11423 (0xd361)
0x86000816 (+0x000816): 00ea      jr v0

<Helper_OsdEventFilter>:
0x86000818 (+0x000818): c6f00048  addiu s0, 12480 (0x30c0)
0x8600081c (+0x00081c): 62a8      lhu v1, 4(s0)
0x8600081e (+0x00081e): 804b      addiu v1, -128
0x86000820 (+0x000820): a84b      addiu v1, -88
0x86000822 (+0x000822): 1a5b      sltiu v1, 26
0x86000824 (+0x000824): 1260      bteqz 0x8600084a
0x86000826 (+0x000826): 46a0      lbu v0, 6(s0)
0x86000828 (+0x000828): 0272      cmpi v0, 2 (0x02)
0x8600082a (+0x00082a): 0d60      bteqz 0x86000846
0x8600082c (+0x00082c): 0372      cmpi v0, 3 (0x03)
0x8600082e (+0x00082e): 0b60      bteqz 0x86000846
0x86000830 (+0x000830): 0672      cmpi v0, 6 (0x06)
0x86000832 (+0x000832): 0960      bteqz 0x86000846
0x86000834 (+0x000834): 0772      cmpi v0, 7 (0x07)
0x86000836 (+0x000836): 0760      bteqz 0x86000846
0x86000838 (+0x000838): 0872      cmpi v0, 8 (0x08)
0x8600083a (+0x00083a): 0560      bteqz 0x86000846
0x8600083c (+0x00083c): 0a72      cmpi v0, 10 (0x0a)
0x8600083e (+0x00083e): 0360      bteqz 0x86000846
0x86000840 (+0x000840): 0b72      cmpi v0, 11 (0x0b)
0x86000842 (+0x000842): 0160      bteqz 0x86000846
0x86000844 (+0x000844): 20e8      jr ra
0x86000846 (+0x000846): 006a      li v0, 0 (0x00)
0x86000848 (+0x000848): 46c0      sb v0, 6(s0)
0x8600084a (+0x00084a): 20e8      jr ra

<Helper_RefreshMenuTimeout>:
0x8600084c (+0x00084c): 42a8      lhu v0, 4(s0)
0x8600084e (+0x00084e): 804a      addiu v0, -128
0x86000850 (+0x000850): a84a      addiu v0, -88
0x86000852 (+0x000852): 1a5a      sltiu v0, 26
0x86000854 (+0x000854): 0560      bteqz 0x86000860
0x86000856 (+0x000856): 10f6236a  lui v0, 0x8603
0x8600085a (+0x00085a): e7f3094a  addiu v0, 15337 (0x3be9)
0x8600085e (+0x00085e): 00ea      jr v0
0x86000860 (+0x000860): 10f6236a  lui v0, 0x8603
0x86000864 (+0x000864): e7f4114a  addiu v0, 15601 (0x3cf1)
0x86000868 (+0x000868): 00ea      jr v0
0x8600086a (+0x00086a) .. 0x8600086f: [erased 0xFF flash padding: 6 bytes]

; -----------------------------------------------------------------------------
; Region 2: UserInterfaceInstantKeyCheck (0x86033DD0..0x86033DE0)
; Stock: Only wakes monitor when PowerStatus == 3 (_POWER_STATUS_SAVING).
; Patched: Trampoline to Helper_InstantInputSelect — opens standalone Input Select
; (ucOsdEventMsg = 12, usOsdState = 216) immediately whenever ActiveRegionCount == 0.
; -----------------------------------------------------------------------------

<UserInterfaceInstantKeyCheck>:
0x86033dd0 (+0x033dd0): 10f6206c  lui a0, 0x8600
0x86033dd4 (+0x033dd4): 40f7014c  addiu a0, 1857 (0x0741)
0x86033dd8 (+0x033dd8): 00ec      jr a0
0x86033dda (+0x033dda): 0065      nop
0x86033ddc (+0x033ddc): 2622      beqz v0, 0x86033e2a
0x86033dde (+0x033dde): 14f0306a  lui v0, 0xa010

; -----------------------------------------------------------------------------
; Region 3: OsdDispEventProc Entry (0x86043D58..0x86043D70)
; Stock: Processes background NO SIGNAL / power-saving OSD events unconditionally.
; Patched: Calls Helper_OsdEventFilter at 0x86043D64 to drop background events
; {2, 3, 6, 7, 8, 10, 11} while Input Select (usOsdState 216..241) is open.
; -----------------------------------------------------------------------------

<OsdDispEventProc>:
0x86043d58 (+0x043d58): fa63      addiu sp, -48
0x86043d5a (+0x043d5a): 0b62      sw ra, 44(sp)
0x86043d5c (+0x043d5c): 0ad1      sw s1, 40(sp)
0x86043d5e (+0x043d5e): 09d0      sw s0, 36(sp)
0x86043d60 (+0x043d60): 14f03068  lui s0, 0xa010
0x86043d64 (+0x043d64): 0c180602  jal 0x86000818 (off 0x000818)
0x86043d68 (+0x043d68): 46a0      lbu v0, 6(s0)
0x86043d6a (+0x043d6a): 1672      cmpi v0, 22 (0x16)
0x86043d6c (+0x043d6c): a0f31760  bteqz 0x860444de

; -----------------------------------------------------------------------------
; Region 4a: RTDKeyMessageProc Popup Check (0x86044736..0x86044744)
; Stock: Reads usOsdState; during 0xFFF0 ('DisplayPort' banner) or 0xFFF1
; ('DisplayPort NO SIGNAL' 5s popup), button presses fail all menu checks and get dropped.
; Patched: Calls Helper_PopupKeyHook at 0x8604473A — on any button press, immediately
; calls OsdDisableOsd(), cancels popup timers 11 & 12, and dispatches the key in the same tick.
; -----------------------------------------------------------------------------
0x86044736 (+0x044736): e0f2022a  bnez v0, 0x86044cfe
0x8604473a (+0x04473a): 0c18c001  jal 0x86000700 (off 0x000700)
0x8604473e (+0x04473e): 0065      nop
0x86044740 (+0x044740): 14f0306c  lui a0, 0xa010

; -----------------------------------------------------------------------------
; Region 4b: RTDKeyMessageProc ModeState 2 Timer 5 Re-arm (0x860447E6..0x860447F0)
; Stock: Unconditionally re-arms Timer 5 (NO SIGNAL banner trigger) during port scan.
; Patched: Calls Helper_SafeNoSigTimer5 at 0x860447EA to skip Timer 5 while Input Select is open.
; -----------------------------------------------------------------------------
0x860447e6 (+0x0447e6): 056d      li a1, 5 (0x05)
0x860447e8 (+0x0447e8): 646c      li a0, 100 (0x64)
0x860447ea (+0x0447ea): 0c18ff01  jal 0x860007fc (off 0x0007fc)
0x860447ee (+0x0447ee): 0065      nop

; -----------------------------------------------------------------------------
; Region 5: RTDKeyMessageProc ModeState 3 ('NO SIGNAL') Handler (0x86044A72..0x86044AA4)
; Stock: sltiu v1, 217 treats usOsdState == 216 (Input Select root) as < 217 and resets OSD.
; Patched: Lowered threshold at 0x86044A78 from 217 -> 214 so Input Select stays open,
; and hooked Timer 5 re-arm at 0x86044A9E via Helper_SafeNoSigTimer5.
; -----------------------------------------------------------------------------
0x86044a72 (+0x044a72): c6f044aa  lhu v0, 12484(v0)
0x86044a76 (+0x044a76): 6f42      addiu v1, v0, -1
0x86044a78 (+0x044a78): d65b      sltiu v1, 214
0x86044a7a (+0x044a7a): 0860      bteqz 0x86044a8c
0x86044a7c (+0x044a7c): 3172      cmpi v0, 49 (0x31)
0x86044a7e (+0x044a7e): 0660      bteqz 0x86044a8c
0x86044a80 (+0x044a80): 5672      cmpi v0, 86 (0x56)
0x86044a82 (+0x044a82): 0460      bteqz 0x86044a8c
0x86044a84 (+0x044a84): 5f72      cmpi v0, 95 (0x5f)
0x86044a86 (+0x044a86): 0260      bteqz 0x86044a8c
0x86044a88 (+0x044a88): 0c18db83  jal 0x86020f6c (off 0x020f6c)
0x86044a8c (+0x044a8c): 016c      li a0, 1 (0x01)
0x86044a8e (+0x044a8e): 8c18c81a  jal 0x86106b20 (off 0x106b20)
0x86044a92 (+0x044a92): 0065      nop
0x86044a94 (+0x044a94): dff60f22  beqz v0, 0x86044836
0x86044a98 (+0x044a98): 056d      li a1, 5 (0x05)
0x86044a9a (+0x044a9a): e0f1146c  li a0, 0x01f4 (500)
0x86044a9e (+0x044a9e): 0c18ff01  jal 0x860007fc (off 0x0007fc)
0x86044aa2 (+0x044aa2): 0065      nop

; -----------------------------------------------------------------------------
; Region 6a: KeyPreProcess Hook Site (0x86044D5C..0x86044D66)
; Stock: Calls KeyPreProcess (0x8600BCE4), which only opens Main OSD when video is active.
; Patched: Calls Helper_KeyPreProcessHook (routes idle key press with 0 active video
; straight to Helper_InstantInputSelect).
; -----------------------------------------------------------------------------
0x86044d5c (+0x044d5c): 41c8      sh v0, 2(s0)
0x86044d5e (+0x044d5e): 0c18f001  jal 0x860007c0 (off 0x0007c0)
0x86044d62 (+0x044d62): 0065      nop
0x86044d64 (+0x044d64): 0b2a      bnez v0, 0x86044d7c

; -----------------------------------------------------------------------------
; Region 6b: OSD Menu Timeout Refresh & ModeState Guard (0x86044DF6..0x86044E24)
; Stock: Blocks directional/enter keys for Input Select when ModeState != 4.
; Patched: Calls Helper_RefreshMenuTimeout at 0x86044DFA, widens state range to 216..241,
; and removes the ModeState == 4 restriction at 0x86044E18.
; -----------------------------------------------------------------------------
0x86044df6 (+0x044df6): 46f180a2  lbu a0, 12608(v0)
0x86044dfa (+0x044dfa): 0c181302  jal 0x8600084c (off 0x00084c)
0x86044dfe (+0x044dfe): 0065      nop
0x86044e00 (+0x044e00): d217      b 0x86044da6
0x86044e02 (+0x044e02): 42a8      lhu v0, 4(s0)
0x86044e04 (+0x044e04): fff71f6b  li v1, 0xffff (65535)
0x86044e08 (+0x044e08): 804a      addiu v0, -128
0x86044e0a (+0x044e0a): a84a      addiu v0, -88
0x86044e0c (+0x044e0c): 6cea      and v0, v1
0x86044e0e (+0x044e0e): 1a5a      sltiu v0, 26
0x86044e10 (+0x044e10): ca60      bteqz 0x86044da6
0x86044e12 (+0x044e12): 8c184714  jal 0x8610511c (off 0x10511c)
0x86044e16 (+0x044e16): 0472      cmpi v0, 4 (0x04)
0x86044e18 (+0x044e18): 0065      nop
0x86044e1a (+0x044e1a): 0792      lw v0, 28(sp)
0x86044e1c (+0x044e1c): 46f180a2  lbu a0, 12608(v0)
0x86044e20 (+0x044e20): 0c18face  jal 0x86033be8 (off 0x033be8)
