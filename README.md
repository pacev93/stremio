# Update 1.2.3 – Origin 1.2.1 + DTS-Fix

Unabhängiger, inoffizieller Fork von [Stremio Origin](https://github.com/stremio-origin/webos), kein offizielles Release.

Homebrew-Adresse unverändert:
https://raw.githubusercontent.com/pacev93/stremio/homebrew/apps.json

1.2.3 behebt gegenüber 1.2.2 ausschließlich das Paketformat. Der auf dem CX gemeldete Fehler -5 IPK verified failed passt zu den beim Vergleich gefundenen abweichenden GNU-ar-Headern. Das originale AR-Format, die GZIP-Header und TAR-Metadaten werden jetzt übernommen. Der Player ist bytegleich zu 1.2.2.

Basis bleibt die offizielle Version 1.2.1; die bisherigen Fork-spezifischen Änderungen wurden nicht übernommen. Einzige Player-Änderung: Bei DTS sound = Convert wird die gewählte DTS-Spur zuerst zur vorhandenen AC3-Konvertierung angeboten. Auto und Off bleiben unverändert. Kann der Konverter nicht gestartet werden, greift der bisherige Fallback.

Alle originalen Bibliotheken, Ressourcen und eingebetteten Konfigurationsdaten bleiben unverändert; keine Schlüssel wurden extrahiert. 8 C-Policy- und 108 ARM-Kontrollfluss-Szenarien der byteidentischen Player-Version bestanden. 2357 Data-Archiv-Einträge samt Dateirechten und Metadaten verifiziert; Originalarchiv-Header und TAR-Extraktion geprüft. Installation und Wiedergabe auf LG CX noch zu bestätigen. Origin schließen und im Homebrew Channel als Update installieren; keine Deinstallation notwendig.

Quellstand: https://github.com/pacev93/stremio/tree/73f7b9d4bfeb7f12fdb8a966fc8b415be829e2db

Reproduzierbarkeit: `python3 patch_release.py <offizielles-1.2.1.ipk> <ausgabe.ipk>` (Python 3). `source_test.py` testet die originale bzw. gepatchte `src/screens/player.c` mit einem C-Compiler; `test_patch.py` benötigt Unicorn und den unveränderten offiziellen ARM-Executable als Eingabe. Original-Lizenz/Quellen siehe Originalrepository; das Paket enthält die ursprünglichen Lizenzdateien.
