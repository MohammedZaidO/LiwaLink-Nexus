"""Reproducible seed data for LiwaLink Nexus.

Data Provenance Notice:
- Settlement coordinates (Mezaira'a, Arada, Hameem, Mahdar Bin Usayyan, Shah,
  Madinat Zayed, Mirfa, Ghayathi, Abu Dhabi City) are based on public
  geographic references for Al Dhafra Region, Abu Dhabi Emirate, UAE.
- All producer profiles, capacities, prices, passports, orders, and 180-day
  daily sales histories are FICTIONAL / SYNTHETIC prototype records created for
  Tatweer Hackathon Edition 2 demonstration and algorithmic validation.
"""

from __future__ import annotations

import json
import math
import random
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from .db import get_conn, init_db

NOW_ISO = "2026-12-15T10:00:00+00:00"

SETTLEMENT_HUBS = [
    {"id": "hub-mezairaa", "name_en": "Mezaira'a (Liwa Oasis)", "name_ar": "مزيرعة (واحة ليوا)", "lat": 23.1360, "lon": 53.7880, "provenance": "verified_public_settlement"},
    {"id": "hub-arada", "name_en": "Arada, Liwa", "name_ar": "عرادة، ليوا", "lat": 22.9760, "lon": 53.4350, "provenance": "verified_public_settlement"},
    {"id": "hub-hameem", "name_en": "Hameem, Liwa", "name_ar": "حميم، ليوا", "lat": 22.9790, "lon": 54.3080, "provenance": "verified_public_settlement"},
    {"id": "hub-mahdar", "name_en": "Mahdar Bin Usayyan", "name_ar": "محضر بن عصيان", "lat": 23.0810, "lon": 53.6620, "provenance": "verified_public_settlement"},
    {"id": "hub-shah", "name_en": "Shah, Liwa", "name_ar": "شاه، ليوا", "lat": 22.8420, "lon": 53.9140, "provenance": "verified_public_settlement"},
    {"id": "hub-zayed", "name_en": "Madinat Zayed", "name_ar": "مدينة زايد", "lat": 23.6522, "lon": 53.7052, "provenance": "verified_public_settlement"},
    {"id": "hub-mirfa", "name_en": "Al Mirfa", "name_ar": "المرفأ", "lat": 24.0950, "lon": 53.4890, "provenance": "verified_public_settlement"},
    {"id": "hub-ghayathi", "name_en": "Ghayathi", "name_ar": "غياثي", "lat": 23.8400, "lon": 52.8100, "provenance": "verified_public_settlement"},
]

PRODUCERS = [
    {
        "id": "prod-mezairaa-dates",
        "slug": "mezairaa-oasis-palms",
        "name_en": "Al Mezaira'a Oasis Palm Farm",
        "name_ar": "مزرعة نخيل واحة مزيرعة",
        "town_en": "Mezaira'a, Liwa",
        "town_ar": "مزيرعة، ليوا",
        "region_zone": "Liwa Core",
        "latitude": 23.1360,
        "longitude": 53.7880,
        "geo_provenance": "verified_public_settlement",
        "data_provenance": "fictional_prototype_producer",
        "category": "dates",
        "story_en": "Third-generation family palm grove in Mezaira'a hand-sorting Khalas and Fard dates for seasonal and year-round gifting.",
        "story_ar": "مزرعة نخيل عائلية من الجيل الثالث في مزيرعة تفرز تمور الخلاص والفرض يدوياً للهدايا الموسمية وطوال العام.",
        "heritage_tags": ["Khalas Dates", "Liwa Oasis", "Family Farm", "Heritage Packaging"],
        "is_small_producer": 1,
        "is_family_business": 1,
        "is_available": 1,
        "lead_time_days": 2,
        "max_total_capacity": 95,
        "consolidation_fee_fils": 4000,
        "reliability_score": 0.96,
        "founded_year": 1998,
        "qr_code_token": "LIWA-QR-MEZAIRAA-01",
    },
    {
        "id": "prod-arada-heritage",
        "slug": "umm-saeed-family-dates",
        "name_en": "Umm Saeed Productive Family Dates",
        "name_ar": "تمور أسرة أم سعيد المنتجة",
        "town_en": "Arada, Liwa",
        "town_ar": "عرادة، ليوا",
        "region_zone": "West Liwa",
        "latitude": 22.9760,
        "longitude": 53.4350,
        "geo_provenance": "verified_public_settlement",
        "data_provenance": "fictional_prototype_producer",
        "category": "dates",
        "story_en": "Woman-led productive family in Arada specializing in hand-packed Liwa date gift boxes finished with traditional Talli ribbon.",
        "story_ar": "أسرة منتجة تقودها نساء في عرادة متخصصة في تغليف صناديق هدايا تمور ليوا بشرائط التلي التراثية.",
        "heritage_tags": ["Productive Family", "Talli Ribbon", "Date Gift Boxes", "Woman-Led"],
        "is_small_producer": 1,
        "is_family_business": 1,
        "is_available": 1,
        "lead_time_days": 3,
        "max_total_capacity": 85,
        "consolidation_fee_fils": 4500,
        "reliability_score": 0.95,
        "founded_year": 2014,
        "qr_code_token": "LIWA-QR-ARADA-02",
    },
    {
        "id": "prod-hameem-harvest",
        "slug": "hameem-dune-dates",
        "name_en": "Hameem Dune Date Growers",
        "name_ar": "مزارعو تمور كثبان حميم",
        "town_en": "Hameem, Liwa",
        "town_ar": "حميم، ليوا",
        "region_zone": "East Liwa",
        "latitude": 22.9790,
        "longitude": 54.3080,
        "geo_provenance": "verified_public_settlement",
        "data_provenance": "fictional_prototype_producer",
        "category": "dates",
        "story_en": "Smallholder oasis growers in eastern Liwa cultivating sun-ripened Dabbas and Khalas dates with cold-storage post-season fulfilment.",
        "story_ar": "مزارعون محليون في شرق ليوا ينتجون تمور الدباس والخلاص مع تخزين مبرد للتوصيل بعد الموسم.",
        "heritage_tags": ["Dabbas Dates", "East Liwa", "Cold Storage", "Year-Round"],
        "is_small_producer": 1,
        "is_family_business": 1,
        "is_available": 1,
        "lead_time_days": 3,
        "max_total_capacity": 80,
        "consolidation_fee_fils": 4500,
        "reliability_score": 0.94,
        "founded_year": 2009,
        "qr_code_token": "LIWA-QR-HAMEEM-03",
    },
    {
        "id": "prod-mahdar-palms",
        "slug": "mahdar-heritage-palms",
        "name_en": "Mahdar Bin Usayyan Heritage Palms",
        "name_ar": "نخيل محضر بن عصيان التراثي",
        "town_en": "Mahdar Bin Usayyan, Liwa",
        "town_ar": "محضر بن عصيان، ليوا",
        "region_zone": "Liwa Core",
        "latitude": 23.0810,
        "longitude": 53.6620,
        "geo_provenance": "verified_public_settlement",
        "data_provenance": "fictional_prototype_producer",
        "category": "dates",
        "story_en": "Boutique oasis estate producing organic Dibs date syrup and cardamom-infused premium gift boxes.",
        "story_ar": "مزرعة واحة متخصصة في إنتاج دبس التمر العضوي وصناديق الهدايا الفاخرة المنكهة بالهيل.",
        "heritage_tags": ["Organic Dibs", "Cardamom Dates", "Smallholder", "Liwa Core"],
        "is_small_producer": 1,
        "is_family_business": 1,
        "is_available": 1,
        "lead_time_days": 2,
        "max_total_capacity": 75,
        "consolidation_fee_fils": 4200,
        "reliability_score": 0.95,
        "founded_year": 2012,
        "qr_code_token": "LIWA-QR-MAHDAR-04",
    },
    {
        "id": "prod-shah-artisan",
        "slug": "shah-sadu-khoos-collective",
        "name_en": "Shah Oasis Sadu & Khoos Collective",
        "name_ar": "تجمع السدو والخوص - واحة شاه",
        "town_en": "Shah, Liwa",
        "town_ar": "شاه، ليوا",
        "region_zone": "South Liwa",
        "latitude": 22.8420,
        "longitude": 53.9140,
        "geo_provenance": "verified_public_settlement",
        "data_provenance": "fictional_prototype_producer",
        "category": "handicrafts",
        "story_en": "Collective of seven Emirati artisans crafting UNESCO-recognized Al Sadu textiles, palm-frond Khoos baskets, and woven-lid date gift boxes.",
        "story_ar": "تجمع يضم سبع حرفيات إماراتيات ينسجن السدو وسلال الخوص من سعف النخيل وصناديق هدايا التمور المنسوجة.",
        "heritage_tags": ["Al Sadu", "Khoos Palm Weaving", "Artisan Collective", "UNESCO Heritage"],
        "is_small_producer": 1,
        "is_family_business": 1,
        "is_available": 1,
        "lead_time_days": 4,
        "max_total_capacity": 70,
        "consolidation_fee_fils": 4800,
        "reliability_score": 0.93,
        "founded_year": 2017,
        "qr_code_token": "LIWA-QR-SHAH-05",
    },
    {
        "id": "prod-zayed-honey",
        "slug": "madinat-zayed-desert-apiary",
        "name_en": "Madinat Zayed Desert Apiary",
        "name_ar": "منحل صحراء مدينة زايد",
        "town_en": "Madinat Zayed",
        "town_ar": "مدينة زايد",
        "region_zone": "Al Dhafra Central",
        "latitude": 23.6522,
        "longitude": 53.7052,
        "geo_provenance": "verified_public_settlement",
        "data_provenance": "fictional_prototype_producer",
        "category": "honey",
        "story_en": "Family-run desert apiary harvesting raw Sidr and Samar honey across Al Dhafra wadis and pairing jars with Liwa dates.",
        "story_ar": "منحل عائلي يحصد عسل السدر والسمر الطبيعي في أودية الظفرة ويقدمه في أطقم هدايا مع تمور ليوا.",
        "heritage_tags": ["Sidr Honey", "Desert Apiary", "Al Dhafra", "Natural"],
        "is_small_producer": 1,
        "is_family_business": 1,
        "is_available": 1,
        "lead_time_days": 2,
        "max_total_capacity": 90,
        "consolidation_fee_fils": 3500,
        "reliability_score": 0.97,
        "founded_year": 2015,
        "qr_code_token": "LIWA-QR-ZAYED-06",
    },
    {
        "id": "prod-mirfa-spices",
        "slug": "mirfa-coastal-gahwa-house",
        "name_en": "Al Mirfa Coastal Gahwa & Spice House",
        "name_ar": "بيت القهوة والتوابل الساحلي - المرفأ",
        "town_en": "Al Mirfa",
        "town_ar": "المرفأ",
        "region_zone": "Al Dhafra Coast",
        "latitude": 24.0950,
        "longitude": 53.4890,
        "geo_provenance": "verified_public_settlement",
        "data_provenance": "fictional_prototype_producer",
        "category": "coffee_spices",
        "story_en": "Small-batch Emirati light-roast Arabic coffee blended with green cardamom and saffron, roasted weekly in Al Mirfa.",
        "story_ar": "تحميص أسبوعي بكميات صغيرة للقهوة العربية الإماراتية الفاتحة الممزوجة بالهيل الأخضر والزعفران في المرفأ.",
        "heritage_tags": ["Emirati Gahwa", "Cardamom", "Small Batch", "Coastal Heritage"],
        "is_small_producer": 1,
        "is_family_business": 1,
        "is_available": 1,
        "lead_time_days": 2,
        "max_total_capacity": 100,
        "consolidation_fee_fils": 3200,
        "reliability_score": 0.96,
        "founded_year": 2018,
        "qr_code_token": "LIWA-QR-MIRFA-07",
    },
    {
        "id": "prod-ghayathi-crafts",
        "slug": "ghayathi-productive-families",
        "name_en": "Ghayathi Productive Families Atelier",
        "name_ar": "مشغل الأسر المنتجة - غياثي",
        "town_en": "Ghayathi",
        "town_ar": "غياثي",
        "region_zone": "West Al Dhafra",
        "latitude": 23.8400,
        "longitude": 52.8100,
        "geo_provenance": "verified_public_settlement",
        "data_provenance": "fictional_prototype_producer",
        "category": "handicrafts",
        "story_en": "Home-based craft atelier in Ghayathi producing Talli embroidered gift pouches and heritage linen wraps for corporate gifting.",
        "story_ar": "مشغل منزلي في غياثي يصنع أكياس الهدايا المطرزة بالتلي ولفائف الكتان التراثية لهدايا الشركات.",
        "heritage_tags": ["Talli Embroidery", "Productive Family", "Corporate Gifts", "Ghayathi"],
        "is_small_producer": 1,
        "is_family_business": 1,
        "is_available": 1,
        "lead_time_days": 3,
        "max_total_capacity": 85,
        "consolidation_fee_fils": 4600,
        "reliability_score": 0.94,
        "founded_year": 2019,
        "qr_code_token": "LIWA-QR-GHAYATHI-08",
    },
    {
        "id": "prod-liwa-experiences",
        "slug": "moreeb-heritage-farm-hosts",
        "name_en": "Moreeb Dune & Oasis Heritage Hosts",
        "name_ar": "مضيفو تراث تل مرعب والواحة",
        "town_en": "Mezaira'a, Liwa",
        "town_ar": "مزيرعة، ليوا",
        "region_zone": "Liwa Core",
        "latitude": 23.0980,
        "longitude": 53.7920,
        "geo_provenance": "verified_public_settlement",
        "data_provenance": "fictional_prototype_producer",
        "category": "experiences",
        "story_en": "Youth-led Al Dhafra hosts organizing off-season palm pollination walks, falconry heritage talks, and starlit farm majlis evenings.",
        "story_ar": "مضيفون شباب من الظفرة ينظمون جولات موسم تلقيح النخيل وأمسيات المجالس التراثية تحت النجوم خارج موسم المهرجان.",
        "heritage_tags": ["Youth-Led", "Off-Season Tourism", "Farm Majlis", "Cultural Heritage"],
        "is_small_producer": 1,
        "is_family_business": 0,
        "is_available": 1,
        "lead_time_days": 1,
        "max_total_capacity": 60,
        "consolidation_fee_fils": 2000,
        "reliability_score": 0.98,
        "founded_year": 2021,
        "qr_code_token": "LIWA-QR-MOREEB-09",
    },
    {
        "id": "prod-dhafra-commercial",
        "slug": "dhafra-commercial-packers",
        "name_en": "Al Dhafra Commercial Date Packers",
        "name_ar": "مغلفو تمور الظفرة التجاريون",
        "town_en": "Madinat Zayed",
        "town_ar": "مدينة زايد",
        "region_zone": "Al Dhafra Central",
        "latitude": 23.6680,
        "longitude": 53.7200,
        "geo_provenance": "verified_public_settlement",
        "data_provenance": "fictional_prototype_producer",
        "category": "dates",
        "story_en": "Industrial-scale regional packing facility in Madinat Zayed offering high-volume standardized date cartons at wholesale rates.",
        "story_ar": "منشأة تغليف إقليمية واسعة النطاق في مدينة زايد توفر كميات كبيرة من التمور بأسعار الجملة.",
        "heritage_tags": ["Wholesale", "High Capacity", "Industrial Facility"],
        "is_small_producer": 0,
        "is_family_business": 0,
        "is_available": 1,
        "lead_time_days": 2,
        "max_total_capacity": 260,
        "consolidation_fee_fils": 2500,
        "reliability_score": 0.97,
        "founded_year": 2005,
        "qr_code_token": "LIWA-QR-COMMERCIAL-10",
    },
]

PRODUCTS = [
    {
        "id": "prod-sku-date-box",
        "sku": "LIWA-DATE-BOX-1KG",
        "name_en": "Premium Emirati Date Gift Box (1kg)",
        "name_ar": "صندوق هدايا التمور الإماراتية الفاخرة (١ كجم)",
        "category": "dates",
        "description_en": "Assorted Liwa Khalas, Fard, and Dabbas dates in a rigid sand-and-bronze presentation box with heritage provenance card.",
        "description_ar": "تشكيلة فاخرة من تمور الخلاص والفرض والدباس من ليوا في صندوق هدايا فاخر مع بطاقة أصل المزرعة.",
        "unit_label_en": "box",
        "unit_label_ar": "صندوق",
        "base_price_fils": 3800,
        "base_cost_fils": 2250,
        "is_festival_featured": 1,
        "off_season_available": 1,
        "heritage_tags": ["Khalas", "Gift Box", "Corporate", "Liwa"],
        "image_motif": "dates-gift-box",
    },
    {
        "id": "prod-sku-sadu-runner",
        "sku": "LIWA-SADU-RUNNER",
        "name_en": "Al Sadu Handwoven Table Runner",
        "name_ar": "مفرش طاولة منسوج يدوياً بالسدو",
        "category": "handicrafts",
        "description_en": "Traditional geometric Al Sadu weave crafted by Al Dhafra artisans using natural dyed wool in desert crimson, sand, and obsidian.",
        "description_ar": "نسيج سدو هندسي تقليدي تصنعه حرفيات الظفرة بصوف طبيعي بألوان الصحراء التراثية.",
        "unit_label_en": "piece",
        "unit_label_ar": "قطعة",
        "base_price_fils": 14500,
        "base_cost_fils": 8200,
        "is_festival_featured": 1,
        "off_season_available": 1,
        "heritage_tags": ["Al Sadu", "Textile", "Artisan", "UNESCO"],
        "image_motif": "sadu-weave",
    },
    {
        "id": "prod-sku-khoos-basket",
        "sku": "LIWA-KHOOS-BASKET",
        "name_en": "Palm-Frond Khoos Heritage Basket",
        "name_ar": "سلة خوص تراثية من سعف النخيل",
        "category": "handicrafts",
        "description_en": "Hand-braided date-palm frond serving basket (Sarood/Khoos) ideal for hospitality gifting and table presentation.",
        "description_ar": "سلة ضيافة منسوجة يدوياً من سعف النخيل مثالية للهدايا وتقديم التمور.",
        "unit_label_en": "basket",
        "unit_label_ar": "سلة",
        "base_price_fils": 6800,
        "base_cost_fils": 3800,
        "is_festival_featured": 1,
        "off_season_available": 1,
        "heritage_tags": ["Khoos", "Palm Frond", "Zero-Waste", "Craft"],
        "image_motif": "khoos-basket",
    },
    {
        "id": "prod-sku-sidr-honey",
        "sku": "LIWA-SIDR-HONEY-500G",
        "name_en": "Al Dhafra Raw Sidr Desert Honey (500g)",
        "name_ar": "عسل سدر صحراء الظفرة الطبيعي (٥٠٠ جم)",
        "category": "honey",
        "description_en": "Unfiltered single-origin Sidr blossom honey harvested in Al Dhafra wadis, bottled with batch harvest date.",
        "description_ar": "عسل زهور السدر الطبيعي غير المصفى من أودية الظفرة، معبأ بتاريخ الحصاد.",
        "unit_label_en": "jar",
        "unit_label_ar": "عبوة",
        "base_price_fils": 12500,
        "base_cost_fils": 7400,
        "is_festival_featured": 1,
        "off_season_available": 1,
        "heritage_tags": ["Sidr Honey", "Raw", "Al Dhafra", "Wellness"],
        "image_motif": "sidr-honey",
    },
    {
        "id": "prod-sku-gahwa",
        "sku": "LIWA-GAHWA-500G",
        "name_en": "Emirati Cardamom & Saffron Gahwa (500g)",
        "name_ar": "قهوة إماراتية بالهيل والزعفران (٥٠٠ جم)",
        "category": "coffee_spices",
        "description_en": "Light-roasted Arabica beans ground fresh with green cardamom and saffron threads in Al Mirfa.",
        "description_ar": "حبوب أرابيكا محمصة تحميصاً فاتحاً ومطحونة مع الهيل الأخضر وخيوط الزعفران في المرفأ.",
        "unit_label_en": "tin",
        "unit_label_ar": "علبة",
        "base_price_fils": 5400,
        "base_cost_fils": 2900,
        "is_festival_featured": 1,
        "off_season_available": 1,
        "heritage_tags": ["Gahwa", "Hospitality", "Cardamom", "Saffron"],
        "image_motif": "emirati-gahwa",
    },
    {
        "id": "prod-sku-talli-pouch",
        "sku": "LIWA-TALLI-POUCH",
        "name_en": "Talli Embroidered Heritage Gift Pouch",
        "name_ar": "كيس هدايا تراثي مطرز بالتلي",
        "category": "handicrafts",
        "description_en": "Hand-braided metallic Talli trim pouch crafted by Ghayathi productive families for luxury events.",
        "description_ar": "كيس هدايا مزين بتطريز التلي اليدوي من مشغل الأسر المنتجة في غياثي للمناسبات الفاخرة.",
        "unit_label_en": "pouch",
        "unit_label_ar": "كيس",
        "base_price_fils": 4900,
        "base_cost_fils": 2600,
        "is_festival_featured": 1,
        "off_season_available": 1,
        "heritage_tags": ["Talli", "Embroidery", "Productive Family"],
        "image_motif": "talli-pouch",
    },
    {
        "id": "prod-sku-dibs",
        "sku": "LIWA-DIBS-350ML",
        "name_en": "Organic Liwa Dibs Date Syrup (350ml)",
        "name_ar": "دبس تمر ليوا العضوي (٣٥٠ مل)",
        "category": "dates",
        "description_en": "Slow-pressed pure Khalas date syrup with zero added sugar from Mahdar Bin Usayyan.",
        "description_ar": "دبس تمر خلاص نقي معصور على البارد دون سكر مضاف من محضر بن عصيان.",
        "unit_label_en": "bottle",
        "unit_label_ar": "زجاجة",
        "base_price_fils": 3200,
        "base_cost_fils": 1750,
        "is_festival_featured": 1,
        "off_season_available": 1,
        "heritage_tags": ["Dibs", "Organic", "Natural Sweetener"],
        "image_motif": "date-syrup",
    },
    {
        "id": "prod-sku-oasis-experience",
        "sku": "LIWA-OFFSEASON-TOUR",
        "name_en": "Off-Season Oasis Farm & Starlit Majlis",
        "name_ar": "جولة مزرعة الواحة ومجلس النجوم خارج الموسم",
        "category": "experiences",
        "description_en": "Spring/autumn guided date-palm pollination walk, farm tasting, and desert majlis dinner hosted by Al Dhafra youth.",
        "description_ar": "جولة موسمية في مزارع النخيل مع تذوق التمور وعشاء مجلس صحراوي بإشراف شباب الظفرة.",
        "unit_label_en": "guest pass",
        "unit_label_ar": "تذكرة ضيف",
        "base_price_fils": 18500,
        "base_cost_fils": 9500,
        "is_festival_featured": 0,
        "off_season_available": 1,
        "heritage_tags": ["Off-Season", "Agritourism", "Youth-Led", "Stargazing"],
        "image_motif": "oasis-experience",
    },
]

# (producer_id, product_id, inventory, daily_cap, price_fils, cost_fils, moq, max_qty, lead_time_days)
PRODUCER_PRODUCTS = [
    # 6 producers can cooperatively supply the flagship 1kg Premium Emirati Date Gift Box!
    # Total small-producer capacity for 5-day deadline: 70 + 60 + 55 + 50 + 40 = 275 boxes
    # So 200 boxes can be fulfilled by small producers, AND even if Mezaira'a (70) drops out,
    # remaining small producers (205 boxes) + commercial packer can fully recover!
    ("prod-mezairaa-dates", "prod-sku-date-box", 50, 8, 3750, 2200, 15, 70, 2),
    ("prod-arada-heritage", "prod-sku-date-box", 42, 6, 3850, 2300, 15, 60, 3),
    ("prod-hameem-harvest", "prod-sku-date-box", 38, 6, 3900, 2350, 10, 55, 3),
    ("prod-mahdar-palms", "prod-sku-date-box", 35, 5, 3950, 2400, 10, 50, 2),
    ("prod-shah-artisan", "prod-sku-date-box", 28, 4, 4150, 2550, 10, 40, 4),
    ("prod-dhafra-commercial", "prod-sku-date-box", 180, 30, 3300, 2050, 25, 220, 2),

    # Other products
    ("prod-shah-artisan", "prod-sku-sadu-runner", 18, 2, 14500, 8200, 2, 25, 4),
    ("prod-ghayathi-crafts", "prod-sku-sadu-runner", 12, 2, 15200, 8600, 2, 20, 4),

    ("prod-shah-artisan", "prod-sku-khoos-basket", 30, 4, 6800, 3800, 5, 40, 3),
    ("prod-arada-heritage", "prod-sku-khoos-basket", 22, 3, 7100, 4000, 5, 30, 3),

    ("prod-zayed-honey", "prod-sku-sidr-honey", 48, 6, 12500, 7400, 4, 60, 2),
    ("prod-mezairaa-dates", "prod-sku-sidr-honey", 16, 2, 13200, 8000, 4, 24, 3),

    ("prod-mirfa-spices", "prod-sku-gahwa", 65, 10, 5400, 2900, 5, 80, 2),
    ("prod-zayed-honey", "prod-sku-gahwa", 24, 4, 5700, 3200, 5, 35, 2),

    ("prod-ghayathi-crafts", "prod-sku-talli-pouch", 55, 8, 4900, 2600, 10, 70, 3),
    ("prod-arada-heritage", "prod-sku-talli-pouch", 28, 4, 5100, 2750, 10, 35, 3),

    ("prod-mahdar-palms", "prod-sku-dibs", 52, 8, 3200, 1750, 5, 65, 2),
    ("prod-hameem-harvest", "prod-sku-dibs", 34, 6, 3350, 1850, 5, 45, 3),

    ("prod-liwa-experiences", "prod-sku-oasis-experience", 40, 10, 18500, 9500, 1, 30, 1),
]


def seed_database(db_path: Path | None = None, force: bool = False) -> None:
    init_db(db_path)
    with get_conn(db_path) as conn:
        existing = conn.execute("SELECT COUNT(*) FROM producers").fetchone()[0]
        if existing > 0 and not force:
            return

        if force:
            for tbl in [
                "audit_trail",
                "disruption_events",
                "order_allocations",
                "order_items",
                "orders",
                "passport_stamps",
                "passports",
                "daily_sales_history",
                "producer_products",
                "products",
                "producers",
            ]:
                conn.execute(f"DELETE FROM {tbl}")

        for p in PRODUCERS:
            conn.execute(
                """
                INSERT INTO producers (
                    id, slug, name_en, name_ar, town_en, town_ar, region_zone,
                    latitude, longitude, geo_provenance, data_provenance,
                    category, story_en, story_ar, heritage_tags,
                    is_small_producer, is_family_business, is_available,
                    lead_time_days, max_total_capacity, consolidation_fee_fils,
                    reliability_score, founded_year, qr_code_token, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    p["id"], p["slug"], p["name_en"], p["name_ar"],
                    p["town_en"], p["town_ar"], p["region_zone"],
                    p["latitude"], p["longitude"], p["geo_provenance"], p["data_provenance"],
                    p["category"], p["story_en"], p["story_ar"], json.dumps(p["heritage_tags"]),
                    p["is_small_producer"], p["is_family_business"], p["is_available"],
                    p["lead_time_days"], p["max_total_capacity"], p["consolidation_fee_fils"],
                    p["reliability_score"], p["founded_year"], p["qr_code_token"], NOW_ISO,
                ),
            )

        for pr in PRODUCTS:
            conn.execute(
                """
                INSERT INTO products (
                    id, sku, name_en, name_ar, category,
                    description_en, description_ar, unit_label_en, unit_label_ar,
                    base_price_fils, base_cost_fils, is_festival_featured,
                    off_season_available, heritage_tags, image_motif
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    pr["id"], pr["sku"], pr["name_en"], pr["name_ar"], pr["category"],
                    pr["description_en"], pr["description_ar"], pr["unit_label_en"], pr["unit_label_ar"],
                    pr["base_price_fils"], pr["base_cost_fils"], pr["is_festival_featured"],
                    pr["off_season_available"], json.dumps(pr["heritage_tags"]), pr["image_motif"],
                ),
            )

        for row in PRODUCER_PRODUCTS:
            conn.execute(
                """
                INSERT INTO producer_products (
                    producer_id, product_id, inventory_units, daily_capacity_units,
                    unit_price_fils, unit_cost_fils, min_order_qty, max_order_qty,
                    lead_time_days, is_compatible
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                """,
                row,
            )

        # Seed demo visitor passport
        conn.execute(
            """
            INSERT INTO passports (id, visitor_alias, preferred_lang, consent_followup, consent_channel, journey_stage, created_at)
            VALUES ('passport-demo-01', 'Amina (Abu Dhabi Visitor)', 'en', 1, 'whatsapp_opt_in', 'at_festival', ?)
            """,
            (NOW_ISO,),
        )
        conn.execute(
            """
            INSERT INTO passport_stamps (passport_id, producer_id, scanned_via, note_en, note_ar, stamped_at)
            VALUES
                ('passport-demo-01', 'prod-mezairaa-dates', 'qr_code', 'Tasted Khalas harvest at Liwa Festival booth A-12', 'تذوقت تمر الخلاص في جناح مهرجان ليوا A-12', ?),
                ('passport-demo-01', 'prod-shah-artisan', 'qr_code', 'Watched live Al Sadu loom demonstration', 'شاهدت عرضاً حياً لنسج السدو', ?)
            """,
            (NOW_ISO, NOW_ISO),
        )

        # Seed 4 historical simulated orders (2 festival, 2 post-festival repeat) for realistic analytics
        historical_orders = [
            (
                "ord-hist-001", "seed-hist-001", "visitor_repeat", "Amina (Abu Dhabi Visitor)",
                "visitor", "passport-demo-01", "post_festival", 1, 1, "Abu Dhabi City",
                24.4539, 54.3773, 4, 25000, "confirmed", 11250, 2400, 13650, 3, 3, 0,
                "prod-mezairaa-dates", "prod-sku-date-box", 3, 3750, 146.8,
                "2026-12-08T11:30:00+00:00",
            ),
            (
                "ord-hist-002", "seed-hist-002", "visitor_direct", "Khalid Al Mansoori",
                "visitor", None, "festival", 0, 1, "Al Ain",
                24.1302, 55.8023, 3, 40000, "confirmed", 25000, 3500, 28500, 2, 2, 0,
                "prod-zayed-honey", "prod-sku-sidr-honey", 2, 12500, 219.4,
                "2026-12-10T15:10:00+00:00",
            ),
            (
                "ord-hist-003", "seed-hist-003", "visitor_repeat", "Sarah Jenkins (Dubai)",
                "visitor", None, "post_festival", 1, 1, "Dubai",
                25.2048, 55.2708, 4, 30000, "confirmed", 21600, 3200, 24800, 4, 4, 0,
                "prod-mirfa-spices", "prod-sku-gahwa", 4, 5400, 218.2,
                "2026-12-12T09:45:00+00:00",
            ),
            (
                "ord-hist-004", "seed-hist-004", "cooperative_commercial", "Qasr Al Sarab Hospitality (Simulated)",
                "hotel", None, "festival", 0, 1, "Liwa Desert Resort",
                22.8930, 54.3310, 5, 450000, "confirmed", 387500, 21500, 409000, 100, 100, 0,
                "prod-arada-heritage", "prod-sku-date-box", 50, 3850, 92.1,
                "2026-12-13T14:20:00+00:00",
            ),
        ]
        for ho in historical_orders:
            conn.execute(
                """
                INSERT INTO orders (
                    id, idempotency_key, order_type, buyer_name, buyer_segment, passport_id,
                    season_context, is_repeat_order, is_simulated, destination_town,
                    destination_lat, destination_lon, deadline_days, budget_fils, status,
                    total_procurement_fils, total_logistics_fils, total_cost_fils,
                    requested_units, fulfilled_units, unmet_units,
                    weights_json, solver_metadata_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ho[0], ho[1], ho[2], ho[3], ho[4], ho[5], ho[6], ho[7], ho[8], ho[9],
                    ho[10], ho[11], ho[12], ho[13], ho[14], ho[15], ho[16], ho[17],
                    ho[18], ho[19], ho[20],
                    json.dumps({"cost": 0.4, "resilience": 0.3, "fairness": 0.3}),
                    json.dumps({"solver": "OR-Tools CBC MILP", "status": "OPTIMAL", "seeded": True}),
                    ho[26], ho[26],
                ),
            )
            conn.execute(
                "INSERT INTO order_items (order_id, product_id, quantity) VALUES (?, ?, ?)",
                (ho[0], ho[22], ho[18]),
            )
            conn.execute(
                """
                INSERT INTO order_allocations (
                    order_id, plan_version, producer_id, product_id, allocated_units,
                    unit_price_fils, procurement_cost_fils, estimated_distance_km,
                    logistics_cost_fils, is_preserved, status
                ) VALUES (?, 1, ?, ?, ?, ?, ?, ?, ?, 0, 'confirmed')
                """,
                (ho[0], ho[21], ho[22], ho[23], ho[24], ho[23] * ho[24], ho[25], ho[16]),
            )
            # Second cooperative leg for ord-hist-004
            if ho[0] == "ord-hist-004":
                conn.execute(
                    """
                    INSERT INTO order_allocations (
                        order_id, plan_version, producer_id, product_id, allocated_units,
                        unit_price_fils, procurement_cost_fils, estimated_distance_km,
                        logistics_cost_fils, is_preserved, status
                    ) VALUES ('ord-hist-004', 1, 'prod-hameem-harvest', 'prod-sku-date-box', 50, 3900, 195000, 9.8, 7200, 0, 'confirmed')
                    """
                )

        # Generate 180 days of reproducible synthetic daily sales history ending 2026-12-14
        rng = random.Random(42)
        end_date = date(2026, 12, 14)
        start_date = end_date - timedelta(days=179)

        # Primary producer-product pairs for forecasting series
        forecast_pairs = [
            ("prod-sku-date-box", "prod-mezairaa-dates", 14.0, 3750),
            ("prod-sku-date-box", "prod-arada-heritage", 11.0, 3850),
            ("prod-sku-date-box", "prod-hameem-harvest", 9.5, 3900),
            ("prod-sku-sidr-honey", "prod-zayed-honey", 6.5, 12500),
            ("prod-sku-gahwa", "prod-mirfa-spices", 8.5, 5400),
            ("prod-sku-khoos-basket", "prod-shah-artisan", 5.0, 6800),
            ("prod-sku-talli-pouch", "prod-ghayathi-crafts", 6.0, 4900),
            ("prod-sku-dibs", "prod-mahdar-palms", 7.5, 3200),
        ]

        sales_rows = []
        for day_offset in range(180):
            cur = start_date + timedelta(days=day_offset)
            dow = cur.weekday()  # 4=Fri, 5=Sat UAE weekend peak
            weekend_boost = 1.32 if dow in (4, 5) else (1.12 if dow == 3 else 0.94)
            # Liwa Date Festival (July) & Liwa International Festival (Dec 1–14+)
            is_festival = 1 if (cur.month == 7 and 12 <= cur.day <= 28) or (cur.month == 12) else 0
            festival_mult = 2.15 if cur.month == 12 else (1.65 if is_festival else 1.0)
            # Gentle post-festival repeat lift in Aug & Nov shoulder
            seasonal_wave = 1.0 + 0.18 * math.cos(2 * math.pi * (cur.timetuple().tm_yday - 350) / 365.0)
            trend = 1.0 + 0.0012 * day_offset

            for prod_id, producer_id, base_mean, unit_price in forecast_pairs:
                expected = base_mean * weekend_boost * festival_mult * seasonal_wave * trend
                noise = rng.gauss(0, max(1.0, expected * 0.14))
                units = max(1, int(round(expected + noise)))
                repeat_share = 0.42 if not is_festival else 0.24
                repeat_units = max(0, min(units, int(round(units * repeat_share + rng.gauss(0, 0.7)))))
                sales_rows.append(
                    (
                        cur.isoformat(),
                        prod_id,
                        producer_id,
                        units,
                        units * unit_price,
                        is_festival,
                        repeat_units,
                        1,
                    )
                )

        conn.executemany(
            """
            INSERT INTO daily_sales_history (
                sale_date, product_id, producer_id, units_sold, revenue_fils,
                is_festival_period, repeat_customer_units, is_synthetic
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            sales_rows,
        )

        conn.execute(
            """
            INSERT INTO audit_trail (entity_type, entity_id, action, actor_role, payload_json, created_at)
            VALUES ('system', 'seed-v1', 'database_seeded', 'system', ?, ?)
            """,
            (
                json.dumps({
                    "producers": len(PRODUCERS),
                    "products": len(PRODUCTS),
                    "daily_sales_rows": len(sales_rows),
                    "provenance": "verified_public_settlement_coords_with_fictional_producers_and_synthetic_sales",
                }),
                NOW_ISO,
            ),
        )
