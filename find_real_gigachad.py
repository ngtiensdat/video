import urllib.request, json, io
from PIL import Image

gql = "query($q: String!) { emotes(query: $q, limit: 20) { items { id name animated } } }"
payload = json.dumps({"query": gql, "variables": {"q": "GIGACHAD"}}).encode("utf-8")
req = urllib.request.Request("https://7tv.io/v3/gql", data=payload, headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"})
with urllib.request.urlopen(req) as resp:
    data = json.loads(resp.read().decode("utf-8"))
    for it in data.get("data", {}).get("emotes", {}).get("items", []):
        url = f"https://cdn.7tv.app/emote/{it['id']}/4x.webp"
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}))
            im = Image.open(io.BytesIO(r.read())).convert("RGBA")
            corners = [im.getpixel((0,0)), im.getpixel((im.width-1, 0)), im.getpixel((0, im.height-1)), im.getpixel((im.width-1, im.height-1))]
            if any(c[3] == 0 for c in corners):
                bbox = im.getbbox()
                w = bbox[2] - bbox[0]
                h = bbox[3] - bbox[1]
                if w > im.width * 0.6 and h > im.height * 0.6:
                    print(f"MATCH: {it['name']} ({it['id']}) size={im.size} bbox={bbox}")
        except Exception:
            pass
