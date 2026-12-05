# Repacking & flashing a custom boot logo

The format is fully reversible. The repack is the unpack run backwards:

1. **Edit frames.** Replace any of the 8 `extracted/frames/boot_frame_NN.png`
   (keep **1080×2400**). Frame 0 (Redmi/white) and frames 4–7 (POCO) are the
   normal boot art. Convert each back to a **24-bpp BMP, bottom-up** (standard BMP).
2. **Concatenate** the 8 BMPs in order → one blob.
3. **gzip** the blob (level 9).
4. **Rebuild the `LOGO!!!!` header**: magic at `0x4000`, then the table of
   per-frame *decompressed* sizes, then the gzip stream at `0x5000`; zero-pad the
   front `0x4000` and tail to the original RAW length (192512) or recompute the
   FFS/section sizes to match the new length.
5. **Rebuild the inner FV**: keep each FFS file's GUID and USER_IFACE name; only
   `logo.img`'s RAW section changes. Re-emit the inner `_FVH`.
6. **LZMA-compress** the inner FV (`lzma`, `FORMAT_ALONE`), wrap it back in the
   GUID_DEFINED section (`ee4e5898-…`) inside the outer FV's type-0x0B FFS file,
   fix the section/FV lengths and checksums.
7. **Flash both slots:**
   ```sh
   fastboot flash imagefv_a imagefv_new.img
   fastboot flash imagefv_b imagefv_new.img
   ```

## Safety / recovery

- Device is **unlocked** (Neo OS); AVB is disabled, so an unsigned `imagefv`
  should still boot. The logo is cosmetic — a bad image = wrong/blank splash, not
  a hard brick, as long as the FV stays structurally valid and within partition size.
- **Backups:** `original/imagefv_a.img` restores slot A; the untouched **slot B**
  is the fallback. Keep one known-good slot while testing.
- Easiest first test: edit only a `charging/*.bmp` (plain BMP, no container) to
  confirm the repack+flash path before touching `logo.img`.

## Status

- [x] Unpack pipeline (imagefv → LZMA → inner FV → logo.img → 8 BMP frames)
- [x] Original dumps + extracted art archived
- [x] Repacker (`tools/editframes.py` → `tools/repack.py` → `tools/verify.py`)
- [x] Snapdragon chip emblem flashed to imagefv_a & verified booting (2026-12-05)

## Working toolchain (this repo)

The repack is implemented and verified end-to-end:

1. `tools/mkchip.py`    — generates `extracted/chip_emblem.png` (Snapdragon-style SoC).
2. `tools/editframes.py`— composites the emblem over the POCO wordmark (x406-674,
   y1090-1171, center 540,1130) on frames 4-7, writing pixels straight into the
   decompressed BMP blob, then gzips it.
3. `tools/repack.py`    — rebuilds logo.img (`LOGO!!!!` + new gzip), grows the inner
   FV by whole 4096-byte blocks (FvLength/numblocks/16-bit FV checksum updated),
   LZMA-compresses it, rebuilds the outer type-0x0B FFS (size + 8-bit header
   checksum; File checksum stays fixed 0xAA since attr=0x00), emits `imagefv_new.img`.
   It first asserts its checksum helpers reproduce all four original checksums.
4. `tools/verify.py`    — re-unpacks `imagefv_new.img` the same way ABL would and
   asserts the 62 MB blob equals the edited blob and frames 0-3 are byte-identical.

Result: `build/imagefv_new.img` flashed to `imagefv_a`; device boots to Android,
readback md5 matches. `imagefv_b` left pristine as the on-device fallback.
