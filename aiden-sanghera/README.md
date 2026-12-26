# aidensanghera.com

Die Seite von Aiden Sanghera: Musik, Fotos, Blog, Top 8, Newsletter. Reines HTML, CSS und JavaScript, ohne Build und ohne Abhängigkeiten.

**Idee:** Der erste Song heißt „colder“. Die Seite ist kalt, und der Mauszeiger ist das einzig Warme darauf. Sie startet bei der echten Temperatur in Karlsruhe. Mit dem Song fällt sie sofort unter null: Eiskristalle schlagen im Takt vom Rand herein, beim Drop bricht alles auf einmal aus, die Schrift gefriert, und der Tiger vom Cover brüllt und nickt mit glühenden Augen. Was man berührt, zersplittert. Bei Pause kommt alles herunter.

## Ansehen

```
npx serve aiden-sanghera
```

Oder alles in eine einzige Datei packen, die sich per Doppelklick öffnen lässt:

```
node tools/single.mjs
```

## Inhalte ändern

1. Seite öffnen und irgendwo `edit` tippen (auf dem Handy `#edit` an die Adresse hängen).
2. Ändern: Songs, Fotos, Blog, Top 8, Texte, Links, Impressum. Man sieht es sofort, und es bleibt im eigenen Browser gespeichert.
3. **Download changes** drücken. In der ZIP liegen eine neue `content.js` und die neuen Dateien aus `media/`. Beides in den Ordner der Seite kopieren und hochladen. Erst dann sehen es alle.

Bilder werden dabei verkleinert. Neue Songs werden analysiert: Eis und Tiger folgen den Kicks, und der erste Kick nach einer langen Pause gilt als Drop. Genauer geht es von Hand in `content.js`, so wie bei „colder“: `bpm`, `beat0` (Sekunde des ersten Schlags) und `drops` (Sekunden).

Unter „Password“ lässt sich ein Passwort setzen. Es hält Besucher vom Editor fern, schützt aber nichts auf dem Server.

## Veröffentlichen

Den Inhalt dieses Ordners auf einen beliebigen Webspace legen. `tools/` und `README.md` werden dort nicht gebraucht. Der Server muss Range-Anfragen beantworten, sonst lässt sich im Song nicht springen; alle üblichen Anbieter können das.

## Aufbau

| Datei | Aufgabe |
| --- | --- |
| `content.js` | alle Inhalte |
| `js/core.js` | Temperatur, Zeiger, Taktgeber, senkt die Auflösung auf langsamen Geräten |
| `js/melt.js` | Schrift, die schmilzt und gefriert |
| `js/player.js` | Song, Eiszapfen als Zeitleiste, kleine Klänge |
| `js/tiger.js` | der Tiger: Brüllen, Nicken, Augen, Atem |
| `js/shards.js` | das Eis: Kristalle, Splitter, Risse |
| `js/flash.js` | Fotos mit Blitz |
| `js/crowd.js` | ein Licht pro Abonnent, Anmeldung |
| `js/page.js` | setzt Inhalte ein, Klicks, Menü |
| `js/editor.js` | der Editor |

## Fremde Dienste

- Anmeldungen und Abonnentenzahl: dasselbe Google-Apps-Script wie auf der bisherigen Seite
- Außentemperatur: [Open-Meteo](https://open-meteo.com), kostenlos für nicht kommerzielle Nutzung
- Bilder der Top 8: Spotify

Schriften: Climate Crisis und Familjen Grotesk, beide unter der SIL Open Font License (Texte in `fonts/`), selbst gehostet. Die Affen-Symbole stammen aus Noto Emoji (ebenfalls OFL).
