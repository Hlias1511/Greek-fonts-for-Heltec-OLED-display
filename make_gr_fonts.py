from PIL import Image, ImageFont, ImageDraw

FONT_PATH = r"C:\Windows\Fonts\segoeui.ttf"
OUT_FILE = r"src\graphics\fonts\OLEDDisplayFontsGR.cpp"

SIZES = [
    ("ArialMT_Plain_10_GR", 10, 13),
    ("ArialMT_Plain_16_GR", 16, 19),
    ("ArialMT_Plain_24_GR", 24, 28),
]

def render_char(font, ch_code, height):
    if ch_code == 32:
        w = max(3, height // 4)
        return 0, w, b""
    try:
        char = bytes([ch_code]).decode("cp1253")
    except Exception:
        return None

    bbox = font.getbbox(char)
    if not bbox:
        return None
    left, top, right, bottom = bbox
    x_offset = -min(0, left)
    width = max(1, right + x_offset)

    img = Image.new("1", (width, height), 0)
    draw = ImageDraw.Draw(img)
    draw.text((x_offset, 0), char, font=font, fill=1)

    bytes_per_col = (height + 7) // 8
    cols = []
    for x in range(width):
        col_bytes = bytearray(bytes_per_col)
        for y in range(height):
            if img.getpixel((x, y)):
                col_bytes[y // 8] |= (1 << (y % 8))
        cols.append(bytes(col_bytes))

    while len(cols) > 1 and all(b == 0 for b in cols[-1]):
        cols.pop()

    num_cols = len(cols)
    advance = max(num_cols + 1, int(round(font.getlength(char))))
    raw = b"".join(cols)
    return len(raw), advance, raw

def build_font_array(name, pt_size, height):
    font = ImageFont.truetype(FONT_PATH, pt_size)
    first_char = 32
    num_chars = 224  # 32..255

    jump_table = bytearray()
    bitmap_data = bytearray()

    for code in range(first_char, first_char + num_chars):
        res = render_char(font, code, height)
        if res is None or res[0] == 0:
            adv = max(3, height // 4) if code == 32 else 3
            jump_table += bytes([0xFF, 0xFF, 0x00, adv])
        else:
            size_bytes, advance, raw = res
            offset = len(bitmap_data)
            jump_table += bytes([
                (offset >> 8) & 0xFF,
                offset & 0xFF,
                size_bytes & 0xFF,
                advance & 0xFF
            ])
            bitmap_data += raw

    lines = [
        f"const uint8_t {name}[] PROGMEM = {{",
        f"    0x{pt_size:02X}, // Width: {pt_size}",
        f"    0x{height:02X}, // Height: {height}",
        f"    0x{first_char:02X}, // First Char: {first_char}",
        f"    0x{num_chars:02X}, // Number of chars: {num_chars}",
        "    // Jump Table:"
    ]
    for i in range(0, len(jump_table), 4):
        c = first_char + (i // 4)
        b = jump_table[i:i+4]
        lines.append(f"    0x{b[0]:02X}, 0x{b[1]:02X}, 0x{b[2]:02X}, 0x{b[3]:02X}, // {c}")

    lines.append("    // Font Data:")
    for i in range(0, len(bitmap_data), 16):
        chunk = ", ".join(f"0x{x:02X}" for x in bitmap_data[i:i+16])
        lines.append(f"    {chunk},")
    lines.append("};\n")
    return "\n".join(lines)

output = [
    "#ifdef OLED_GR",
    '#include "OLEDDisplayFontsGR.h"',
    ""
]
for name, pt, h in SIZES:
    output.append(build_font_array(name, pt, h))
output.append("#endif // OLED_GR\n")

with open(OUT_FILE, "w", encoding="utf-8") as f:
    f.write("\n".join(output))

print("OK! Generated with Segoe UI:", OUT_FILE)
