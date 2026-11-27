import urllib.request, json, io, os
from PIL import Image, ImageSequence

def get_composite_emote(emote_id):
    url = f"https://cdn.7tv.app/emote/{emote_id}/4x.webp"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req) as r:
        im = Image.open(io.BytesIO(r.read()))
        canvas = Image.new("RGBA", im.size, (0, 0, 0, 0))
        for frame in ImageSequence.Iterator(im):
            canvas.alpha_composite(frame.convert("RGBA"))
            bbox = canvas.getbbox()
            if bbox and (bbox[2] - bbox[0]) > im.width * 0.6 and (bbox[3] - bbox[1]) > im.height * 0.6:
                break
        return canvas

folder = "E:/VIDEO AI/studio-web/assets/memes/images"

# 1. GigaChad
gc = get_composite_emote("01M4HB73W2Z4HVBDCRYC1Q8NPF")
gc.save(os.path.join(folder, "meme_gigachad.png"), "PNG")
print("Saved GigaChad:", gc.size, gc.getbbox())

# 2. Huh Cat
query_str = "query($q: String!) { emotes(query: $q, limit: 10) { items { id name } } }"
payload = json.dumps({"query": query_str, "variables": {"q": "huh"}}).encode("utf-8")
req = urllib.request.Request("https://7tv.io/v3/gql", data=payload, headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"})
with urllib.request.urlopen(req) as resp:
    data = json.loads(resp.read().decode("utf-8"))
    for it in data.get("data", {}).get("emotes", {}).get("items", []):
        try:
            im = get_composite_emote(it["id"])
            bbox = im.getbbox()
            if bbox and (bbox[2] - bbox[0]) > im.width * 0.6:
                print("Found Huh Cat:", it["id"], it["name"], im.size, bbox)
                im.save(os.path.join(folder, "meme_huh_cat.png"), "PNG")
                break
        except Exception:
            pass

# Check all 41
weird = []
for f in sorted(os.listdir(folder)):
    if f.endswith(".png"):
        im = Image.open(os.path.join(folder, f))
        bbox = im.getbbox()
        if not bbox:
            weird.append((f, "EMPTY"))
        else:
            w = bbox[2] - bbox[0]
            h = bbox[3] - bbox[1]
            if w < im.width * 0.5 or h < im.height * 0.5:
                weird.append((f, im.size, bbox, f"{w}x{h}"))

print("\nRemaining weird memes:", weird)
