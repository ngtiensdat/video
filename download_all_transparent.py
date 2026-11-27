import urllib.request
import os
import io
from PIL import Image

output_dir = "E:/VIDEO AI/studio-web/assets/memes/images"

replacements = {
    "meme_kekw.png": "01M63M20925HB2E3Y88M1W72D1",
    "meme_gigachad.png": "01M4HB73W2Z4HVBDCRYC1Q8NPF",
    "meme_pepe_laugh.png": "01M4BQ9HMR25HCB8FF8GHZZ01X",
    "meme_sus_among_us.png": "01KX174HY6DWDBH0ZFTGXF44MT",
    "meme_cat_laugh.png": "01M1AFMHQJCBM33K9TQJZ7A307",
    "meme_crying_cat.png": "01KXXKEZBMKVC71G8KN5FGQHFM",
    "meme_cat_jam.png": "01M3SN5WDFBR18C0G8ZHHSKE2X",
    "meme_thug_life.png": "01M202W8ZD02M2PJ8KS3JQS97S"
}

for filename, emote_id in replacements.items():
    url = f"https://cdn.7tv.app/emote/{emote_id}/4x.webp"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req) as r:
            im = Image.open(io.BytesIO(r.read())).convert("RGBA")
            target_path = os.path.join(output_dir, filename)
            im.save(target_path, "PNG")
            print(f"Updated {filename}: size={im.size}, mode={im.mode}")
    except Exception as e:
        print(f"Error {filename}: {e}")

# Check all 41 files
all_files = [f for f in os.listdir(output_dir) if f.endswith(".png")]
opaque_files = []
for f in all_files:
    p = os.path.join(output_dir, f)
    im = Image.open(p)
    if im.mode != "RGBA":
        opaque_files.append(f)
        continue
    corners = [im.getpixel((0,0))[3], im.getpixel((im.width-1, 0))[3], im.getpixel((0, im.height-1))[3], im.getpixel((im.width-1, im.height-1))[3]]
    if not any(c == 0 for c in corners):
        opaque_files.append(f)

print(f"\nTotal memes: {len(all_files)}")
print(f"Fully transparent stickers: {len(all_files) - len(opaque_files)}")
print(f"Remaining opaque files: {opaque_files}")
