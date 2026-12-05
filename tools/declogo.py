import struct, zlib, io, gzip
from PIL import Image

d = open("/mnt/f4gt/k612-logo/extracted/logo.img", "rb").read()

# find all gzip streams
offs = []
i = 0
while True:
    j = d.find(b"\x1f\x8b\x08", i)
    if j < 0:
        break
    offs.append(j); i = j + 1
print("gzip streams at:", [hex(o) for o in offs])

for n, o in enumerate(offs):
    # decompress a gzip member starting at o (zlib with gzip window)
    dobj = zlib.decompressobj(16 + zlib.MAX_WBITS)
    try:
        raw = dobj.decompress(d[o:])
    except Exception as e:
        print(n, hex(o), "decompress error", e); continue
    print("stream %d @0x%x -> %d bytes" % (n, o, len(raw)))
    path = "/mnt/f4gt/k612-logo/extracted/frame_%02d" % n
    open(path + ".bin", "wb").write(raw)
    # is it a BMP?
    if raw[:2] == b"BM":
        w = struct.unpack_from("<i", raw, 18)[0]
        h = struct.unpack_from("<i", raw, 22)[0]
        bpp = struct.unpack_from("<H", raw, 28)[0]
        print("   BMP %dx%d %dbpp" % (w, h, bpp))
        try:
            Image.open(io.BytesIO(raw)).convert("RGBA").save(path + ".png")
        except Exception as e:
            print("   PIL:", e)
    else:
        # maybe raw BGRA/BGR full screen
        n3 = len(raw)
        for bpp, mode, rawmode in [(3,"RGB","BGR"),(4,"RGBA","BGRA")]:
            if n3 % (1080*bpp) == 0:
                h = n3 // (1080*bpp)
                print("   raw candidate 1080x%d %dbpp" % (h, bpp*8))
