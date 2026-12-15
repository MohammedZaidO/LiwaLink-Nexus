"""Hybrid Explainable Recommendation Engine.

Combines lightweight local TF-IDF semantic retrieval (with deterministic
keyword fallback), availability, budget fit, delivery deadline fit, geographic
relevance, producer diversity, repeat-purchase signals, and cold-start handling
for new visitors and newer producers.
"""

from __future__ import annotations

import json
import math
import re
import sqlite3
from collections import Counter
from typing import Any

try:
    from sklearn.feature_extraction.text import TfidfVectorizer  # type: ignore
    from sklearn.metrics.pairwise import cosine_similarity  # type: ignore
    _HAS_SKLEARN = True
except ImportError:
    _HAS_SKLEARN = False


def _pure_tfidf_cosine(corpus: list[str], query: str) -> list[float]:
    def tokenize(text: str) -> list[str]:
        toks = re.findall(r"[\w\u0600-\u06FF]+", text.lower())
        bigrams = [f"{toks[i]} {toks[i + 1]}" for i in range(len(toks) - 1)]
        return toks + bigrams

    docs = [tokenize(d) for d in corpus]
    q_toks = tokenize(query)
    if not q_toks:
        return [0.0] * len(corpus)
    n_docs = len(docs) + 1
    df: Counter[str] = Counter()
    for d in docs + [q_toks]:
        for t in set(d):
            df[t] += 1
    idf = {t: math.log((1.0 + n_docs) / (1.0 + c)) + 1.0 for t, c in df.items()}

    def vec(toks: list[str]) -> tuple[dict[str, float], float]:
        tf = Counter(toks)
        v = {t: cnt * idf.get(t, 1.0) for t, cnt in tf.items()}
        norm = math.sqrt(sum(val * val for val in v.values())) or 1.0
        return v, norm

    qv, qn = vec(q_toks)
    sims: list[float] = []
    for d in docs:
        dv, dn = vec(d)
        dot = sum(val * dv.get(t, 0.0) for t, val in qv.items())
        sims.append(dot / (qn * dn))
    return sims


def get_recommendations(
    conn: sqlite3.Connection,
    query: str = "",
    passport_id: str | None = None,
    budget_aed: float | None = None,
    max_lead_time_days: int | None = None,
    preferred_category: str | None = None,
    preferred_region: str | None = None,
    season_context: str = "post_festival",
    limit: int = 6,
) -> dict[str, Any]:
    rows = [
        dict(r)
        for r in conn.execute(
            """
            SELECT pr.id AS product_id, pr.sku, pr.name_en AS product_name_en,
                   pr.name_ar AS product_name_ar, pr.category,
                   pr.description_en, pr.description_ar, pr.heritage_tags AS product_tags,
                   pr.off_season_available, pr.image_motif,
                   p.id AS producer_id, p.name_en AS producer_name_en,
                   p.name_ar AS producer_name_ar, p.town_en, p.town_ar,
                   p.region_zone, p.is_small_producer, p.is_family_business,
                   p.founded_year, p.is_available, p.story_en, p.story_ar,
                   pp.inventory_units, pp.unit_price_fils, pp.min_order_qty,
                   pp.lead_time_days
            FROM producer_products pp
            JOIN products pr ON pr.id = pp.product_id
            JOIN producers p ON p.id = pp.producer_id
            WHERE p.is_available = 1 AND pp.is_compatible = 1
            """
        ).fetchall()
    ]

    if not rows:
        return {"retrieval_mode": "empty", "is_cold_start": True, "recommendations": []}

    # Check visitor history for repeat/saved producers
    saved_producers: set[str] = set()
    ordered_products: set[str] = set()
    if passport_id:
        saved_producers = {
            r["producer_id"]
            for r in conn.execute(
                "SELECT producer_id FROM passport_stamps WHERE passport_id = ?",
                (passport_id,),
            ).fetchall()
        }
        ordered_products = {
            r["product_id"]
            for r in conn.execute(
                """
                SELECT oi.product_id
                FROM order_items oi
                JOIN orders o ON o.id = oi.order_id
                WHERE o.passport_id = ?
                """,
                (passport_id,),
            ).fetchall()
        }

    is_cold_start = not (query.strip() or saved_producers or ordered_products or preferred_category)

    # Local TF-IDF semantic retrieval with deterministic fallback
    retrieval_mode = "deterministic_hybrid"
    sem_scores = [0.0] * len(rows)
    if query.strip():
        corpus = [
            f"{r['product_name_en']} {r['product_name_ar']} {r['description_en']} {r['description_ar']} "
            f"{r['producer_name_en']} {r['town_en']} {r['category']} {r['product_tags']}"
            for r in rows
        ]
        try:
            if _HAS_SKLEARN:
                vec = TfidfVectorizer(ngram_range=(1, 2), min_df=1)
                mat = vec.fit_transform(corpus + [query])
                sims = cosine_similarity(mat[-1], mat[:-1])[0]
                sem_scores = [float(s) for s in sims]
            else:
                sem_scores = _pure_tfidf_cosine(corpus, query)
            retrieval_mode = "tfidf_cosine_hybrid"
        except Exception:
            q_tokens = set(query.lower().split())
            for i, doc in enumerate(corpus):
                d_tokens = set(doc.lower().split())
                sem_scores[i] = len(q_tokens & d_tokens) / max(1, len(q_tokens))
            retrieval_mode = "deterministic_keyword_fallback"

    scored: list[dict[str, Any]] = []
    for i, r in enumerate(rows):
        score = 0.0
        reasons_en: list[str] = []
        reasons_ar: list[str] = []

        # 1. Semantic relevance
        if query.strip():
            s_val = sem_scores[i]
            score += s_val * 45.0
            if s_val > 0.08:
                reasons_en.append(f"Matches your query ({round(s_val * 100)}% semantic similarity)")
                reasons_ar.append(f"يطابق بحثك (تطابق دلالي {round(s_val * 100)}%)")

        # 2. Availability
        if r["inventory_units"] >= 15:
            score += 15.0
            reasons_en.append(f"In stock ({r['inventory_units']} units ready)")
            reasons_ar.append(f"متوفر في المخزون ({r['inventory_units']} وحدة)")
        elif r["inventory_units"] > 0:
            score += 8.0

        # 3. Budget fit
        price_aed = r["unit_price_fils"] / 100.0
        if budget_aed is not None:
            if price_aed <= budget_aed:
                score += 14.0
                reasons_en.append(f"Within budget (AED {price_aed:.2f} <= AED {budget_aed:.2f})")
                reasons_ar.append(f"ضمن الميزانية ({price_aed:.2f} درهم)")
            else:
                score -= 12.0

        # 4. Delivery deadline fit
        if max_lead_time_days is not None:
            if r["lead_time_days"] <= max_lead_time_days:
                score += 10.0
                reasons_en.append(f"Ships within {r['lead_time_days']}d deadline")
                reasons_ar.append(f"جاهز خلال {r['lead_time_days']} أيام")
            else:
                score -= 15.0

        # 5. Category / Region match
        if preferred_category and r["category"] == preferred_category:
            score += 16.0
            reasons_en.append(f"Matches preferred category ({r['category']})")
            reasons_ar.append("يطابق الفئة المفضلة")

        if preferred_region and preferred_region.lower() in (r["town_en"] + " " + r["region_zone"]).lower():
            score += 12.0
            reasons_en.append(f"Located in {r['town_en']}")
            reasons_ar.append(f"من {r['town_ar']}")

        # 6. Saved Passport & Repeat purchase preference
        if r["producer_id"] in saved_producers:
            score += 18.0
            reasons_en.append("Saved in your Liwa Digital Passport")
            reasons_ar.append("محفوظ في جواز ليوا الرقمي الخاص بك")
        if r["product_id"] in ordered_products:
            score += 10.0
            reasons_en.append("Easy post-festival repeat order")
            reasons_ar.append("إعادة طلب سهلة بعد المهرجان")

        # 7. Off-season return incentive
        if season_context == "post_festival" and r["off_season_available"]:
            score += 7.0
            if r["category"] == "experiences":
                score += 10.0
                reasons_en.append("Curated reason to return to Al Dhafra outside festival season")
                reasons_ar.append("تجربة مميزة للعودة إلى الظفرة خارج موسم المهرجان")

        # 8. Small local producer & new-producer cold-start boost
        if r["is_small_producer"]:
            score += 8.0
        if r["founded_year"] >= 2018:
            score += 5.0
            reasons_en.append("Emerging local Al Dhafra producer (cold-start discovery boost)")
            reasons_ar.append("منتج محلي صاعد في الظفرة")

        if not reasons_en:
            reasons_en.append(f"Authentic Al Dhafra offering from {r['town_en']}")
            reasons_ar.append(f"منتج أصيل من {r['town_ar']}")

        scored.append(
            {
                "product_id": r["product_id"],
                "sku": r["sku"],
                "product_name_en": r["product_name_en"],
                "product_name_ar": r["product_name_ar"],
                "category": r["category"],
                "image_motif": r["image_motif"],
                "producer_id": r["producer_id"],
                "producer_name_en": r["producer_name_en"],
                "producer_name_ar": r["producer_name_ar"],
                "town_en": r["town_en"],
                "town_ar": r["town_ar"],
                "is_small_producer": bool(r["is_small_producer"]),
                "unit_price_fils": int(r["unit_price_fils"]),
                "unit_price_aed": round(price_aed, 2),
                "inventory_units": int(r["inventory_units"]),
                "lead_time_days": int(r["lead_time_days"]),
                "score": round(score, 2),
                "reasons_en": reasons_en[:3],
                "reasons_ar": reasons_ar[:3],
            }
        )

    # Diversity-aware selection: ensure distinct producers appear in top results
    scored.sort(key=lambda x: (-x["score"], x["producer_id"]))
    selected: list[dict[str, Any]] = []
    seen_producers: set[str] = set()
    seen_products: set[str] = set()

    for item in scored:
        if len(selected) >= limit:
            break
        if item["producer_id"] not in seen_producers and item["product_id"] not in seen_products:
            selected.append(item)
            seen_producers.add(item["producer_id"])
            seen_products.add(item["product_id"])

    # Fill remainder if needed
    for item in scored:
        if len(selected) >= limit:
            break
        if item not in selected:
            selected.append(item)

    return {
        "retrieval_mode": retrieval_mode,
        "is_cold_start": is_cold_start,
        "evaluation_note": "Prototype hybrid ranker; personalization accuracy is not claimed without live user evaluation.",
        "recommendations": selected,
    }
