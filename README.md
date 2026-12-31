# Update 1.2.2 – Origin 1.2.1 + DTS-Fix

Unabhängiger, inoffizieller Fork von [Stremio Origin](https://github.com/stremio-origin/webos), kein offizielles Release.

Homebrew-Adresse unverändert:
https://raw.githubusercontent.com/pacev93/stremio/homebrew/apps.json

Basis ist die offizielle Version 1.2.1; die bisherigen Fork-spezifischen Änderungen wurden nicht übernommen. Einzige Player-Änderung: Bei DTS sound = Convert wird die gewählte DTS-Spur zuerst zur vorhandenen AC3-Konvertierung angeboten. Auto und Off bleiben unverändert. Kann der Konverter nicht gestartet werden, greift der bisherige Fallback.

Das offizielle, durch SHA-256 verifizierte IPK wurde minimal gepatcht. Alle originalen Bibliotheken, Ressourcen und eingebetteten Konfigurationsdaten bleiben unverändert; keine Schlüssel wurden extrahiert. 8 C-Policy- und 108 ARM-Kontrollfluss-Szenarien bestanden. 2357 Data-Archiv-Einträge samt Dateirechten und Metadaten verifiziert. Keine Wiedergabeprüfung am tatsächlichen TV. Die App vollständig schließen und im Homebrew Channel als Update installieren; keine Deinstallation notwendig. Die alte Homebrew-Paketversion bleibt abrufbar.

Quellstand: https://github.com/pacev93/stremio/tree/d6724911166e9d935cbea69f832622d737614963

Reproduzierbarkeit: `python3 patch_release.py <offizielles-1.2.1.ipk> <ausgabe.ipk>` (Python 3 und ar). `source_test.py` testet die originale bzw. gepatchte `src/screens/player.c` mit einem C-Compiler; `test_patch.py` benötigt Unicorn und den unveränderten offiziellen ARM-Executable als Eingabe. Original-Lizenz/Quellen siehe Originalrepository; das Paket enthält die ursprünglichen Lizenzdateien.
