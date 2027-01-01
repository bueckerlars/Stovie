# Stovie – Projekt-Spec (High-Level)

> Projektname: **Stovie** · Status: Entwurf v0.14 · Stand: 31.12.2026
>
> **Änderung in v0.17:** Profilbilder (3.7).
>
> **Änderung in v0.16:** Monatliches KI-Limit je Nutzer, das der Admin festlegt (5.5, ADR-0030).
>
> **Änderung in v0.15:** Anmeldung mit Passkeys als Alternative zu E-Mail und Passwort (3.7, ADR-0029). Sie kommt als Release 0.5.0, der Playground rückt auf 0.6.0.
>
> **Änderung in v0.14:** Etappen 4 bis 6 der KI, damit ist die Reihe aus ADR-0021 gebaut: Zutatenkatalog als Datei im Repo mit privaten Zuordnungen je Nutzer (ADR-0025), „Was kann ich kochen?“ mit Ersatzvorschlägen (ADR-0026) und erfundene Rezepte als Job wie ein Import (ADR-0027). Für Zuordnung und Ersatz gibt es eine zweite Modell-Spezifikation, `DECISION_MODEL_SPECIFICATION`.
>
> **Änderung in v0.13:** Etappe 3 der KI (ADR-0024): Teilen vom Handy und aus dem Browser. Android teilt über das Share Target der PWA, das der Service Worker statt des Backends annimmt. iOS bekommt eine Anleitung für den Kurzbefehl statt einer signierten Datei. Das Bookmarklet nutzt die Sitzung statt eines Tokens. Geteilte Importe starten erst nach einem Tipp auf „Importieren“. API-Tokens gelten in der REST-API nur auf Routen mit eigenem Scope, bisher nur `POST /api/v1/imports`.
>
> **Änderung in v0.12:** Das Speicherbudget ab 0.3.0 steigt von 300 MB auf rund 450 MB für API, Worker und Health zusammen (8, ADR-0023). Gemessen wurden 345 MB im Leerlauf und 409 MB beim Import eines gescannten PDFs mit 10 Seiten. Spätere Etappen werden an 450 MB gemessen.
>
> **Änderung in v0.11:** Etappe 2 der KI (ADR-0021, ADR-0023): Worker-Prozess und `ImportJob` als Warteschlange, die Quellen bleiben als `SourceAsset` erhalten, PDF-Import, Review neben dem Original und eine Fähigkeitstabelle der Modelle (nur `vision`). Noch ohne `uncertain`-Markierungen und `AIRun`.
>
> **Änderung in v0.10:** Das KI-Release wird in Etappen geliefert (ADR-0021). **0.3.0 ist Etappe 1:** ModelRegistry, Text-Import, Foto-/Screenshot-Import und KI-Fallback beim Link-Import, noch synchron ohne Worker und `ImportJob`, ohne Aufbewahrung des Originaltexts und ohne `AIRun`. Alles Weitere, das unten mit „0.3.0“ markiert ist, folgt in späteren Etappen; deren Versionsnummern sind offen. PWA-Offline-Lesen gehört nicht mehr zu dieser Reihe.
>
> **Änderung in v0.9:** Neues Release **0.2.0 MCP** (3.8, ADR-0020). Alle späteren Releases rücken um eine Nummer nach hinten. Die Notizen zu v0.7 und v0.8 nennen noch die alten Nummern.
>
> **Änderung in v0.8:** Neuer Abschnitt 5.2 „Modularer Monolith“ (D13): Module, Erweiterungspunkte, Events, Daten- und API-Evolution. Jedes spätere Release dockt als eigenes Modul an. Das Frontend bekommt Feature-Manifeste und Slots (5.4a).
>
> **Änderung in v0.7:** Der MVP ist jetzt **Release 0.1.0** und wurde auf eine reine Rezept-App zusammengestrichen: Auth, Rezepte anlegen, verwalten, suchen, kochen. Alle KI-Funktionen kommen mit **0.2.0**. Playground, Einkaufsliste und Bring! kommen danach. Die Architektur bleibt unverändert, sie wird nur schrittweise befüllt.

## 0. Release-Plan

| Release | Thema | Inhalt |
|---------|-------|--------|
| **0.1.0 (MVP)** | **Reine Rezept-App** | Auth & Nutzerverwaltung (3.7), Rezepte anlegen/bearbeiten/löschen, Bilder, Tags, Volltextsuche & Filter, Portionen skalieren, Kochansicht, Import per Link **nur über schema.org/JSON-LD** (ohne LLM), Export/Backup, Health-Service, responsive Web-App |
| **0.2.0** | **MCP** | MCP-Server unter `/mcp`, persönliche API-Tokens mit Rechten je Token, Obergrenze je Nutzer durch den Admin (3.8) |
| **0.3.0** | **KI** | ModelRegistry + Logfire, Worker + ImportJob-Pipeline, KI-Import (Link-Fallback, Screenshot, Foto/Handschrift, Text, PDF), Teilen vom Handy (Share Target, iOS-Kurzbefehl mit Token-Scope `imports:create`), Zutatenkatalog mit LLM-Mapping, „Was kann ich kochen?“, KI-Generierung |
| **0.4.0** | **KI-Etappen 2–6, Bring!** | Hintergrund-Importe, PDF, Teilen vom Handy, Zutatenkatalog, „Was kann ich kochen?“, KI-Generierung, Zutaten an Bring! senden (ADR-0021, ADR-0028) |
| **0.5.0** | **Passkeys** | Anmeldung mit Passkey statt E-Mail und Passwort (3.7, ADR-0029) |
| **0.6.0** | **Playground** | Kochprotokolle, neue Version aus Protokoll, Diff, Timeline, KI-Review der Protokolle |

Stand 01.01.2027: Bring! kam mit 0.4.0, Passkeys kommen mit 0.5.0, der Playground folgt mit 0.6.0. Wo unten noch „0.4.0“ beim Playground und „0.5.0“ bei Einkauf und Bring! steht, ist die ursprüngliche Planung gemeint. Die Reihenfolge ab 0.6.0 ist vorläufig. Playground und Einkaufsliste brauchen keine KI und könnten auch vorgezogen werden.

**Was 0.1.0 bewusst schon vorbereitet, damit später nichts migriert werden muss**
- **Versionen im Datenmodell:** Jede Bearbeitung legt intern eine neue `RecipeVersion` an. In 0.1.0 gibt es dafür den „Verlauf“ (Dialog im Menü „Mehr“) mit einem einfachen Diff gegen die aktuelle Fassung und Wiederherstellen. Kochprotokolle, der Zwei-Versionen-Diff und KI-Review kommen mit dem Playground
- **Strukturierte Zutaten:** Ein regelbasierter Parser zerlegt Zeilen in Menge, Einheit, Zutat und Notiz (Voraussetzung fürs Skalieren). Das Mapping auf den Zutatenkatalog kommt in 0.3.0
- **Modul-Gerüst** wie in 5.2: Kernel, Event-Bus, Capabilities und `/api/v1` gibt es ab 0.1.0. Spätere Releases docken als eigene Module an, ohne fertige Module umzubauen

## 1. Vision

Stovie ist ein self-hosted Rezept-Hub, in dem man Rezepte **sammelt**, **findet** und **weiterentwickelt**.
Der Unterschied zu Mealie/Tandoor: Rezepte sind keine statischen Einträge, sondern leben.
Jedes Nachkochen kann protokolliert, bewertet und in eine neue Version überführt werden.
Dazu kommt eine KI, die aus den vorhandenen Zutaten passende Rezepte findet oder neue vorschlägt.

**Leitprinzipien**
- **Eine Web-App für Desktop und Mobil:** keine nativen Apps, kein Desktop-Client. Ein responsives Frontend im Browser (optional als PWA zum Startbildschirm hinzufügbar)
- Self-hosted first: ein `docker compose up`, Daten liegen lokal (SQLite + Bilder im Volume)
- KI ist optional: die App funktioniert auch ohne LLM vollständig als Rezeptsammlung. 0.1.0 enthält gar keine KI
- Provider-agnostisch: Modelle per Konfiguration wählbar (OpenAI, Google, Anthropic, OpenRouter, Ollama …), siehe 5.5
- Open Source unter **MIT-Lizenz**
- Offene Formate: Import/Export via schema.org/Recipe (JSON-LD), Markdown-Export

## 2. Zielgruppe & Kern-Use-Cases

Primär: ein Haushalt (1–4 Nutzer), technisch versiert, betreibt einen Homelab-Server.

| # | Use Case | Release |
|---|----------|---------|
| UC1 | Rezept manuell anlegen, bearbeiten, löschen (mit Bildern, Tags) | **0.1.0** |
| UC2a | Rezept per Link importieren (schema.org/JSON-LD, ohne KI) | **0.1.0** |
| UC2b | Rezept importieren: Link-Fallback per KI, Screenshot, Foto (auch Handschrift), Text, PDF, Teilen vom Handy | 0.3.0 |
| UC3 | Rezepte durchsuchen und filtern (Volltext, Tags, Zeit) | **0.1.0** |
| UC3a | Rezept kochen: Kochansicht, Portionen skalieren | **0.1.0** |
| UC4 | „Was kann ich kochen?“: Zutaten eingeben, passende Rezepte aus der eigenen Sammlung finden | 0.3.0 |
| UC5 | KI generiert ein neues Rezept aus den vorhandenen Zutaten (+ Vorgaben) | 0.3.0 |
| UC6 | **Playground:** Kochvorgang protokollieren (Änderungen, Notizen, Bewertung) | 0.4.0 |
| UC7 | **Playground:** aus einem Protokoll eine neue Rezeptversion erzeugen, Versionen vergleichen | 0.4.0 |
| UC8 | KI schlägt Verbesserungen für die nächste Iteration vor (auf Basis der Protokolle) | 0.4.0 |
| UC9 | Einkaufsliste aus Rezepten erzeugen und an **Bring!** übergeben | 0.5.0 |
| UC10 | Import aus Video-Links (YouTube, Instagram, TikTok), Massenimport aus anderen Apps | später |
| UC11 | Vorrat/Pantry dauerhaft pflegen, Wochenplan | später |

## 3. Funktionsumfang

Jeder Abschnitt nennt das Release, in dem er umgesetzt wird. Was mit **0.1.0** markiert ist, ist der MVP.

### 3.1 Rezeptverwaltung · **0.1.0**
- Felder: Titel, Beschreibung, Portionen, Zeiten (Vorbereitung/Kochen), Zutatenliste (Menge, Einheit, Zutat, Notiz), optionale Zutatengruppen („Für den Teig“), Schritte, Tags, Quelle (URL oder Freitext, z. B. „Omas Kochbuch S. 42“), Bild(er), eigene Notiz
- **Besitz & Sichtbarkeit** (ADR-0017): Jedes Rezept gehört seinem Ersteller und ist **privat** (Standard, nur der Ersteller sieht es) oder **öffentlich** (alle angemeldeten Nutzer der Instanz sehen es, nur lesend). **Nur der Ersteller bearbeitet**: ändern, löschen, Fassung wiederherstellen, Sichtbarkeit ändern, Bilder hochladen und löschen, Links verwalten. Admins haben darüber hinaus keine Rechte an Rezepten (Admin heißt Nutzerverwaltung). Lesende (Ersteller, bei öffentlichen Rezepten jeder Angemeldete) dürfen ansehen, in der Kochansicht öffnen, skalieren, favorisieren und duplizieren; die Kopie ist ein neues privates Rezept des Duplizierenden (ohne die Notiz des Erstellers). Favorit und „zuletzt angesehen“ gelten pro Nutzer. Die eigene Notiz sieht nur der Ersteller, ebenso der „Verlauf“. Ein nicht lesbares Rezept liefert dieselbe 404 wie ein nicht vorhandenes (nie Existenz verraten); ein lesbares, aber fremdes Rezept liefert bei Schreibversuchen 403 `not_owner`. Sammlung, Suche, Tags, Favoriten und „zuletzt angesehen“ zeigen nur Lesbares; die Sammlung lässt sich auf „Meine“ einschränken (`scope=mine`)
- **Schrittbilder** (ADR-0019): Jeder Schritt kann ein optionales Bild haben. Die Kochansicht zeigt es immer mit an
- Anlegen, bearbeiten, duplizieren, löschen (mit Bestätigung). Zutaten- und Schrittliste per Drag & Drop sortierbar. Mehrere Zutatenzeilen können auf einmal eingefügt werden (eine Zeile pro Zutat)
- Zutaten werden **strukturiert** gespeichert: Ein regelbasierter Parser (Schritt 1 aus 3.1a) zerlegt jede Zeile in Menge, Einheit, Zutatenname und Notiz. Der Name bleibt in 0.1.0 Freitext. Das Mapping auf den Zutatenkatalog kommt in 0.3.0
- **Sammlung:** Raster- und Listenansicht, Sortierung (hinzugefügt, Name, zuletzt angesehen; jeweils auf- oder absteigend umkehrbar), Favoriten
- **Suche & Filter:** Volltext über Titel, Zutaten, Schritte und Tags (SQLite FTS5), Filter nach Tags, Gesamtzeit und Favorit
- **Portionen skalieren** in der Ansicht, mit sinnvollem Runden (½, ¼) und Einheiten-Umrechnung bei großen Mengen (1000 g → 1 kg)
- **Kochansicht:** große Schrift, Schritt für Schritt, Bildschirm bleibt an (Wake Lock), Zutaten abhaken, Zeitangaben in Schritten als Timer antippbar: ein Popup am Text stellt die Dauer (bei Spannen mit Wahl der Grenze) und startet den Timer. Die Dauer lässt sich vor dem Start und während der Laufzeit in Minutenschritten anpassen, ein abgelaufener Timer lässt sich verlängern. Läuft ein Timer ab, erscheint ein animiertes Popup, und es piept bis zum Stoppen, höchstens 30 Sekunden; ist die Seite im Hintergrund, kommt zusätzlich eine Browser-Benachrichtigung. Eine Timer-Leiste neben der Navigation bleibt über alle Schritte sichtbar; dort lassen sich über ein Timer-Symbol auch eigene Timer (Minuten) und eine Stoppuhr starten. Zutaten des aktuellen Schritts stehen oben: von Hand im Editor gewählt (einzeln oder ganze Gruppen, optional, ADR-0022), sonst per Wortabgleich erkannt; lange Schritte werden in Absätze geteilt, das Schrittbild lässt sich vergrößern
- **Fassungen:** Jedes Speichern erzeugt intern eine neue `RecipeVersion` (Grundlage für den Playground). In 0.1.0 zeigt die UI den „Verlauf“ (Menü „Mehr“ der Rezeptseite): Liste mit Datum, Bearbeiter und „Aktuell“-Marker. Eine ältere Fassung wird als einfacher Diff gegen die aktuelle gezeigt (geänderte Felder alt → neu, Zutaten und Schritte als Zeilendiff mit +/−) und lässt sich dort mit Bestätigung wiederherstellen
- **Teilen per Link** (ADR-0016): Zu jedem Rezept kann es mehrere Links geben. Art **intern** („Konto nötig“): Öffnen verlangt ein Login auf dieser Instanz; jeder angemeldete Nutzer sieht das Rezept über den Link, auch wenn es privat ist. Art **öffentlich**: jeder mit dem Link, ohne Login, nur lesend. Der Link-Name ist standardmäßig zufällig, optional frei wählbar (3 bis 64 Zeichen, `a-z`, `0-9`, `-`, nicht reserviert, nie wiederverwendbar). Links sind immer nur lesend, eine Berechtigung „Mitarbeiten“ gibt es nicht; bearbeiten kann nur der Ersteller. Verwalten (anlegen, ändern, widerrufen) darf ebenfalls nur der Ersteller. Optional: Bezeichnung und Ablaufdatum; Links lassen sich widerrufen. Gäste sehen weder die Notiz noch die Rezept-ID (die Notiz sieht nur der Ersteller) und die Ansicht zählt nicht als „zuletzt angesehen“. Ungültige, widerrufene, abgelaufene Links und gelöschte Rezepte liefern dieselbe 404. Antworten sind `noindex`, ohne Referrer und nicht cachebar; anonyme Aufrufe sind pro IP ratenbegrenzt
- **Export/Backup:** einzelnes Rezept als JSON-LD oder Markdown, alle **eigenen** Rezepte als ZIP (JSON-LD + Bilder)

### 3.1a Zutatennormalisierung (D3: regelbasiert + LLM) · Parser **0.1.0**, Rest 0.3.0
Ziel: Jede Rezeptzeile wird zu `(Menge, Einheit, Zutat aus dem Katalog, Notiz)`.
1. **Parser (Regeln):** Menge (auch Brüche, Spannen „1–2“, „eine Prise“), Einheit (Alias-Tabelle: EL/Esslöffel/tbsp …), Notiz in Klammern bzw. nach dem Komma („gehackt“, „zimmerwarm“)
2. **Katalog-Lookup (Regeln):** Kleinschreibung, Umlaute vereinheitlicht, Singular/Plural, Alias-Tabelle (`Lauchzwiebel` = `Frühlingszwiebel`), Fuzzy-Match mit Schwelle (rapidfuzz)
3. **LLM-Fallback:** Nur nicht oder unsicher erkannte Zeilen gehen gebündelt in **einem** Call ans LLM. Es mappt auf bestehende Katalogeinträge oder schlägt einen neuen Eintrag samt `en_key` vor
4. **Lernen:** Ein neues Mapping wird als Alias gespeichert. Dieselbe Zeile braucht beim nächsten Mal kein LLM mehr
5. Startkatalog: kuratierte Seed-Liste mit ca. 500 gängigen Zutaten inklusive Basiszutaten-Flag, im Repo versioniert

**Stand Etappe 4 (ADR-0025):** 630 Zutaten im Repo. Beim Speichern zählt nur ein genauer Treffer nach der Normalisierung, der Fuzzy-Match liefert nur Vorschläge beim Tippen. Statt des LLMs wählt ein Entscheidungsmodell unter den vorhandenen Einträgen und legt keine neuen an. Gelernte Zuordnungen sind privat je Nutzer.

### 3.2 Import · Link per JSON-LD **0.1.0**, alles andere 0.3.0

**In 0.1.0:** nur **Link-Import ohne KI**. Die URL wird abgerufen (SSRF-Schutz, 8.1), das schema.org/Recipe-JSON-LD bzw. Microdata über `recipe-scrapers` ausgelesen und als vorausgefülltes Formular angezeigt. Der Nutzer prüft und speichert. Das Rezeptbild wird übernommen. Findet sich kein strukturiertes Rezept, gibt es eine klare Meldung („Auf dieser Seite wurde kein Rezept erkannt. Du kannst es manuell anlegen.“). Ist die URL schon in der Sammlung, gibt es einen Hinweis mit Link zum bestehenden Rezept. Der Abruf läuft synchron mit 10 s Timeout, ein Worker ist dafür noch nicht nötig.

**Ab 0.3.0:**
Alle Importwege laufen durch **eine** Pipeline: `Quelle → Extraktion → Rohrezept → Normalisierung (Zutatenkatalog, Einheiten) → Review → Speichern als v1`.
Pro Quellentyp gibt es einen eigenen Extractor-Adapter. Die Pipeline und das Ziel-Schema (`RecipeDraft`) sind für alle gleich.

| Quelle | Extraktion | Release |
|--------|------------|-----|
| **Link** | 1. schema.org/Recipe JSON-LD/Microdata (`recipe-scrapers`) → 2. Fallback: bereinigtes HTML → LLM | 1.: **0.1.0**, 2.: 0.3.0 |
| **Screenshot** (z. B. Instagram, Rezept-App, Chat) | Vision-LLM → `RecipeDraft` | 0.3.0 |
| **Foto** (Kochbuch, Zeitschrift, **handschriftliche Karte**) | Vision-LLM, mehrere Seiten/Bilder pro Rezept, Bild wird vorher automatisch gedreht und verkleinert | 0.3.0 |
| **Text** (eingefügt, z. B. aus WhatsApp/E-Mail) | LLM | 0.3.0 |
| **PDF** | Text-Layer extrahieren → LLM, gescannte PDFs → Seiten als Bilder → Vision-LLM | 0.3.0 |
| **Foto direkt aufnehmen** | `<input type="file" accept="image/*" capture>`: Kamera im mobilen Browser, mehrere Seiten nacheinander | 0.3.0 |
| **Teilen vom Handy** | Android: PWA *Web Share Target* (Link, Text, Bild aus dem Share-Menü). iOS: Safari unterstützt Share Target nicht, deshalb ein mitgelieferter **Apple-Kurzbefehl**, der URL/Bild per API-Token an `/api/imports` schickt | 0.3.0 |
| **Desktop-Browser** | Drag & Drop von Bildern/PDFs, Einfügen aus der Zwischenablage (Strg+V für Screenshots), Bookmarklet „Zu Stovie“ | 0.3.0 |
| Video-Link (YouTube, Instagram Reels, TikTok) | Beschreibung/Untertitel bzw. Audio-Transkript → LLM | später |
| Massenimport | Exporte von Mealie, Tandoor, Paprika, Nextcloud Cookbook; JSON-LD-ZIP | später |
| E-Mail-Weiterleitung / Diktat | Eigene Mailadresse bzw. Speech-to-Text → LLM | später |

**Regeln für alle Importe ab 0.3.0**
- Import ist ein **asynchroner Job** (`ImportJob` mit Status `queued → extracting → review → done/failed`). Die UI zeigt den Fortschritt, ein Fehler verliert nie die Quelle
- **Original wird aufbewahrt:** Fotos, Screenshots, PDF und URL hängen als Quelle am Rezept, z. B. um Omas handschriftliche Karte jederzeit wieder ansehen zu können
- **Review-Screen** vor dem Speichern: Original und Extrakt nebeneinander. Unsichere Felder (unleserliche Handschrift, unklare Menge) markiert das LLM als `uncertain` und die UI hebt sie hervor
- **Abweichung (ADR-0021):** Das LLM schreibt das Rezept neu und gut lesbar, mit vollständigen Schritten. Zutaten und Mengen bleiben erhalten.
- Handschrift und Fremdsprache: Das LLM transkribiert originalgetreu, übersetzt optional ins Deutsche und rechnet Einheiten optional um (cups → ml, °F → °C). Das Original bleibt im Feld `source_text`
- Ein Bild darf auch Nicht-Rezepte enthalten. Dann gibt es eine klare Meldung statt eines halluzinierten Rezepts
- Duplikaterkennung über die URL bzw. Titel plus Zutaten-Ähnlichkeit, mit Hinweis „Gibt es schon – als neue Version übernehmen?“
- Für Bild-Import muss ein **vision-fähiges Modell** konfiguriert sein. Ohne Vision sind diese Wege in der UI deaktiviert

**Stand Etappe 3 (ADR-0024):** Share Target (Android), Kurzbefehl (iOS, als Anleitung in `docs/ios-shortcut.md`), Bookmarklet, Kamera mit mehreren Seiten, Drag & Drop und Strg+V auf der Sammlung. Alle Wege enden in `POST /api/v1/imports`. `/share-target` beantwortet der Service Worker, nicht das Backend. Geteilte und per Bookmarklet geschickte Importe zeigt `/import` und startet sie erst nach „Importieren“.

**Stand Etappe 2 (ADR-0023):** Link, Text, Foto und PDF laufen als `ImportJob` im Worker. Fehlgeschlagene und offene Importe behalten ihre Quelle, bis der Nutzer sie verwirft. Die Markierung `uncertain`, Übersetzung, Einheitenumrechnung und die Duplikaterkennung über Titel und Zutaten fehlen noch. Der MCP-Link-Import bleibt synchron und nur JSON-LD.

### 3.3 Finden („Was kann ich kochen?“) · 0.3.0
- Eingabe: Liste vorhandener Zutaten (Freitext oder Chips), optional Filter (Zeit, Tags, vegetarisch …)
- **Stufe 1 (ohne KI):** Matching gegen die eigene Sammlung → Ranking nach Abdeckung („8/10 Zutaten vorhanden, fehlt: Sahne, Thymian“). Basiszutaten (Salz, Pfeffer, Öl, Wasser) werden ignoriert
- **Stufe 2 (KI):** LLM bewertet die Top-Treffer, schlägt Ersatzzutaten für Fehlendes vor
- Semantische Suche (Embeddings) ist ein Kandidat für später

**Stand Etappe 5 (ADR-0026):** Die Suche umfasst eigene und öffentliche Rezepte, umschaltbar auf „Meine“. Ersatz kommt nur aus den eingegebenen Zutaten, vom Entscheidungsmodell und nach den Treffern. Eine Bewertung der Treffer gibt es nicht. Die Zuordnung der Zutaten lässt sich unter „Einstellungen → Zutaten-Zuordnung“ ansehen und korrigieren.

### 3.4 Erstellen (KI-assistiert) · 0.3.0
- Eingabe: vorhandene Zutaten + Vorgaben (Küche, Zeitbudget, Portionen, Ernährungsform, „nur das Vorhandene“ vs. „max. 2 Zukäufe“)
- Ausgabe: 1–3 Rezeptvorschläge als strukturierte Entwürfe
- Entwurf kann verfeinert („schärfer“, „ohne Ofen“) und dann als Rezept (Version 1) übernommen werden
- KI-generierte Rezepte werden als solche markiert (`origin: ai_generated`)

**Stand Etappe 6 (ADR-0027):** Ein Entwurf je Anfrage. „Anderer Vorschlag“ fragt erneut und nennt die schon gesehenen Titel. „Verfeinern“ ersetzt den Entwurf durch einen neuen. Ob das Modell „nur das Vorhandene“ und die Ernährungsform einhält, wird nicht geprüft.

### 3.5 Rezept-Playground (Kern-Differenzierung) · 0.4.0
Konzept: **Rezept → Versionen → Kochprotokolle**, ähnlich wie Git mit Commits und Notizen.

- **Version:** unveränderlicher Snapshot eines Rezepts (v1, v2, …). Bearbeiten erzeugt eine neue Version, es wird nichts überschrieben
- **Kochprotokoll (Cook Log):** bezieht sich auf eine konkrete Version und enthält
  - Datum, wer gekocht hat
  - Abweichungen vom Rezept (strukturiert: Zutat geändert/hinzugefügt/entfernt, Menge, Zeit, Temperatur, oder als Freitext)
  - Bewertung (1–5) + optionale Kriterien (Geschmack, Aufwand, Textur)
  - Notizen, Fotos
  - Fazit: „beibehalten“ / „verwerfen“ / „nächstes Mal probieren: …“
- **Neue Version aus Protokoll:** übernommene Abweichungen werden mit einem Klick zu einem neuen Versions-Entwurf
- **Diff-Ansicht:** zwei Versionen nebeneinander, Zutaten- und Schrittänderungen hervorgehoben
- **Verlauf:** Timeline mit Versionen, Protokollen und Bewertungstrend
- **KI-Review (einfach):** „Analysiere die letzten N Protokolle und schlage die nächste Iteration vor“. Die KI begründet ihre Vorschläge und verweist dabei auf die jeweiligen Protokolle
- Optional (später): Varianten/Branches („vegane Variante“) als Fork eines Rezepts

### 3.6 Einkaufsliste & Bring!-Integration
**Stand (ADR-0028):** Stovie schickt die Zutaten eines Rezepts direkt an eine Bring!-Liste und speichert selbst keine Einkaufsliste. Jeder Nutzer verbindet sein eigenes Bring!-Konto. Der Dialog „Auf Einkaufsliste“ zeigt die Artikel für die eingestellten Portionen; Basiszutaten sind abgewählt. Steht ein Artikel schon auf der Liste, wird die Menge dazugezählt. Packungsware wie Mehl, Zucker, Reis und Nudeln steht bis zu einer üblichen Packung ohne Menge auf der Liste; Mehl wird nach Type unterschieden („Mehl“ / „Type 550“), und was schon passend draufsteht, bleibt unverändert. Schalter für Mengen und Duplikate und ein zwischengespeichertes Access-Token gibt es nicht. Die folgenden Punkte beschreiben den ursprünglichen Umfang.

- **Einkaufsliste (intern):** aus einem oder mehreren Rezepten (bzw. konkreten Versionen) erzeugen. Portionen werden skaliert, gleiche Zutaten über den Zutatenkatalog zusammengeführt (200 g + 300 g Mehl → 500 g Mehl), Basiszutaten optional ausgeblendet
- Aus „Was kann ich kochen?“ heraus kommen nur die **fehlenden** Zutaten auf die Liste
- Vor dem Senden gibt es einen Review-Schritt: Einträge abhaken/entfernen/ergänzen
- **Bring!-Sync:** Einträge landen als Artikel mit Spezifikation in einer gewählten Bring!-Liste (Artikel = Zutat, Spezifikation = Menge + Einheit, z. B. „Mehl“ / „500 g“)
- **Entscheidung (D6):** direkte Anbindung über die inoffizielle Python-Bibliothek `bring-api` (async, aiohttp; auch Basis der Home-Assistant-Integration). Login mit Bring!-Mail/Passwort, Listen laden, Artikel per `batch_update_list` hinzufügen. Das gibt volle Kontrolle über Zielliste, Spezifikation und Duplikate. Risiko: inoffiziell, kann bei API-Änderungen brechen. Die Bibliothek wird deshalb gepinnt, und ein Contract-Test läuft optional gegen einen Test-Account
- Umsetzung hinter dem Port **`ShoppingListProvider`**, damit später weitere Ziele ohne Änderungen am Kern möglich sind

**Einrichtung im Frontend (Einstellungen → Bring!)**
1. Bring!-E-Mail und Passwort eingeben → **„Verbindung testen“** (Login + Listen laden)
2. Zielliste aus einem Dropdown wählen (Bring!-Listen des Accounts), optional „Standardliste pro Nutzer“
3. Optionen: Spezifikation mit Menge/Einheit an/aus, Basiszutaten nie senden, Duplikate zusammenführen statt doppelt anlegen
4. Speichern. Status-Badge „verbunden / Fehler“ und Button „Trennen“
- Zugangsdaten werden **verschlüsselt** gespeichert (Fernet, Schlüssel `APP_SECRET_KEY` aus `.env`) und nie an das Frontend zurückgegeben. Das Access-Token wird gecacht, ein Re-Login erfolgt automatisch, wenn es abläuft
- Keine Bring!-Konfiguration in `.env` nötig: alles geschieht über die UI
- Fehler (Login ungültig, API geändert, Liste gelöscht) zeigt die UI verständlich an, mit Link zur Einrichtung. Die interne Liste bleibt immer nutzbar und lässt sich als Text kopieren (Fallback)

**Spätere Adapter:** Home Assistant (`todo.add_item`), offizieller Bring!-Deeplink-Import (setzt eine öffentlich erreichbare Rezept-URL voraus), KitchenOwl, Grocy

### 3.7 Nutzer, Auth & Registrierung · **0.1.0** (vollständig)
**Grundsätze:** lokale Accounts (E-Mail + Passwort), ein Haushalt pro Instanz. Rezepte gehören ihrem Ersteller und sind privat oder öffentlich (3.1, ADR-0017): Nur der Ersteller bearbeitet, öffentliche Rezepte sehen alle Angemeldeten lesend. Adminrechte braucht es nur für die Verwaltung und geben keinen Zugriff auf fremde private Rezepte.

**Rollen**
| Rolle | Rechte |
|-------|--------|
| `admin` | wie `member` (keine Sonderrechte an fremden Rezepten) + Nutzerverwaltung, Einladungen, Registrierungsmodus |
| `member` | eigene Rezepte (inkl. Import, bearbeiten nur eigene), öffentliche Rezepte anderer lesen, duplizieren und favorisieren, eigenes Profil und Passwort (später auch Playground, Einkaufsliste, eigene API-Tokens) |

**Erster Nutzer wird Admin**
- Gibt es noch keinen Nutzer, zeigt die App beim ersten Aufruf ein **Setup** („Admin-Konto anlegen“). Der Registrierungsmodus spielt dabei keine Rolle
- Race-sicher: Die Prüfung „0 Nutzer?“ und das Anlegen laufen in **einer** Transaktion mit `BEGIN IMMEDIATE` (SQLite-Schreibsperre). Ein zweiter gleichzeitiger Setup-Request scheitert und wird als normale Registrierung behandelt
- Danach ist der Setup-Endpunkt dauerhaft gesperrt. Es muss immer mindestens einen aktiven Admin geben (der letzte Admin kann sich nicht herabstufen oder deaktivieren)

**Registrierungsmodi** (Admin-Einstellung, Default nach dem Setup: `invite`)
| Modus | Verhalten |
|-------|-----------|
| `open` | Jeder kann sich registrieren → Rolle `member` |
| `invite` | Registrieren nur mit gültigem Einladungslink |
| `closed` | Keine Registrierung. Bestehende Einladungen sind gesperrt, nur der Admin legt Nutzer an |

**Einladungen**
- Der Admin erzeugt einen Link `…/register?invite=<token>` mit Rolle, Ablauf (Default 7 Tage), optional einer festen E-Mail-Adresse, und kann ihn widerrufen
- Token: 32 Byte Zufall (`secrets.token_urlsafe`), in der DB nur als **SHA-256-Hash**, einmalig verwendbar (Verbrauch atomar per `UPDATE … WHERE used_at IS NULL`)
- Kein Mailserver im MVP: Der Admin kopiert den Link selbst (Teilen-Button auf dem Handy)

**Passwörter**
- Hashing mit **bcrypt** (Kostenfaktor 12, über eine Einstellung anhebbar, Rehash beim Login, wenn der Faktor gestiegen ist)
- bcrypt wertet nur die ersten 72 Byte aus. Passwörter > 72 Byte (UTF-8) werden deshalb mit einer klaren Meldung abgelehnt und nicht still abgeschnitten
- E-Mail-Adressen werden streng geprüft: nur ASCII, keine Apostrophe, Domain-Endung aus mindestens zwei Buchstaben, höchstens 254 Zeichen. Das gilt auch beim Anmelden. Die Formulare prüfen vor dem Absenden, der Server prüft erneut
- Richtlinie nach NIST 800-63B: mindestens 12 Zeichen, keine Kompositionsregeln, Abgleich gegen eine mitgelieferte Liste häufiger Passwörter. Passwort-Manager werden unterstützt (korrekte `autocomplete`-Attribute)
- Vergleich nur über `bcrypt.checkpw` (konstante Laufzeit). Bei unbekannter E-Mail wird trotzdem ein Dummy-Hash geprüft, damit die Antwortzeit nicht verrät, ob es den Account gibt
- Passwort vergessen (ohne Mailserver): Der Admin erzeugt einen einmaligen Reset-Link (gleiche Mechanik wie Einladungen, 1 h gültig)

**Passkeys** · 0.5.0 (ADR-0029)
- Zweiter Weg zur Anmeldung, das Passwort bleibt Pflicht. Anmelden ohne E-Mail-Eingabe: Button „Mit Passkey anmelden“ oder Vorschlag im E-Mail-Feld. „Angemeldet bleiben“ gilt auch hier
- Das Gerät prüft immer den Nutzer (Fingerabdruck, Gesicht oder PIN)
- Hinzufügen unter „Einstellungen → Sicherheit“ verlangt das aktuelle Passwort (gleiches Limit wie beim Login), Entfernen nur eine Rückfrage. Höchstens 20 je Konto
- Der Reset-Link des Admins löscht alle Passkeys, ein Passwortwechsel nicht
- Gebunden an den Host aus `APP_BASE_URL`. Ohne HTTPS mit Domain (Ausnahme `localhost`) ausgeblendet
- Challenges gelten einmal und 5 Minuten. Ein Signaturzähler, der nicht steigt, wird abgelehnt und protokolliert

**Profilbild**
- Jeder lädt unter „Einstellungen → Profil“ ein eigenes Bild hoch oder entfernt es. Ohne Bild bleibt die Initiale
- Vor dem Hochladen wählt man den runden Ausschnitt (zoomen und verschieben)
- Der Server prüft und kodiert neu wie bei Rezeptbildern (ohne EXIF) und speichert quadratisch höchstens 512 px WebP, dazu ein 96-px-Thumbnail für kleine Darstellungen
- Sichtbar nur für angemeldete Nutzer, nicht auf geteilten Links

**Sessions: Access- und Refresh-Token**
| Token | Inhalt | Lebensdauer | Speicherung Client | Speicherung Server |
|-------|--------|-------------|--------------------|--------------------|
| Access (Session) | opakes Zufallstoken, 32 Byte | 15 min | Cookie `__Host-session`: `HttpOnly; Secure; SameSite=Lax; Path=/` | SHA-256-Hash in `Session` |
| Refresh | opakes Zufallstoken, 32 Byte | 30 Tage (bzw. Browser-Session ohne „Angemeldet bleiben“) | Cookie `__Host-refresh`: `HttpOnly; Secure; SameSite=Strict; Path=/` | SHA-256-Hash in `RefreshToken` |

- Tokens sind opak, keine JWTs. Dadurch sind sie jederzeit **widerrufbar** und tragen keine Daten. Die Prüfung ist ein Index-Lookup in SQLite
- Kein Token in `localStorage` oder im JavaScript erreichbar
- **Refresh-Rotation:** Jeder Refresh gibt ein neues Paar aus und entwertet den alten Refresh-Token. Taucht ein bereits verbrauchter Refresh-Token erneut auf (Reuse), wird die **gesamte Token-Familie** widerrufen und der Nutzer abgemeldet (Diebstahlerkennung)
- Das Frontend ruft bei `401` automatisch einmal `/api/auth/refresh` auf und wiederholt danach den Request. Parallele Refreshes werden im Client zusammengeführt
- Logout widerruft die aktuelle Familie. „Überall abmelden“ widerruft alle. Passwortwechsel und Deaktivierung widerrufen alle anderen Sessions
- Profilseite „Aktive Sitzungen“ zeigt Gerät, Browser und letzte Nutzung, mit Button zum Widerrufen
- Login rotiert immer eine neue Session-ID (Schutz gegen Session Fixation)

**CSRF**
- `SameSite`-Cookies, dazu für alle zustandsändernden Requests (POST/PUT/PATCH/DELETE) ein **Double-Submit-Token**: Cookie `csrf` (nicht HttpOnly) + Header `X-CSRF-Token`, serverseitig in konstanter Zeit verglichen
- Zusätzlich wird `Origin`/`Referer` gegen die konfigurierte `APP_BASE_URL` geprüft

**Persönliche API-Tokens** · 0.2.0 für MCP (3.8), ab 0.3.0 auch für iOS-Kurzbefehl und Bookmarklet
- Nutzer erzeugen Tokens mit Namen, Scopes (0.2.0: `mcp:*`, 0.3.0 zusätzlich `imports:create`) und Ablaufdatum (30 Tage, 90 Tage als Standard, 1 Jahr oder nie). Das Token wird nur einmal angezeigt und als Hash gespeichert
- Übergabe per `Authorization: Bearer`. Requests mit Bearer-Token sind von der CSRF-Prüfung ausgenommen, dürfen aber nur ihren Scope nutzen
- **Stand Etappe 3 (ADR-0024):** In der REST-API nimmt nur eine Route Tokens an, die ihren Scope nennt, bisher nur `POST /api/v1/imports` mit `imports:create`. Jede andere Route beantwortet einen Bearer-Request mit `401`, auch mit gültiger Sitzung. Das Bookmarklet nutzt die Sitzung statt eines Tokens. Die Obergrenze des Admins gilt nur für `mcp:*`

**Schutz vor Missbrauch**
- Rate-Limits: Login 5 Fehlversuche pro Account/15 min (danach exponentielles Backoff), 20 pro IP/15 min, Registrierung und Setup ebenfalls begrenzt. Speicherung in SQLite, Proxy-IP nur aus `TRUSTED_PROXIES`
- Einheitliche Fehlermeldungen („E-Mail oder Passwort falsch“). Die Registrierung verrät nicht, ob eine E-Mail schon existiert
- Audit-Log für sicherheitsrelevante Ereignisse: Login, fehlgeschlagener Login, Refresh-Reuse, Passwortwechsel, Rollenwechsel, Einladung erstellt/verwendet

**Später:** OIDC (Authentik/Authelia/Pocket ID), TOTP-2FA, Mailversand für Einladungen und Resets

### 3.8 MCP-Server · **0.2.0**
KI-Programme (Claude Code, Cursor, …) arbeiten über das Model Context Protocol mit den Rezepten. Der Server ruft selbst kein LLM auf.

- Streamable HTTP, zustandslos, unter `/mcp` im API-Prozess. Anmeldung nur per `Authorization: Bearer <Token>`, kein OAuth (damit keine Connectors von claude.ai oder ChatGPT)
- Jedes Token hat eigene Rechte, jederzeit änderbar. Der Admin setzt je Nutzer eine Obergrenze (Standard: alles, leer: MCP gesperrt). Wirksam ist die Schnittmenge, sofort beim nächsten Aufruf
- Nicht erlaubte Tools werden nicht angeboten und beim Aufruf abgelehnt. Es gelten dieselben Besitz- und Sichtbarkeitsregeln wie in der Web-App
- Deaktivierung und Passwort-Reset per Admin-Link widerrufen alle Tokens. Passwortwechsel und „Überall abmelden“ nicht
- Das Audit-Log erfasst Token-Änderungen und schreibende Tool-Aufrufe. Pro Token wird „zuletzt benutzt“ angezeigt
- Oberfläche: „MCP-Zugriff“ im eigenen Konto, Obergrenze in der Mitgliederliste

| Scope | Tools |
|---|---|
| `mcp:read` | `search_recipes`, `get_recipe` (auch skaliert), `list_tags`, `set_favorite` |
| `mcp:create` | `create_recipe` (immer privat) |
| `mcp:update` | `update_recipe` (neue Fassung) |
| `mcp:delete` | `delete_recipe` |
| `mcp:share` | `set_visibility`, `list_share_links`, `create_share_link`, `revoke_share_link` |
| `mcp:import` | `import_recipe_from_url` (speichert direkt ein privates Rezept) |

Nicht über MCP: Bilder-Upload, Export, Konto, Verwaltung.

## 4. Nicht-Ziele

**Nicht in 0.1.0** (kommt später, siehe Release-Plan): jede KI-Funktion und jeder LLM-Aufruf, Import aus Bildern/PDF/Text, Teilen vom Handy, Zutatenkatalog und „Was kann ich kochen?“, Kochprotokolle und Zwei-Versionen-Diff, Einkaufsliste und Bring!, API-Tokens, Worker-Prozess, Offline-Lesen in der PWA.

**Grundsätzlich nicht geplant:**
- Keine Community-Funktionen (öffentliche Profile, Feeds, Bewertungen), keine Multi-Tenant-SaaS. Teilen per Link ist erlaubt, siehe 3.1 und ADR-0016
- Keine nativen Apps (iOS/Android), kein Desktop-Client (Electron/Tauri), kein App-Store-Wrapper
- Kein Offline-Modus für Bearbeitung (nur lesend gecachte Rezepte, siehe 5.4)
- Keine Nährwertberechnung, kein Meal-Planning, keine eigene Einkaufs-App (die Liste ist nur ein Zwischenschritt zu Bring!; abgehakt wird dort)
- Kein Rück-Sync von Bring! in die App
- Kein Video-Import, kein Massenimport aus anderen Apps
- Keine eigene Modellausführung im Container (Ollama läuft separat, falls gewünscht)

## 5. Architektur

### 5.1 Prinzip: Hexagonal / Onion
Das Backend ist in Ringe geteilt. **Abhängigkeiten zeigen ausschließlich nach innen.** Die Ringe gelten **pro Modul** (5.2): Jedes fachliche Modul ist ein eigenes kleines Hexagon, `bootstrap` verdrahtet sie alle.

```
            ┌───────────────────────────────────────────────────────────┐
            │ bootstrap (Composition Root: Config, DI-Verdrahtung, App) │
            │  ┌─────────────────────────────────────────────────────┐  │
            │  │ adapters                                            │  │
            │  │  inbound:  http (FastAPI), worker, cli              │  │
            │  │  outbound: persistence, llm, importers, shopping,   │  │
            │  │            storage, jobs                            │  │
            │  │  ┌───────────────────────────────────────────────┐  │  │
            │  │  │ application                                   │  │  │
            │  │  │  Use Cases (Commands/Queries)                 │  │  │
            │  │  │  Ports (typing.Protocol): inbound + outbound  │  │  │
            │  │  │  ┌─────────────────────────────────────────┐  │  │  │
            │  │  │  │ domain                                  │  │  │  │
            │  │  │  │  Entities, Value Objects, Domain        │  │  │  │
            │  │  │  │  Services, Domain Events, Errors        │  │  │  │
            │  │  │  └─────────────────────────────────────────┘  │  │  │
            │  │  └───────────────────────────────────────────────┘  │  │
            │  └─────────────────────────────────────────────────────┘  │
            └───────────────────────────────────────────────────────────┘
     bootstrap → adapters → application → domain      (nie umgekehrt)
```

| Ring | Inhalt | Darf importieren |
|------|--------|------------------|
| `domain` | `Recipe`, `RecipeVersion`, `Ingredient`, `Quantity`/`Unit` (Value Objects), `CookLog`, `ShoppingList`. Reine Logik: Portionen skalieren, Einheiten umrechnen, Versions-Diff, Zutaten-Matching und -Ranking, Einkaufslisten-Aggregation | nur Standardbibliothek |
| `application` | Use Cases wie `CreateRecipe`, `UpdateRecipe`, `SearchRecipes`, `ImportRecipeFromUrl` (0.1.0), später `ImportRecipe`, `FindRecipesByIngredients`, `GenerateRecipe`, `CreateVersionFromCookLog`, `SyncShoppingList`. Ports (Protocols), DTOs, Unit of Work | `domain` (+ Pydantic für DTOs) |
| `adapters` | Implementierungen der Ports und Einstiegspunkte (HTTP, Worker) | `application`, `domain`, Frameworks/Bibliotheken |
| `bootstrap` | Settings, verdrahtet Ports mit Adaptern, startet FastAPI und Worker | alles |

**Zentrale Outbound-Ports** (in `application/ports`). Die Spalte „ab“ nennt das Release, in dem Port und Adapter gebaut werden:

| Port | Adapter | ab | Später möglich |
|------|---------|----|----------------|
| `RecipeRepository`, `UnitOfWork` | SQLAlchemy + SQLite | 0.1.0 | Postgres |
| `RecipeSearchIndex` | SQLite FTS5 | 0.1.0 | Embeddings/Vektorsuche |
| `RecipeExtractor` (pro Quellentyp) | `SchemaOrgExtractor` (0.1.0); `LlmHtmlExtractor`, `VisionExtractor`, `TextExtractor`, `PdfExtractor` (0.3.0) | 0.1.0 | `VideoExtractor`, `MealieExportExtractor` |
| `RecipeAssistant` (generieren, verfeinern, reviewen, Ersatz) | Pydantic AI über die `ModelRegistry` (5.5) | 0.3.0 | `FlavorGraphPairing` als Zusatzsignal |
| `IngredientParser` / `IngredientNormalizer` | Regel-Parser (0.1.0); Katalog + LLM-Fallback (0.3.0) | 0.1.0 | Embeddings |
| `ShoppingListProvider` | `BringApiProvider` | 0.5.0 | `HomeAssistantTodoProvider`, `BringDeeplinkProvider`, KitchenOwl, Grocy |
| `SecretCipher` | Fernet | 0.5.0 | – |
| `PasswordHasher` | bcrypt | 0.1.0 | Argon2id |
| `PasskeyAuthenticator` | `webauthn` (py_webauthn) | 0.5.0 | – |
| `TokenService` (erzeugen, hashen, konstant vergleichen) | `secrets` + `hashlib`/`hmac` | 0.1.0 | – |
| `UserRepository`, `SessionRepository`, `InviteRepository`, `AuditLog` | SQLAlchemy + SQLite | 0.1.0 | – |
| `RateLimiter` | SQLite-basiert | 0.1.0 | Redis |
| `BlobStorage` | Dateisystem (`/data/media`) | 0.1.0 | S3/MinIO |
| `JobQueue` | Worker-Prozess mit Jobs in SQLite (kein Redis nötig) | 0.3.0 | Arq/Celery |
| `Clock`, `IdGenerator` | System | 0.1.0 | Fakes in Tests |

**Regeln**
- Domain-Objekte sind **keine ORM- und keine Pydantic-Modelle**. Die Persistenz mappt im Persistenz-Adapter des jeweiligen Moduls (`modules/<x>/adapters/outbound/persistence.py`) zwischen SQLAlchemy-Modellen und Domain-Objekten
- LLM-Output-Schemas (Pydantic) liegen im LLM-Adapter und werden dort auf `RecipeDraft` (Application-DTO) gemappt. Der Kern kennt weder Pydantic AI noch Prompts
- HTTP-Schemas (Request/Response) liegen im HTTP-Adapter. Router rufen nur Use Cases auf, nie Repositories
- Use Cases sind async und bekommen ihre Ports per Konstruktor-Injection. DI erfolgt manuell im Composition Root, kein DI-Framework nötig
- **Durchsetzung automatisch:** `import-linter`-Contracts in CI und als prek-Hook:
  - *Layers-Contract*: `bootstrap > adapters > application > domain`, in jedem Modul einzeln (5.2)
  - *Forbidden-Contract*: `domain` und `application` importieren nie `fastapi`, `sqlalchemy`, `pydantic_ai`, `httpx`, `bring_api`, `bcrypt`, `webauthn` (gilt ab 0.1.0, auch für Pakete, die erst später dazukommen)
  - *Independence-Contract*: Adapter kennen einander nicht (z. B. `modules.shopping.adapters` ⟂ `modules.ai.adapters`). Die Regeln zwischen Modulen stehen in 5.2
  - *Forbidden-Contract Health*: `platform.health` importiert weder `platform.http` noch `modules.*` noch `fastapi`. `bootstrap/health_main.py` sammelt die Checks der Module und übergibt sie an die HealthCheck-Registry. Die Checks bestehen nur aus leichten Funktionen ohne Framework-Abhängigkeit. Der Health-Prozess startet dadurch schnell und schlank und ist von Fehlern in der App entkoppelt

### 5.2 Modularer Monolith & Erweiterbarkeit (D13)

**Ziel:** Jedes spätere Release (KI, Playground, Einkaufen) und jedes Feature danach kommt als **neues Modul** dazu oder erweitert ein Modul über einen definierten Erweiterungspunkt. Bestehende Module werden dafür höchstens **additiv** geändert, zum Beispiel durch eine neue Spalte, ein neues Event oder einen neuen Slot. Fachlogik in fertigen Modulen umzubauen ist nicht vorgesehen.

Stovie ist deshalb ein **modularer Monolith**: ein Deployment und ein Prozessmodell (5.6), aber intern in fachliche Module geschnitten. **Jedes Modul ist für sich ein Hexagon** mit den Ringen aus 5.1 (`domain → application → adapters`). `bootstrap` verdrahtet alle Module.

```
backend/src/stovie/
├── platform/                    # technischer Kern, fachlich leer (0.1.0)
│   ├── kernel/                  # Module-Protocol, ModuleRegistry, EventBus, UnitOfWork-Basis,
│   │                            #   Clock, IdGenerator (UUIDv7), Fehlerbasis, Capability-Registry
│   ├── http/                    # FastAPI-App-Fabrik, Auth-Dependency, Problem-Details, Paging
│   ├── persistence/             # Engine, Session, Alembic-Umgebung, Outbox (ab 0.3.0)
│   ├── jobs/                    # JobQueue-Port + SQLite-Worker (ab 0.3.0)
│   ├── health/                  # HealthCheck-Registry + eigenständiger Health-Prozess (5.6)
│   └── storage/                 # BlobStorage-Port + Dateisystem-Adapter
├── modules/
│   ├── identity/                # 0.1.0 · Nutzer, Sitzungen, Einladungen, Rollen, Audit
│   ├── recipes/                 # 0.1.0 · Rezept, Fassungen, Bilder, Tags, Favoriten, Suche, Export
│   ├── ingredients/             # 0.1.0 · Parser, Einheiten, Skalierung · 0.3.0 Katalog + Mapping
│   ├── importing/               # 0.1.0 · Link-Import (schema.org) · 0.3.0 Pipeline + weitere Extractor
│   ├── mcp_server/              # 0.2.0 · MCP-Endpunkt und Tools
│   ├── ai/                      # 0.3.0 · ModelRegistry, RecipeAssistant-Adapter (nur Infrastruktur)
│   ├── discovery/               # 0.3.0 · „Was kann ich kochen?“
│   ├── playground/              # 0.4.0 · Kochprotokolle, Diff, Timeline, Review
│   └── shopping/                # 0.5.0 · Einkaufslisten, Provider (Bring! …)
│       ├── domain/
│       ├── application/         # use_cases/, ports.py, dto.py
│       ├── adapters/            # inbound/http.py, outbound/…
│       ├── api.py               # ÖFFENTLICHE Schnittstelle des Moduls (Facade + DTOs)
│       ├── events.py            # Events, die das Modul veröffentlicht
│       └── module.py            # Registrierung beim Kernel (siehe unten)
└── bootstrap/                   # settings.py, container.py, api_main.py, worker_main.py, health_main.py
```

In 0.1.0 existieren nur `platform` (ohne `jobs` und Outbox), `identity`, `recipes`, `ingredients` und `importing`. Die anderen Ordner gibt es noch nicht. Sie entstehen mit ihrem Release.

#### Regeln zwischen Modulen
1. **Ein Modul kennt von einem anderen nur dessen `api.py` und `events.py`.** Domain, Use Cases, Adapter und ORM-Modelle eines anderen Moduls sind tabu
2. **Abhängigkeiten zeigen vom Neueren zum Älteren:** `playground` darf `recipes.api` nutzen, `recipes` kennt `playground` nie. Braucht ein älteres Modul eine Reaktion des neueren, läuft das über ein Event oder einen Erweiterungspunkt
3. **Jedes Modul besitzt seine Tabellen.** Andere Module referenzieren nur IDs (z. B. `recipe_version_id`), ohne ORM-Beziehungen oder JOINs über Modulgrenzen. Lesen läuft über Query-Methoden in `api.py`
4. **`platform` ist fachlich leer** und kennt kein Modul. Module hängen von `platform` ab, nie umgekehrt
5. **Kein Modul verändert den Zustand eines anderen direkt.** Es ruft einen Use Case über dessen `api.py` auf, zum Beispiel `recipes.api.create_recipe(draft)` aus `importing` oder `ai`

#### Modul-Vertrag
Jedes Modul liefert in `module.py` ein Objekt, das das `Module`-Protocol aus `platform.kernel` erfüllt:

```python
class Module(Protocol):
    name: str                                   # "recipes"
    requires: tuple[str, ...]                   # ("identity", "ingredients")
    settings: type[BaseSettings] | None         # eigener Namensraum: STOVIE_<MODUL>__*
    def register(self, c: Container) -> None: ...          # Ports → Adapter, Use Cases
    def routers(self) -> list[APIRouter]: ...              # gemountet unter /api/v1/<modul>
    def event_handlers(self) -> list[Subscription]: ...    # Reaktionen auf fremde Events
    def jobs(self) -> list[JobHandler]: ...                # ab 0.3.0
    def health_checks(self) -> list[HealthCheck]: ...      # erscheinen automatisch in /health
    def capabilities(self, settings) -> dict[str, bool]: ...  # z. B. {"ai.vision": True}
```

- `bootstrap` lädt die Module aus einer festen Liste in `bootstrap/modules.py`, prüft `requires` (Startfehler bei Lücken oder Zyklen) und ruft die Hooks in Abhängigkeitsreihenfolge auf
- Ein Modul lässt sich per `STOVIE_MODULES__DISABLED=shopping` abschalten. Seine Routen, Jobs und Capabilities fehlen dann, die Tabellen bleiben erhalten
- Später möglich, nicht in 0.x: Module von Dritten über Python-Entry-Points (`stovie.modules`). Das Protocol ist dafür schon passend geschnitten

#### Erweiterungspunkte
Ein Erweiterungspunkt ist ein Port oder eine Registry, die ein älteres Modul **bewusst offen** anbietet. Neue Implementierungen melden sich in `register()` an. Am anbietenden Modul ändert sich dabei nichts.

| Erweiterungspunkt | Angeboten von | 0.1.0 | Kommt später dazu |
|-------------------|---------------|-------|-------------------|
| `RecipeExtractor`-Registry (nach Quelltyp) | `importing` | `SchemaOrgExtractor` | LLM-HTML, Vision, Text, PDF (0.3.0), Video, Mealie/Paprika-Export |
| `ExportFormat`-Registry | `recipes` | JSON-LD, Markdown, ZIP | PDF, Paprika, Cooklang |
| `RecipeSearchIndex` | `recipes` | SQLite FTS5 | Embeddings/Vektorsuche |
| `IngredientNormalizer` | `ingredients` | nur Parser | Katalog + LLM-Fallback (0.3.0) |
| `RecipeAssistant` | `ai` (0.3.0) | – | weitere Provider über die ModelRegistry |
| `ShoppingListProvider`-Registry | `shopping` (0.5.0) | – | Bring!, Home Assistant, Grocy, KitchenOwl |
| `IdentityProvider` | `identity` | lokales Passwort | OIDC (Authentik, Authelia, Keycloak) |
| `HealthCheck`-Registry | `platform` | api, database, storage | worker, llm, bring |
| Capability-Registry | `platform` | `recipes.import_url`, `auth.registration` | `ai.*`, `playground`, `shopping.*` |
| Domain-Events | jedes Modul | siehe unten | – |
| UI-Slots (Frontend, 5.4a) | Shell, `recipes` | Navigation, Rezept-Aktionen, Einstellungen | Playground-Tab, „Auf Einkaufsliste“, KI-Import-Wege |

#### Domain-Events
- Module veröffentlichen Fakten als unveränderliche Events, z. B. `RecipeCreated`, `RecipeVersionCreated`, `RecipeDeleted`, `RecipeRestored`, `UserRegistered`, `UserDeactivated`. Events enthalten **IDs und eine `schema_version`**, keine Domain-Objekte
- **0.1.0:** In-Process-Bus. Events werden in der Unit of Work gesammelt und **erst nach dem Commit** an Handler verteilt. Erster Abnehmer ist der Suchindex. So ist der Mechanismus vom ersten Tag an im Einsatz und kein toter Code
- **Ab 0.3.0:** zusätzlich eine **Outbox-Tabelle**. Handler, die als `async_job=True` markiert sind, laufen im Worker. Damit kann zum Beispiel das Zutaten-Mapping nach `RecipeVersionCreated` laufen, ohne dass `recipes` davon weiß
- Handler sind idempotent (Event-ID wird gespeichert). Ein fehlerhafter Handler blockiert nie das Speichern eines Rezepts

#### Daten weiterentwickeln, ohne zu migrieren
- **IDs sind UUIDv7** in allen Tabellen. Sie bleiben über Export, Import und Zusammenführung stabil, und ein Modul kann IDs vergeben, ohne die Datenbank zu fragen
- **Additive Migrationen:** neue Tabellen und nullable Spalten. Umbenennen oder Löschen läuft in zwei Releases (expand/contract). Jede Alembic-Revision nennt das Modul, zu dem sie gehört
- **Enums als Text** (`origin`, `role`, `source_type`). Neue Werte brauchen keine Migration, unbekannte Werte werden beim Lesen toleriert
- Felder, die erst später befüllt werden, gibt es schon nullable, wenn sie im Kern-Aggregat liegen: `RecipeIngredient.ingredient_id`, `Recipe.origin`, `RecipeVersion.parent_version_id`. Alles andere bekommt sein Modul in eigenen Tabellen
- Das **Exportformat ist versioniert** (`stovie_export_version` im ZIP) und bleibt abwärtskompatibel lesbar

#### API weiterentwickeln
- Alle Routen liegen unter **`/api/v1/<modul>/…`**. Innerhalb von v1 gibt es nur additive Änderungen: neue Endpunkte, neue optionale Felder
- Das **OpenAPI-Schema ist der Vertrag.** Der TypeScript-Client wird daraus generiert, und CI bricht ab, wenn `oasdiff` eine inkompatible Änderung gegenüber dem letzten Release findet
- Fehler einheitlich als **Problem Details (RFC 9457)** mit stabilen `type`-Codes. Paging überall gleich (Cursor)
- **`GET /api/v1/system/capabilities` gibt es ab 0.1.0.** Das Frontend blendet Funktionen nur ein, wenn die passende Capability gemeldet wird. Ohne LLM-Key gibt es in 0.3.0 also einfach keine KI-Knöpfe, ohne Sonderfälle im Code

#### Durchsetzung
`import-linter` in CI und als prek-Hook, zusätzlich zu den Contracts aus 5.1:
- *Layers pro Modul*: `adapters > application > domain` in jedem `modules.<x>`
- *Modulgrenzen*: Ein Modul darf aus einem anderen nur `api` und `events` importieren (`forbidden`-Contract je Modul, generiert aus der Modulliste)
- *Richtung*: Die Reihenfolge `platform < identity < ingredients < recipes < importing < ai < discovery < playground < shopping` erlaubt Importe nur nach links
- *Plattform*: `platform` importiert kein `modules.*`

**Architekturentscheidungen** werden als kurze ADRs in `docs/adr/` festgehalten (eine pro Entscheidung aus Abschnitt 10, neue ab ADR-0014).

#### Checkliste: ein neues Feature einbauen
1. Passt es in ein bestehendes Modul? Sonst neuer Ordner unter `modules/` mit `module.py`
2. Domain-Modell und Use Cases schreiben, Ports als Protocols, Tests gegen Fakes
3. Adapter bauen, Contract-Tests für jeden Port
4. In `module.py` registrieren: Routen, Handler, Jobs, Health-Checks, Capabilities
5. Migration additiv, Tabellen gehören dem Modul
6. Frontend: Feature-Ordner mit `manifest.ts`, Beiträge über Slots (5.4a), sichtbar nur bei passender Capability
7. Prüfen: Wurde ein bestehendes Modul anders als additiv geändert? Dann ist ein Erweiterungspunkt zu wenig offen. Erst den Punkt öffnen (eigener PR), dann das Feature bauen

#### Wie die geplanten Releases andocken

| Feature | Andockpunkt | Änderung an bestehenden Modulen |
|---------|-------------|---------------------------------|
| KI-Import, Screenshot, Foto, PDF (0.3.0) | neue Extractor in der `importing`-Registry, Jobs im Worker | `importing`: Pipeline + Job-Status (eigenes Modul, eigene Tabellen). `recipes`: keine |
| Zutatenkatalog + Mapping (0.3.0) | `IngredientNormalizer`, Handler auf `RecipeVersionCreated` | `ingredients`: neue Tabelle. `recipes`: keine (Spalte `ingredient_id` existiert) |
| „Was kann ich kochen?“ (0.3.0) | neues Modul `discovery`, liest über `recipes.api` und `ingredients.api` | keine |
| KI-Generierung (0.3.0) | Modul `ai` + `recipes.api.create_recipe` mit `origin=ai_generated` | keine |
| Playground (0.4.0) | neues Modul, referenziert `RecipeVersion`-IDs, Tab über den Slot `recipe.detail.tabs` | `recipes.api`: neue Query „Fassungen vergleichen“ (additiv) |
| Einkaufsliste + Bring! (0.5.0) | neues Modul `shopping` mit Provider-Registry, Aktion über `recipe.detail.actions` | keine |
| Login über OIDC (später) | `IdentityProvider` | keine |
| Wochenplan, Vorrat (später) | neue Module | keine |
| Postgres statt SQLite (später) | Persistenz-Adapter tauschen, Contract-Tests | keine fachlichen |

**Tests entlang der Ringe**
- Domain: reine Unit-Tests ohne Mocks
- Application: Use Cases gegen **In-Memory-Fakes** der Ports (keine DB, kein LLM)
- Adapter: Integrationstests. Pro Port eine gemeinsame **Contract-Test-Suite**, die jede Implementierung bestehen muss (Fake und echter Adapter verhalten sich gleich)
- LLM-Adapter: Golden-Set aus aufgezeichneten Antworten plus optionaler Live-Lauf

### 5.3 Technologie

| Bereich | Wahl | Begründung |
|---------|------|------------|
| Backend | Python 3.13, FastAPI, uv | bekannter Stack, gutes Ökosystem (recipe-scrapers) |
| Domain | Standardbibliothek (`dataclasses`, `enum`, `decimal`) | Kern frei von Frameworks |
| Persistenz | SQLAlchemy 2 + Alembic (nur im Adapter) | erprobt, später Postgres-fähig |
| DTOs/Schemas | Pydantic v2 (Application-DTOs, HTTP- und LLM-Schemas) | Validierung an den Rändern |
| KI (ab 0.3.0) | Pydantic AI (structured output) + eigene `ModelRegistry` | typisierte LLM-Antworten, Provider per `.env` wechselbar |
| Observability | structlog (0.1.0); Pydantic Logfire für Tracing und LLM-Kosten (ab 0.3.0) | Kosten pro Feature/Use Case sichtbar |
| Bildverarbeitung | Pillow (Drehen nach EXIF, Verkleinern, Neu-Kodieren der Rezeptbilder, 0.1.0), pypdfium2 (PDF → Bild/Text, 0.3.0) | leichtgewichtig, ohne Systemabhängigkeiten |
| Architektur-Checks | import-linter, ruff, mypy/pyright strict | Abhängigkeitsregel wird erzwungen |
| DB | SQLite (WAL) + FTS5 für die Volltextsuche | null Betriebsaufwand, Backup = Datei kopieren |
| Frontend | SvelteKit (Svelte 5, `adapter-static` als SPA), TypeScript, Tailwind CSS v4, PWA-Manifest + Service Worker, API-Client aus dem OpenAPI-Schema generiert | D2 |
| UI-Komponenten | shadcn-svelte (Bits UI) + eigene Primitives, `tailwind-variants`, `@lucide/svelte`, `mode-watcher`, Storybook | D9, 5.4a |
| Deployment | Ein Docker-Image mit zwei Prozessen in 0.1.0 (API, Health), ab 0.3.0 drei (+ Worker), unter einem Prozess-Supervisor, Frontend statisch von der API ausgeliefert, Compose | Homelab-tauglich, siehe 5.6 |
**Hinweis zu lokalen Modellen:** Ein älterer Xeon-Server ohne GPU ist für lokale LLMs mit brauchbarer Latenz zu schwach. Default ist deshalb ein Cloud-Provider mit günstigem Modell. Ollama bleibt über die ModelRegistry möglich. KI-Calls laufen asynchron mit Statusanzeige.

### 5.4 Frontend: eine Web-App für Desktop und Mobil
Das Frontend ist ein weiterer **Inbound-Adapter**. Es spricht nur über die REST-API mit dem Backend, die Fachlogik liegt nicht im Frontend.

**Responsive-Konzept (mobile first)**

| Kontext | Typische Nutzung | Layout |
|---------|------------------|--------|
| Handy (< 640 px) | Kochen, Rezepte nachschlagen, schnell erfassen (später: Fotografieren, Teilen, Kochprotokoll, Einkaufsliste) | eine Spalte, Bottom-Navigation, große Touch-Ziele (≥ 44 px), Aktionen in Daumenreichweite |
| Tablet (640–1024 px) | Kochansicht in der Küche | Zutaten und Schritte nebeneinander, Querformat |
| Desktop (> 1024 px) | Sammlung pflegen, Rezepte erfassen und bearbeiten (später: Import-Review, Versions-Diff, KI-Generierung) | Sidebar-Navigation, Master-Detail, Diff zweispaltig, Tastaturkürzel |

**Anforderungen**
- Jede Funktion ist auf beiden Formfaktoren nutzbar. Komplexe Ansichten (Diff, Import-Review) bekommen auf dem Handy eine eigene Darstellung: Tabs statt Spalten, Diff als Liste von Änderungen
- Kochansicht: Bildschirm bleibt an (Wake Lock API), große Schrift, Wischen zwischen den Schritten, Timer aus den Schritten erkannt
- (0.4.0) Kochprotokoll in unter 30 Sekunden auf dem Handy erfassbar: Sterne, ein Foto, kurze Notiz, Abweichungen per Schnellauswahl
- Bild-Upload clientseitig verkleinern (lange Kante max. 2048 px), damit mobile Uploads schnell sind
- PWA: installierbar (Manifest, Icon) ab 0.1.0. App-Shell und zuletzt angesehene Rezepte offline lesbar ab 0.3.0. Schreiben erfordert eine Verbindung
- Getestete Browser: aktuelle Versionen von Chrome/Edge, Firefox, Safari (macOS + iOS), Chrome Android
- Barrierefreiheit: Grundniveau WCAG 2.1 AA (Kontraste, Tastaturbedienung, Labels)
- Hell- und Dunkelmodus nach Systemeinstellung, unter „Einstellungen → Darstellung“ je Gerät fest wählbar, Gestaltung nach dem Design System **Küchentisch** (warm, Fraunces + Nunito Sans)
- Die gesamte UI entsteht aus wiederverwendbaren Komponenten des Komponentensystems (5.4a)

### 5.4a UI-Komponentensystem (D9)
**Basis: [shadcn-svelte](https://shadcn-svelte.com)**, der Svelte-Port von shadcn/ui. Er baut auf **Bits UI** (headless, WAI-ARIA-konform) und Tailwind CSS v4 auf. Komponenten werden per CLI **als Quellcode ins Repo kopiert** (`shadcn-svelte add button dialog …`). Sie gehören damit dem Projekt und sind anpassbar, ohne Versions-Lock-in.

**Grundregel:** Seiten, Dialoge, Formulare und Layouts werden **ausschließlich aus Komponenten** zusammengesetzt. Fehlt eine Komponente, wird sie **zuerst als wiederverwendbare Komponente gebaut** und dann verwendet. Einmal-Markup in Seiten gibt es nicht.

**Schichten im Frontend** (Abhängigkeiten zeigen nur nach unten, analog zum Backend)

```
src/
├── routes/                    # Seiten: nur Komposition + Datenladen, kein eigenes Styling
├── lib/features/<feature>/    # fachliche Bausteine (RecipeCard, CookLogForm, ImportReview …)
│                              #   → nur aus ui/ + patterns/ zusammengesetzt
├── lib/components/patterns/   # fachneutrale Komposita (ResponsiveDialog, ConfirmDialog,
│                              #   PageHeader, EmptyState, DataList, FormField …)
├── lib/components/ui/         # Primitives: shadcn-svelte + eigene Primitives im selben Stil
└── lib/styles/                # Design-Tokens (CSS-Variablen), Theme hell/dunkel
   routes → features → patterns → ui → tokens      (nie umgekehrt)
```

| Ebene | Beispiele | Regeln |
|-------|-----------|--------|
| **Tokens** | Farben, Radius, Abstände, Typografie, Schatten als CSS-Variablen (`@theme`) | einzige Quelle für Gestaltungswerte, keine Hex-Werte oder Magic Numbers in Komponenten |
| **ui (Primitives)** | aus shadcn-svelte: Button, Input, Textarea, Select, Combobox, Checkbox, Switch, Dialog, Drawer, Sheet, Popover, Dropdown Menu, Tabs, Card, Badge, Avatar, Tooltip, Toast (Sonner), Skeleton, Separator, Scroll Area, Table, Form, Breadcrumb, Carousel, Command | fachneutral, keine API-Calls, keine Stores der App, über Props/Snippets/Varianten (`tailwind-variants`) konfigurierbar, barrierefrei |
| **ui (eigene Primitives)**, die voraussichtlich fehlen | `Stack`/`Cluster`/`Grid`/`Container` (Layout), `StarRating`, `QuantityInput` (Menge + Einheit), `ImageDropzone` (Drag & Drop + Paste), `CameraCapture`, `StepperNav` (Kochschritte), `Timer`, `DiffText` (Inline-Diff), `Chip`/`ChipInput` (Zutaten-Eingabe), `BottomNav`, `ProgressStatus` (Job-Status) | gleiche Regeln wie shadcn-Komponenten, gebaut auf Bits UI, wo Interaktion/ARIA nötig ist |
| **patterns** | `ResponsiveDialog` (Desktop: Dialog, Handy: Drawer), `ConfirmDialog`, `PageHeader`, `EmptyState`, `ErrorState`, `FormField` (Label + Control + Hilfe + Fehler), `SettingsSection`, `AppShell` (Sidebar ↔ BottomNav) | nur aus `ui/` gebaut, fachneutral |
| **features** | `RecipeCard`, `IngredientList`, `CookView`, `CookLogForm`, `VersionTimeline`, `VersionDiff`, `ImportReview`, `ShoppingListEditor`, `BringSetup`, `InviteManager` | nur aus `ui/` + `patterns/`, keine nativen interaktiven Elemente, kein freies Styling |
| **routes** | `/recipes/[id]`, `/import`, `/settings/bring` … | laden Daten, setzen Features und Patterns zusammen |

**Feature-Module und Slots (Erweiterbarkeit im Frontend)**
Das Frontend ist genauso geschnitten wie das Backend: ein Ordner pro Modul unter `lib/features/<modul>/`. Jedes Feature-Modul exportiert ein `manifest.ts`:

```ts
export default defineFeature({
  id: 'playground',
  requires: 'playground',                 // Capability aus /api/v1/system/capabilities
  routes: ['/recipes/[id]/playground'],
  nav: [{ label: 'Playground', icon: 'flask', href: '/playground', order: 30 }],
  slots: {
    'recipe.detail.tabs':    [{ label: 'Playground', component: PlaygroundTab }],
    'recipe.detail.actions': [{ label: 'Kochprotokoll', component: LogCookButton }],
  },
});
```

- Die **AppShell** baut Sidebar und Bottom-Navigation aus den registrierten Manifesten, gefiltert nach Capabilities. In 0.1.0 sind das Sammlung, Favoriten, Neues Rezept und Einstellungen
- **Slots** sind benannte Stellen, an denen andere Features Inhalte beitragen: `nav.primary`, `recipe.detail.actions`, `recipe.detail.share` (Einträge im Menü „Teilen“), `recipe.detail.overlays` (Dialoge), `recipe.detail.tabs`, `recipe.detail.aside`, `recipe.create.sources` (weitere Import-Wege), `collection.filters`. Die Rezeptdetailseite rendert nur ihre Slots. Ein neues Feature ändert sie dadurch nicht
- **Einstellungen:** Jedes Feature meldet seine Bereiche im Manifest unter `settings` an (Name, Icon, Gruppe, nötige Capability, nur für Admins). Jeder Bereich hat eine eigene Adresse `/settings/<slug>`. Links steht die Liste, daneben der offene Bereich, auf dem Handy kommt erst die Liste
- Adressen der Oberfläche sind englisch, sichtbare Texte deutsch
- Features importieren einander nie (Lint-Regel, siehe unten). Sie teilen sich Daten nur über die API und Inhalte nur über Slots
- Der API-Client ist aus dem OpenAPI-Schema generiert, pro Modul ein Namensraum (`api.recipes.list()`, später `api.playground.…`)

**Ablauf, wenn eine Komponente fehlt**
1. Prüfen, ob es sie in shadcn-svelte gibt → per CLI hinzufügen
2. Sonst auf Bits-UI-Primitive aufbauen (Interaktion, Fokus, ARIA) → in `ui/` im shadcn-Stil anlegen
3. Story in Storybook + Test schreiben, erst dann in Features verwenden
4. Ist das Muster fachneutral und aus mehreren Primitives zusammengesetzt → `patterns/`, nicht ins Feature

**Durchsetzung (CI + prek)**
- ESLint `svelte/no-restricted-html-elements` außerhalb von `lib/components/**`: verbietet `button`, `input`, `select`, `textarea`, `dialog`, `form`, `a`, `table`, `img` u. a. → stattdessen das passende Primitive
- Freies Styling verboten: in `routes/` und `features/` kein `style=`-Attribut und kein `<style>`-Block, `class` nur über erlaubte Props der Komponenten (Lint-Regel). Layout ausschließlich über `Stack`/`Grid`/`Container`
- Import-Grenzen per `eslint-plugin-boundaries`: `ui` importiert nie `patterns`/`features`/`routes`, `patterns` nie `features`, Features nie untereinander, die Shell nur Manifeste und Slots
- `svelte/no-at-html-tags` (siehe 8.1)

**Katalog & Qualität**
- **Storybook** (Svelte 5) als Komponentenkatalog: jedes Primitive und Pattern mit Stories für alle Varianten, hell/dunkel und Handy/Desktop
- Automatisch: Accessibility-Checks (axe), Interaktionstests (Vitest + Testing Library), optional visuelle Regressionstests
- Icons ausschließlich über `@lucide/svelte` mit einer `Icon`-Primitive-Hülle (einheitliche Größen)
- Dark Mode über `mode-watcher` und Token-Sets, keine komponentenweisen Sonderfälle

### 5.5 ModelRegistry & LLM-Konfiguration (D4) · ab 0.3.0
Die Registry liegt im Modul `ai` (`modules/ai/adapters/outbound/`) und wird im Composition Root gebaut. Der Kern sieht nur den Port `RecipeAssistant`.

**Konfiguration (`.env`)**
```dotenv
# Geordnete Liste: erstes Modell = primär, weitere = Fallback
MODEL_SPECIFICATION=["gemini-3.5-flash-lite", "openai/gpt-5.6"]

# API-Key pro Provider (Provider-Name klein oder groß)
PROVIDER_API_KEY__GOOGLE=...
PROVIDER_API_KEY__OPENAI=...

# Optional: abweichende Base-URL (z. B. Ollama, OpenRouter, Proxy)
PROVIDER_BASE_URL__OLLAMA=http://ollama:11434/v1

# Optional: Logfire
LOGFIRE_TOKEN=...
```

**Auflösung eines Spec-Eintrags**
1. Format `provider/model` (auch `provider:model` im Pydantic-AI-Stil) → Provider explizit
2. Nur Modellname → Provider per Präfix-Regel: `gemini-*` → google, `gpt-*`/`o*` → openai, `claude-*` → anthropic, `deepseek-*` → deepseek. Ist der Name nicht eindeutig, gibt es einen Startfehler mit dem Hinweis auf `provider/model`
3. Provider → Pydantic-AI-Model- und Provider-Klasse, Key aus `PROVIDER_API_KEY__<PROVIDER>`, optional Base-URL
4. Mehrere Einträge → Pydantic AI `FallbackModel` in der angegebenen Reihenfolge

**Validierung beim Start (fail fast)**
- Liste parsebar und nicht leer, jeder Eintrag auflösbar
- Für jeden benötigten Provider ist ein Key gesetzt (Ausnahme: Provider ohne Key wie Ollama, dann ist eine Base-URL Pflicht)
- Die Fehlermeldung nennt Eintrag, erkannten Provider und die fehlende Variable, z. B. `MODEL_SPECIFICATION[1] "openai/gpt-5.6": PROVIDER_API_KEY__OPENAI fehlt`
- Optional `MODEL_VALIDATE_ONLINE=true`: ein günstiger Ping je Modell beim Start
- **Capabilities:** Die Registry kennt pro Modell `vision`, `structured_output` und `pdf`, aus einer gepflegten Tabelle mit der Möglichkeit, Werte zu überschreiben. Ist kein vision-fähiges Modell in der Spec, sind Bild- und PDF-Scan-Import deaktiviert. Das wird beim Start geloggt und in der UI angezeigt. **Etappe 2:** Die Tabelle kennt nur `vision`, Override per `MODEL_CAPABILITIES`; Bilder gehen nur an die vision-fähigen Einträge
- Ist `MODEL_SPECIFICATION` leer oder nicht gesetzt, startet die App **ohne KI**: Sammlung, Suche und Playground funktionieren, KI-Buttons sind ausgeblendet

**Erweiterung (vorgesehen, nicht in 0.3.0):** Rollenspezifische Specs, z. B. `MODEL_SPECIFICATION__VISION` und `MODEL_SPECIFICATION__CHEAP` für Normalisierung. Fehlt eine Rolle, greift die Standard-Spec.

**Etappe 4 (ADR-0025):** `DECISION_MODEL_SPECIFICATION` folgt denselben Regeln mit denselben Keys, für Entscheidungsmodelle von `google`, `openai` und `typesafe`.

**Kostentracking mit Logfire**
- `logfire.instrument_pydantic_ai()` (+ HTTPX/FastAPI) im Composition Root. Jeder Agent-Run erzeugt Spans mit Modell, Tokens und Kosten
- Jeder Span bekommt Attribute `use_case` (z. B. `import.vision`, `generate`, `normalize`), `user_id` und `import_job_id`. So lassen sich Kosten in Logfire nach Feature und Nutzer auswerten
- Ohne `LOGFIRE_TOKEN` bleibt alles lokal (Konsole und structlog), die App funktioniert unverändert
- `AIRun` in der DB speichert nur Ein- und Ausgabe-Referenz und Trace-ID für die Nachvollziehbarkeit in der UI. Kostenauswertungen laufen über Logfire

**KI-Limit je Nutzer (ADR-0030)**
- Gezählt werden KI-Anfragen, die ein Nutzer selbst auslöst: Import mit Modell, Generieren, Verfeinern, Wiederholen, auch per API-Token. Fehlversuche zählen, ein Neustart nach einem Worker-Absturz nicht. Ersatzvorschläge und Zutaten-Zuordnung sind frei
- Der Admin setzt einen Standardwert und je Nutzer eine eigene Zahl, „unbegrenzt“ oder 0 (gesperrt). Ohne Einstellung ist alles unbegrenzt. Das gilt auch für Admins
- Der Monat beginnt am 1. um 00:00 UTC. Die Grenze von 20 Anfragen pro Stunde bleibt zusätzlich
- Jeder sieht den eigenen Stand unter „Einstellungen → KI-Nutzung“. Admins setzen dort auch den Standard und die Limits je Nutzer. Ohne Modell ist der Abschnitt ausgeblendet

### 5.6 Prozessmodell & Health-Service
**0.1.0:** zwei Prozesse, `api` und `health`. Der `worker` kommt mit 0.3.0 (asynchrone Importe und KI-Jobs). Die Health-Komponenten `worker`, `llm` und `bring` werden erst mit ihren Releases geprüft. Bis dahin fehlen sie in der Antwort.

**Etappe 2 der KI (ADR-0023):** Der `worker` läuft und prüft sich über einen Heartbeat. Statt einer allgemeinen `JobQueue` ist die Tabelle `import_job` die Warteschlange, ein Job zur Zeit. Die Komponente `llm` fehlt noch.

Zielbild: Die Anwendung läuft als **drei getrennte Prozesse** aus demselben Image und Code. Jeder hat seinen eigenen Einstiegspunkt im Composition Root:

| Prozess | Einstieg | Port | Aufgabe |
|---------|----------|------|---------|
| `api` | `bootstrap/api_main.py` (uvicorn + FastAPI) | 8000 | REST-API + Auslieferung des SvelteKit-Builds |
| `worker` (ab 0.3.0) | `bootstrap/worker_main.py` | – | Import- und KI-Jobs aus der `JobQueue`, schreibt alle 10 s einen Heartbeat |
| `health` | `bootstrap/health_main.py` (uvicorn, 1 Worker, minimale ASGI-App ohne FastAPI) | 8081 | **nur** Health-Endpunkte |

**Warum ein eigener Prozess:** Health-Abfragen dürfen nie hinter blockierten API-Requests (lange LLM-Calls, große Uploads, ausgeschöpfter Threadpool, gesperrte DB-Transaktion) warten. Der Health-Prozess teilt weder Event-Loop noch Threadpool, Connection-Pool oder Speicher mit der API.

**Funktionsweise**
- Ein Hintergrund-Task im Health-Prozess prüft alle **5 s** die Komponenten und legt das Ergebnis in einem In-Memory-Cache ab
- HTTP-Anfragen werden **nur aus dem Cache** beantwortet: keine I/O im Request-Pfad, Antwortzeit im Millisekundenbereich, auch wenn eine Prüfung gerade hängt
- Jede einzelne Prüfung hat ein hartes Timeout (Default 2 s). Ein hängender Check markiert nur seine Komponente, nie den Health-Prozess selbst
- Status einer Komponente wechselt erst nach **3 aufeinanderfolgenden** Fehlschlägen auf `down` (gegen Flattern)

**Geprüfte Komponenten**
| Komponente | Prüfung | Kritisch? |
|------------|---------|-----------|
| `api` | `GET http://127.0.0.1:8000/internal/ping` (keine DB, kein Auth, nur von localhost erreichbar), Latenz wird mitgemessen | ja |
| `database` | eigene, read-only SQLite-Verbindung: `SELECT 1` + Migrationsstand = erwartete Alembic-Revision | ja |
| `storage` | `/data` beschreibbar (Temp-Datei), freier Speicher > Schwelle (Default 1 GB) | ja |
| `worker` | Heartbeat in der DB nicht älter als 60 s, Anzahl wartender Jobs, ältester Job | nein (→ `degraded`) |
| `llm` | nur Konfiguration (Registry valide). **Kein** Live-Call, das würde Kosten verursachen und externe Ausfälle durchreichen | nein |
| `bring` | letzter Sync-Status aus `IntegrationConfig` (kein Live-Call) | nein |

**Endpunkte (Port 8081, ohne Auth, ohne sensible Daten)**
| Endpunkt | Bedeutung | Antwort |
|----------|-----------|---------|
| `GET /health/live` | Health-Prozess selbst läuft | immer `200 {"status":"ok"}` |
| `GET /health/ready` | App kann Requests bedienen (alle kritischen Komponenten ok) | `200` bei `ok`/`degraded`, `503` bei `down` |
| `GET /health` | Detailansicht für Monitoring (Uptime Kuma, Gatus, Homepage) | JSON mit Gesamtstatus, Komponenten, Latenzen, Zeitpunkt des letzten Checks, App-Version, Uptime |

```json
{"status":"degraded","version":"0.1.0","checked_at":"2026-11-30T10:31:05Z",
 "components":{"api":{"status":"ok","latency_ms":4},
               "database":{"status":"ok","migration":"head"},
               "storage":{"status":"ok","free_gb":112.4},
               "worker":{"status":"degraded","heartbeat_age_s":95,"queued_jobs":3},
               "llm":{"status":"ok","configured":true,"vision":true},
               "bring":{"status":"ok","last_sync":"2026-11-30T09:12:44Z"}}}
```
- Keine Fehlermeldungen mit Pfaden, Hostnamen oder Stacktraces, nur Statuscodes wie `timeout` oder `unreachable`. Port 8081 wird per Default nur im internen Docker-Netz bzw. auf `127.0.0.1` veröffentlicht

**Prozess-Supervision & Docker**
- Im Container startet ein schlanker Supervisor (z. B. **s6-overlay** oder supervisord) die drei Prozesse und startet abgestürzte Prozesse automatisch neu. Signale (SIGTERM) werden für ein Graceful Shutdown durchgereicht
- `HEALTHCHECK` im Dockerfile: `curl -fsS http://127.0.0.1:8081/health/ready` (Intervall 30 s, Timeout 3 s, Retries 3)
- Alternative für Fortgeschrittene: dasselbe Image als drei Compose-Services (`command: api|worker|health`) mit geteiltem `/data`-Volume. SQLite im WAL-Modus erlaubt das auf demselben Host
- Startreihenfolge: `health` startet zuerst und meldet `ready=503`, bis API, DB und Migration bereit sind. Das ergibt korrekte Readiness auch während Migrationen

## 6. Datenmodell (Kern)

**0.1.0:** `User`, `Session`, `RefreshToken`, `Invite`, `AppSetting`, `AuditEvent`, `LoginAttempt`, `Recipe`, `RecipeVersion`, `RecipeIngredient`, `RecipeImage`, `RecipeShare`. Alle anderen Tabellen kommen mit ihren Releases über Alembic-Migrationen dazu.

```
User(id, email UNIQUE COLLATE NOCASE, display_name, password_hash, role, is_active,
     created_at, last_login_at, password_changed_at)
Session(id, user_id, token_hash UNIQUE, family_id, expires_at, revoked_at,
        user_agent, ip, created_at, last_used_at)                       # Access-Session
RefreshToken(id, family_id, user_id, token_hash UNIQUE, expires_at, used_at,
             revoked_at, persistent, created_at)
Invite(id, token_hash UNIQUE, role, email?, purpose[invite|reset], user_id?,
       expires_at, used_at, revoked_at, created_by, created_at)
ApiToken(id, user_id, name, token_hash UNIQUE, scopes[], expires_at, last_used_at, revoked_at)   # 0.2.0
McpLimit(user_id, scopes[])                                             # 0.2.0 · Obergrenze durch den Admin
AiLimit(user_id, monthly_limit?)                                        # NULL: unbegrenzt; Null-UUID: Standard
Passkey(id, user_id, name, credential_id UNIQUE, public_key, sign_count, created_at, last_used_at)   # 0.5.0
PasskeyChallenge(challenge_hash, user_id?, expires_at)                  # 0.5.0 · offene Anfragen, 5 min
AppSetting(key, value)                                                  # u. a. registration_mode
AuditEvent(id, user_id?, type, ip, user_agent, details_json, created_at)
LoginAttempt(id, key[account|ip], value_hash, attempted_at)             # Rate-Limiting
Ingredient(id, canonical_name, en_key, aliases[], is_staple)  # Datei im Repo statt Tabelle (ADR-0025), id = uuid5(en_key); Tabelle nur: ingredient_alias(user_id, name, ingredient_id, source)
Recipe(id, title, tags[], source_url, source_text, origin, current_version_id, created_by (Besitzer), visibility[private|public], created_at, deleted_at)
RecipeUserState(recipe_id, user_id, is_favorite, last_viewed_at)         # pro Nutzer: Favorit, zuletzt angesehen (ADR-0017)
RecipeVersion(id, recipe_id, version_no, parent_version_id,
              description, servings, prep_min, cook_min,
              steps[], change_summary, created_by, created_at)
RecipeIngredient(id, version_id, raw_text, quantity, unit, name, note, group, position,
                 ingredient_id?)                                        # ingredient_id ab 0.3.0
RecipeImage(id, recipe_id, blob_path, mime, width, height, position)
RecipeShare(id, recipe_id, slug UNIQUE, kind[internal|public], label?,
            created_by, created_at, expires_at?, revoked_at?)           # Teilen per Link (ADR-0016)
CookLog(id, version_id, cooked_at, cooked_by, rating, ratings_detail{},   # 0.4.0
        notes, verdict, photos[])
CookLogDeviation(id, cook_log_id, type, target, before, after, note)   # 0.4.0
AIRun(id, use_case, model, input_ref, output_json, trace_id, created_at)  # 0.3.0 · Nachvollziehbarkeit; Kosten in Logfire
ShoppingConnection(user_id, provider, email, secret_encrypted, list_id, list_name)   # Bring!-Konto je Nutzer (ADR-0028)
ImportJob(id, source_type, status, error, draft_json, recipe_id, created_by, created_at)   # 0.3.0
SourceAsset(id, import_job_id, recipe_id, kind, url | blob_path, mime, page_no)  # 0.3.0 · Original bleibt erhalten
```

(Das sind die Persistenz-Tabellen. Die Domain-Objekte sind davon getrennt, siehe 5.1.)

Versionen sind unveränderlich. „Rezept bearbeiten“ heißt immer, eine neue Version anzulegen.

## 7. API-Skizze (REST)

Alle Pfade liegen tatsächlich unter `/api/v1/` und sind nach Modul gruppiert (5.2). Hier sind sie zur Lesbarkeit ohne `/v1` notiert.

```
# ── 0.1.0 ───────────────────────────────────────────────
GET/POST        /api/recipes                      # Liste mit ?q= (FTS), tags, max_time, favorite, sort (created_desc|created_asc|title_asc|title_desc|viewed_desc|viewed_asc), scope=all|mine, Paging; nur Lesbares. POST nimmt optional visibility (Standard private)
GET/PATCH/DELETE /api/recipes/{id}                # PATCH = neue Version
POST            /api/recipes/{id}/duplicate
PUT             /api/recipes/{id}/favorite        # pro Nutzer
PUT             /api/recipes/{id}/visibility      # {visibility: private|public}, nur Ersteller, erzeugt keine Fassung, liefert das Rezept
GET             /api/recipes/{id}/versions        # Verlauf (Liste)
GET             /api/recipes/{id}/versions/{v}    # eine Fassung mit Inhalt, nur Ersteller (Diff in der UI)
POST            /api/recipes/{id}/versions/{v}/restore
POST/DELETE     /api/recipes/{id}/images[/{img}]  # Upload (multipart), Reihenfolge per PATCH
GET             /api/media/{id}                   # authentifizierte Bildauslieferung
GET/POST        /api/recipes/{id}/shares          # Links verwalten (nur Ersteller; sonst 403 not_owner bzw. 404); Fehler: slug_taken, slug_invalid, slug_reserved, expires_in_past
PATCH/DELETE    /api/recipes/{id}/shares/{share}  # Bezeichnung, Ablauf ändern / widerrufen (kind und slug unveränderlich)
GET             /api/shares/{slug}[?servings=N]   # öffentlich, Login optional; intern ohne Login → 401 login_required, sonst gleiche 404
GET             /api/shares/{slug}/media/{img}    # Bild nur, wenn es zum geteilten Rezept gehört
POST            /api/ingredients/parse            # Zeilen → Menge/Einheit/Name/Notiz (Formular-Vorschau)
POST            /api/import/url                   # {url} → RecipeDraft (nur schema.org, synchron)
GET             /api/tags                         # nur Tags lesbarer Rezepte
GET             /api/export/{id}?format=jsonld|md
GET             /api/export/all                   # ZIP der eigenen Rezepte (mit stovie_export_version)
GET             /api/system/capabilities          # aktive Module und Funktionen; ab 0.3.0 auch KI an/aus, Vision, Modelle (ohne Keys)

# Auth
GET             /api/auth/status                  # setup_required, registration_mode, eingeloggt?
POST            /api/auth/setup                   # erster Nutzer → admin (nur wenn 0 Nutzer)
POST            /api/auth/register                # {email, password, display_name, invite_token?}
POST            /api/auth/login                   # {email, password, remember_me}
POST            /api/auth/refresh                 # rotiert Access + Refresh
POST            /api/auth/logout | /api/auth/logout-all
POST            /api/auth/reset                   # {reset_token, new_password}
GET/PATCH       /api/me                           # Profil
POST            /api/me/password
GET/DELETE      /api/me/sessions[/{id}]

# Admin (Rolle admin)
GET/PATCH       /api/admin/users[/{id}]           # Rolle, aktiv/deaktiviert
POST            /api/admin/users/{id}/reset-link
GET/POST/DELETE /api/admin/invites[/{id}]
GET/PATCH       /api/admin/settings               # registration_mode
GET             /api/admin/audit
PUT/DELETE      /api/me/avatar                    # eigenes Profilbild
GET             /api/users/{id}/avatar            # nur angemeldet
GET/PUT         /api/admin/ai-limits              # Standardlimit und Verbrauch (Rolle admin)
PUT/DELETE      /api/admin/ai-limits/users/{id}   # eigenes Limit setzen / zurück zum Standard

# ── 0.2.0 ───────────────────────────────────────────────
GET/POST        /api/me/tokens                    # persönliche API-Tokens (3.8)
PATCH/DELETE    /api/me/tokens/{id}               # Rechte ändern / widerrufen
GET/PUT         /api/admin/users/{id}/mcp         # Obergrenze (Rolle admin)
POST            /mcp                              # MCP, Streamable HTTP (ohne /api/v1)

# ── 0.3.0 ───────────────────────────────────────────────
POST            /api/imports                      # multipart: url | text | files[] (Bilder/PDF) → ImportJob
GET             /api/imports/{id}                 # Status + Draft + Unsicherheiten
POST            /api/imports/{id}/confirm         # Review abschließen → Rezept v1
POST            /share-target                     # PWA Web Share Target (Android)
GET             /api/ingredients/suggest          # Namen aus dem Katalog beim Tippen
GET/PUT         /api/ingredients/mappings         # eigene Zuordnungen ansehen / korrigieren
POST            /api/search/by-ingredients        # Treffer nach Abdeckung, ggf. substitutes_id
GET             /api/search/substitutes/{id}      # Ersatz, sobald der Worker fertig ist
GET             /api/ai/usage                     # eigener Stand im Monat
POST            /api/ai/generate                  # neues Rezept aus Zutaten → ImportJob
POST            /api/ai/refine                    # Entwurf verfeinern → neuer ImportJob

# ── 0.4.0 ───────────────────────────────────────────────
GET             /api/recipes/{id}/versions/{a}/diff/{b}
GET/POST        /api/versions/{id}/cooklogs
POST            /api/cooklogs/{id}/to-version
POST            /api/recipes/{id}/ai/review   # Iterationsvorschlag

# ── 0.5.0 (ADR-0029) ────────────────────────────────────
POST            /api/auth/passkey/options         # Anfrage für den Browser, ohne Kontobezug
POST            /api/auth/passkey/login           # {credential, remember_me}
GET/POST        /api/me/passkeys                  # Liste / hinzufügen {name, credential}
POST            /api/me/passkeys/options          # {current_password}
DELETE          /api/me/passkeys/{id}

# ── Bring! (ADR-0028) ───────────────────────────────────
GET/PUT/DELETE  /api/integrations/bring           # Konto und Zielliste des Nutzers
POST            /api/integrations/bring/test      # Login testen, gibt Listen zurück
GET             /api/integrations/bring/lists     # verfügbare Bring!-Listen
POST            /api/shopping/preview             # Zutaten → Artikel, Angabe, Basiszutat
POST            /api/shopping/send                # Artikel an die Liste senden
```

## 8. Nicht-funktionale Anforderungen
- Läuft auf schwacher Hardware: 0.1.0 < 200 MB RAM für API + Health zusammen (ab 0.3.0 < 450 MB inkl. Worker, ADR-0023), Health-Prozess < 40 MB
- Seiten laden flüssig: Sammlung mit 500 Rezepten und Suche antworten in < 200 ms (p95) auf einem Homelab-Server
- Health: `/health/*` antwortet in < 50 ms (p99), auch wenn die API unter Last steht oder hängt. Wird mit einem Lasttest geprüft (API künstlich blockiert → Health antwortet weiter und meldet `api: down`)
- (0.3.0) Alle KI-Ausgaben werden gegen Pydantic-Schemas validiert (Retry bei ungültigem Output)
- (0.3.0) Kostentransparenz über Logfire (Tokens und Kosten je Use Case/Nutzer). Begrenzt wird die Zahl der Anfragen (ADR-0030), nicht das Geld
- Secrets: nur aus `.env` (später auch API-Keys), Bring!-Zugangsdaten (0.5.0) verschlüsselt in der DB, nichts davon in Logs oder API-Antworten

### 8.1 Security-Anforderungen
**SQL-Injection**
- Datenbankzugriff **ausschließlich** über SQLAlchemy Core/ORM mit gebundenen Parametern. Keine String-Konkatenation, keine f-Strings in SQL
- `text()` nur mit `:param`-Platzhaltern und nur im Persistenz-Adapter. Durchgesetzt per ruff/bandit (`S608`) und einem eigenen Lint-Check, der `text(f"…")` und `.format()` in SQL verbietet
- Dynamische Sortierung und Filter nur über **Whitelists** (Enum → Spalte), nie Spaltennamen aus dem Request
- **FTS5:** Suchbegriffe werden vor `MATCH` tokenisiert und jedes Token als Phrase gequotet (`"…"`, innere Anführungszeichen verdoppelt). Nutzer können keine FTS-Operatoren einschleusen. Der MATCH-Ausdruck selbst ist ebenfalls ein gebundener Parameter
- Tests: Fuzz- und Negativtests mit typischen Payloads (`' OR 1=1--`, `"; DROP`, FTS-Syntax wie `NEAR(`, `*`, `^`) für Suche, Login und alle Filter

**Eingaben & Ausgaben**
- Jeder Request wird über Pydantic-Schemas validiert, mit Längenlimits für alle Strings und Listen. Unbekannte Felder werden abgelehnt (`extra="forbid"`)
- **XSS:** Svelte escaped standardmäßig. `{@html}` ist für Nutzer- und Importinhalte verboten (ESLint-Regel `svelte/no-at-html-tags`). Rezepttexte werden als Plaintext gespeichert und angezeigt
- Security-Header: strikte **CSP** (`default-src 'self'`, keine Inline-Skripte; nur `img-src` erlaubt zusätzlich `blob:` für die Bildvorschau), `X-Content-Type-Options: nosniff`, `Referrer-Policy: same-origin`, `Permissions-Policy` (Kamera nur `self`), `frame-ancestors 'none'`. HSTS kommt vom Reverse Proxy
- Fehlerantworten ohne Stacktraces oder SQL. Interne Details landen nur im Log

**Zugriffskontrolle**
- Autorisierung im **Application-Layer** (Use Case bekommt den `Actor` und prüft Rolle bzw. Besitz), nicht nur im Router
- Jeder Endpunkt ist standardmäßig authentifiziert (Deny by default). Öffentliche Endpunkte (`/api/auth/*`) sind explizit markiert. `/internal/ping` akzeptiert nur Requests von `127.0.0.1`/`::1`. Health-Endpunkte laufen getrennt auf Port 8081 (5.6)
- IDs sind UUIDv7. Nicht vorhandene und nicht erlaubte Ressourcen liefern beide `404`

**URL-Import (SSRF)** · ab 0.1.0, weil der Link-Import schon im MVP ist
- Nur `http`/`https`. Hostname wird aufgelöst und **private, Loopback-, Link-Local- und Metadaten-Adressen werden blockiert** (inklusive IPv6 und DNS-Rebinding: die aufgelöste IP wird gepinnt)
- Redirects werden einzeln erneut geprüft (max. 5). Timeout 10 s, Antwort max. 5 MB, nur `text/html`/JSON
- Opt-in-Allowlist für interne Hosts per `.env`

**Datei-Uploads** · ab 0.1.0 (Rezeptbilder)
- Limits: 15 MB pro Datei, 10 Dateien pro Rezept bzw. Import. Typ wird per Magic Bytes geprüft (nicht per Dateiendung). Erlaubt sind JPEG, PNG, WebP, HEIC und ab 0.3.0 PDF
- Bilder werden mit Pillow **neu kodiert** (entfernt EXIF/GPS und eingebetteten Schadcode), Schutz vor Decompression Bombs über `MAX_IMAGE_PIXELS`
- Speicherung unter zufälligen Namen außerhalb des Web-Roots. Auslieferung nur über einen authentifizierten Endpunkt mit korrektem `Content-Type` und `Content-Disposition`

**LLM-spezifisch** · ab 0.3.0
- Importierte Inhalte (Webseiten, Bilder) gelten als **nicht vertrauenswürdig** (Prompt Injection). Import-Agents haben **keine Tools mit Seiteneffekten**, Ausgaben sind strikt schema-validiert und landen immer im Review
- Keine Secrets oder Nutzerdaten anderer Nutzer im Prompt-Kontext

**Betrieb**
- `APP_SECRET_KEY` Pflicht (Start schlägt fehl, wenn er fehlt oder zu kurz ist), Cookies nur mit `Secure` (für lokale Entwicklung abschaltbar per `APP_ENV=dev`)
- Dependency-Scans in CI (`pip-audit`, `npm audit`), Renovate/Dependabot, Container läuft als Non-Root mit Read-only-Root-FS
- Sicherheitsrelevante Ereignisse im Audit-Log, dazu strukturierte Logs ohne Passwörter oder Tokens (structlog-Processor maskiert bekannte Felder)
- Security-Checkliste orientiert an **OWASP ASVS Level 1** als Abnahmekriterium für 0.1.0
- Backup: SQLite-Datei + Media-Ordner; Export aller Rezepte als JSON-LD-ZIP
- i18n-fähig, MVP auf Deutsch
- Tests: siehe 5.2. Für 0.1.0 ein Test-Set mit mindestens 20 echten Rezept-URLs (deutsche und englische Seiten) für den JSON-LD-Import. Ab 0.3.0 ein Golden-Set für den KI-Import mit mindestens 20 Quellen (Webseiten, Screenshots, Kochbuchfotos, 5 handschriftliche Karten)
- Architektur: ein Verstoß gegen die Abhängigkeitsregel lässt den CI-Build scheitern

## 9. Meilensteine bis 0.1.0 (MVP)

| # | Meilenstein | Ergebnis |
|---|-------------|----------|
| M0 | Projekt-Setup & Architektur-Skelett | Repo (MIT), uv, **Modul-Gerüst gemäß 5.2** (`platform`-Kernel mit Module-Protocol, ModuleRegistry, EventBus nach Commit, Capability- und HealthCheck-Registry, UUIDv7, Problem Details, `/api/v1`), import-linter-Contracts pro Modul und für Modulgrenzen in CI und prek, `oasdiff`-Check, ADR-Ordner, Composition Root, structlog, ein Durchstich-Use-Case von HTTP bis SQLite, SvelteKit-Skeleton mit shadcn-svelte, **Küchentisch-Tokens**, Storybook, ESLint-Regeln für Komponenten und Grenzen, AppShell (Sidebar ↔ BottomNav) mit Feature-Manifesten und Slots, **Zwei-Prozess-Setup (API + Health) mit Supervisor und Docker-HEALTHCHECK**, Docker-Image |
| M1 | Auth & Nutzerverwaltung | Setup (erster Nutzer = Admin), Login/Logout, Access+Refresh mit Rotation und Reuse-Erkennung, CSRF, Rate-Limits, Registrierungsmodi, Einladungen, Reset-Links, Admin-Nutzerverwaltung, aktive Sitzungen, Audit-Log, Security-Header, Auth-Tests |
| M2 | Rezepte anlegen & verwalten | Datenmodell mit Versionen, Formular (Zutaten-Parser, Gruppen, Sortieren per Drag & Drop, Mehrzeilen-Einfügen), Bilder hochladen, Tags, Favoriten, Duplizieren, Löschen, Detailansicht, Verlauf mit einfachem Diff + Wiederherstellen |
| M3 | Finden & Kochen | Sammlung (Raster/Liste, Sortierung), FTS-Suche mit Query-Escaping, Filter, Portionen skalieren, Kochansicht (Wake Lock, Abhaken, Timer) |
| M4 | Link-Import (ohne KI) | `SchemaOrgExtractor` mit SSRF-Schutz, vorausgefülltes Formular, Bildübernahme, Duplikathinweis per URL, Test-Set mit 20 URLs |
| M5 | Polish & Release 0.1.0 | Export (JSON-LD, Markdown, ZIP), PWA-Manifest, Responsive-Feinschliff und Test auf echten Geräten, Security-Review gegen ASVS L1, Doku (Installation, Backup), Docker-Image `0.1.0` |

**Definition of Done 0.1.0:** Alle folgenden Abläufe funktionieren am Desktop und auf dem Handy im Browser. Der erste Nutzer richtet die Instanz ein und lädt ein Haushaltsmitglied per Link ein. Der Haushalt legt 50+ Rezepte an, manuell und per Link von gängigen Rezeptseiten (Chefkoch, Kitchen Stories, NYT Cooking …), jeweils mit Bild. Er findet jedes Rezept über Suche oder Filter in wenigen Sekunden wieder, kocht es in der Kochansicht für eine andere Portionszahl und kann eine versehentliche Änderung über den „Verlauf“ rückgängig machen. Alle Rezepte lassen sich als ZIP exportieren. Es gibt keinen einzigen LLM-Aufruf, und `.env` braucht keine Provider-Keys.

### Ausblick: Meilensteine nach 0.1.0

| Release | Meilensteine |
|---------|--------------|
| **0.3.0 KI** | ModelRegistry inklusive Startvalidierung und Logfire · Worker + ImportJob-Pipeline · KI-Import (Link-Fallback, Screenshot, Foto/Handschrift, Text, PDF) mit Review-Screen und Original-Ansicht · Share Target, API-Tokens, iOS-Kurzbefehl, Bookmarklet · Zutatenkatalog (Seed, Regel-Lookup, LLM-Mapping, Alias-Lernen, Migration bestehender Zutaten) · „Was kann ich kochen?“ · KI-Generierung · PWA-Offline-Lesen |
| **0.4.0 Playground** | Kochprotokolle · Abweichungen → neue Version · Diff · Timeline mit Bewertungstrend · KI-Review |
| **0.5.0 Einkaufen** | Einkaufsliste aus Rezepten/fehlenden Zutaten · Zusammenführung · Review · `bring_api`-Adapter · Bring!-Einrichtung in den Einstellungen |

## 10. Entscheidungen (getroffen am 30.11.2026)

| # | Thema | Entscheidung | Details |
|---|-------|--------------|---------|
| D1 | Eigenständig vs. Aufsatz | **Eigenständiges Projekt**, keine Abhängigkeit von Mealie o. Ä. | – |
| D2 | Frontend | **SvelteKit** (SPA, `adapter-static`, vom Backend ausgeliefert) | 5.4 |
| D3 | Zutatennormalisierung | **Regelbasiert + LLM-Mapping**, Embeddings erst später | 3.1a |
| D4 | LLM-Provider (ab 0.3.0) | **ModelRegistry auf Basis von Pydantic AI**, Auswahl über `MODEL_SPECIFICATION` in `.env`, Keys über `PROVIDER_API_KEY__<provider>`, Validierung beim Start, Kostentracking mit Logfire | 5.5 |
| D5 | Lizenz | **MIT** | – |
| D6 | Bring! (ab 0.5.0) | **Direkt über `bring-api`**, Einrichtung bequem im Frontend. Home Assistant nur als spätere Option | 3.6 |
| D7 | Auth | **bcrypt + opake Access-Session (15 min) + Refresh-Token (30 Tage, Rotation)** in HttpOnly-Cookies. Erster Nutzer wird Admin, Registrierung `open`/`invite`/`closed` | 3.7, 8.1 |
| D8 | Health | **Eigener Health-Prozess** (Port 8081, nur Health-Endpunkte, antwortet aus Cache), getrennt von API und Worker | 5.6 |
| D9 | UI-Komponenten | **shadcn-svelte** (Bits UI, Tailwind v4). UI nur aus wiederverwendbaren Komponenten, fehlende Primitives werden zuerst gebaut. Durchsetzung per ESLint | 5.4a |
| D10 | Design | Design System **„Küchentisch“**: warmes Papier statt Weiß, Fraunces für Titel, Nunito Sans für UI, Akzente Tomate/Kräuter/Butter/Pflaume, große Radien. Schriften werden self-hosted (Fontsource) | 5.4 |
| D11 | Release-Schnitt | **0.1.0 = reine Rezept-App ohne KI.** KI in 0.3.0, Playground in 0.4.0, Einkaufsliste/Bring! in 0.5.0. Versionen und strukturierte Zutaten sind trotzdem ab 0.1.0 im Datenmodell | 0 |
| D12 | Projektname | **Stovie** (von „Stove“, angelehnt an Mealie). Geprüft: keine Rezept-App gleichen Namens gefunden | – |
| D13 | Architektur für Erweiterbarkeit | **Modularer Monolith:** ein Hexagon pro fachlichem Modul, Kontakt nur über `api.py`, Events und Erweiterungspunkte. Abhängigkeiten nur vom neueren zum älteren Modul. Frontend mit Feature-Manifesten und Slots, `/api/v1` mit OpenAPI als Vertrag. Neue Releases kommen als neue Module dazu | 5.2, 5.4a |

**Noch offen**
- Konkrete Default-Modelle in `.env.example` (nach dem Golden-Set-Vergleich in 0.3.0)
- Reihenfolge von 0.4.0 (Playground) und 0.5.0 (Einkaufen)

## 10a. Ideen für später
- **TODO: Dauerhafte Timer-Benachrichtigung auf Android:** laufende Koch-Timer wie beim System-Timer als dauerhafte Benachrichtigung anzeigen. Offen: Eine Web-App kann vermutlich weder eine nicht wegwischbare Benachrichtigung noch einen live herunterzählenden Wert garantieren; zuerst prüfen, was die PWA kann und ob es eine native Hülle braucht.
- **Pairing-/Ersatz-Engine mit FlavorGraph-Embeddings** (Apache-2.0, 300-dimensionale Vektoren pro Zutat, ca. 10 MB): Zutaten, die gut zusammenpassen, und Ersatzkandidaten werden lokal per Kosinus-Ähnlichkeit berechnet, ohne LLM-Kosten. Einsatz als Experiment: (a) Ersatzzutaten in „Was kann ich kochen?“, (b) „Passt auch dazu“-Vorschläge im Playground, (c) zusätzliches Signal für das Ranking von KI-Vorschlägen. Voraussetzung: der Zutatenkatalog führt einen englischen Schlüssel, der auf das Vokabular von Recipe1M gemappt ist. Erst nach einem eigenen Vergleichstest gegen reine LLM-Vorschläge produktiv nehmen.

## 11. Marktüberblick (Kurzfassung der Recherche)
- **Mealie** (AGPL, FastAPI/Vue): Marktführer. KI für Import (URL, Bild, Video), Zutaten-Parsing, eigene Prompts. Keine Versionierung, keine Kochprotokolle
- **Tandoor** (source-available, Django/Vue): KI-Import aus Bild/PDF/Text, Kostenlimits. Fokus auf Power-User und Meal-Planning
- **KitchenOwl, RecipeSage, Norish, Receptory, CookTrace:** Sammlung, Einkauf, KI-Import; CookTrace hat ein Kochtagebuch
- **Cegin** (GPL-3.0): kommt der Idee am nächsten. KI-Assistent, Kühlschrank-Scan → Vorschläge, Kitchen Log. Keine echte Versionierung
- **my-kitchen.io, What to cook?, Pantry Host:** Zutaten/Vorrat → Vorschlag, teils LLM-Generierung
- **Iterecipe, Loz, Reciine:** Iterieren/Versionieren von Rezepten, aber proprietär bzw. nicht self-hosted

**Lücke / USP:** Es gibt keine self-hosted Open-Source-App, die Versionierung, Kochprotokolle mit Bewertung und KI-gestützte Iteration verbindet. Sammeln, KI-Import und Zutatensuche sind dagegen bereits gut abgedeckt. Der Playground sollte deshalb im Zentrum stehen, nicht nur ein Feature unter vielen sein.
