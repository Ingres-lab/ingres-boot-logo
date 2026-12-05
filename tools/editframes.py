import struct, zlib
from PIL import Image, ImageDraw

BLOB = "/mnt/f4gt/k612-logo/extracted/frame_00.bin"
blob = bytearray(open(BLOB, "rb").read())
assert len(blob) == 62208562

frame_offsets = [0x0, 0x76a738, 0xed4e70, 0x163f5a6, 0x1da9cde, 0x2514416, 0x2c7ebc2, 0x33e92fa]
POCO_FRAMES = [4, 5, 6, 7]
W, Hh, STRIDE = 1080, 2400, 1080*3

emb = Image.open("/mnt/f4gt/k612-logo/extracted/chip_emblem.png").convert("RGBA")
SZ = 430
emb = emb.resize((SZ, SZ), Image.LANCZOS)

def get_frame_img(o):
    doff = struct.unpack_from("<I", blob, o+10)[0]
    px = blob[o+doff : o+doff + STRIDE*Hh]
    # BMP bottom-up BGR -> PIL RGB top-down
    im = Image.frombytes("RGB", (W, Hh), bytes(px), "raw", "BGR", 0, -1)
    return im, doff

def put_frame_img(o, im, doff):
    raw = im.tobytes("raw", "BGR", 0, -1)
    assert len(raw) == STRIDE*Hh
    blob[o+doff : o+doff+len(raw)] = raw

for n in POCO_FRAMES:
    o = frame_offsets[n]
    im, doff = get_frame_img(o)
    im = im.convert("RGBA")
    ImageDraw.Draw(im).rectangle([380, 1060, 700, 1200], fill=(0, 0, 0, 255))
    im.alpha_composite(emb, (540 - SZ//2, 1130 - SZ//2))
    put_frame_img(o, im.convert("RGB"), doff)

open("/mnt/f4gt/k612-logo/extracted/blob_edited.bin", "wb").write(blob)

# gzip measure
co = zlib.compressobj(9, zlib.DEFLATED, 16+15)
gz = co.compress(bytes(blob)) + co.flush()
print("edited gzip length:", len(gz))
print("fits in 192512-0x5000 =", 192512 - 0x5000, "?", len(gz) <= 192512-0x5000)
print("original gzip length was 168232")
open("/mnt/f4gt/k612-logo/extracted/blob_edited.gz", "wb").write(gz)
