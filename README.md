# Bahnradar

Live-Karte von Bahnen (Zug, S-Bahn, U-Bahn, Straßenbahn) und Bahnhöfen im sichtbaren Kartenausschnitt.
Datenquelle: Transitous / MOTIS (kostenlos, ohne Schlüssel, Deutschland und Europa, mit Echtzeit-Verspätungen).
Haltestellen und Bahnpositionen kommen direkt aus dem Browser; geht das nicht (CORS), leitet `server.py` sie weiter.

## Starten
    python3 server.py       # nur Python 3, nichts installieren
    # dann http://localhost:3000

Bahn oder Bahnhof antippen zeigt, wie viele sie markiert haben. Markieren geht nur im Umkreis von 500 m (10 Minuten gültig, Server prüft es auch).
GPS erlaubt der Browser nur über https oder localhost. Zum Online-Stellen z. B. Render oder Railway (Startbefehl `python3 server.py`).

Quellenhinweis (Pflicht bei Transitous): https://transitous.org/sources/ · Karte © OpenStreetMap-Mitwirkende
