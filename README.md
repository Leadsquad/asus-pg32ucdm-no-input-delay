# ASUS ROG Swift OLED PG32UCDM (`MCM112`) — 0ms No-Signal / Input-Select Firmware Patch

![ASUS PG32UCDM DisplayPort NO SIGNAL popup](assets/no-signal-popup.jpg)

Open-source binary patcher (pure Python 3, zero external dependencies) for the **ASUS ROG Swift OLED PG32UCDM** scalar firmware (**`MCM112`**, Realtek RX3081 MIPS16e).

## Why This Exists

I run a dual-monitor setup, and ASUS's stock firmware and companion software are atrocious. Whenever a connected machine powers off, sleeps, or switches inputs, the monitor throws up an unskippable `"DisplayPort NO SIGNAL"` / input-source banner and **completely locks out every physical button and the 5-way joystick for ~5 seconds**. Until that popup expires and the monitor finally crawls into deep sleep, nothing responds — you cannot switch inputs, open the menu, or dismiss the banner.

Since ASUS's software is hot garbage and offers zero way to disable this lockout, I reverse-engineered the Realtek RX3081 MIPS16e firmware image and patched the delay straight out of the binary.

### What It Fixes
Eliminates the **~5-second button & joystick lockout** during:
* `"DisplayPort NO SIGNAL"` / `"HDMI NO SIGNAL"` / `"USB Type-C NO SIGNAL"` popups (`usOsdState == 0xFFF1`)
* Input-source info banners (`"DisplayPort"` / `"HDMI"`, `usOsdState == 0xFFF0`)
* Background port scanning / input switching when no active video signal is present (`ModeState == 2` / `3`)

Pressing any joystick direction or shortcut button now **dismisses the popup and opens `Input Select` in the very same main-loop tick (`0 ms` delay)**.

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
   * **Patched `PG32UCDM.bin` SHA-256:** `6f0836809f9b5ca6ad71482295d60babc9c236a7b7d6386cb9fb92a15fd00d24` (`CRC-8 = 0xE0`, `394` bytes modified out of `2,031,616`)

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

You can view the exact instruction-level **MIPS16e assembly diff** and **hex diff** of all 7 hook sites right in Git without needing any binary files:

```bash
git diff stock-mcm112..patched-mcm112 -- disasm/patched_regions.asm
git diff stock-mcm112..patched-mcm112 -- disasm/hexdump_regions.txt
```

---

## Technical Root Cause & Patch Architecture

### Why Stock Firmware Freezes Input for ~5 Seconds
1. **Popup State Drop (`RTDKeyMessageProc @ 0x8604473A`):**
   When signal drops or an input changes, `usOsdState` (`[0xA01030C4]`) is set to `0xFFF1` (`"NO SIGNAL"` popup, ~5s Timer 11/12) or `0xFFF0` (input source banner). Because `usOsdState` is neither `0` (idle) nor a registered interactive menu ID, `RTDKeyMessageProc` drops every button press until the 5-second popup timer expires.
2. **Power-Saving-Only Gate (`UserInterfaceInstantKeyCheck @ 0x86033DD0`):**
   Stock firmware only opens the standalone `Input Select` menu (`ucOsdEventMsg = 12`, `usOsdState = 216`) once `SysPowerGetPowerStatus() == 3` (`_POWER_STATUS_SAVING`, `ModeState == 4`). While in `ModeState == 2` (`SEARCH`) or `ModeState == 3` (`NOSIGNAL`), button presses are ignored.
3. **Port-Scan Clobbering (`0x86043D64`, `0x86044A78`, `0x86044E0A`):**
   During background port scanning without video, the main loop fires `NO SIGNAL` / sleep OSD events (`{2, 3, 6, 7, 8, 10, 11}`), re-arms `Timer 5` (`0x860447EA`, `0x86044A9E`), resets `usOsdState < 217` in `ModeState 3` (`0x86044A78`), and blocks `Input Select` directional keys whenever `ModeState != 4` (`0x86044E18`).

### Patch Map (Realtek RX3081 MIPS16e, XIP Base `0x86000000`)
Six MIPS16e O32-ABI-compliant helper routines (`362` bytes total, 24-byte stack frames preserving outgoing arg slots `0(sp)..15(sp)`, no branch delay slots in 16-bit mode) are placed in unused `0xFF` `.text` padding at `0x86000700..0x8600086A`:

| Helper (`vaddr`) | Hook Site(s) | Behavior |
| :--- | :--- | :--- |
| `Helper_PopupKeyHook` (`0x86000700`) | `0x8604473A` | Immediately dismisses `0xFFF0 / 0xFFF1 / 0xFFF2` via `OsdDisableOsd` (`0x86020F6C`), cancels popup timers `11` & `12` (`0x8611D370`), and dispatches the pressed key in the **same tick**. |
| `Helper_InstantInputSelect` (`0x86000740`) | `0x86033DD0` | Whenever `SysRegionGetDisplayStateCount(4 == ACTIVE) == 0`, cancels timers `11..14` and sets `ucOsdEventMsg = 12` (`[0xA01030C6]`) to open `Input Select` immediately without waiting for sleep. |
| `Helper_KeyPreProcessHook` (`0x860007C0`) | `0x86044D5E` | Routes any joystick/hotkey press when `usOsdState == 0` and `ActiveCount == 0` directly to `Helper_InstantInputSelect`. |
| `Helper_SafeNoSigTimer5` (`0x860007FC`) | `0x860447EA`, `0x86044A9E` | Suppresses `Timer 5` (`NO SIGNAL` popup trigger) re-arming while `Input Select` (`usOsdState` `216..241`) is open. |
| `Helper_OsdEventFilter` (`0x86000818`) | `0x86043D64` | Drops background port-scan OSD events `{2, 3, 6, 7, 8, 10, 11}` while `Input Select` (`216..241`) is open so background scanning cannot close the menu. |
| `Helper_RefreshMenuTimeout` (`0x8600084C`) | `0x86044DFA` (+ `0x044A78`, `0x044E0A..0x044E18`) | Refreshes `Input Select` timeout on key activity and enables full directional/enter navigation across `ModeState` `2`, `3`, and `4`. |

### Hardware CRC-8 Verification
The monitor's USB bootloader (`0x8611B050..0x8611B364`) masks `[0x1EFFFF]` to `0xFF`, computes **CRC-8 (`poly = 0x07`, `init = 0x00`)** across all `0x1F0000` bytes, and compares the result against byte `0x1EFFFF` (`0x3E` stock -> `0xE0` patched). `tools/build_patch.py` reproduces and verifies this exact hardware check.
