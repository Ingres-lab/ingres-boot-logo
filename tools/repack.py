import struct, zlib, lzma, sys

K = "/mnt/f4gt/k612-logo/"
E = K + "extracted/"

orig_outer = bytearray(open(K + "imagefv_a.img", "rb").read())
orig_inner = open(K + "imagefv_inner.bin", "rb").read()
new_gz = open(E + "blob_edited.gz", "rb").read()         # from editframes.py
orig_blob = open(E + "frame_00.bin", "rb").read()        # 62MB decompressed, original
edited_blob = open(E + "blob_edited.bin", "rb").read()   # 62MB, frames 4-7 edited

# ---------- checksum helpers ----------
def sum8(b):
    return sum(b) & 0xff

def ffs_header_checksum(hdr24):
    b = bytearray(hdr24[:24])
    b[16] = 0; b[17] = 0; b[23] = 0          # Header ck, File ck, State zeroed
    return (0x100 - sum8(b)) & 0xff

def fv_header_checksum(hdr):
    b = bytearray(hdr)
    b[50] = 0; b[51] = 0                      # zero the checksum u16
    s = 0
    for i in range(0, len(b), 2):
        s = (s + (b[i] | (b[i+1] << 8))) & 0xffff
    return (-s) & 0xffff

# ---- verify helpers reproduce originals ----
assert ffs_header_checksum(orig_outer[0x1048:0x1048+24]) == orig_outer[0x1048+16] == 0xb8, "outer ffs ck mismatch"
assert ffs_header_checksum(orig_inner[0x18a988:0x18a988+24]) == orig_inner[0x18a988+16] == 0x18, "inner ffs ck mismatch"
assert fv_header_checksum(orig_outer[0x1000:0x1000+72]) == struct.unpack_from("<H", orig_outer, 0x1000+50)[0], "outer fv ck"
assert fv_header_checksum(orig_inner[0x8:0x8+72]) == struct.unpack_from("<H", orig_inner, 0x8+50)[0], "inner fv ck"
print("[ok] checksum helpers reproduce all 4 original checksums")

# ---------- 1. build new logo.img RAW container ----------
orig_logo = orig_inner[0x18a9bc:0x18a9bc+192512]           # original RAW payload
assert orig_logo[0x4000:0x4008] == b"LOGO!!!!"
GZOFF = 0x5000
NL = GZOFF + len(new_gz)
NL = (NL + 3) & ~3                                          # 4-byte align
logo = bytearray(orig_logo[:GZOFF])                        # keep header+table (through 0x5000)
logo += new_gz
logo += b"\x00" * (NL - len(logo))
struct.pack_into("<I", logo, 0x400c, len(new_gz))          # update compressed-length field
assert len(logo) == NL
print("[ok] new logo.img RAW = %d bytes (was 192512), gz=%d" % (NL, len(new_gz)))

# ---------- 2. rebuild logo.img FFS file ----------
ffs_hdr = bytearray(orig_inner[0x18a988:0x18a988+24])       # keep GUID/type/attr/state
uiface = orig_inner[0x18a9a0:0x18a9b8]                      # USER_IFACE section + pad (24 bytes)
assert len(uiface) == 24
raw_sec = bytearray(4)
raw_sec[3] = 0x19                                           # RAW section type
secsize = 4 + NL
raw_sec[0] = secsize & 0xff; raw_sec[1] = (secsize>>8)&0xff; raw_sec[2] = (secsize>>16)&0xff
raw_sec += logo
ffs_body = uiface + raw_sec
ffs_size = 24 + len(ffs_body)
ffs_hdr[20] = ffs_size & 0xff; ffs_hdr[21] = (ffs_size>>8)&0xff; ffs_hdr[22] = (ffs_size>>16)&0xff
ffs_hdr[16] = ffs_header_checksum(ffs_hdr)                 # header ck (File ck[17]=0xAA, state[23]=0xf8 preserved)
new_logo_ffs = bytes(ffs_hdr) + bytes(ffs_body)
print("[ok] new logo.img FFS = %d bytes (was 192564)" % len(new_logo_ffs))

# ---------- 3. rebuild inner FV ----------
BLK = 4096
inner = bytearray(orig_inner[:0x18a988])                   # everything before logo.img FFS
# 8-align the file start is already satisfied (0x18a988 % 8 == 0)
inner += new_logo_ffs
content_end = len(inner)
# pad file to 8-align for FV cleanliness
while len(inner) % 8: inner.append(0x00)
# FvLength spans from base 0x8; round content up to whole blocks
need = len(inner) - 0x8
new_fvlen = ((need + BLK - 1) // BLK) * BLK
total = 0x8 + new_fvlen
inner += b"\x00" * (total - len(inner))                    # original inner pads with 0x00
numblocks = new_fvlen // BLK
struct.pack_into("<Q", inner, 0x8+32, new_fvlen)
struct.pack_into("<I", inner, 0x8+56, numblocks)           # blockmap numblocks
struct.pack_into("<H", inner, 0x8+50, 0)
struct.pack_into("<H", inner, 0x8+50, fv_header_checksum(inner[0x8:0x8+72]))
print("[ok] new inner FV: fvlen=0x%x numblocks=%d total=%d (was 0x1ba000/442)" % (new_fvlen, numblocks, total))

# ---------- 4. LZMA compress inner FV ----------
new_lzma = lzma.compress(bytes(inner), format=lzma.FORMAT_ALONE,
                         filters=[{"id": lzma.FILTER_LZMA1, "preset": 9}])
# sanity: decompress must match
assert lzma.decompress(new_lzma, format=lzma.FORMAT_ALONE) == bytes(inner)
print("[ok] LZMA inner -> %d bytes (orig section payload was 108861)" % len(new_lzma))

# ---------- 5. rebuild outer FFS (type 0x0b) + guided section ----------
sec_hdr = bytearray(orig_outer[0x1060:0x1060+24])          # GUID_DEFINED section header (24B, dataoff=24)
new_secsize = 24 + len(new_lzma)
sec_hdr[0] = new_secsize & 0xff; sec_hdr[1] = (new_secsize>>8)&0xff; sec_hdr[2] = (new_secsize>>16)&0xff
outer_ffs_hdr = bytearray(orig_outer[0x1048:0x1048+24])
new_ffs_size = 24 + new_secsize
outer_ffs_hdr[20] = new_ffs_size & 0xff; outer_ffs_hdr[21] = (new_ffs_size>>8)&0xff; outer_ffs_hdr[22] = (new_ffs_size>>16)&0xff
outer_ffs_hdr[16] = ffs_header_checksum(outer_ffs_hdr)
new_outer_ffs = bytes(outer_ffs_hdr) + bytes(sec_hdr) + new_lzma
print("[ok] new outer FFS = %d bytes (was 108909)" % len(new_outer_ffs))

# ---------- 6. assemble new imagefv image ----------
out = bytearray(orig_outer)                                # keep partition size + trailing data past FV
FV_END = 0x1000 + 0x600000
assert 0x1048 + len(new_outer_ffs) < FV_END, "outer FFS overflows FV!"
out[0x1048:FV_END] = b"\xff" * (FV_END - 0x1048)           # erase FV free space
out[0x1048:0x1048+len(new_outer_ffs)] = new_outer_ffs
open(K + "imagefv_new.img", "wb").write(out)
print("[ok] wrote imagefv_new.img (%d bytes)" % len(out))
