import lzma, struct, uuid

d = open("/mnt/f4gt/k612-logo/imagefv_a.img", "rb").read()
start = 0x1078
blob = d[start:0x1048 + 108909]

# EDK2 LZMA = .lzma alone format: 5 bytes props + 8 bytes uncompressed size
dec = lzma.LZMADecompressor(format=lzma.FORMAT_ALONE)
out = dec.decompress(blob)
print("decompressed %d bytes" % len(out))
open("/mnt/f4gt/k612-logo/imagefv_inner.bin", "wb").write(out)

# scan inner for _FVH and image-ish content
import re
for name, sig in [("_FVH", b"_FVH"), ("MZ", b"MZ"), ("PNG", b"\x89PNG"),
                  ("JPEG", b"\xff\xd8\xff"), ("BMP", b"BM")]:
    offs = [m.start() for m in re.finditer(re.escape(sig), out)]
    print(name, len(offs), [hex(o) for o in offs[:8]])
