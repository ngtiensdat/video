import json

manifest_path = "E:/VIDEO AI/studio-web/assets/memes/manifest.json"

with open(manifest_path, "r", encoding="utf-8") as f:
    data = json.load(f)

# Mapping dictionary for situation and intensity tier
tier_mapping = {
    # QUESTION & SCIENCE
    "meme_question_3d": {"situation": "TOPIC_INQUIRY", "intensity": 2},
    "meme_thinking_face": {"situation": "FACT_SCIENCE", "intensity": 1},
    "meme_nerd_face": {"situation": "FACT_SCIENCE", "intensity": 2},
    "meme_face_monocle": {"situation": "FACT_SCIENCE", "intensity": 1},
    "meme_huh_cat": {"situation": "DEBATE_ROAST", "intensity": 2},
    "meme_raised_eyebrow": {"situation": "DEBATE_ROAST", "intensity": 2},
    "meme_side_eye": {"situation": "DEBATE_ROAST", "intensity": 1},
    "meme_sus_among_us": {"situation": "DEBATE_ROAST", "intensity": 2},
    "meme_shushing_face": {"situation": "FACT_SCIENCE", "intensity": 1},

    # FUNNY & TROLL
    "meme_tears_of_joy": {"situation": "DEBATE_ROAST", "intensity": 1},
    "meme_pepe_laugh": {"situation": "DEBATE_ROAST", "intensity": 2},
    "meme_cat_laugh": {"situation": "DEBATE_ROAST", "intensity": 2},
    "meme_trollface": {"situation": "DEBATE_ROAST", "intensity": 2},
    "meme_kekw": {"situation": "HYSTERICAL_LAUGH", "intensity": 3},
    "meme_rolling_laugh": {"situation": "HYSTERICAL_LAUGH", "intensity": 3},
    "meme_skull_dead": {"situation": "HYSTERICAL_LAUGH", "intensity": 3},

    # SPEECHLESS & AWKWARD
    "meme_cheems": {"situation": "AWKWARD_SELF_OWN", "intensity": 1},
    "meme_melting_face": {"situation": "AWKWARD_SELF_OWN", "intensity": 2},
    "meme_khaby_lame": {"situation": "AWKWARD_SELF_OWN", "intensity": 2},
    "meme_facepalm": {"situation": "AWKWARD_SELF_OWN", "intensity": 3},
    "meme_clown": {"situation": "AWKWARD_SELF_OWN", "intensity": 3},

    # SHOCK & PLOT TWIST
    "meme_eyes_shocked": {"situation": "SHOCK_PLOT_TWIST", "intensity": 1},
    "meme_ghost": {"situation": "SHOCK_PLOT_TWIST", "intensity": 2},
    "meme_pikachu_shocked": {"situation": "SHOCK_PLOT_TWIST", "intensity": 2},
    "meme_screaming_fear": {"situation": "SHOCK_PLOT_TWIST", "intensity": 3},
    "meme_exploding_head": {"situation": "SHOCK_PLOT_TWIST", "intensity": 3},

    # COOL & CHAD
    "meme_sunglasses_cool": {"situation": "CHAD_FLEX", "intensity": 1},
    "meme_saluting_face": {"situation": "CHAD_FLEX", "intensity": 1},
    "meme_money_mouth": {"situation": "CHAD_FLEX", "intensity": 2},
    "meme_100_points": {"situation": "CHAD_FLEX", "intensity": 2},
    "meme_fire": {"situation": "CHAD_FLEX", "intensity": 2},
    "meme_thug_life": {"situation": "CHAD_FLEX", "intensity": 2},
    "meme_buff_doge": {"situation": "CHAD_FLEX", "intensity": 3},
    "meme_gigachad": {"situation": "CHAD_FLEX", "intensity": 3},

    # WHOLESOME & EMPATHY
    "meme_cat_jam": {"situation": "SERIOUS_EMPATHY", "intensity": 1},
    "meme_sparkles": {"situation": "SERIOUS_EMPATHY", "intensity": 1},
    "meme_popcat": {"situation": "SERIOUS_EMPATHY", "intensity": 1},
    "meme_cat_kiss": {"situation": "SERIOUS_EMPATHY", "intensity": 2},
    "meme_heart_hands": {"situation": "SERIOUS_EMPATHY", "intensity": 2},
    "meme_crying_cat": {"situation": "SERIOUS_EMPATHY", "intensity": 2},
    "meme_partying_face": {"situation": "SERIOUS_EMPATHY", "intensity": 2}
}

for m in data["memes"]:
    m_id = m["id"]
    if m_id in tier_mapping:
        m["situation"] = tier_mapping[m_id]["situation"]
        m["intensity"] = tier_mapping[m_id]["intensity"]
    else:
        m["situation"] = "GENERAL"
        m["intensity"] = 1

data["version"] = "5.0 Master Intelligence"
data["architecture"] = "Situational Humor & Emotion Intensity Tier Engine"

with open(manifest_path, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print("✅ Updated manifest.json with Situation Tags and Intensity Tiers (1 to 3)!")
