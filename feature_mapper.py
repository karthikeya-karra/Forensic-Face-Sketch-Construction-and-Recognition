import re

def map_description_to_features(text):
    text = text.lower()

    features = {}
    confidence = {}

    rules = {
        "face": {
            "face_long": ["long face", "elongated", "slim face"],
            "face_round": ["round face", "chubby", "fat face", "full face"],
            "face_oval": ["oval face"]
        },
        "eyes": {
            "eyes_small": ["small eyes", "narrow eyes"],
            "eyes_big": ["big eyes", "large eyes", "wide eyes"]
        },
        "nose": {
            "nose_sharp": ["sharp nose", "pointed nose"],
            "nose_wide": ["wide nose", "broad nose"]
        },
        "mouth": {
            "mouth_thin": ["thin lips"],
            "mouth_thick": ["thick lips", "full lips"]
        },
        "hair": {
            "hair_short": ["short hair"],
            "hair_long": ["long hair"],
            "hair_bald": ["bald", "no hair"]
        },
        "beard": {
            "beard_full": ["full beard", "beard", "thick beard"],
            "beard_none": ["clean shave", "no beard"]
        }
    }

    # 🔍 STEP 1: Strong Phrase Matching (Highest Priority)
    for category, options in rules.items():
        best_match = None
        best_score = 0

        for value, keywords in options.items():
            for phrase in keywords:
                pattern = r'\b' + re.escape(phrase) + r'\b'
                if re.search(pattern, text):
                    score = len(phrase.split()) * 2  # phrase weight
                    if score > best_score:
                        best_match = value
                        best_score = score

        if best_match:
            features[category] = best_match
            confidence[category] = best_score

    # 🔍 STEP 2: Word-Level Fallback (if category missing)
    for category, options in rules.items():
        if category in features:
            continue

        best_match = None
        best_score = 0

        for value, keywords in options.items():
            for phrase in keywords:
                words = phrase.split()
                score = sum(1 for w in words if w in text)

                if score > best_score:
                    best_match = value
                    best_score = score

        if best_match and best_score > 0:
            features[category] = best_match
            confidence[category] = best_score

    # 🔥 STEP 3: Conflict Handling (important for beard)
    if "beard" in features:
        if "beard_none" == features["beard"]:
            confidence["beard"] += 2  # strong override

    # 🔥 STEP 4: Normalize Confidence (0–1 scale)
    max_score = max(confidence.values()) if confidence else 1

    for key in confidence:
        confidence[key] = round(confidence[key] / max_score, 2)

    return {
        "features": features,
        "confidence": confidence
    }