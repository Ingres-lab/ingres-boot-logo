# ingres boot logo — teardown & rebuild kit

Boot/power-on splash reverse-engineering for the **Xiaomi POCO F4 GT** (`ingres`,
Redmi K50 Gaming — SM8450 / waipio, Snapdragon 8 Gen 1), as running the custom
**Neo OS** 6.12 GKI kernel.

This repo documents where the boot logo actually lives, the exact nested format,
and ships the original partition dumps, the extracted art, and the tools to
unpack (and later repack) it.

> ⚠️ **Private repo.** `original/imagefv_a.img` and `original/abl_a.img` are
> Xiaomi/Qualcomm proprietary firmware dumps from one device. Do not redistribute.

---

## TL;DR — where the logo is

The `splash` partition that you'd expect to hold the logo is **completely empty**
(32 MiB of zeros — `original/splash.img.gz` unpacks to all-zero; md5 of a pure
zero-fill). On MIUI 13+ / Android the boot art moved into the **`imagefv`**
partition, wrapped in several layers:

```
imagefv  (partition, 48 MiB, ~6 MiB used)
└─ UEFI Firmware Volume (_FVH)
   └─ FFS file, type 0x0B (FV image)
      └─ GUID_DEFINED section  ee4e5898-3914-4259-9d6e-dc7bd79403cf  = EDK2 LZMA
         └─ inner UEFI Firmware Volume  (1.81 MiB)
            ├─ logo.img                         ← the 8-frame boot logo
            ├─ battery_symbol_*.bmp             ← charging / low-battery screens
            └─ tsens_thermal_*.bmp              ← overheat screens
```

`abl_a` (the UEFI ABL bootloader, 8 MiB partition, only ~203 KiB used) contains
**no** `splash`/`logo` strings — it renders the logo out of `imagefv`.

### `logo.img` internal format

`logo.img` (192512-byte RAW section) is Xiaomi's **`LOGO!!!!`** container:

| offset | field |
|--------|-------|
| `0x0000` | 0x4000 bytes of zero padding |
| `0x4000` | magic `LOGO!!!!` |
| `0x4008` | u32 count/flags (`0x2a`) |
| `0x400C` | u32 (`0x29128`) |
| `0x4014` | table of per-frame **decompressed** sizes (≈`0x76a738` = 1080·2400·3 + 54 per full frame) |
| `0x5000` | single **gzip** stream |

The gzip stream decompresses to **62,208,562 bytes = 8 concatenated 1080×2400
24-bpp BMP frames** (each starts with `BM`):

| # | frame | shown when |
|---|-------|-----------|
| 0 | **Redmi** (white) + "Powered by android" | normal boot |
| 1 | **Redmi** (yellow) | variant |
| 2 | **FASTBOOT** (orange) | fastboot mode |
| 3 | ⚠ red triangle "The system has been destroyed" | dm-verity failure |
| 4–7 | **POCO** (yellow) + unlock-lock glyph | POCO-branded boot |

See `extracted/frames/_all_frames.png` for the montage.

---

## Layout

```
original/      imagefv_a.img, abl_a.img, splash.img.gz   (device dumps)
extracted/
  logo.img                 raw LOGO!!!! container
  imagefv_inner.bin        LZMA-decompressed inner UEFI FV
  frames/                  the 8 boot frames (1080×2400 PNG) + montage
  charging/                battery/thermal BMPs (raw .bmp + rendered .png)
tools/                     python unpackers (PIL required; no binwalk needed)
docs/                      REPACK.md — how to rebuild & flash
```

## Tools (Python 3, `PIL` only)

| script | does |
|--------|------|
| `tools/fvparse.py`  | parse outer imagefv UEFI FV, find the LZMA section |
| `tools/unlzma.py`   | LZMA-decompress inner FV → `imagefv_inner.bin` |
| `tools/inner.py`    | list inner FV FFS files (names + sections) |
| `tools/extract.py`  | dump every FFS RAW payload; render BMPs to PNG |
| `tools/declogo.py`  | find gzip stream(s) in `logo.img`, inflate, split BMP frames |

Paths inside the scripts point at the original working tree
(`/mnt/f4gt/k612-logo/...`); adjust before reuse.

## Dumping from the device

```sh
adb root
adb pull /dev/block/by-name/imagefv_a  imagefv_a.img
adb pull /dev/block/by-name/abl_a      abl_a.img
adb pull /dev/block/by-name/splash     splash.img
```

(`splash` symlinks to `sde60`, `imagefv_a`→`sde20`, `abl_a`→`sde11` on this unit.)

See `docs/REPACK.md` for the (reversible) rebuild + flash procedure.

---

## ⛔ VERDICT: `imagefv` is signed — the pre-OS logo cannot be changed

Tested on 2026-12-05: a byte-perfect repack (POCO wordmark → Snapdragon chip,
`verify.py` round-trips it exactly) was flashed to `imagefv_a`. The phone **booted
normally but ABL refused to draw the logo** and showed its built-in "bootloader
unlocked" text instead.

Reason: immediately after the 6 MiB firmware volume, the partition carries a
**Qualcomm signed-image footer** — an ASN.1/DER X.509 certificate chain + RSA-PSS
signature (`3082…`/`308202…` at `0x601218`,`0x601470`,`0x601721`) over a SHA-384
hash table of the FV payload. Editing the payload invalidates the hash, so ABL's
verification fails. This is enforced **even with the bootloader unlocked**.

- Re-signing needs Xiaomi's private key (impossible).
- Patching ABL to skip the check is impossible too — ABL sits in Qualcomm's fused
  PBL→XBL→ABL secure-boot chain, which unlocking does **not** disable; a modified
  ABL won't load (brick).

**Therefore the only customizable boot visual on ingres is the Android
`bootanimation`** (`/product/media/bootanimation.zip`, unsigned, in the OS). The
tools here remain a complete, correct `imagefv` unpack/repack reference.
