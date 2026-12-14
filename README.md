# ASUS ROG Swift OLED PG32UCDM (`MCM112`) — 0ms No-Signal, Input-Select & Power-Button Firmware Patch

![ASUS PG32UCDM DisplayPort NO SIGNAL popup](assets/no-signal-popup.jpg)

Open-source binary patcher (pure Python 3, zero external dependencies) for the **ASUS ROG Swift OLED PG32UCDM** scalar firmware (**`MCM112`**, Realtek RX3081 MIPS16e).

## Why This Exists

I run a dual-monitor setup, and ASUS's stock firmware and companion software are atrocious. Whenever a connected machine powers off, sleeps, or switches inputs, the monitor throws up an unskippable `"DisplayPort NO SIGNAL"` / input-source banner and **completely locks out every physical button — including the 5-way joystick and the Power button — for ~5 seconds**. Even on normal desktop, pressing the physical Power button doesn't actually turn the monitor off on the first press (forcing a redundant 2-press `"Power: Turn Off"` confirmation dialog), and powering the monitor back on stalls for another **3–5 seconds** on the ROG boot splash before even starting video signal search.

Since ASUS's software is hot garbage and offers zero way to disable these delays, I reverse-engineered the Realtek RX3081 MIPS16e firmware image and patched every single one of them straight out of the binary.

### What It Fixes (`0 ms` Response Everywhere)
1. **0ms Button & Joystick Response During `"NO SIGNAL"` / Input Banners:**
   * Eliminates the **~5-second button & joystick lockout** during `"DisplayPort NO SIGNAL"` / `"HDMI NO SIGNAL"` / `"USB Type-C NO SIGNAL"` popups (`usOsdState == 0xFFF1`), input-source info banners (`"DisplayPort"` / `"HDMI"`, `usOsdState == 0xFFF0`), and background port scanning (`ModeState == 2` / `3`).
   * Pressing any joystick direction or shortcut button **dismisses the popup and opens `Input Select` in the very same main-loop tick (`0 ms` delay)**.
2. **0ms Single-Press Power-OFF (Any State, Zero Confirmation Dialog):**
   * Eliminates the **5-second Power button lockout** during `"NO SIGNAL"` (`0xFFF1`) and source banners (`0xFFF0`).
   * Eliminates the **2-press `"Power: Turn Off"` confirmation popup** (`Dialog 32`, `usOsdState == 245`, 10s `Timer 54`) — a **single press** of the physical Power button immediately disables any OSD popup, blanks the OLED D-Domain to pure `0`-nit black `(0, 0, 0)` on tick 0 (`0 ms`), turns off the power LED, and enters standby while **preserving** `Key Lock`, `Power Key Lock`, the USB firmware update guard (`usOsdState` `243..244`), and automatic standby **OLED Pixel Cleaning** (`0x860381E0`).
3. **0ms Power-ON (Skips 3–5s ROG Boot Logo Hold):**
   * Skips the **3–5 second ROG Boot Logo hold timer** (`OsdDispShowLogo @ 0x86031074` + `Timer 3` `3000`/`5000 ms` @ `0x86044678`) so pressing Power to turn the monitor ON advances `ModeState 0 -> 1 -> 2` (`SEARCH`) immediately (`0 ms` splash stall, and no bright boot logo flash in a dark room).

---

> [!CAUTION]
> **Disclaimer — Use at Your Own Risk**
> * **No proprietary firmware binaries are hosted in this repository.** You must download the official `MCM112` firmware archive directly from ASUS Support.
> * This patch is **strictly for the `ASUS ROG Swift OLED PG32UCDM` running firmware `MCM112`** (`SHA-256: b947c99c13f884091b63d6270f9f9f356494f7d7723fe04c732a2f8a6078227d`). `tools/build_patch.py` enforces an exact `SHA-256` and model-header check and will refuse to patch any other model (`PG32UCDP`, `PG27UCDM`, etc.) or firmware version.
> * Flashing modified firmware is done entirely **at your own risk** and may void manufacturer warranty. The authors accept no responsibility for hardware damage or malfunction.
> * **Hardware Dual-Bank Safety:** The PG32UCDM uses a Dual-Bank flash layout — flashing updates only the secondary User Code Bank while keeping your previously running firmware intact in the other bank for instant hardware rollback (Buttons `2 + 4` on AC power-on).

---

## Quick Start

### 1. Patch the Official `MCM112` Firmware
1. Download the official **`ASUS_PG32UCDM_MCM112`** firmware package from the [ASUS ROG PG32UCDM Support Page](https://rog.asus.com/monitors/27-to-31-5-inches/rog-swift-oled-pg32ucdm/helpdesk_bios/) and extract `USBFlashDriveUpdate/PG32UCDM.bin`.
2. Run the patcher:
   ```bash
   python3 tools/build_patch.py /path/to/stock/PG32UCDM.bin ./PG32UCDM_patched.bin
   python3 tools/build_patch.py --verify ./PG32UCDM_patched.bin
   ```
3. Verify the output digest matches:
   * **Stock `PG32UCDM.bin` SHA-256:** `b947c99c13f884091b63d6270f9f9f356494f7d7723fe04c732a2f8a6078227d` (`CRC-8 = 0x3E`)
   * **Patched `PG32UCDM.bin` SHA-256:** `c7769b3bb81b84214949e692518a823a468fb72623bdd34ef1abc6e259c9fe8e` (`CRC-8 = 0xF3`, `542` bytes modified out of `2,031,616`)

### 2. Flash via USB Drive (macOS / Windows / Linux)
1. Format a USB flash drive as **FAT32 with MBR (`512`-byte sectors)**.
   * *Note: The monitor's bootloader (`0x8610B080`) strictly requires FAT32 (`0x0B` / `0x0C` MBR or GPT Basic Data FAT32) and rejects exFAT / NTFS.*
   * macOS example: `diskutil eraseDisk FAT32 PG32UCDM MBRFormat /dev/diskX`
2. Copy `PG32UCDM_patched.bin` to the root of the USB drive named **`PG32UCDM.bin`**:
   * macOS tip: use `cp -X ./PG32UCDM_patched.bin /Volumes/PG32UCDM/PG32UCDM.bin` to avoid AppleDouble `._PG32UCDM.bin` files.
3. With the monitor powered **ON**, plug the USB drive into the **USB Upgrade port** (the USB-A port directly next to the 3.5mm headphone jack).
   * **Preserving Your OSD Settings:** User settings live in separate EEPROM/NVRAM outside the 31-sector code image. If your monitor is **already on `MCM112`**, simply **skip `All Reset`** — the NVRAM schema magic (`0x0A / 0xFD / 0x06` checked in `RTDNVRamStartup @ 0x86042914`) is unchanged, so all your calibration, shortcuts, and `MyFavorite` slots remain intact.
4. **Press and hold the center of the 5-way joystick for >5 seconds** until `"Updating firmware..."` appears (~5–6 minutes; the monitor reboots automatically at `100%`).

### 3. Hardware Dual-Bank Rollback (Optional)
To revert to the firmware version installed immediately prior to flashing:
1. Unplug the monitor's AC power cord (keep DP/HDMI connected).
2. Press and hold physical **Buttons 2 & 4** (on both sides of the center joystick) simultaneously, and plug the AC power cord back in while holding them until the monitor powers up.

---

## Inspecting Before / After Diffs

You can view the exact instruction-level **MIPS16e assembly diff** and **hex diff** of all hook sites right in Git without needing any binary files:

```bash
git diff stock-mcm112..HEAD -- disasm/patched_regions.asm
git diff stock-mcm112..HEAD -- disasm/hexdump_regions.txt
```

---

## Technical Root Cause & Patch Architecture

### Why Stock Firmware Freezes Input & Stalls Power Toggles
1. **Popup State Drop (`RTDKeyMessageProc @ 0x8604473A`):**
   When signal drops or an input changes, `usOsdState` (`[0xA01030C4]`) is set to `0xFFF1` (`"NO SIGNAL"` popup, ~5s Timer 11/12) or `0xFFF0` (input source banner). Because `usOsdState` is neither `0` (idle) nor a registered interactive menu ID, `RTDKeyMessageProc` drops every button press until the 5-second popup timer expires.
2. **Power-Saving-Only Gate (`UserInterfaceInstantKeyCheck @ 0x86033DD0`):**
   Stock firmware only opens the standalone `Input Select` menu (`ucOsdEventMsg = 12`, `usOsdState = 216`) once `SysPowerGetPowerStatus() == 3` (`_POWER_STATUS_SAVING`). While in `ModeState == 2` (`SEARCH`) or `ModeState == 3` (`NOSIGNAL`), button presses are ignored.
3. **Port-Scan Clobbering (`0x86043D64`, `0x86044A78`, `0x86044E0A`):**
   During background port scanning without video, the main loop fires `NO SIGNAL` / sleep OSD events (`{2, 3, 6, 7, 8, 10, 11}`), re-arms `Timer 5` (`0x860447EA`, `0x86044A9E`), resets `usOsdState < 217` in `ModeState 3` (`0x86044A78`), and blocks `Input Select` directional keys whenever `ModeState != 4` (`0x86044E18`).
4. **Power Button Lockout & 2-Press Dialog (`RTDKeyPowerKeyAllowCheck @ 0x86043398`):**
   Called from `RTDKeyPowerKeyProc @ 0x8604331A`: when `usOsdState >= 243` (including `0xFFF0` banners and `0xFFF1` `"NO SIGNAL"`), `sltiu v0, 243` fails and returns `0`, ignoring the Power button for 5 seconds. When `usOsdState < 243`, it queues `ucOsdEventMsg = 33` (`Dialog 32`, `"Power: Turn Off"`, `usOsdState = 245`) and returns `0`, requiring a second physical press before entering standby.
5. **3–5s ROG Boot Logo Gate (`ModeState 0 @ 0x86044678` & `SysModeHandler @ 0x861041AC`):**
   On power-on, `0x8604467A` calls `OsdDispShowLogo` (`0x86031074`, which sets `[0xA01030C0] |= 1`) and arms `Timer 3` (`3000` or `5000 ms`). `SysModeHandler` (`0x861041AC -> 0x86123764`) polls `([0xA01030C0] & 1)` every tick and refuses to advance from `ModeState 1` (`INITIAL`) to `ModeState 2` (`SEARCH`) until `Timer 3` expires.

### Patch Map (Realtek RX3081 MIPS16e, XIP Base `0x86000000`)
Seven MIPS16e O32-ABI-compliant helper routines (`506` bytes total, 24-byte stack frames preserving outgoing arg slots `0(sp)..15(sp)`, no branch delay slots in 16-bit mode) are placed in unused `0xFF` `.text` padding at `0x86000700..0x860008FA`:

| Helper / Hook (`vaddr`) | Hook Site(s) | Behavior |
| :--- | :--- | :--- |
| `Helper_PopupKeyHook` (`0x86000700`) | `0x8604473A` | Immediately dismisses `0xFFF0 / 0xFFF1 / 0xFFF2` via `OsdDisableOsd` (`0x86020F6C`), cancels popup timers `11` & `12` (`0x8611D370`), and dispatches the pressed key in the **same tick**. |
| `Helper_InstantInputSelect` (`0x86000740`) | `0x86033DD0` | Whenever `SysRegionGetDisplayStateCount(4 == ACTIVE) == 0` (and OLED standby `[0xA01031E0] == 0`), cancels timers `11..14` and sets `ucOsdEventMsg = 12` (`[0xA01030C6]`) to open `Input Select` immediately. |
| `Helper_KeyPreProcessHook` (`0x860007C4`) | `0x86044D5E` | Routes any joystick/hotkey press when `usOsdState == 0` and `ActiveCount == 0` directly to `Helper_InstantInputSelect`. |
| `Helper_SafeNoSigTimer5` (`0x86000800`) | `0x860447EA`, `0x86044A9E` | Suppresses `Timer 5` (`NO SIGNAL` popup trigger) re-arming while OLED standby (`[0xA01031E0] != 0`) or `Input Select` (`usOsdState` `216..241`) is active. |
| `Helper_OsdEventFilter` (`0x86000824`) | `0x86043D64` | Drops pending OSD popup events during OLED power-off (`[0xA01031E0] != 0`) and drops background port-scan events `{2, 3, 6, 7, 8, 10, 11}` while `Input Select` (`216..241`) is open. |
| `Helper_RefreshMenuTimeout` (`0x86000860`) | `0x86044DFA` (+ `0x044A78`, `0x044E0A..0x044E18`) | Refreshes `Input Select` timeout on key activity and enables full directional/enter navigation across `ModeState` `2`, `3`, and `4`. |
| `Helper_InstantPowerOffCheck` (`0x86000880`) | `0x8604331A` | Single-press `0 ms` Power-OFF in any state: disables any active OSD/popup, clears pending OSD events, cancels timers `{3, 5, 11..14, 54}`, blanks OLED D-Domain to `(0, 0, 0)` on tick 0, and enters standby / OLED Pixel Cleaning. |
| Boot Logo Skip (`b 0x860446a6`) | `0x86044678` | Replaces `bnez v0, 0x860446a6` with `b 0x860446a6` to bypass `OsdDispShowLogo` (`0x86031074`) and 3–5s `Timer 3`, advancing `ModeState 0 -> 1 -> 2` with `0 ms` delay. |

### Hardware CRC-8 Verification
The monitor's USB bootloader (`0x8611B050..0x8611B364`) masks `[0x1EFFFF]` to `0xFF`, computes **CRC-8 (`poly = 0x07`, `init = 0x00`)** across all `0x1F0000` bytes, and compares the result against byte `0x1EFFFF` (`0x3E` stock -> `0xF3` patched). `tools/build_patch.py` reproduces and verifies this exact hardware check.
