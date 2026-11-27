import urllib.request, json, io, os
from PIL import Image

query_str = "query($q: String!) { emotes(query: $q, limit: 20) { items { id name } } }"
payload = json.dumps({"query": query_str, "variables": {"q": "khaby"}}).encode("utf-8")
req = urllib.request.Request("https://7tv.io/v3/gql", data=payload, headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"})
with urllib.request.urlopen(req) as resp:
    data = json.loads(resp.read().decode("utf-8"))
    for it in data.get("data", {}).get("emotes", {}).get("items", []):
        url = f"https://cdn.7tv.app/emote/{it['id']}/4x.webp"
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}))
            im = Image.open(io.BytesIO(r.read()))
            corners = [im.getpixel((0,0)), im.getpixel((im.width-1, 0))]
            if im.mode == "RGBA" and any(c[3] == 0 for c in corners):
                print("Found:", it["id"], it["name"])
                im.save("E:/VIDEO AI/studio-web/assets/memes/images/meme_khaby_lame.png", "PNG")
                print("Saved!")
                break
        except Exception:
            pass
