def calibrate_score(raw_score, reasons):
    """
    raw_score: AI'nin verdiği 1-10 arası skor
    reasons: AI reasons listesi
    """

    text = " ".join(reasons).lower()

    # Sert negatif sinyaller
    low_signals = [
        "no tests",
        "missing tests",
        "no deployment",
        "incomplete",
        "missing core",
        "not production ready",
        "no source code",
    ]

    # Güçlü pozitif sinyaller
    high_signals = [
        "well structured",
        "clean architecture",
        "production ready",
        "tests included",
        "scalable",
        "good separation",
    ]

    low_hits = sum(1 for s in low_signals if s in text)
    high_hits = sum(1 for s in high_signals if s in text)

    # 1️⃣ Band tespiti
    if raw_score <= 3 or low_hits >= 2:
        band = "LOW"
        base_score = 2

    elif raw_score >= 7 and high_hits >= 1:
        band = "HIGH"
        base_score = 8

    else:
        band = "MID"
        base_score = 5

    # 2️⃣ İnce ayar (küçük oynamalar)
    adjustment = 0

    if raw_score > base_score:
        adjustment = 0.5
    elif raw_score < base_score:
        adjustment = -0.5

    final_score = base_score + adjustment
    final_score = max(1, min(9, round(final_score)))

    return {
        "final_score": final_score,
        "band": band,
        "label": {
            "LOW": "Poor / Incomplete project",
            "MID": "Mid-level project",
            "HIGH": "Strong project foundation",
        }[band]
    }