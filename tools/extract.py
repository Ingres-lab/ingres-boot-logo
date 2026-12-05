import struct, uuid, os
from PIL import Image

out = open("/mnt/f4gt/k612-logo/imagefv_inner.bin", "rb").read()
dstdir = "/mnt/f4gt/k612-logo/extracted"
os.makedirs(dstdir, exist_ok=True)

def al(x, a=4):
    return (x + a - 1) & ~(a - 1)

def parse_fv(buf, base):
    fvlen = struct.unpack_from("<Q", buf, 32)[0]
    hdrlen = struct.unpack_from("<H", buf, 48)[0]
    p = hdrlen
    files = []
    while p + 24 < min(fvlen, len(buf)):
        ftype = buf[p+18]
        size = buf[p+20] | (buf[p+21] << 8) | (buf[p+22] << 16)
        if size < 24 or size == 0xffffff or p + size > len(buf):
            break
        secbuf = buf[p+24:p+size]
        name = None; raw = None
        sp = 0
        while sp + 4 <= len(secbuf):
            ssize = secbuf[sp] | (secbuf[sp+1]<<8) | (secbuf[sp+2]<<16)
            stype = secbuf[sp+3]
            if ssize < 4 or sp+ssize > len(secbuf): break
            body = secbuf[sp+4:sp+ssize]
            if stype == 0x15:
                name = body.decode("utf-16le","ignore").rstrip("\x00")
            elif stype == 0x19:
                raw = body
            sp = al(sp+ssize)
        if name and raw is not None:
            files.append((name, raw))
        p = al(p + size, 8)
    return files

files = parse_fv(out[0x8:], 0x8)
for name, raw in files:
    path = os.path.join(dstdir, name.replace("/","_"))
    open(path, "wb").write(raw)
    info = ""
    if raw[:2] == b"BM":
        w = struct.unpack_from("<i", raw, 18)[0]
        h = struct.unpack_from("<i", raw, 22)[0]
        bpp = struct.unpack_from("<H", raw, 28)[0]
        info = "BMP %dx%d %dbpp" % (w, h, bpp)
        try:
            Image.open(path).convert("RGBA").save(path + ".png")
        except Exception as e:
            info += " (PIL:%s)" % e
    print("%-48s %7d  %s" % (name, len(raw), info))
