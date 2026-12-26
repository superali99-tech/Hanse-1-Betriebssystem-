# Changelog

## PC 0.1.1.152 (26.12.2026)

* **Updates laden trotz einer kaputten fremden Paketquelle:** War die Quelle eines anderen Programms falsch eingetragen,
  brach „Jetzt laden“ mit englischen Fehlermeldungen ab. Jetzt steht dort nur, welche Quelle nicht erreicht wurde, und alles
  andere wird geladen. Wo das Update-Center deswegen nichts mehr laden kann: „Updates“ → „Apps“ → Nova Browser →
  „Aktualisieren“ bringt die Reparatur mit.

## NovaOS 4 Beta: erste Verbesserungen (PC 0.1.1.151, 26.12.2026)

* **Website im Nova Browser:** Die Startseite zeigt NovaOS 4 Beta mit Bildern und allem, was neu ist. Neue Anleitungen für
  NovaOS 4 Beta, Startmenü und Taskleiste und Neo AI. Auf einem PC mit NovaOS 4 steht dort „Auf diesem PC installiert“
  statt „NovaOS 4 Beta holen“.
* **Windows-Taste + A** öffnet wieder das Kontrollzentrum. Nach dem Umstieg von NovaOS 3 gehörte die Taste noch zum alten
  Kontrollzentrum. Bei schon umgestellten PCs wird sie beim nächsten Anmelden repariert.
* **Kleine Bildschirme:** Einstellungen, Updates, Neo AI und das Willkommens-Fenster werden nicht mehr höher als der Platz
  über der Taskleiste.
* **Startmenü:** Die rechte Spalte ist nicht mehr angeschnitten.

## NovaOS 4 Beta „Quasar“ (25.12.2026)

NovaOS 4 kommt als **freiwillige Beta** über den PC-Update-Kanal (Paket `novaos-4`, „NovaOS 4 Beta holen“). Wer sie nicht
holt, behält sein NovaOS. „NovaOS 4 Beta verlassen“ im Update-Center führt zurück zu NovaOS 3; Dateien und Apps bleiben.

* **Desktop:** Taskleiste unten über die ganze Breite, Startmenü mit Suche (Apps, Dateien, Einstellungen, Rechnen),
  eigene Fensterrahmen, Symbole und Farben, Hintergrundbilder für hell und dunkel.
* **Nova Einstellungen** (`nova-settings`): alle Einstellungen in einem Fenster, mit Suche.
* **Update-Center** (`nova-updates`): Systemupdates laden im Hintergrund und werden beim Neustart installiert, Updates
  ohne Neustart sofort. Apps aktualisieren sich einmal am Tag selbst (nicht über Mobilfunk). Verlauf aller Updates.
* **Neo AI** (`nova-neo`, Paket `novaos-neo` mit llama.cpp): Chat, Texte und Befehle für den PC auf dem eigenen Rechner.
  Fünf offene Modelle stehen zur Wahl; das gewählte wird einmal von huggingface.co geladen, danach geht es ohne Internet.
* **PERSEID: STERNENFALL** (Paket `novaos-perseid`): das Spiel von NovaOS in einem eigenen Fenster, ohne Internet.
* **Startbildschirm, Anmeldung und Begrüßung** im neuen Design, neues Willkommens-Fenster.
* **Nova Store, Notizen, Kalender, Task Manager, Hilfe, Disk:** unter NovaOS 4 flach und in der Akzentfarbe.
* Nicht getestet ist die Beta auf echten PCs mit WLAN, Bluetooth, Akku und Grafikkarte, siehe `docs/TESTBERICHT.md`.

## PC 0.1.1.140 (23.12.2026)

* **„NovaOS 3 holen“ bricht nicht mehr ab** („NovaOS 3 could not be prepared (exit code 1)“): Lief gerade eine andere
  Update-Suche, gab apt sofort auf. Jetzt wird gewartet und danach weitergemacht, auch bei „Nach Updates suchen“ und
  „Alle Updates installieren“. Eine kaputte Paketquelle eines anderen Programms hält NovaOS 3 nicht mehr auf.
* **Fehlermeldungen mit Grund:** keine Verbindung, eine andere Installation läuft noch, kein Platz auf der Festplatte.

## NovaOS 3 „Supernova“ (PC 0.1.1.138, 23.12.2026)

NovaOS 3 kommt wie NovaOS 2 als **freiwilliges Upgrade** über den PC-Update-Kanal. Ein Teil der Neuerungen steckt im
normalen Update und gilt für alle NovaOS-Versionen, der Rest im neuen Paket `novaos-3`.

**Für alle NovaOS-Versionen:**

* **Neuer Startbildschirm** (Plymouth-Theme `novaos`, Bilder aus `artwork/generate_supernova.py`): Sterne fliegen
  zusammen, ein Lichtblitz, und ein Ring aus 48 Lichtern zeigt, wie weit der Start ist. Bei Updates stehen Prozente und
  Text darunter. Verschlüsselte Laufwerke: Passwort-Abfrage mit Eingabefeld und Hinweis auf die Feststelltaste.
  Behoben: Texte (Update-Meldung, Passwort-Frage) waren nie zu sehen, weil ihre Namen nur in einer Funktion galten.
* **Schneller startklar:** Nova Willkommen startet beim Anmelden nur, wenn es etwas zu zeigen hat (kleine Shell-Prüfung
  statt Python: 0,15 s → 0,007 s). Kalender-Erinnerungen laufen ohne Oberfläche (36 → 15 MB) und nur, wenn es einen
  Kalender gibt.
* **Schutz vor dem Einfrieren:** `earlyoom` schließt das größte Programm (Browser-Tabs zuerst), bevor der Speicher
  ausgeht. Desktop, Anmeldung und Ton werden nie geschlossen. Speicher-Einstellungen passend zum komprimierten
  Auslagern im Arbeitsspeicher (zram).
* **„Über NovaOS“** zeigt die Dauer des letzten Starts, den belegten Arbeitsspeicher und „Start-Details“ (welche Dienste
  am längsten gebraucht haben).
* **Anmeldebildschirm:** normale Schriftstärke (die Schrift-Einstellung war im alten Format und machte alles extra fett).
* **Desktop-Widgets** (Kalender, Prozessor, Speicher, Wetter) behalten ihren Platz: Plasma merkt sich die Plätze der
  Grundeinstellung nicht und schiebt die Widgets bei einer anderen Bildschirmgröße übereinander. Die Plätze werden jetzt
  für alle üblichen Bildschirme und Skalierungen gespeichert (neue Benutzer; bei NovaOS 3 auch vorhandene).
* **Hinweise von Nova Updates** („Update verfügbar“, „Updates installiert“, „NovaOS 3 ist da“) warten, bis der Desktop
  bereit ist. Auf langsamen PCs gingen sie verloren oder kamen ohne Knopf.
  Behoben: Die Knöpfe „Ansehen“, „Details“ und „Jetzt neu starten“ in diesen Hinweisen taten nichts. Das Fenster gehörte
  zum Hinweis-Dienst und wurde mit ihm sofort wieder geschlossen; der Neustart-Dialog wurde nicht abgewartet.
* **Nova Updates:** eine Karte für jede neue NovaOS-Generation; Texte und Name kommen aus dem Paket (`Nova-Card`).
  Der Fortschritt ist durchgehend deutsch, und der Knopf ist nach einer abgebrochenen Passwort-Frage wieder frei.
  Die Erinnerung heißt jetzt „NovaOS 3 ist bereit“ statt „1 Updates sind bereit“ und kommt nicht mehr, während das
  Fenster offen ist; „Neu starten und installieren“ ist der farbige Knopf. Nach dem Umstieg steht da „NovaOS 3 ist
  installiert“. „1 Update“ statt „1 Updates“ (auch in Nova Store, Notizen, Kalender, Task Manager und Nova Disk).
  Behoben: „zuletzt gesucht“ zeigte das Datum der Liste auf dem Server statt der Zeit der Suche; die Fortschrittsanzeige
  hinkte hinterher (jetzt kommt jede Meldung sofort, auch „Startdateien werden erstellt …“ am Ende).
* **Systemeinstellungen:** Die erste Seite („Schnelleinstellungen“) bietet jetzt „NovaOS“ und „NovaOS Dunkel“ an statt
  „Breeze“ und „Breeze Dunkel“ – ein Klick darauf hätte das NovaOS-Design ersetzt. Mit NovaOS 3 mit echten Vorschaubildern.
* **Nova Task Manager:** Status auf Deutsch („läuft“, „wartet“), „Lesen/Schreiben“ statt „R/W“, Zahlen mit Komma, keine
  abgeschnittenen Spaltentitel.
* **Installationen laufen immer zu Ende:** Wird das Fenster von Nova Updates, Nova Store oder Nova Disk mitten in der Arbeit
  geschlossen, geht sie weiter. Eine Meldung sagt das, und das Fenster kommt mit dem Ergebnis zurück. Die Installation
  gehört nicht mehr zur Anmeldung (eigener Bereich `nova-apt-….scope` in systemd).
  Behoben: Bisher blieb dabei ein Paket halb installiert, und danach ließ sich kein Update mehr installieren.
* **Neu starten, Ausschalten oder Abmelden während einer Installation** (`plasma-workspace/shutdown/novaos-wait.sh`): Der
  Desktop bleibt mit der Meldung „Einen Moment noch …“ stehen, bis die Installation fertig ist, dann geht es von selbst
  weiter. Behoben: Bisher war der Desktop schon weg, systemd lehnte den Neustart ab, und der Bildschirm blieb für immer
  schwarz.
* **Herunterfahren ohne englischen Text:** „The system will reboot now!“ blitzt nicht mehr zwischen Desktop und
  NovaOS-Bild auf (`novaos-quiet-shutdown.service`).
* **Reparatur nach einem Stromausfall** (`nova-repair`, `novaos-repair.service`): Eine unterbrochene Installation wird beim
  nächsten Start von selbst zu Ende gebracht, auch wenn der Strom mitten in den Dateien eines Pakets weg war. Läuft gerade
  eine andere Installation, warten Nova Updates und Nova Store und machen danach weiter.
* **Ein Fenster pro App:** Nova Task Manager, Nova Updates, Nova Store und Nova Disk öffnen kein zweites Fenster mehr,
  sondern holen das offene nach vorne.
* **Nova-Apps:** kein schwarzer Streifen mehr neben der Bildlaufleiste. Behoben: Einige Nova-Apps stürzten beim Schließen
  unbemerkt ab.

**Mit NovaOS 3 (Paket `novaos-3`):**

* **Kontrollzentrum** in der Taskleiste (Plasmoid `org.novaos.controlcenter`): WLAN, Bluetooth, dunkles Design,
  Nachtlicht, „Nicht stören“, „Wach bleiben“, Energiesparen, Flugmodus, Helligkeit, Lautstärke, Musik und Akku, mit
  eigenen Seiten für WLAN, Bluetooth und Ton. Oben: Bildschirmfoto, Einstellungen, Sperren, Ausschalten. Es zeigt nur,
  was der PC hat. Auch mit **Windows-Taste + A**.
* **Design „Supernova“:** Hintergrundbild für Tag und Nacht (wechselt mit dem hellen und dunklen Design), runde
  Glas-Fenster, runde Knöpfe und Eingabefelder (Plasma-Design `novaos3`), Anmeldebildschirm und Begrüßung nach dem Anmelden
  mit demselben Bild, Sperrbildschirm (immer das Nachtbild, damit die weiße Uhr gut lesbar ist), Schriftzug „NovaOS 3“
  im Startbildschirm.
* **Widget „Nova System“:** Prozessor, Arbeitsspeicher und Festplatte als Ringe, statt zwei Plasma-Widgets, die bei der
  ersten Anmeldung leer blieben.
* **Willkommenskarte** für NovaOS 3.
* **Vorhandene Benutzer** werden einmal vor dem Start des Desktops umgestellt (`nova-look-3`): nur was noch von NovaOS
  stammt, eigene Bilder, Designs und Widget-Plätze bleiben. Die alte Anordnung liegt als Sicherung in
  `~/.local/state/novaos/layout-before-novaos3`.
* **Von NovaOS 1 direkt zu NovaOS 3** ist möglich. Wer `novaos-3` entfernt, hat wieder NovaOS 2, auch mit dessen Bild.

## NovaOS als App (PC 0.1.1.102)

* **„Als App installieren“:** Knopf auf der NovaOS-Website (nur sichtbar, wenn sie in NovaOS läuft) und
  Lesezeichen „NovaOS als App installieren“ im Nova Browser (Menü → Lesezeichen → NovaOS; in das Firefox-Menü
  selbst lassen sich keine eigenen Punkte einbauen). Beide öffnen den Link `novaos-app:install-website`:
  `nova-app-link` (Handler für `x-scheme-handler/novaos-app`, Firefox-Richtlinie `Handlers` ohne Rückfrage) legt
  die App „NovaOS“ an (eigenes Fenster wie die Web-Apps), heftet sie an die Taskleiste (Plasma-Skript:
  Starter des Taskmanagers), meldet „NovaOS ist installiert“ und öffnet sie.

## NovaOS-Website (PC 0.1.1.101)

* **Neue NovaOS-Website** (`website/`, erzeugt mit `website/build.py`): Startseite im Nebula-Design (Glas,
  Hell/Dunkel, PC und Handy, kurze Einblend-Animationen), **Neuigkeiten** mit allen Updates als Zeitleiste und
  einer Seite pro Update wie bei Samsung (Highlights, alle Änderungen, „So installierst du das Update“,
  Blättern zwischen Updates), **Anleitungen** (NovaOS installieren, aktualisieren, NovaOS 2 holen, WLAN,
  Dateien retten, Speicher frei machen, Apps installieren, E-Mail bestätigen) und häufige Fragen. Lädt nichts
  aus dem Internet nach, keine Cookies.
* **Im Nova Browser eingebaut:** `novaos-browser` bringt die Website mit (`/usr/share/novaos/website`, auch
  ohne Internet) – Startseite des Browsers und Lesezeichen-Ordner „NovaOS“ (Start, Was ist neu, Alle Updates,
  Anleitungen).
* **Software-Update:** unter „Neu in NovaOS“ die fünf wichtigsten Punkte und **Alle Details ansehen** – öffnet
  die Seite des Updates im Nova Browser.
* **Online:** Workflow „NovaOS website (GitHub Pages)“ veröffentlicht die Website kostenlos unter
  `superali99-tech.github.io/Hanse-1-Betriebssystem-/` (NovaOS TV Web unter `/tv/`), sobald GitHub Pages
  einmal eingeschaltet ist.
* `build-debs.sh` gibt `build.sh` der Pakete die Paketversion mit (`NOVAOS_DEB_VERSION`).

## Runde Taskleiste wird sicher eingeschaltet (PC 0.1.1.100)

* Auf einem PC blieb nach 0.1.1.99 die eckige Breeze-Leiste: das Design `novaos` war installiert, aber nicht
  eingeschaltet. `nova-look-update` setzt das Design jetzt in einem eigenen Schritt (Marker `look-theme`),
  **unabhängig** davon, ob Plasma schon bereit ist, schreibt es in die eigene `plasmarc` des Benutzers und
  **prüft das Ergebnis** (erst `plasma-apply-desktoptheme`, dann `kwriteconfig6 --notify`, zuletzt direkt in der
  Datei). Umgestellt wird von Breeze (`default`, `breeze-light`, `breeze-dark`) oder keiner Einstellung; ein selbst
  gewähltes Design bleibt, und wer danach wieder Breeze wählt, behält es.

## Runde Taskleiste und neue NovaOS-2-Karte (PC 0.1.1.99)

* **Runde Taskleiste:** eigenes Plasma-Design `novaos` (`/usr/share/plasma/desktoptheme/novaos`, erzeugt mit
  `artwork/generate_plasma_theme.py`, alles andere kommt weiter von Breeze über `FallbackTheme`/`FallbackImageSet`):
  Leiste mit 22 px Eckenradius (fast eine Pille), Glasfüllung, feiner Rand, weicher Schatten (16 px) und
  Blur-Maske in derselben Form; hinter den Apps runde Pillen mit Abstand zum Rand statt eckiger Kästen (aktive
  App in der Akzentfarbe, laufende Apps dezent, Hover heller). Dock 58 px hoch. Neue Benutzer über
  `/etc/xdg/plasmarc` und die Look-and-Feel-Voreinstellungen; eingerichtete PCs einmal bei der nächsten Anmeldung
  (`nova-look-update` Version 4 – nur wenn noch Breeze oder nichts eingestellt ist, über
  `plasma-apply-desktoptheme`).
* **NovaOS-2-Karte neu:** randlose, runde Karte mit Nebula-Bild, großem „NovaOS 2“ und vier Kacheln (Nova Disk,
  neuer Nova Store, runde Taskleiste, Design „Nebula“ – Klick öffnet), Animationen kurz und schnell (220 ms je
  Element, 70 ms versetzt, alles in unter 0,8 s), mit der Maus verschiebbar, Esc/Enter schließt. Erscheint einmal
  nach dem Update – auch bei allen, die die erste Karte schon gesehen haben (`TOUR_VERSION`). Der Satz
  „… genau wie bisher“ ist weg.

## NovaOS 2 „Nebula“ (PC 0.1.1.98)

NovaOS 2 kommt als **freiwilliges Upgrade** über den PC-Update-Kanal – installierte PCs bleiben bei NovaOS 1,
bis man es holt.

* **„NovaOS 2 holen“ in Software-Update:** Nova Updates (Systemeinstellungen → System → Software-Update) zeigt die
  Karte „NovaOS 2“ mit den Neuerungen, sobald das Paket `novaos-2` im Kanal ist. „NovaOS 2 holen“ lädt alles im
  Hintergrund (`nova-apt-helper novaos2` → `nova-scheduled-update novaos2`: Paketlisten, alle Updates und
  `novaos-2` mit Abhängigkeiten herunterladen) und installiert es beim nächsten Neustart vor dem Start wie ein
  großes Update: Fortschritt im Startbildschirm „NovaOS 2 wird installiert – … %“, danach „NovaOS 2 ist
  installiert – Neustart …“. Dateien, Einstellungen und Apps bleiben. `prepared` merkt sich `install` und
  `title`; Nova Updates zeigt „NovaOS 2 ist bereit – bitte neu starten“ mit „Neu starten und installieren“.
* **Paket `novaos-2`:** Datei `/usr/share/novaos/edition` (2), Name „NovaOS 2 (Nebula)“ (`os-release`, bleibt bei
  Updates von `novaos-base`), Startbildschirm `novaos2` (Plymouth, Schriftzug „NovaOS 2“), Anmeldehintergrund
  (Alternative `novaos-login-background`, Priorität 20), Hintergrundbild **„Nova Nebula“** (hell und dunkel,
  `artwork/generate_nova2.py`). Entfernen geht zum Aussehen von NovaOS 1 zurück.
* **Nova Disk (neu, Paket `novaos-disk`):** Festplattenanalyse und Datenrettung – Laufwerke mit Belegung und
  Zustand (SMART über `smartctl`), „Was füllt deine Festplatte?“ (nach Dateiart, größte Ordner und Dateien, in den
  Papierkorb verschieben), Papierkorb mit Wiederherstellen, **Dateien retten** mit PhotoRec (Fotos, Videos,
  Dokumente, Musik, Archive; USB-Sticks und Speicherkarten zuerst; liest das Laufwerk nur, speichert auf ein
  anderes Laufwerk, Warnung bei gleichem Laufwerk, Abbrechen jederzeit; Helfer `nova-disk-helper` über pkexec).
* **Neuer Nova Store** (bei NovaOS 2): Startseite mit „App des Tages“ und bunten Kategorie-Kacheln.
* **Willkommen bei NovaOS 2:** einmalige Tour nach dem Upgrade (Nova Welcome, Einstellung `seen_edition`) mit
  „Nova Disk öffnen“, „Nova Store öffnen“, „Hintergrundbild ändern“.
* **Hintergrund „Nebula“ für jeden Benutzer:** `nova-look-update` setzt bei NovaOS 2 einmalig (`look-edition`)
  Nebula auf dem Desktop und dem Sperrbildschirm – nur wo noch das NovaOS-Standardbild eingestellt ist.

## 0.1.1 „Aurora“ – in Arbeit

* **Updates alle 14 Tage, Installation beim Neustart:** NovaOS sucht alle 14 Tage nach
  Updates (Debian + systemweite Flatpak-Apps), lädt sie herunter und installiert sie beim
  nächsten Neustart (systemd offline updates, Fortschritt im Boot-Bildschirm). Alle
  Benutzer erhalten „Update verfügbar – bitte neu starten“ (bei Anmeldung, alle 4 Stunden).
  Einstellungen: `/etc/novaos/updates.conf`. Tägliche Sicherheitsupdates optional.
* **PC-Update-Kanal:** installierte PCs bekommen die NovaOS-Pakete (Nova-Apps, Desktop, Einstellungen) als
  Update – signierte apt-Quelle im GitHub-Release `pc-update` (Version 0.1.1.N, N = Anzahl der Commits, Workflow
  `build-pc-update.yml`, Schlüssel wie bei NovaOS Mobile einmal erzeugt und im Entwurf „NovaOS PC archive key“
  verwahrt). Paket `novaos-archive-keyring` (Quelle + Schlüssel, gilt nur für diese Quelle); PCs mit 0.1.0
  richten den Kanal einmal mit `novaos-update-einrichten.deb` ein. **„Software-Update“ in den
  KDE-Systemeinstellungen** (Kategorie System) öffnet Nova Updates; Knopf heißt jetzt „Nach Updates suchen“.
  Beim Update von 0.1.0 bleiben die täglichen Sicherheitsupdates an (0.1.0 hatte sie an).
* **Moderne Taskleiste (0.1.1.97):** schwebendes Glas-Dock in der Mitte, so breit wie sein Inhalt
  (`lengthMode = "fit"`, `alignment = "center"`), etwas höher, mit Start, Apps, Trenner, Statussymbolen und Uhr –
  ohne Platzhalter, Arbeitsflächen-Umschalter und „Desktop anzeigen“. Neue Benutzer bekommen es aus dem
  NovaOS-Layout, eingerichtete PCs einmalig bei der nächsten Anmeldung (`nova-look-update` Version 3: entfernt nur
  diese drei Elemente aus der unteren Leiste, andere Leisten bleiben unberührt).
* **Nova Browser 0.1.1.96:** neuer Tab ohne gesponserte Kacheln und Geschichten, keine „Trend“-Vorschläge in der
  Adressleiste (`novaos-browser`, Preferences-Richtlinie) – zum Ausprobieren von „Aktualisieren“ im Nova Store.
* **Nova Browser fest im Nova Store (0.1.1.94):** neuer Bereich „NovaOS-Apps“ auf der Startseite (und in der
  Suche: „Browser“, „Firefox“) – Nova Browser mit „Öffnen“ und Version oder, wenn ein Update wartet, „Neu: …“ und
  „Aktualisieren“. Neue Browser-Version: weicheres Scrollen (`general.smoothScroll.msdPhysics.enabled`), inaktive
  Tabs bei knappem Speicher schon nach 5 Minuten entladbar.
* **Nova Browser im Nova Store aktualisieren (0.1.1.92):** neues Paket `novaos-browser` (übernimmt die
  Firefox-Richtlinien von `novaos-desktop`, Breaks/Replaces `<< 0.1.1.92`): **Optimierung und
  Stabilitätsverbesserung** – inaktive Tabs werden bei knappem Speicher entladen, Hardware-Videodekodierung
  (VA-API), Sitzung nur noch jede Minute gespeichert. Der Nova Store zeigt NovaOS-Apps aus Systempaketen unter
  „Updates“ mit „Neu: …“ (Felder `Nova-News`/`Nova-News-En` des Pakets) und „Aktualisieren“ (über
  `nova-apt-helper install`, zusammen mit den anderen NovaOS-Paketen); auch ein noch nicht installiertes neues
  NovaOS-Paket zählt als Update. „Nach Updates suchen“ im Store frischt auch die Paketlisten auf.
  `build-debs.sh`: Paketversion jetzt auch für das ISO 0.1.1.<Commits>.
* **Claude, ChatGPT, WhatsApp im Nova Store:** PC (0.1.1.91): neuer Bereich „Web-Apps“ – für diese Dienste gibt es
  keine Linux-App; „Hinzufügen“ legt einen Startmenü-Eintrag an, der die offizielle Webseite (claude.ai, chatgpt.com,
  web.whatsapp.com) in einem eigenen Firefox-Fenster mit eigenem Profil und Taskleisten-Eintrag öffnet
  (`novaos.store.webapps`, `nova-webapp`, eigene Symbole ohne Firmenlogos; auch in der Suche). Keine inoffiziellen
  Clients. Handy: Claude und ChatGPT (offizielle Apps aus dem Play Store) im Nova Store, WhatsApp war schon da –
  als reines Nova-Store-Update.
* **Mein Konto (0.1.1.90):** neue App (auch Systemeinstellungen → System → „Mein Konto“): E-Mail-Adresse
  hinzufügen und mit einem 6-stelligen Code bestätigen. Der Code kommt als echte E-Mail – verschickt über das
  eigene E-Mail-Konto (SMTP mit TLS und Zertifikatsprüfung, Anbieter wie GMX, WEB.DE, Gmail, T-Online, Outlook
  erkannt, Hinweise zu App-Passwort/POP3-IMAP); das Passwort wird nicht gespeichert. Code 10 Minuten gültig,
  5 Versuche, erneut senden nach 60 s. Gespeichert nur Adresse + „bestätigt“ (`~/.config/novaos/account.json`).
  Telefonnummer per SMS gibt es bewusst nicht: ein PC kann keine SMS senden (bräuchte einen bezahlten Dienst).
* **„Jetzt neu starten“ nach dem Update (0.1.1.89):** `novaos-base`/`novaos-desktop` setzen bei einem Update
  Debians Merker `/run/reboot-required`; Nova Updates fragt danach „Updates installiert – zum Abschließen neu
  starten“ mit „Jetzt neu starten“ / „Später“ und zeigt bis zum Neustart „Fertig – bitte neu starten“.
* **Nova Updates im neuen Look (0.1.1.88):** oben die installierte NovaOS-Version, bei nichts zu tun die Karte
  „Alles ist aktuell“ statt einer leeren Tabelle, „Neu in NovaOS …“ (`/usr/share/novaos/whatsnew-pc.txt`),
  „Nach Updates suchen“ als Hauptknopf, „Alle Updates installieren“ nur wenn es etwas gibt.
* **Glas-Design für den PC (0.1.1.87):** Taskleiste schwebend und durchsichtig mit Unschärfe dahinter
  (`panel.opacity = "translucent"`), Menüs leicht durchsichtig (Breeze `MenuOpacity=82`), größere Fensterschatten,
  zarter Fensterrand, Fenstertitel in der Mitte, stärkere Unschärfe (KWin). Nova-Apps: Glas-Karten mit hellerer
  Oberkante, Knöpfe und Auswahl im Verlauf Violett → Blau, runde Listen und Felder. Anmeldebildschirm (SDDM) mit
  weichem, unscharfem Hintergrund, NovaOS-Logo und Uhr; Start nach der Anmeldung (KSplash) als Glas-Karte mit
  „Willkommen“ und Verlaufsbalken; Startbildschirm (Plymouth) mit violettem Leuchten hinter dem Logo. PCs, die
  vorher eingerichtet wurden, bekommen die Glas-Taskleiste einmalig bei der nächsten Anmeldung
  (`nova-look-update`). Bilder: `artwork/generate_glass.py`.
* **WLAN wie am Handy:** neue App **Nova WLAN** (auch Systemeinstellungen → Netzwerk → „Mit WLAN verbinden“ und
  neuer Schritt „Mit dem Internet verbinden“ im Willkommensassistenten): Netzwerke mit Signalstärke und Schloss,
  antippen, Passwort eingeben, „Verbinden“ – keine IP-Adressen oder anderen Einstellungen. Klare Meldungen bei
  falschem Passwort, außer Reichweite oder ohne WLAN-Gerät (`novaos.common.wifi` über `nmcli`, getestet).
* **Mauszeiger wird nicht mehr groß:** KWins „Zeiger durch Schütteln finden“ (`shakecursor`) ist aus – der Zeiger
  wurde bei schnellen Mausbewegungen plötzlich riesig.
* Boot-Bildschirm: Meldungen werden jetzt angezeigt (falscher Plymouth-Funktionsname korrigiert)
* Status: Unit-Tests bestanden; Test im installierten System **noch nicht abgeschlossen**
* **NovaOS TV:** App für Google TV / Android TV (Startseite mit Favoriten, allen Apps, Suche,
  TV-Einstellungen, Bedienung per Fernbedienung, Deutsch/Englisch);
  in Android-x86 9 getestet, gefundene Bedien- und Layoutfehler behoben
* **NovaOS TV – Fernsehen:** 30 Sender als Livestream (Das Erste, ZDF, 3sat, ARTE, phoenix,
  tagesschau24, KiKA, alle Dritten, WELT, DELUXE MUSIC) im eigenen Vollbild-Player
  (▲▼/P+/P− zappen, Zifferntasten, Senderliste mit OK); dazu „Sender vom Fernseher“ mit allen
  Sendern des eingebauten Empfängers (Antenne/Kabel/Satellit, auch Privatsender)
* **NovaOS TV – Nova Filme:** kostenlose Spielfilme, Serien, Dokus und Kinderprogramm von
  offiziellen YouTube-Kanälen (Netzkino, Moviedome, ZDFneo, funk, Terra X, ARTE, TOGGO …). NovaOS TV nutzt dafür jetzt das Internet (Datenschutztext angepasst)
* **NovaOS Mobile:** NovaOS-Startbildschirm für Android-Handys und -Tablets (Uhr, App-Suche,
  Nova-Karten, Schnelleinstellungen mit Taschenlampe, Favoriten, Dock, App-Übersicht, Gesten),
  Fernsehen mit Touch-Player und Nova Filme im eingebetteten YouTube-Player; teilt Code mit NovaOS TV
* **NovaOS TV Web** für Fernseher ohne Android (Samsung/Tizen, LG/webOS, Philips mit Saphi/Titan OS):
  Fernsehen und Nova Filme als Webseite im TV-Browser, Bedienung mit Pfeiltasten/OK oder Zeiger;
  Daten mit derselben Logik wie die App, alle 3 Stunden neu gebaut und auf GitHub Pages veröffentlicht
* **NovaOS TV – Nova Filme spielt jetzt direkt in der App** (offizieller eingebetteter
  YouTube-Player, NovaOS-Infoleiste unter dem Bild, OK = Pause, ◀▶ = 10 s); nur Videos, die das
  Einbetten erlauben (Biene Maja, ZDFtivi und KiKA entfernt)
* NovaOS TV: Fernsehen und Nova Filme in Android-x86 9 mit Internet getestet (Das Erste, NDR
  Hamburg, tagesschau24 live; Nova Filme mit 94 echten Videos); gefundene Fehler behoben (Fokus,
  Bild ohne Ton weiter, schwarzes Umschalten, Live-TV-Erkennung)
* **NovaOS Mobile – Software-Update:** „Neues Update verfügbar“ in den NovaOS-Einstellungen und
  auf dem Startbildschirm; Download mit SHA-256- und Signaturprüfung,
  Installation über Android, danach Neustart von NovaOS mit **Start-Animation** und „Was ist neu“;
  „NovaOS neu starten“ in den Einstellungen. Versionsnummer = Version + Zahl der Commits
* **NovaOS Mobile – Nova Store** mit echten Apps (freie Apps direkt aus F-Droid installieren und
  aktualisieren, bekannte Apps über den Play Store) und eigene Apps **Nova Kamera**, **Nova Galerie**,
  **Nova Dateien** und **Nova Notizen** mit eigenen Symbolen
* NovaOS Mobile – Update-Kanal **ohne GitHub Pages**: das Update liegt als öffentliches Paket
  `novaos-mobile` in GitHubs Container-Registry (ghcr.io), das Repository bleibt privat; fester
  Signierschlüssel ohne Secrets (vom Workflow einmal erzeugt, im Entwurfs-Release aufbewahrt)
* **NovaOS Mobile – Nova Chat**: Chat, Sprach- und Videoanrufe über Matrix (matrix.org, kompatibel
  mit Element), Benachrichtigungen, eingehende Anrufe auch auf dem Sperrbildschirm, Kontakte im
  Matrix-Konto auf dem Server
* **NovaOS Mobile – Nova, der Assistent**: „Hey Nova“ und Mikrofon auf dem Startbildschirm, ohne
  Cloud-KI (Uhrzeit, Wecker, Timer, Taschenlampe, Apps, Anrufe, Notizen, Wetter, TV, Rechnen …)
* NovaOS Mobile: Updates erscheinen von selbst („Update verfügbar“, Benachrichtigung mit
  „Aktualisieren“) und laufen wie ein System-Update in Stufen (etwa 2–3 Minuten); neue Karten für
  Nova Chat und Nova auf dem Startbildschirm
* **NovaOS Mobile – Nova Chat**: Sprachnachrichten, Emoji-Tastatur, Fotos senden/ansehen,
  Schnellantworten, bearbeitete und gelöschte Nachrichten werden übernommen; **„Nova schreibt für
  dich“** (diktieren, vorlesen, „Soll ich das senden?“); Nova-Assistent liest Chat-Nachrichten vor
  und schreibt über Nova Chat
* **NovaOS Mobile – Nova Mail**: echte E-Mails mit dem eigenen Konto (GMX, WEB.DE, Gmail, T-Online,
  Yahoo, iCloud, freenet und andere über IMAP/SMTP, nur verschlüsselt), Ordner, Anhänge, Antworten,
  Weiterleiten, mehrere Konten, Benachrichtigungen; Nova liest E-Mails vor und schreibt sie
* **NovaOS Mobile – Einrichtung beim ersten Start**: Anmelden (Google-Konto des Handys, Microsoft,
  E-Mail mit Prüfung beim Anbieter), Bildschirmsperre (Passwort/PIN/Muster von Android),
  Berechtigungen, Alter; Begrüßung mit Namen
* **NovaOS Mobile – Nova Family**: Eltern sperren das Kinderhandy (sofort, bis zu einer Uhrzeit, Ruhezeit),
  Bildschirmzeit, Apps sperren, Bitten erlauben; gesperrt nur Sperrbildschirm mit Anrufen (Eltern, 112),
  Taschenlampe und Eltern-PIN; Verbindung über ntfy.sh, Ende-zu-Ende-verschlüsselt
* **NovaOS Mobile 0.1.1.59**: Software-Update mit ⋮-Menü („Was ist neu“, Update-Verlauf aller Versionen,
  „Nach Updates suchen“), neue Fortschrittsanzeige (Ring mit Prozent, echte MB und Download-Geschwindigkeit,
  Restzeit, Schritte); Suchfelder in Nova Store, Nova Chat, Kontakten und Nova Mail (auch ohne Umlaute:
  „mueller“ findet „Müller“); Adressbuch in Nova Mail (Name, Adresse, Telefon, Notiz; „Als Kontakt speichern“
  in jeder Mail), Kontakt speichern direkt aus einem Chat und Umbenennen in Nova Chat; „Neue E-Mail-Adresse
  erstellen“ (GMX, WEB.DE, freenet, Gmail) und richtiger Outlook-Hilfelink; „Hey Nova“ standardmäßig aus –
  dadurch kein Android-Ton mehr nach jedem Tippen auf dem Startbildschirm
* **NovaOS Mobile 0.1.1.60 – Nova Store wie der Play Store**: Detailseite je App (Entwickler, Größe, Version,
  Android-Version, Lizenz, echte Bildschirmfotos, „Über diese App“, App-Info, Hinweise von F-Droid, Website und
  Quellcode; Daten aus F-Droids Index über `mobile/tools/store_meta.py`, keine erfundenen Bewertungen);
  Installieren mit Fortschrittsring um das Symbol, „42 % von 107,3 MB“ und „Abbrechen“; danach „Deinstallieren“/
  „Öffnen“; heruntergeladene APKs werden gelöscht. Neuer Bereich **Nova-Apps**: „Aktualisieren“ bei jeder Nova-App,
  die das wartende NovaOS-Update ändert (`@apps:` in `whatsnew.txt` → `apps=` in `update.properties`).
  Behoben: hängendes „Wird installiert …“ nach Abbrechen im Android-Installationsfenster
* **NovaOS Mobile 0.1.1.61 – Nova Musik**: eigene Musik (MediaStore, Alle abspielen/Zufällig, Suche), Live-Radio
  aus radio-browser.info (nur https-Streams, Logo, Genre, gerade laufender Titel aus den ICY-Daten), echte Songs
  aus Deezers öffentlicher Suche und Charts (30-Sekunden-Hörprobe, ganzes Lied über Deezer/Spotify/YouTube Music);
  Wiedergabe mit ExoPlayer im Hintergrund (Vordergrunddienst „Medienwiedergabe“), MediaSession für Sperrbildschirm,
  Bluetooth- und Kopfhörer-Tasten, Benachrichtigung ⏮ ⏯ ⏭, Pause beim Trennen von Kopfhörern, Anzeige des
  Ausgabegeräts mit Sprung in die Bluetooth-Einstellungen; Nova-Befehle „Spiel Radio …“, „Spiel <Lied>“, „Spiel meine
  Musik“, „Nächstes/Vorheriges Lied“, „Musik pausieren/weiter“; Karte auf dem Startbildschirm
* **NovaOS Mobile 0.1.1.62 – Nova Phone Shop**: Konzept-Handys Nova 2 Pro Max (ab 1.099 €), Nova 2 Pro (ab 999 €),
  Nova 2 (ab 799 €), Nova 1 Pro (649 €), Nova 1 (ab 449 €) und Nova Lite (ab 249 €), höchstens 1.199 €; Produktbilder
  werden gezeichnet (`PhoneRender`: Vorderseite mit NovaOS-Bildschirm, Rückseite mit Kameramodul je Modell, Metallrahmen,
  Glanz, Schatten), Trailer-Banner, Filter, Suche, Produktseite mit Farben, Speicher und Preis, Highlights,
  technischen Daten und Wunschliste; klar als Konzept gekennzeichnet, keine Zahlungsdaten
* **NovaOS Mobile 0.1.1.63 – Konto und Sicherheit, klügerer Nova**: Seite „Konto und Sicherheit“ (Name, E-Mail,
  Anmeldeweg, Alter, Gerät, Bildschirmsperre, Fingerabdruck); Schutz der Nova-Apps mit persönlichen Daten (Chat, Mail,
  Family, Notizen, Dateien, Galerie, Einstellungen) über Androids eigene Abfrage (BiometricPrompt bzw. Sperrbildschirm-
  Bestätigung: PIN, Muster, Passwort, Fingerabdruck/Gesicht) – frei bis der Bildschirm ausgeht oder 5 Minuten ungenutzt;
  Abmelden, Namen ändern und Schutz ausschalten nur nach Bestätigung (ohne Sperre: 6-stelliger Code per E-Mail über das
  eigene Nova-Mail-Konto, 10 Minuten gültig, 5 Versuche); „PIN vergessen?“ mit ehrlichen Wegen (neue PIN, Google „Mein
  Gerät finden“, Samsung „SmartThings Find“, Zurücksetzen). Nova: Wikipedia-Antworten („Wer ist …“, „Was ist …“),
  „Wie viele Tage bis Weihnachten/Ostern/24.12.“, Einheiten umrechnen (km/Meilen, °C/°F, kg/Pfund, Liter/Gallonen,
  km/h/mph), Würfeln und Münzwurf
* **NovaOS Mobile 0.1.1.64 – Update-Seite wie bei Samsung**: gezeichnetes Titelbild (`UpdateArt`), „Update verfügbar“ /
  „Download und Installation …“, Neuerungen, zweiteiliger Balken (Download | Bestätigung), ein großer Knopf
  „Aktualisieren“ → „Pause“ → „Fortsetzen“; Querformat mit Bild links. Das Update läuft jetzt in `UpdateEngine` unabhängig
  von der Seite (Drehen, Verlassen, andere Apps brechen es nicht mehr ab), Download mit Pause und Fortsetzen per
  HTTP-Range (`Download.resumable`), Fortschritt in der Benachrichtigung. Behoben: Drehen ins Querformat brach das Update ab
* **NovaOS Mobile 0.1.1.66 – Neuerungen und Infoseiten der Nova-Apps**: Nova-Apps im Nova Store antippbar mit Seite
  wie im Play Store (NovaOS, Version, kostenlos, keine Werbung, Öffnen/Aktualisieren, „Neuerungen •“, „Über diese App“);
  Detailseite „Neue Funktionen •“; „Neuerungen“ mit blauem Punkt 3 Stunden nach einem Update und wenn das nächste wartet
  (Nova-Apps: Zeilen `{app} …` in `whatsnew.txt` → `appnote.<app>.*` in `update.properties`; F-Droid-Apps: Änderungstext
  der Version aus F-Droids Index), abschaltbar über ⋮ → „Neuerungen anzeigen“. Software-Update: „Zuletzt aktualisiert“
  und „Zuletzt nach Updates gesucht“ mit Datum und Uhrzeit, „Was ist neu“ und Update-Verlauf mit Erscheinungs- und
  Installationsdatum (Installationen werden auf dem Handy mitgeschrieben). Behoben: ein „|“ im Text der Neuerungen von
  0.1.1.64 schnitt die Zeile ab (Test prüft das jetzt für alle Zeilen)
* **NovaOS Mobile 0.1.1.70 – Nova Karte**: neue Karten-App wie Google Maps – Karte von OpenStreetMap (Ziehen, Zoomen,
  Doppeltippen, langes Drücken setzt einen Punkt), Suche nach Orten und Adressen (Photon, Treffer in der Nähe zuerst,
  doppelte Einträge zusammengefasst, letzte Ziele), Route mit Auto, Fahrrad oder zu Fuß (OSRM von FOSSGIS) mit Dauer,
  Strecke, Ankunftszeit und „über …“, Liste der Schritte. Navigation mit grünem Banner (Pfeil, Entfernung, „Danach: …“),
  Ansagen über die Sprachausgabe des Handys („In 150 Metern rechts abbiegen auf Neue Burg, danach rechts“, „Jetzt …“,
  Kreisverkehr mit Ausfahrt, „Du hast dein Ziel erreicht – es ist links“), neue Route beim Abweichen, Ton aus/an,
  Bildschirm bleibt an; „Vorschau“ fährt die Route simuliert ab. Im Querformat liegen die Karten links und Route/Ziel
  werden im freien Teil der Karte gezeigt. Nova versteht „Navigiere nach …“, „Bring mich zum …“, „Wie komme ich zum …?“
  und „Öffne die Karte“; `geo:`-Links öffnen Nova Karte. Neuer Vertrauensanker ISRG Root X2 (Let's Encrypt) in der
  Netzwerk-Sicherheitskonfiguration, falls ein Server die kurze Kette ohne X1-Gegenzeichnung schickt (Android < 14 kennt
  X2 nicht); Nutzer-Zertifikate und unverschlüsseltes http bleiben verboten
* **NovaOS Mobile 0.1.1.72 – Software-Update wie bei One UI**: ohne neues Update eine dunkle Seite mit leuchtender
  Kugel, groß „NovaOS 1.0“ und „Deine Software ist auf dem neuesten Stand.“ (← und ⋮ oben); „NovaOS 1.0“ antippen oder
  ⋮ → „Letztes Update“ öffnet „Letztes erfolgreiches Update“ mit gezeichnetem „1“, Datum „… um 16:37“, Beschreibung,
  „Alle Änderungen“ und Aktualisierungsinformationen (NovaOS-Version 1.0, Android-Version, Build 0.1.1.N, Größe,
  Sicherheitspatch-Ebene). „NovaOS 1.0“ ist der Anzeigename; die Build-Nummer zählt für Updates weiter. Behoben: im
  Update-Verlauf standen Markierungen wie „{map}“ vor den Punkten
* **NovaOS Mobile 0.1.1.74 – Nova Karte nimmt den GPS-Standort**: Rückmeldung aus Mölln, die Karte zeigte Grambek. Ursache:
  eine neuere, aber ungenaue Position aus dem Mobilfunknetz (± 2–3 km) ersetzte die GPS-Position, beim Start wurde die
  neueste statt der genauesten bekannten Position genommen, und „ungefährer Standort“ (Android 12+) wurde nicht erkannt.
  Jetzt entscheidet `Fixes` (getestet): eine schlechtere Position anderer Herkunft ersetzt eine genaue erst, wenn diese
  2 Minuten alt ist; GPS, „fused“ (Android 12+) und Mobilfunk werden einzeln angemeldet; bei nur ungefährem Standort
  fragt Nova Karte nach dem genauen (oder öffnet die App-Einstellungen), bei ausgeschaltetem Standort nach dem
  Einschalten; ein Hinweis unter dem Suchfeld zeigt „Standort noch ungenau (± 2,4 km)“; Navigation startet erst ab
  einer Genauigkeit von 150 m
* **NovaOS Mobile 0.1.1.75 – NovaOS 1.5**: Startbildschirm wie bei Samsung One UI – Wetter-Widget (Ort aus dem
  besten bekannten Standort, Name über Photon, alle 30 Minuten neu) zwischen den ersten Apps, weitere Apps unten und auf
  weiteren Seiten (eigener `Pager` mit Punkten), Suchleiste, Dock mit Telefon, Browser, Kamera, Nachrichten, rote Zahlen
  für ungelesene Chats/Mails und Nova-Apps mit Update; Begrüßung, große Uhr, Nova-Karten und Schnelleinstellungen
  entfallen (Schnelleinstellungen gibt es im Benachrichtigungsfeld). Alle Apps: Seiten zum Seitwärts-Wischen, „Suchen“
  unten, ⋮ → Sortieren (eigene Reihenfolge mit neuen Apps hinten, oder alphabetisch), Apps nach vorne/hinten
  verschieben (`DrawerOrder`, getestet). Nova TV und Nova Filme sind eigene Apps. Nova Store: „Aktualisieren“ bei
  einer Nova-App startet das Update direkt dort mit Ring ums Symbol, „Wird heruntergeladen … 45 %“ und Pause,
  „Alle aktualisieren“ (die Nova-Apps stecken in NovaOS: ein Update bringt alle geänderten mit). Software-Update
  zeigt „NovaOS 1.5 (0.1.1.N)“ (`release=` in `update.properties`), „Letztes erfolgreiches Update“ zeigt „1.5“
* **NovaOS Mobile 0.1.1.77 – große Updates heißen „NovaOS 1.5“**: steht in `whatsnew.txt` die Zeile `@release: 1.5`,
  zeigen „Was ist neu“, Update-Verlauf, Software-Update, Nova Store, Einstellungen, Hinweise und die Startanimation
  „NovaOS 1.5“ statt der langen Nummer; kleine und mittlere Updates (ohne die Zeile) zeigen weiter 0.1.1.N. Im
  Update-Verlauf: „== NovaOS 1.5 (0.1.1.75) · Datum“. `release=` steht nur noch bei großen Updates in `update.properties`
* **NovaOS Mobile 0.1.1.78 – Glas-Design**: Vorlage: Bild des Glas-Designs (Chat auf buntem Hintergrund, Musik-Steuerung,
  Startbildschirm mit Glas-Widgets); eigene NovaOS-Umsetzung, keine fremden Symbole. Schrift **Inter** (OFL, `res/font`,
  Android 8+ über das Theme, alle Texte von `Ui.text` über `Fonts`); Glas-Hintergründe für Karten, Knöpfe, Dock
  (oben heller, Lichtrand, größere Rundung), dünnerer Schleier auf allen Seiten. Startbildschirm: Glas-Widgets Wetter
  (→ **Nova Wetter**, neue App: Open-Meteo mit 24 Stunden und 7 Tagen, Temperaturbalken, Himmel nach Wetter und
  Tageszeit, letzte Antwort gespeichert) und Kalender (nächster Termin, Berechtigung „Kalender lesen“ erst beim Antippen),
  Musik-Widget während Musik läuft, Apps darunter (`DrawerOrder.fill`, getestet). Nova Musik: Glas-Leiste, großer
  Player (`NowPlayingActivity`) mit Hintergrund in den Cover-Farben. Nova Chat: bunter Verlauf, blaue eigene und
  Glas-Blasen. „Letztes erfolgreiches Update“ zeigt die Neuerungen. Kleines/mittleres Update: lange Nummer
* **NovaOS Mobile 0.1.1.80 – Nova AI**: Nova als Chat (Blasen, `NovaOrb` „Nova denkt nach …“, Senden-Knopf), Modell
  auswählen (`NovaModelsActivity`): Nova 5 (Befehle und Wikipedia, 30 Fragen am Tag), Nova Pro 5 (6 Sätze mit Quelle,
  unbegrenzt, nur mit Abo), Nova Mini (nur Befehle, ohne Internet, unbegrenzt), Nova Vision 5 („kommt bald“, nicht
  wählbar) – ehrlich beschrieben, Nova bleibt ohne Cloud-KI (`NovaAi`, getestet). **Nova Pro 5 Abo**
  (`NovaProActivity`): keine Zahlung – Preise durchgestrichen, „0,00 €“, in der Testphase kostenlos, bestätigt mit
  der Sperre des Handys (Gesicht/Fingerabdruck/PIN über `ConfirmActivity`), jederzeit beendbar; eine Prüfung per
  Personalausweis gibt es bewusst nicht. Nova Store: Nova-Apps aktualisieren im Schnellmodus (`UpdateEngine.start(u,
  true)`: kurze Stufen) und ohne Start-Animation danach (nur „Nova-Apps aktualisiert ✓“)
* **NovaOS Mobile 0.1.1.82 – Zoomen und Bearbeiten (nur Nova-Store-Update für Kamera und Galerie)**: Fotos und
  Videos zoomen (`ZoomLayout`: zwei Finger, Doppeltippen 2,5×, im Zoom verschieben bis zum Bildrand; Videos jetzt in
  `VideoPane` auf einer TextureView mit eigenen Knöpfen). **Fotos bearbeiten** (`PhotoEditActivity`): zuschneiden
  (frei, 1:1, 4:3, 16:9, 9:16), drehen, spiegeln, Helligkeit, Kontrast, Sättigung, Wärme, 7 Filter – gespeichert als
  Kopie „…_bearbeitet.jpg“ in DCIM/NovaOS (`MediaSave`). **Videos kürzen** (`VideoTrimActivity`): Anfang/Ende ziehen,
  auf Wunsch ohne Ton, ohne neu zu kodieren (MediaExtractor/MediaMuxer), Kopie „…_gekürzt.mp4“. **Kamera-Zoom**: zwei
  Finger oder 0,5×/1×/2×/5× (je nach Handy, `CONTROL_ZOOM_RATIO` oder Bildausschnitt). Rechenteil in `Zoom` (getestet).
  Neu: **`@store-only`** in den Neuerungen → `storeOnly=true` – das Update erscheint nur im Nova Store, nicht als
  Software-Update und ohne Neustart-Animation (`Updates.systemPending`, Benachrichtigung „App-Updates im Nova Store“)
* Nova-Apps übernehmen einen Wechsel hell/dunkel jetzt auch, wenn sie schon geöffnet sind
* Trailer-Werkzeuge (`tools/trailer/`) und Full-HD-Screenshots

## 0.1.0 „Aurora“ – erste Entwicklerversion

* Startfähiges 64-Bit-ISO (BIOS + UEFI, Secure-Boot-Kette von Debian) auf Basis von
  Debian 13 „trixie“ mit Linux 6.12 und KDE Plasma 6.3
* Live-System mit Autologin, Installer Calamares 3.3 mit NovaOS-Branding
  (Verschlüsselung, ext4/btrfs/xfs, Dual-Boot, Offline-Bootloader-Installation)
* NovaOS-Design: Look-and-Feel hell/dunkel, Farbschemata, Aurora-Wallpaper, 16 App-Icons,
  schwebende Leiste, Desktop-Widgets, Boot-Splash, Login-Splash, GRUB-Themes
* Eigene Apps: Nova Store (Flathub), Nova Updates, Nova Notes, Nova Calendar,
  Nova Task Manager, Nova Welcome, Nova Help, Über NovaOS
* Integrierte Apps unter NovaOS-Namen: Nova Browser (Firefox ESR), Nova Files, Nova Terminal,
  Nova Settings, Nova Calculator, Nova Media, Nova Photos
* Installiertes System startet unter UEFI selbstständig: NVRAM-Eintrag „NovaOS“ aus dem
  Live-System plus Fallback-Pfad `EFI/BOOT/BOOTX64.EFI` (shim legt den Eintrag bei Verlust neu an)
* ISO-Build und Veröffentlichung als GitHub-Release über GitHub Actions
* Sicherheit: ufw aktiv, automatische Sicherheitsupdates, Flatpak-Sandbox, keine Telemetrie
