import urllib.request
import json
from PIL import Image
import io

def search_7tv(query):
    query_str = "query($q: String!) { emotes(query: $q, limit: 15) { items { id name animated } } }"
    payload = json.dumps({"query": query_str, "variables": {"q": query}}).encode("utf-8")
    req = urllib.request.Request("https://7tv.io/v3/gql", data=payload, headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"})
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return data.get("data", {}).get("emotes", {}).get("items", [])

queries = ["CatLaugh", "CryingCat", "CatJAM", "Khaby", "dealwithit"]
for q in queries:
    items = search_7tv(q)
    print(f"Query: {q}")
    for it in items:
        url = f"https://cdn.7tv.app/emote/{it['id']}/4x.webp"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req) as r:
                im = Image.open(io.BytesIO(r.read()))
                corners = [im.getpixel((0,0)), im.getpixel((im.width-1, 0)), im.getpixel((0, im.height-1))]
                has_alpha = im.mode == "RGBA" and any(c[3] == 0 for c in corners)
                if has_alpha:
                    print(f"   -> MATCH: {it['name']} (id: {it['id']}) size={im.size}")
                    break
        except Exception:
            pass
