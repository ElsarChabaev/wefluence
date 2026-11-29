# wefluence – Überblick auf Deutsch

wefluence ist eine Open-Source-Infrastruktur für
eine selbstbestimmte, integre und werteorientierte Influencer-Wirtschaft.

## Worum geht es?

Der globale Influencer-Markt ist von rund 1,7 Mrd. USD (2016) auf über 32 Mrd. USD (2025) gewachsen,
operiert aber bis heute ohne gemeinsame Infrastruktur, Standards und
Vertrauen. Creator – gerade kleinere – finden kaum passende Marken und geraten
unter Druck, Produkte zu bewerben, die nicht zu ihren Werten passen.
Unternehmen wählen Partner nach Reichweite statt nach Passung. Das Ergebnis:
Werbeflut, Streuverluste, sinkende Glaubwürdigkeit.

wefluence verbindet Creator, Marken und Markt über **KI-gestützte,
semantische und multimodale Werteprofile** – und stellt beiden Seiten ein
eigenes Dashboard bereit:

* **Creator-Dashboard** – der zentrale Arbeitsplatz für selbstbestimmte
  Karrieren: laufend passende Angebote, volle Kontrolle über jede Kooperation,
  transparente Einnahmen, tiefe Einblicke in Identität, Content und Community.
* **Unternehmens-Dashboard** – die Steuerzentrale für Influencer-Marketing:
  Kampagnenbaukasten, automatisierte Ausspielung an die passendsten Creator,
  Transparenz über Budget, Performance und Markenwirkung.

## Die Matching Engine

Das Herzstück ist eine **universelle, domänenagnostische Matching Engine**:

1. Identität wird **geometrisch** strukturiert statt attributiv beschrieben.
2. Passung ist **semantische Nähe** (Cosine Similarity) in einem gemeinsamen
   Raum – keine Überlappung von Kategorien.
3. Profile entstehen **multimodal** aus Content, Community, Werten und Stil.
4. **Identitätssignale und Performance-Kennzahlen werden getrennt** – das
   reduziert Popularitätsbias systematisch.
5. Matching ist **zweistufig**: Dense Retrieval für Skalierbarkeit,
   kontextualisiertes Reranking für Präzision.

Der Influencer-Markt ist der erste Anwendungsfall. Dieselbe Architektur lässt
sich auf Recruiting, Gesundheitswesen, Startup-Investor-Matching, Bildung,
Kultur und Wissenschaft übertragen – im Repo ist Recruiting als Beispiel ohne
eine einzige Änderung am Kern umgesetzt.

## Geschäftsmodell

Offener Zugang, gemeinsame Wertschöpfung: Die Plattform ist für Creator und Unternehmen
kostenlos. Erst wenn eine Kooperation erfolgreich zustande kommt, fällt eine
Erfolgsbeteiligung an. Optional gibt es eine professionelle Nutzungsebene mit
vertieften Analysen und Automatisierung.

## Loslegen

```bash
make install && make test && make demo
make api   # → http://localhost:8000/docs
```

Weitere Details (englisch): [Architektur](../architecture.md) ·
[Matching Engine](../matching-engine.md) · [Pflichtenheft](../requirements.md) ·
[Roadmap](../roadmap.md).
