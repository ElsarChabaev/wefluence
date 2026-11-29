"""Fictional demo population. All names and handles are invented."""

from __future__ import annotations

from .domains.influencer import campaign_profile, creator_profile
from .profile import Profile


def demo_creators() -> list[Profile]:
    return [
        creator_profile(
            "cr_lena",
            "Lena Grünwald",
            bio="Vegane Rezepte, saisonal und regional, Zero-Waste-Küche für jeden Tag.",
            content_samples=[
                "Meal Prep mit Linsen, Hafer und regionalem Gemüse",
                "Plastikfrei einkaufen auf dem Wochenmarkt",
            ],
            community_samples=[
                "Danke für das Rezept, endlich vegan ohne Ersatzprodukte",
                "Welche Hafermilch nimmst du?",
            ],
            values=["Nachhaltigkeit", "Ehrlichkeit", "Tierwohl", "bewusster Konsum"],
            style=["ruhig", "warm", "erklärend", "natürliches Licht"],
            topics=["vegan", "food", "sustainability", "zero-waste"],
            channels=[{"platform": "instagram", "followers": 18_000, "engagement_rate": 0.071}],
        ),
        creator_profile(
            "cr_max",
            "Max Hardstyle",
            bio="Lifestyle, Partys, Autos und schnelle Gewinne. Jede Woche neue Deals.",
            content_samples=["Supercar Unboxing", "Krypto Gewinne zeigen", "Energy Drink Challenge"],
            community_samples=["Krass!!", "Link?", "Gewinnspiel wann"],
            values=["Erfolg", "Luxus", "Status"],
            style=["laut", "schnell geschnitten", "provokant"],
            topics=["luxury", "automotive", "finance"],
            channels=[
                {"platform": "tiktok", "followers": 2_400_000, "engagement_rate": 0.012},
                {"platform": "instagram", "followers": 900_000, "engagement_rate": 0.009},
            ],
        ),
        creator_profile(
            "cr_aylin",
            "Aylin Runs",
            bio="Laufen, Trailrunning und Ausdauertraining. Pflanzenbasierte Sporternährung.",
            content_samples=["Marathon Vorbereitung vegan", "Trailrun in den Alpen"],
            community_samples=["Dein Trainingsplan hat mir geholfen", "Welche Schuhe für Trail?"],
            values=["Gesundheit", "Disziplin", "Nachhaltigkeit", "Gemeinschaft"],
            style=["motivierend", "authentisch", "outdoor"],
            topics=["running", "fitness", "vegan", "outdoor"],
            channels=[
                {"platform": "youtube", "followers": 42_000, "engagement_rate": 0.054},
                {"platform": "instagram", "followers": 31_000, "engagement_rate": 0.061},
            ],
        ),
        creator_profile(
            "cr_jonas",
            "Jonas codes",
            bio="Softwareentwicklung, KI-Tools und Produktivität für Entwickler.",
            content_samples=["Python Tutorial Vektorsuche", "Mein Setup für Remote Work"],
            community_samples=["Super erklärt", "Mach bitte was zu Rust"],
            values=["Wissen teilen", "Open Source", "Ehrlichkeit"],
            style=["sachlich", "humorvoll", "Bildschirmaufnahmen"],
            topics=["tech", "software", "ai", "education"],
            channels=[{"platform": "youtube", "followers": 120_000, "engagement_rate": 0.038}],
        ),
        creator_profile(
            "cr_mara",
            "Mara Wohnt",
            bio="Interior, DIY und Second-Hand-Möbel. Schöner wohnen mit kleinem Budget.",
            content_samples=["Flohmarkt Upcycling Kommode", "Altbau Wohnzimmer Makeover"],
            community_samples=["Wo ist die Lampe her?", "Upcycling Liebe"],
            values=["Nachhaltigkeit", "Kreativität", "Bodenständigkeit"],
            style=["gemütlich", "hell", "Vorher-Nachher"],
            topics=["interior", "diy", "home", "sustainability"],
            channels=[
                {"platform": "instagram", "followers": 64_000, "engagement_rate": 0.044},
                {"platform": "pinterest", "followers": 22_000, "engagement_rate": 0.02},
            ],
        ),
    ]


def demo_campaign_oat_drink() -> Profile:
    return campaign_profile(
        "cp_oat",
        "Launch: regionaler Bio-Haferdrink",
        brand_mission="Pflanzliche Lebensmittel aus regionalem Anbau, fair und transparent.",
        entity_description="Bio-Haferdrink ohne Zusätze, Hafer aus Brandenburg, Mehrwegflasche.",
        briefing="Authentische Rezepte oder Alltagsmomente mit dem Haferdrink, keine Rabattcode-Hektik.",
        target_audience=["bewusst konsumierende junge Erwachsene", "vegan und flexitarisch"],
        values=["Nachhaltigkeit", "Ehrlichkeit", "Regionalität", "Tierwohl"],
        tone_of_voice=["warm", "ruhig", "natürlich"],
        topics=["vegan", "food", "sustainability"],
    )
