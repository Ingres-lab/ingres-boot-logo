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
- [ ] Repacker script (`tools/repack.py`) — TODO
- [ ] New logo design flashed & verified on-device
