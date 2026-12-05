import struct, uuid, sys

d = open("/mnt/f4gt/k612-logo/imagefv_a.img", "rb").read()

def al(x, a=4):
    return (x + a - 1) & ~(a - 1)

SECTYPE = {0x01:"COMPRESSION",0x02:"GUID_DEFINED",0x10:"PE32",0x11:"PIC",
    0x12:"TE",0x13:"DXE_DEPEX",0x14:"VERSION",0x15:"USER_IFACE",0x16:"COMPAT16",
    0x17:"FV_IMAGE",0x18:"FREEFORM_GUID",0x19:"RAW",0x1b:"PEI_DEPEX",0x1c:"SMM_DEPEX"}

def sections(buf, base, depth=0):
    p = 0
    while p + 4 <= len(buf):
        size = buf[p] | (buf[p+1] << 8) | (buf[p+2] << 16)
        stype = buf[p+3]
        if size < 4 or p + size > len(buf):
            break
        name = SECTYPE.get(stype, "?")
        print("  "*depth + "sec @abs0x%x type=0x%02x(%s) size=%d" % (base+p, stype, name, size))
        body = buf[p+4:p+size]
        if stype == 0x17:
            parse_fv(body, base+p+4, depth+1)
        elif stype == 0x02:
            g = uuid.UUID(bytes_le=body[0:16]); doff = struct.unpack_from("<H", body, 16)[0]
            print("  "*(depth+1) + "guid=%s dataoff=%d" % (g, doff))
        elif stype == 0x15:
            print("  "*(depth+1) + "ui=%r" % body.decode("utf-16le", "ignore"))
        elif stype in (0x19, 0x18):
            print("  "*(depth+1) + "RAW datalen=%d head=%s" % (len(body), body[:16].hex()))
        p = al(p + size)

def parse_fv(buf, base, depth):
    if buf[40:44] != b"_FVH":
        print("  "*depth + "(no _FVH)"); return
    fvlen = struct.unpack_from("<Q", buf, 32)[0]
    hdrlen = struct.unpack_from("<H", buf, 48)[0]
    p = hdrlen
    while p + 24 < min(fvlen, len(buf)):
        ftype = buf[p+18]
        size = buf[p+20] | (buf[p+21] << 8) | (buf[p+22] << 16)
        if size < 24 or size == 0xffffff or p + size > len(buf):
            break
        g = uuid.UUID(bytes_le=buf[p:p+16])
        print("  "*depth + "FFS @abs0x%x type=0x%02x size=%d guid=%s" % (base+p, ftype, size, g))
        sections(buf[p+24:p+size], base+p+24, depth+1)
        p = al(p + size, 8)

f = 0x1048
size = d[f+20] | (d[f+21] << 8) | (d[f+22] << 16)
print("top FFS size=%d type=0x%02x" % (size, d[f+18]))
sections(d[f+24:f+size], f+24)
