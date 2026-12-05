import struct, zlib, lzma, uuid

K = "/mnt/f4gt/k612-logo/"
d = open(K + "imagefv_new.img", "rb").read()
orig_blob = open(K + "extracted/frame_00.bin", "rb").read()
edited_blob = open(K + "extracted/blob_edited.bin", "rb").read()

def al(x, a=4): return (x + a - 1) & ~(a - 1)

# --- outer FV: find type-0x0b FFS, its guided LZMA section ---
assert d[0x1028:0x102c] == b"_FVH"
f = 0x1048
ftype = d[f+18]; size = d[f+20]|(d[f+21]<<8)|(d[f+22]<<16)
assert ftype == 0x0b, ftype
# verify outer ffs header checksum
b = bytearray(d[f:f+24]); b[16]=0;b[17]=0;b[23]=0
assert (0x100 - (sum(b)&0xff))&0xff == d[f+16], "outer ffs ck bad"
sec = f+24
ssize = d[sec]|(d[sec+1]<<8)|(d[sec+2]<<16); stype = d[sec+3]
assert stype == 0x02, stype
g = uuid.UUID(bytes_le=d[sec+4:sec+20])
assert str(g) == "ee4e5898-3914-4259-9d6e-dc7bd79403cf", g
doff = struct.unpack_from("<H", d, sec+20)[0]
lzdata = d[sec+doff: sec+ssize]
inner = lzma.decompress(lzdata, format=lzma.FORMAT_ALONE)
print("[ok] outer parsed, inner FV = %d bytes" % len(inner))

# --- inner FV header checksum ---
assert inner[0x8+40:0x8+44] == b"_FVH"
hb = bytearray(inner[0x8:0x8+72]); hb[50]=0;hb[51]=0
s=0
for i in range(0,72,2): s=(s+(hb[i]|(hb[i+1]<<8)))&0xffff
assert ((-s)&0xffff) == struct.unpack_from("<H", inner, 0x8+50)[0], "inner fv ck bad"
print("[ok] inner FV header checksum valid")

# --- walk inner FV, find logo.img, pull RAW ---
fvlen = struct.unpack_from("<Q", inner, 0x8+32)[0]
p = 0x8 + struct.unpack_from("<H", inner, 0x8+48)[0]
logo = None; names = []
while p+24 < min(0x8+fvlen, len(inner)):
    t = inner[p+18]; sz = inner[p+20]|(inner[p+21]<<8)|(inner[p+22]<<16)
    if sz < 24 or sz == 0xffffff or p+sz > len(inner): break
    # sections
    name=None; raw=None; sp=p+24
    while sp+4 <= p+sz:
        zs = inner[sp]|(inner[sp+1]<<8)|(inner[sp+2]<<16); zt = inner[sp+3]
        if zs < 4: break
        if zt==0x15: name=inner[sp+4:sp+zs].decode("utf-16le","ignore").rstrip("\x00")
        if zt==0x19: raw=inner[sp+4:sp+zs]
        sp = al(sp+zs)
    if name: names.append(name)
    if name == "logo.img": logo = raw
    p = al(p+sz, 8)
print("[ok] inner files:", len(names), "logo.img found:", logo is not None)
assert logo is not None

# --- logo.img: gunzip, split, compare frames ---
assert logo[0x4000:0x4008] == b"LOGO!!!!"
gzlen = struct.unpack_from("<I", logo, 0x400c)[0]
blob = zlib.decompressobj(16+zlib.MAX_WBITS).decompress(logo[0x5000:0x5000+gzlen])
assert len(blob) == len(orig_blob) == 62208562, (len(blob),)
assert blob == edited_blob, "decoded blob != edited blob!"
print("[ok] decoded 62MB blob == edited blob exactly")

offs = [0x0,0x76a738,0xed4e70,0x163f5a6,0x1da9cde,0x2514416,0x2c7ebc2,0x33e92fa]
ends = offs[1:]+[len(blob)]
for n,(o,e) in enumerate(zip(offs,ends)):
    same = blob[o:e] == orig_blob[o:e]
    tag = "UNCHANGED" if same else "CHANGED"
    exp = "unchanged" if n<4 else "changed"
    ok = (same and n<4) or (not same and n>=4)
    print("  frame %d: %s  (expected %s)  %s" % (n, tag, exp, "OK" if ok else "!!WRONG!!"))
    assert ok
print("\n*** SELF-TEST PASSED: imagefv_new.img round-trips correctly ***")
