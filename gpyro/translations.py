"""The message catalogues, keyed by the English source string.

One dict per language; a key that is missing falls back to the English source
(see `i18n._`). English needs no catalogue. Placeholders in braces, brand names
(gPyro, pyro), and tokens such as ISO 9660, UDF, CD, DVD, Blu-ray, MiB and the
speed "x" are kept as they are.
"""

DE = {
    "cannot be read":
        "nicht lesbar",
    "different":
        "anders",
    "missing":
        "fehlt",
    "Read at {speed} on average.":
        "Im Mittel mit {speed} gelesen.",
    # Checking a disc
    "Check a disc…":
        "Disc prüfen…",
    "Check disc":
        "Disc prüfen",
    "Cancel check":
        "Prüfung abbrechen",
    "Save list…":
        "Liste speichern…",
    "Text files":
        "Textdateien",
    "{volume}. The disc is only read.":
        "{volume}. Die Disc wird nur gelesen.",
    "Cannot check yet":
        "Noch nicht prüfbereit",
    "Ready to check":
        "Bereit zum Prüfen",
    "Insert the disc to check, then refresh.":
        "Legen Sie die zu prüfende Disc ein und aktualisieren Sie.",
    "The disc is blank.":
        "Die Disc ist leer.",
    "Checking the disc":
        "Disc wird geprüft",
    "Comparing it with {volume} on this computer.":
        "Vergleich mit {volume} auf diesem Rechner.",
    "The check was cancelled.":
        "Die Prüfung wurde abgebrochen.",
    "The disc could not be checked":
        "Die Disc konnte nicht geprüft werden",
    "The disc differs from {volume}":
        "Die Disc weicht von {volume} ab",
    "The disc matches {volume}":
        "Die Disc stimmt mit {volume} überein",
    "All {files} files are there and read the same.":
        "Alle {files} Dateien sind vorhanden und gleich.",
    "{matching} of {files} files match.":
        "{matching} von {files} Dateien stimmen überein.",
    "A check is running":
        "Eine Prüfung läuft",
    "Cannot check":
        "Prüfen nicht möglich",
    # Speed
    "speed":
        "Geschwindigkeit",
    "written {speed}":
        "geschrieben {speed}",
    "read back {speed}":
        "gelesen {speed}",
    "{speed} chosen":
        "{speed} gewählt",
    "Written at {write}, read back at {read}.":
        "Geschrieben mit {write}, zurückgelesen mit {read}.",
    # pyro
    "is {version}":
        "ist {version}",
    "does not tell its version":
        "nennt seine Version nicht",
    "pyro {needed} or later is needed; {program} {found}":
        "pyro {needed} oder neuer wird benötigt; {program} {found}",
    "cannot list the drives":
        "die Laufwerke können nicht aufgelistet werden",
    "pyro stopped unexpectedly":
        "pyro wurde unerwartet beendet",
    # Window, menu and guards
    "Add files": "Dateien hinzufügen",
    "Add folders": "Ordner hinzufügen",
    "New": "Neu",
    "Open…": "Öffnen…",
    "About gPyro": "Über gPyro",
    "Quit": "Beenden",
    "Back": "Zurück",
    "Remove from the list (Delete)": "Aus der Liste entfernen (Entf)",
    "Save compilation (Ctrl+S)": "Zusammenstellung speichern (Strg+S)",
    "Open": "Öffnen",
    "Compilations and disc images": "Zusammenstellungen und Abbilder",
    "Discard the changes?": "Änderungen verwerfen?",
    "The compilation has changes that are not saved.":
        "Die Zusammenstellung hat ungespeicherte Änderungen.",
    "Discard": "Verwerfen",
    "A burn is running": "Ein Brennvorgang läuft",
    "Wait for it to finish, or cancel it first.":
        "Warten Sie, bis er fertig ist, oder brechen Sie ihn zuerst ab.",
    # Preferences
    "Language": "Sprache",
    "Automatic (system language)": "Automatisch (Systemsprache)",
    "Close": "Schließen",
    "Cancel": "Abbrechen",
    # Editor
    "Disc name": "Disc-Name",
    "Burn…": "Brennen…",
    "Icon view": "Symbolansicht",
    "List view": "Listenansicht",
    "Compact view": "Kompakte Ansicht",
    "Not everything was added": "Nicht alles wurde hinzugefügt",
    "Save compilation": "Zusammenstellung speichern",
    "gPyro compilations": "gPyro-Zusammenstellungen",
    "Replace {name}?": "{name} ersetzen?",
    "A compilation with this name is already there.":
        "Eine Zusammenstellung mit diesem Namen gibt es bereits.",
    "Replace": "Ersetzen",
    "Cannot save": "Speichern nicht möglich",
    "Cannot burn": "Brennen nicht möglich",
    "Remove from the list?": "Aus der Liste entfernen?",
    "What you unticked or removed inside it is forgotten. Your files "
    "stay on this computer.":
        "Was Sie darin abgewählt oder entfernt haben, geht verloren. Ihre "
        "Dateien bleiben auf diesem Rechner.",
    "Remove": "Entfernen",
    # Dialogs
    "All files": "Alle Dateien",
    # Burn page
    "Choose a drive…": "Laufwerk wählen…",
    "Standard (ISO 9660)": "Standard (ISO 9660)",
    "DVD (UDF 1.02)": "DVD (UDF 1.02)",
    "Blu-ray (UDF 2.50)": "Blu-ray (UDF 2.50)",
    "Newest (UDF 2.60)": "Neueste (UDF 2.60)",
    "already on the disc": "bereits auf der Disc",
    "Details": "Details",
    "Cancel burn": "Brennen abbrechen",
    "Burn": "Brennen",
    "Done": "Fertig",
    "Refresh": "Aktualisieren",
    "Drive": "Laufwerk",
    "In the drive": "Im Laufwerk",
    "Speed": "Geschwindigkeit",
    "Disc format": "Disc-Format",
    "Test write with the laser off": "Testschreiben mit abgeschaltetem Laser",
    "Leave the disc open for more files":
        "Disc für weitere Dateien offen lassen",
    "Chosen to suit the disc. The UDF formats add a UDF file system "
    "beside ISO 9660, over the same files.":
        "Passend zur Disc gewählt. Die UDF-Formate legen neben ISO 9660 ein "
        "UDF-Dateisystem über dieselben Dateien.",
    "Erase and burn": "Löschen und brennen",
    "The {kind} will be erased first.":
        "Die {kind} wird zuerst gelöscht.",
    "It only fits if the {kind} is erased first.":
        "Es passt nur, wenn die {kind} zuerst gelöscht wird.",
    "A {kind} needs no UDF: Standard is advised.":
        "Eine {kind} braucht kein UDF: Standard wird empfohlen.",
    "Suits the {kind} in the drive.":
        "Passt zur {kind} im Laufwerk.",
    "Stopping…": "Wird angehalten…",
    "The drive is being left in a safe state.":
        "Das Laufwerk wird in einen sicheren Zustand gebracht.",
    "No optical drive found.": "Kein optisches Laufwerk gefunden.",
    "Cannot run pyro: {error}": "pyro lässt sich nicht starten: {error}",
    "Reading the disc…": "Disc wird gelesen…",
    "Cannot burn yet": "Noch nicht brennbereit",
    "Ready to burn": "Bereit zum Brennen",
    "Image: {path}": "Abbild: {path}",
    "It is verified after writing.": "Es wird nach dem Schreiben geprüft.",
    "The buffer is low: data is reaching the drive too slowly.":
        "Der Puffer ist niedrig: Die Daten erreichen das Laufwerk zu langsam.",
    "Writing at {speed}": "Schreiben mit {speed}",
    "of {size} written": "von {size} geschrieben",
    "of {size} verified": "von {size} geprüft",
    "left": "übrig",
    "buffer": "Puffer",
    "buffer low": "Puffer niedrig",
    "Bad sectors: {count} from sector {first}.":
        "Fehlerhafte Sektoren: {count} ab Sektor {first}.",
    "Verifying": "Prüfung",
    "Comparing it with what was sent. Do not open the tray.":
        "Vergleich mit dem Gesendeten. Die Lade nicht öffnen.",
    "Cancel verification": "Prüfung abbrechen",
    "Waiting for your answer…": "Warten auf Ihre Antwort…",
    "Erase this disc?": "Diese Disc löschen?",
    "The files are then burned to it.":
        "Die Dateien werden anschließend darauf gebrannt.",
    "Write to the disc?": "Auf die Disc schreiben?",
    "This disc already has files": "Diese Disc enthält bereits Dateien",
    "The {kind} already holds files. What should happen to them?":
        "Die {kind} enthält bereits Dateien. Was soll mit ihnen geschehen?",
    "Keep the old files": "Alte Dateien behalten",
    "The disc shows old and new together. A new file replaces an old "
    "one with the same name.":
        "Die Disc zeigt Altes und Neues zusammen. Eine neue Datei ersetzt eine "
        "alte mit gleichem Namen.",
    "Erase the disc first": "Disc zuerst löschen",
    "The old files are gone for good. The whole disc is free again.":
        "Die alten Dateien sind endgültig weg. Die ganze Disc ist wieder frei.",
    "Show only the new files": "Nur die neuen Dateien zeigen",
    "The old files stay on the disc, hidden, and still use space.":
        "Die alten Dateien bleiben verborgen auf der Disc und belegen weiter "
        "Platz.",
    "Cannot unmount the disc": "Disc lässt sich nicht aushängen",
    "Unmount the disc?": "Disc aushängen?",
    "It is open at {where} and has to be unmounted before it can be "
    "written.":
        "Sie ist unter {where} eingehängt und muss vor dem Schreiben "
        "ausgehängt werden.",
    "Unmount": "Aushängen",
    "Preparing…": "Vorbereitung…",
    "The tray is locked.": "Die Lade ist verriegelt.",
    "Erasing the disc…": "Disc wird gelöscht…",
    "This can take many minutes. The tray is locked.":
        "Das kann viele Minuten dauern. Die Lade ist verriegelt.",
    "Test write finished": "Testschreiben abgeschlossen",
    "Nothing was written to the disc.":
        "Es wurde nichts auf die Disc geschrieben.",
    "Burned and verified": "Gebrannt und geprüft",
    "The disc holds exactly what was sent.":
        "Die Disc enthält genau das Gesendete.",
    "The details say what happened.": "Die Details sagen, was geschah.",
    "Verification failed: the disc does not hold what was sent.":
        "Prüfung fehlgeschlagen: Die Disc enthält nicht das Gesendete.",
    "Written, but the verification was cancelled.":
        "Geschrieben, aber die Prüfung wurde abgebrochen.",
    "Failed: {error}": "Fehlgeschlagen: {error}",
    # Disc
    "Insert a disc that can be written, then refresh.":
        "Legen Sie eine beschreibbare Disc ein und aktualisieren Sie.",
    "A {kind} cannot be written.": "Eine {kind} kann nicht beschrieben werden.",
    "This drive cannot write a {kind}.":
        "Dieses Laufwerk kann keine {kind} beschreiben.",
    "The {kind} is closed.": "Die {kind} ist abgeschlossen.",
    "A burn was interrupted on this disc; run `pyro close` first.":
        "Ein Brennvorgang auf dieser Disc wurde unterbrochen; führen Sie zuerst "
        "`pyro close` aus.",
    "The {kind} already holds data: an image needs a blank disc.":
        "Die {kind} enthält bereits Daten: Ein Abbild braucht eine leere Disc.",
    "It does not fit: {needed} MiB are needed and the {kind} has {free} "
    "MiB free.":
        "Es passt nicht: {needed} MiB werden benötigt und die {kind} hat {free} "
        "MiB frei.",
    "Blank {kind}, {free} free": "Leere {kind}, {free} frei",
    "{kind} in an unknown state": "{kind} in unbekanntem Zustand",
    "Closed {kind}": "Abgeschlossene {kind}",
    "{kind} with files on it, which will be erased. It holds {free}":
        "{kind} mit Dateien, die gelöscht werden. Sie fasst {free}",
    "{kind} with files on it, {free} free":
        "{kind} mit Dateien, {free} frei",
    "under 1 min": "unter 1 Min.",
    "{minutes} min": "{minutes} Min.",
    # Fit
    "Keep this disc": "Diese Disc behalten",
    "Kept. Click to follow the files": "Behalten. Klicken, um den Dateien zu folgen",
    "{count} item": "{count} Element",
    "{count} items": "{count} Elemente",
    "counting…": "wird gezählt…",
    "{size} too big for a {name}.": "{size} zu groß für eine {name}.",
    "Room for {size} on a {name}.": "Platz für {size} auf einer {name}.",
    "Fits on a {name}, {size} free.": "Passt auf eine {name}, {size} frei.",
    "{kind} (kept)": "{kind} (behalten)",
    # Speeds
    "Slowest, the safest choice.": "Langsamste, die sicherste Wahl.",
    "Faster speeds can leave more read errors on the disc.":
        "Höhere Geschwindigkeiten können mehr Lesefehler auf der Disc "
        "hinterlassen.",
    "The drive does not say what it offers, so 1x is asked for.":
        "Das Laufwerk nennt seine Geschwindigkeiten nicht, daher wird 1x "
        "angefordert.",
    # Tree
    "On the disc": "Auf der Disc",
    "Off the disc": "Nicht auf der Disc",
    "Partly on the disc": "Teilweise auf der Disc",
    "{ticked} of {total}": "{ticked} von {total}",
    # Hint
    "Drop files and folders here": "Dateien und Ordner hier ablegen",
    "Let go to add them": "Loslassen zum Hinzufügen",
    "A compilation or disc image is opened instead":
        "Eine Zusammenstellung oder ein Abbild wird stattdessen geöffnet",
    "or add them with": "oder hinzufügen mit",
    "and": "und",
    "above": "oben",
    # Grid
    "Back up": "Zurück",
    # Compilation errors
    "{name}: the name is not valid UTF-8":
        "{name}: Der Name ist kein gültiges UTF-8",
    "the whole file system cannot be added":
        "das ganze Dateisystem kann nicht hinzugefügt werden",
    "{name} is already on the disc": "{name} ist bereits auf der Disc",
    "no longer there: {names}": "nicht mehr vorhanden: {names}",
    "{path}: made by a newer gPyro": "{path}: von einem neueren gPyro erstellt",
    "{path}: not a compilation ({error})":
        "{path}: keine Zusammenstellung ({error})",
    "cannot read {folder}: {error}": "{folder} kann nicht gelesen werden: {error}",
    "problem":
        "Problem",
    "problems":
        "Probleme",
    "only on the disc":
        "nur auf der Disc",
    "of {size} checked":
        "von {size} geprüft",
    "The disc’s list of files":
        "Die Dateiliste der Disc",
    "{count} sectors from {first}":
        "{count} Sektoren ab {first}",
    "The disc is not readable":
        "Die Disc ist nicht lesbar",
    "1 file cannot be read back. Burn it to another disc.":
        "1 Datei lässt sich nicht zurücklesen. Brennen Sie sie auf eine andere Disc.",
    "{count} files cannot be read back. Burn them to another disc.":
        "{count} Dateien lassen sich nicht zurücklesen. Brennen Sie sie auf eine andere Disc.",
    "1 file is not as sent. Burn it to another disc.":
        "1 Datei ist nicht wie gesendet. Brennen Sie sie auf eine andere Disc.",
    "{count} files are not as sent. Burn them to another disc.":
        "{count} Dateien sind nicht wie gesendet. Brennen Sie sie auf eine andere Disc.",
    "The disc does not hold what was sent":
        "Die Disc enthält nicht, was gesendet wurde",
    "Recent":
        "Zuletzt verwendet",
    "on a {disc}":
        "auf einer {disc}",
    "too big for any disc":
        "zu groß für jede Disc",
}

FR = {
    "cannot be read":
        "illisible",
    "different":
        "différent",
    "missing":
        "absent",
    "Read at {speed} on average.":
        "Lu à {speed} en moyenne.",
    # Checking a disc
    "Check a disc…":
        "Vérifier un disque…",
    "Check disc":
        "Vérifier le disque",
    "Cancel check":
        "Annuler la vérification du disque",
    "Save list…":
        "Enregistrer la liste…",
    "Text files":
        "Fichiers texte",
    "{volume}. The disc is only read.":
        "{volume}. Le disque est seulement lu.",
    "Cannot check yet":
        "Vérification pas encore possible",
    "Ready to check":
        "Prêt à vérifier",
    "Insert the disc to check, then refresh.":
        "Insérez le disque à vérifier, puis actualisez.",
    "The disc is blank.":
        "Le disque est vierge.",
    "Checking the disc":
        "Vérification du disque",
    "Comparing it with {volume} on this computer.":
        "Comparaison avec {volume} sur cet ordinateur.",
    "The check was cancelled.":
        "La vérification a été annulée.",
    "The disc could not be checked":
        "Impossible de vérifier le disque",
    "The disc differs from {volume}":
        "Le disque diffère de {volume}",
    "The disc matches {volume}":
        "Le disque correspond à {volume}",
    "All {files} files are there and read the same.":
        "Les {files} fichiers sont tous là et identiques.",
    "{matching} of {files} files match.":
        "{matching} fichiers sur {files} correspondent.",
    "A check is running":
        "Une vérification est en cours",
    "Cannot check":
        "Vérification impossible",
    # Speed
    "speed":
        "vitesse",
    "written {speed}":
        "écrit à {speed}",
    "read back {speed}":
        "relu à {speed}",
    "{speed} chosen":
        "{speed} choisie",
    "Written at {write}, read back at {read}.":
        "Gravé à {write}, relu à {read}.",
    # pyro
    "is {version}":
        "est en version {version}",
    "does not tell its version":
        "n’indique pas sa version",
    "pyro {needed} or later is needed; {program} {found}":
        "pyro {needed} ou plus récent est requis ; {program} {found}",
    "cannot list the drives":
        "impossible de lister les lecteurs",
    "pyro stopped unexpectedly":
        "pyro s’est arrêté de façon inattendue",
    "Add files": "Ajouter des fichiers",
    "Add folders": "Ajouter des dossiers",
    "New": "Nouveau",
    "Open…": "Ouvrir…",
    "About gPyro": "À propos de gPyro",
    "Quit": "Quitter",
    "Back": "Retour",
    "Remove from the list (Delete)": "Retirer de la liste (Suppr)",
    "Save compilation (Ctrl+S)": "Enregistrer la compilation (Ctrl+S)",
    "Open": "Ouvrir",
    "Compilations and disc images": "Compilations et images disque",
    "Discard the changes?": "Abandonner les modifications ?",
    "The compilation has changes that are not saved.":
        "La compilation a des modifications non enregistrées.",
    "Discard": "Abandonner",
    "A burn is running": "Une gravure est en cours",
    "Wait for it to finish, or cancel it first.":
        "Attendez la fin, ou annulez-la d’abord.",
    "Language": "Langue",
    "Automatic (system language)": "Automatique (langue du système)",
    "Close": "Fermer",
    "Cancel": "Annuler",
    "Disc name": "Nom du disque",
    "Burn…": "Graver…",
    "Icon view": "Vue en icônes",
    "List view": "Vue en liste",
    "Compact view": "Vue compacte",
    "Not everything was added": "Tout n’a pas été ajouté",
    "Save compilation": "Enregistrer la compilation",
    "gPyro compilations": "Compilations gPyro",
    "Replace {name}?": "Remplacer {name} ?",
    "A compilation with this name is already there.":
        "Une compilation portant ce nom existe déjà.",
    "Replace": "Remplacer",
    "Cannot save": "Enregistrement impossible",
    "Cannot burn": "Gravure impossible",
    "Remove from the list?": "Retirer de la liste ?",
    "What you unticked or removed inside it is forgotten. Your files "
    "stay on this computer.":
        "Ce que vous y avez décoché ou retiré est oublié. Vos fichiers restent "
        "sur cet ordinateur.",
    "Remove": "Retirer",
    "All files": "Tous les fichiers",
    "Choose a drive…": "Choisir un lecteur…",
    "Standard (ISO 9660)": "Standard (ISO 9660)",
    "DVD (UDF 1.02)": "DVD (UDF 1.02)",
    "Blu-ray (UDF 2.50)": "Blu-ray (UDF 2.50)",
    "Newest (UDF 2.60)": "Le plus récent (UDF 2.60)",
    "already on the disc": "déjà sur le disque",
    "Details": "Détails",
    "Cancel burn": "Annuler la gravure",
    "Burn": "Graver",
    "Done": "Terminé",
    "Refresh": "Actualiser",
    "Drive": "Lecteur",
    "In the drive": "Dans le lecteur",
    "Speed": "Vitesse",
    "Disc format": "Format du disque",
    "Test write with the laser off": "Test d’écriture laser éteint",
    "Leave the disc open for more files":
        "Laisser le disque ouvert pour d’autres fichiers",
    "Chosen to suit the disc. The UDF formats add a UDF file system "
    "beside ISO 9660, over the same files.":
        "Choisi selon le disque. Les formats UDF ajoutent un système de "
        "fichiers UDF à côté d’ISO 9660, sur les mêmes fichiers.",
    "Erase and burn": "Effacer et graver",
    "The {kind} will be erased first.":
        "Le {kind} sera effacé d’abord.",
    "It only fits if the {kind} is erased first.":
        "Cela ne tient que si le {kind} est effacé d’abord.",
    "A {kind} needs no UDF: Standard is advised.":
        "Un {kind} n’a pas besoin d’UDF : Standard est conseillé.",
    "Suits the {kind} in the drive.":
        "Convient au {kind} dans le lecteur.",
    "Stopping…": "Arrêt en cours…",
    "The drive is being left in a safe state.":
        "Le lecteur est remis dans un état sûr.",
    "No optical drive found.": "Aucun lecteur optique trouvé.",
    "Cannot run pyro: {error}": "Impossible de lancer pyro : {error}",
    "Reading the disc…": "Lecture du disque…",
    "Cannot burn yet": "Gravure pas encore possible",
    "Ready to burn": "Prêt à graver",
    "Image: {path}": "Image : {path}",
    "It is verified after writing.": "Il est vérifié après l’écriture.",
    "The buffer is low: data is reaching the drive too slowly.":
        "Le tampon est bas : les données arrivent trop lentement au lecteur.",
    "Writing at {speed}": "Écriture à {speed}",
    "of {size} written": "sur {size} gravés",
    "of {size} verified": "sur {size} vérifiés",
    "left": "restant",
    "buffer": "tampon",
    "buffer low": "tampon bas",
    "Bad sectors: {count} from sector {first}.":
        "Secteurs défectueux : {count} à partir du secteur {first}.",
    "Verifying": "Vérification",
    "Comparing it with what was sent. Do not open the tray.":
        "Comparaison avec ce qui a été envoyé. N’ouvrez pas le tiroir.",
    "Cancel verification": "Annuler la vérification",
    "Waiting for your answer…": "En attente de votre réponse…",
    "Erase this disc?": "Effacer ce disque ?",
    "The files are then burned to it.":
        "Les fichiers y sont ensuite gravés.",
    "Write to the disc?": "Écrire sur le disque ?",
    "This disc already has files": "Ce disque contient déjà des fichiers",
    "The {kind} already holds files. What should happen to them?":
        "Le {kind} contient déjà des fichiers. Qu’en faire ?",
    "Keep the old files": "Conserver les anciens fichiers",
    "The disc shows old and new together. A new file replaces an old "
    "one with the same name.":
        "Le disque montre anciens et nouveaux ensemble. Un nouveau fichier "
        "remplace un ancien de même nom.",
    "Erase the disc first": "Effacer le disque d’abord",
    "The old files are gone for good. The whole disc is free again.":
        "Les anciens fichiers sont perdus pour de bon. Tout le disque est de "
        "nouveau libre.",
    "Show only the new files": "Ne montrer que les nouveaux fichiers",
    "The old files stay on the disc, hidden, and still use space.":
        "Les anciens fichiers restent sur le disque, cachés, et occupent "
        "toujours de la place.",
    "Cannot unmount the disc": "Impossible de démonter le disque",
    "Unmount the disc?": "Démonter le disque ?",
    "It is open at {where} and has to be unmounted before it can be "
    "written.":
        "Il est monté sur {where} et doit être démonté avant de pouvoir être "
        "écrit.",
    "Unmount": "Démonter",
    "Preparing…": "Préparation…",
    "The tray is locked.": "Le tiroir est verrouillé.",
    "Erasing the disc…": "Effacement du disque…",
    "This can take many minutes. The tray is locked.":
        "Cela peut prendre plusieurs minutes. Le tiroir est verrouillé.",
    "Test write finished": "Test d’écriture terminé",
    "Nothing was written to the disc.":
        "Rien n’a été écrit sur le disque.",
    "Burned and verified": "Gravé et vérifié",
    "The disc holds exactly what was sent.":
        "Le disque contient exactement ce qui a été envoyé.",
    "The details say what happened.": "Les détails disent ce qui s’est passé.",
    "Verification failed: the disc does not hold what was sent.":
        "Échec de la vérification : le disque ne contient pas ce qui a été "
        "envoyé.",
    "Written, but the verification was cancelled.":
        "Écrit, mais la vérification a été annulée.",
    "Failed: {error}": "Échec : {error}",
    "Insert a disc that can be written, then refresh.":
        "Insérez un disque inscriptible, puis actualisez.",
    "A {kind} cannot be written.": "Un {kind} ne peut pas être écrit.",
    "This drive cannot write a {kind}.":
        "Ce lecteur ne peut pas écrire de {kind}.",
    "The {kind} is closed.": "Le {kind} est fermé.",
    "A burn was interrupted on this disc; run `pyro close` first.":
        "Une gravure a été interrompue sur ce disque ; lancez d’abord "
        "`pyro close`.",
    "The {kind} already holds data: an image needs a blank disc.":
        "Le {kind} contient déjà des données : une image exige un disque vierge.",
    "It does not fit: {needed} MiB are needed and the {kind} has {free} "
    "MiB free.":
        "Cela ne tient pas : {needed} Mio sont nécessaires et le {kind} a "
        "{free} Mio libres.",
    "Blank {kind}, {free} free": "{kind} vierge, {free} libres",
    "{kind} in an unknown state": "{kind} dans un état inconnu",
    "Closed {kind}": "{kind} fermé",
    "{kind} with files on it, which will be erased. It holds {free}":
        "{kind} avec des fichiers, qui seront effacés. Il contient {free}",
    "{kind} with files on it, {free} free":
        "{kind} avec des fichiers, {free} libres",
    "under 1 min": "moins d’1 min",
    "{minutes} min": "{minutes} min",
    "Keep this disc": "Garder ce disque",
    "Kept. Click to follow the files": "Gardé. Cliquez pour suivre les fichiers",
    "{count} item": "{count} élément",
    "{count} items": "{count} éléments",
    "counting…": "comptage…",
    "{size} too big for a {name}.": "{size} de trop pour un {name}.",
    "Room for {size} on a {name}.": "De la place pour {size} sur un {name}.",
    "Fits on a {name}, {size} free.": "Tient sur un {name}, {size} libres.",
    "{kind} (kept)": "{kind} (gardé)",
    "Slowest, the safest choice.": "La plus lente, le choix le plus sûr.",
    "Faster speeds can leave more read errors on the disc.":
        "Des vitesses plus rapides peuvent laisser plus d’erreurs de lecture "
        "sur le disque.",
    "The drive does not say what it offers, so 1x is asked for.":
        "Le lecteur n’indique pas ce qu’il propose, donc 1x est demandé.",
    "On the disc": "Sur le disque",
    "Off the disc": "Hors du disque",
    "Partly on the disc": "En partie sur le disque",
    "{ticked} of {total}": "{ticked} sur {total}",
    "Drop files and folders here": "Déposez fichiers et dossiers ici",
    "Let go to add them": "Lâchez pour les ajouter",
    "A compilation or disc image is opened instead":
        "Une compilation ou une image disque est ouverte à la place",
    "or add them with": "ou ajoutez-les avec",
    "and": "et",
    "above": "ci-dessus",
    "Back up": "Remonter",
    "{name}: the name is not valid UTF-8":
        "{name} : le nom n’est pas de l’UTF-8 valide",
    "the whole file system cannot be added":
        "tout le système de fichiers ne peut pas être ajouté",
    "{name} is already on the disc": "{name} est déjà sur le disque",
    "no longer there: {names}": "n’existe plus : {names}",
    "{path}: made by a newer gPyro": "{path} : créé par un gPyro plus récent",
    "{path}: not a compilation ({error})":
        "{path} : pas une compilation ({error})",
    "cannot read {folder}: {error}": "impossible de lire {folder} : {error}",
    "problem":
        "problème",
    "problems":
        "problèmes",
    "only on the disc":
        "seulement sur le disque",
    "of {size} checked":
        "sur {size} vérifiés",
    "The disc’s list of files":
        "La liste des fichiers du disque",
    "{count} sectors from {first}":
        "{count} secteurs à partir de {first}",
    "The disc is not readable":
        "Le disque n’est pas lisible",
    "1 file cannot be read back. Burn it to another disc.":
        "1 fichier ne peut pas être relu. Gravez-le sur un autre disque.",
    "{count} files cannot be read back. Burn them to another disc.":
        "{count} fichiers ne peuvent pas être relus. Gravez-les sur un autre disque.",
    "1 file is not as sent. Burn it to another disc.":
        "1 fichier n’est pas conforme à l’envoi. Gravez-le sur un autre disque.",
    "{count} files are not as sent. Burn them to another disc.":
        "{count} fichiers ne sont pas conformes à l’envoi. Gravez-les sur un autre disque.",
    "The disc does not hold what was sent":
        "Le disque ne contient pas ce qui a été envoyé",
    "Recent":
        "Récents",
    "on a {disc}":
        "sur un {disc}",
    "too big for any disc":
        "trop grand pour tout disque",
}

RU = {
    "cannot be read":
        "не читается",
    "different":
        "отличается",
    "missing":
        "отсутствует",
    "Read at {speed} on average.":
        "Средняя скорость чтения: {speed}.",
    # Checking a disc
    "Check a disc…":
        "Проверить диск…",
    "Check disc":
        "Проверить диск",
    "Cancel check":
        "Отменить проверку диска",
    "Save list…":
        "Сохранить список…",
    "Text files":
        "Текстовые файлы",
    "{volume}. The disc is only read.":
        "{volume}. Диск только читается.",
    "Cannot check yet":
        "Пока нельзя проверить",
    "Ready to check":
        "Готово к проверке",
    "Insert the disc to check, then refresh.":
        "Вставьте проверяемый диск и обновите.",
    "The disc is blank.":
        "Диск чистый.",
    "Checking the disc":
        "Проверка диска",
    "Comparing it with {volume} on this computer.":
        "Сравнение с {volume} на этом компьютере.",
    "The check was cancelled.":
        "Проверка отменена.",
    "The disc could not be checked":
        "Не удалось проверить диск",
    "The disc differs from {volume}":
        "Диск отличается от {volume}",
    "The disc matches {volume}":
        "Диск совпадает с {volume}",
    "All {files} files are there and read the same.":
        "Все файлы на месте и совпадают: {files}.",
    "{matching} of {files} files match.":
        "Совпадают файлы: {matching} из {files}.",
    "A check is running":
        "Идёт проверка",
    "Cannot check":
        "Не удаётся проверить",
    # Speed
    "speed":
        "скорость",
    "written {speed}":
        "запись {speed}",
    "read back {speed}":
        "чтение {speed}",
    "{speed} chosen":
        "выбрано {speed}",
    "Written at {write}, read back at {read}.":
        "Записано на {write}, прочитано на {read}.",
    # pyro
    "is {version}":
        "имеет версию {version}",
    "does not tell its version":
        "не сообщает свою версию",
    "pyro {needed} or later is needed; {program} {found}":
        "нужен pyro {needed} или новее; {program} {found}",
    "cannot list the drives":
        "не удаётся получить список приводов",
    "pyro stopped unexpectedly":
        "pyro неожиданно завершился",
    "Add files": "Добавить файлы",
    "Add folders": "Добавить папки",
    "New": "Создать",
    "Open…": "Открыть…",
    "About gPyro": "О программе gPyro",
    "Quit": "Выход",
    "Back": "Назад",
    "Remove from the list (Delete)": "Убрать из списка (Delete)",
    "Save compilation (Ctrl+S)": "Сохранить подборку (Ctrl+S)",
    "Open": "Открыть",
    "Compilations and disc images": "Подборки и образы дисков",
    "Discard the changes?": "Отменить изменения?",
    "The compilation has changes that are not saved.":
        "В подборке есть несохранённые изменения.",
    "Discard": "Отменить",
    "A burn is running": "Идёт запись",
    "Wait for it to finish, or cancel it first.":
        "Дождитесь её завершения или сначала отмените её.",
    "Language": "Язык",
    "Automatic (system language)": "Автоматически (язык системы)",
    "Close": "Закрыть",
    "Cancel": "Отмена",
    "Disc name": "Имя диска",
    "Burn…": "Записать…",
    "Icon view": "Значки",
    "List view": "Список",
    "Compact view": "Компактный вид",
    "Not everything was added": "Добавлено не всё",
    "Save compilation": "Сохранить подборку",
    "gPyro compilations": "Подборки gPyro",
    "Replace {name}?": "Заменить {name}?",
    "A compilation with this name is already there.":
        "Подборка с таким именем уже существует.",
    "Replace": "Заменить",
    "Cannot save": "Не удаётся сохранить",
    "Cannot burn": "Не удаётся записать",
    "Remove from the list?": "Убрать из списка?",
    "What you unticked or removed inside it is forgotten. Your files "
    "stay on this computer.":
        "Снятые галочки и удалённое внутри будут забыты. Ваши файлы останутся "
        "на этом компьютере.",
    "Remove": "Убрать",
    "All files": "Все файлы",
    "Choose a drive…": "Выберите привод…",
    "Standard (ISO 9660)": "Стандартный (ISO 9660)",
    "DVD (UDF 1.02)": "DVD (UDF 1.02)",
    "Blu-ray (UDF 2.50)": "Blu-ray (UDF 2.50)",
    "Newest (UDF 2.60)": "Новейший (UDF 2.60)",
    "already on the disc": "уже на диске",
    "Details": "Подробности",
    "Cancel burn": "Отменить запись",
    "Burn": "Записать",
    "Done": "Готово",
    "Refresh": "Обновить",
    "Drive": "Привод",
    "In the drive": "В приводе",
    "Speed": "Скорость",
    "Disc format": "Формат диска",
    "Test write with the laser off": "Тест записи с выключенным лазером",
    "Leave the disc open for more files":
        "Оставить диск открытым для новых файлов",
    "Chosen to suit the disc. The UDF formats add a UDF file system "
    "beside ISO 9660, over the same files.":
        "Выбрано под диск. Форматы UDF добавляют файловую систему UDF рядом с "
        "ISO 9660 поверх тех же файлов.",
    "Erase and burn": "Стереть и записать",
    "The {kind} will be erased first.":
        "Сначала будет стёрт диск {kind}.",
    "It only fits if the {kind} is erased first.":
        "Поместится, только если сначала стереть диск {kind}.",
    "A {kind} needs no UDF: Standard is advised.":
        "Диску {kind} не нужен UDF: рекомендуется Стандартный.",
    "Suits the {kind} in the drive.":
        "Подходит диску {kind} в приводе.",
    "Stopping…": "Остановка…",
    "The drive is being left in a safe state.":
        "Привод приводится в безопасное состояние.",
    "No optical drive found.": "Оптический привод не найден.",
    "Cannot run pyro: {error}": "Не удаётся запустить pyro: {error}",
    "Reading the disc…": "Чтение диска…",
    "Cannot burn yet": "Пока нельзя записать",
    "Ready to burn": "Готово к записи",
    "Image: {path}": "Образ: {path}",
    "It is verified after writing.": "После записи выполняется проверка.",
    "The buffer is low: data is reaching the drive too slowly.":
        "Буфер мал: данные поступают в привод слишком медленно.",
    "Writing at {speed}": "Запись на {speed}",
    "of {size} written": "из {size} записано",
    "of {size} verified": "из {size} проверено",
    "left": "осталось",
    "buffer": "буфер",
    "buffer low": "буфер мал",
    "Bad sectors: {count} from sector {first}.":
        "Плохие секторы: {count} начиная с сектора {first}.",
    "Verifying": "Проверка",
    "Comparing it with what was sent. Do not open the tray.":
        "Сравнение с отправленным. Не открывайте лоток.",
    "Cancel verification": "Отменить проверку",
    "Waiting for your answer…": "Ожидание вашего ответа…",
    "Erase this disc?": "Стереть этот диск?",
    "The files are then burned to it.":
        "После этого на него записываются файлы.",
    "Write to the disc?": "Записать на диск?",
    "This disc already has files": "На диске уже есть файлы",
    "The {kind} already holds files. What should happen to them?":
        "Диск {kind} уже содержит файлы. Что с ними сделать?",
    "Keep the old files": "Сохранить старые файлы",
    "The disc shows old and new together. A new file replaces an old "
    "one with the same name.":
        "На диске видны старые и новые вместе. Новый файл заменяет старый с тем "
        "же именем.",
    "Erase the disc first": "Сначала стереть диск",
    "The old files are gone for good. The whole disc is free again.":
        "Старые файлы исчезнут навсегда. Весь диск снова свободен.",
    "Show only the new files": "Показать только новые файлы",
    "The old files stay on the disc, hidden, and still use space.":
        "Старые файлы остаются на диске скрытыми и по-прежнему занимают место.",
    "Cannot unmount the disc": "Не удаётся отмонтировать диск",
    "Unmount the disc?": "Отмонтировать диск?",
    "It is open at {where} and has to be unmounted before it can be "
    "written.":
        "Он смонтирован в {where} и должен быть отмонтирован перед записью.",
    "Unmount": "Отмонтировать",
    "Preparing…": "Подготовка…",
    "The tray is locked.": "Лоток заблокирован.",
    "Erasing the disc…": "Стирание диска…",
    "This can take many minutes. The tray is locked.":
        "Это может занять много минут. Лоток заблокирован.",
    "Test write finished": "Тест записи завершён",
    "Nothing was written to the disc.":
        "На диск ничего не записано.",
    "Burned and verified": "Записано и проверено",
    "The disc holds exactly what was sent.":
        "На диске ровно то, что было отправлено.",
    "The details say what happened.": "Подробности объясняют, что произошло.",
    "Verification failed: the disc does not hold what was sent.":
        "Проверка не пройдена: на диске не то, что было отправлено.",
    "Written, but the verification was cancelled.":
        "Записано, но проверка была отменена.",
    "Failed: {error}": "Сбой: {error}",
    "Insert a disc that can be written, then refresh.":
        "Вставьте записываемый диск и обновите.",
    "A {kind} cannot be written.": "Диск {kind} записать нельзя.",
    "This drive cannot write a {kind}.":
        "Этот привод не может записать диск {kind}.",
    "The {kind} is closed.": "Диск {kind} закрыт.",
    "A burn was interrupted on this disc; run `pyro close` first.":
        "Запись на этот диск была прервана; сначала выполните `pyro close`.",
    "The {kind} already holds data: an image needs a blank disc.":
        "Диск {kind} уже содержит данные: для образа нужен чистый диск.",
    "It does not fit: {needed} MiB are needed and the {kind} has {free} "
    "MiB free.":
        "Не помещается: нужно {needed} МиБ, а на диске {kind} свободно {free} "
        "МиБ.",
    "Blank {kind}, {free} free": "Чистый {kind}, свободно {free}",
    "{kind} in an unknown state": "{kind} в неизвестном состоянии",
    "Closed {kind}": "Закрытый {kind}",
    "{kind} with files on it, which will be erased. It holds {free}":
        "{kind} с файлами, которые будут стёрты. Вмещает {free}",
    "{kind} with files on it, {free} free":
        "{kind} с файлами, свободно {free}",
    "under 1 min": "менее 1 мин",
    "{minutes} min": "{minutes} мин",
    "Keep this disc": "Оставить этот диск",
    "Kept. Click to follow the files": "Закреплён. Нажмите, чтобы следовать за файлами",
    "{count} item": "Элементов: {count}",
    "{count} items": "Элементов: {count}",
    "counting…": "подсчёт…",
    "{size} too big for a {name}.": "{size} лишних для {name}.",
    "Room for {size} on a {name}.": "На {name} место для {size}.",
    "Fits on a {name}, {size} free.": "Помещается на {name}, свободно {size}.",
    "{kind} (kept)": "{kind} (закреплён)",
    "Slowest, the safest choice.": "Самая медленная — самый надёжный выбор.",
    "Faster speeds can leave more read errors on the disc.":
        "Более высокие скорости могут оставить на диске больше ошибок чтения.",
    "The drive does not say what it offers, so 1x is asked for.":
        "Привод не сообщает свои скорости, поэтому запрошена 1x.",
    "On the disc": "На диске",
    "Off the disc": "Не на диске",
    "Partly on the disc": "Частично на диске",
    "{ticked} of {total}": "{ticked} из {total}",
    "Drop files and folders here": "Перетащите файлы и папки сюда",
    "Let go to add them": "Отпустите, чтобы добавить",
    "A compilation or disc image is opened instead":
        "Вместо этого откроется подборка или образ диска",
    "or add them with": "или добавьте их через",
    "and": "и",
    "above": "выше",
    "Back up": "Вверх",
    "{name}: the name is not valid UTF-8":
        "{name}: имя не является допустимым UTF-8",
    "the whole file system cannot be added":
        "нельзя добавить всю файловую систему",
    "{name} is already on the disc": "{name} уже на диске",
    "no longer there: {names}": "больше нет: {names}",
    "{path}: made by a newer gPyro": "{path}: создано более новым gPyro",
    "{path}: not a compilation ({error})":
        "{path}: не подборка ({error})",
    "cannot read {folder}: {error}": "не удаётся прочитать {folder}: {error}",
    "problem":
        "проблема",
    "problems":
        "проблемы",
    "only on the disc":
        "только на диске",
    "of {size} checked":
        "из {size} проверено",
    "The disc’s list of files":
        "Список файлов на диске",
    "{count} sectors from {first}":
        "Секторы: {count} начиная с {first}",
    "The disc is not readable":
        "Диск не читается",
    "1 file cannot be read back. Burn it to another disc.":
        "1 файл не читается. Запишите его на другой диск.",
    "{count} files cannot be read back. Burn them to another disc.":
        "Не читаются файлы: {count}. Запишите их на другой диск.",
    "1 file is not as sent. Burn it to another disc.":
        "1 файл отличается от отправленного. Запишите его на другой диск.",
    "{count} files are not as sent. Burn them to another disc.":
        "Отличаются от отправленного файлы: {count}. Запишите их на другой диск.",
    "The disc does not hold what was sent":
        "На диске не то, что было отправлено",
    "Recent":
        "Недавние",
    "on a {disc}":
        "на {disc}",
    "too big for any disc":
        "не помещается ни на один диск",
}

BG = {
    "cannot be read":
        "не се чете",
    "different":
        "различен",
    "missing":
        "липсва",
    "Read at {speed} on average.":
        "Средна скорост на четене: {speed}.",
    # Checking a disc
    "Check a disc…":
        "Проверка на диск…",
    "Check disc":
        "Проверка на диска",
    "Cancel check":
        "Отмяна на проверката на диска",
    "Save list…":
        "Запазване на списъка…",
    "Text files":
        "Текстови файлове",
    "{volume}. The disc is only read.":
        "{volume}. Дискът само се чете.",
    "Cannot check yet":
        "Още не може да се проверява",
    "Ready to check":
        "Готов за проверка",
    "Insert the disc to check, then refresh.":
        "Поставете диска за проверка и опреснете.",
    "The disc is blank.":
        "Дискът е празен.",
    "Checking the disc":
        "Проверка на диска",
    "Comparing it with {volume} on this computer.":
        "Сравнение с {volume} на този компютър.",
    "The check was cancelled.":
        "Проверката беше отменена.",
    "The disc could not be checked":
        "Дискът не можа да се провери",
    "The disc differs from {volume}":
        "Дискът се различава от {volume}",
    "The disc matches {volume}":
        "Дискът съвпада с {volume}",
    "All {files} files are there and read the same.":
        "Всички файлове са налице и съвпадат: {files}.",
    "{matching} of {files} files match.":
        "Съвпадащи файлове: {matching} от {files}.",
    "A check is running":
        "Тече проверка",
    "Cannot check":
        "Проверката е невъзможна",
    # Speed
    "speed":
        "скорост",
    "written {speed}":
        "запис {speed}",
    "read back {speed}":
        "четене {speed}",
    "{speed} chosen":
        "избрана {speed}",
    "Written at {write}, read back at {read}.":
        "Записано при {write}, прочетено при {read}.",
    # pyro
    "is {version}":
        "е версия {version}",
    "does not tell its version":
        "не съобщава версията си",
    "pyro {needed} or later is needed; {program} {found}":
        "нужен е pyro {needed} или по-нов; {program} {found}",
    "cannot list the drives":
        "устройствата не могат да се изброят",
    "pyro stopped unexpectedly":
        "pyro спря неочаквано",
    "Add files": "Добавяне на файлове",
    "Add folders": "Добавяне на папки",
    "New": "Нов",
    "Open…": "Отваряне…",
    "About gPyro": "Относно gPyro",
    "Quit": "Изход",
    "Back": "Назад",
    "Remove from the list (Delete)": "Премахване от списъка (Delete)",
    "Save compilation (Ctrl+S)": "Запазване на компилацията (Ctrl+S)",
    "Open": "Отваряне",
    "Compilations and disc images": "Компилации и образи на дискове",
    "Discard the changes?": "Да се отхвърлят ли промените?",
    "The compilation has changes that are not saved.":
        "Компилацията има незапазени промени.",
    "Discard": "Отхвърляне",
    "A burn is running": "Тече запис",
    "Wait for it to finish, or cancel it first.":
        "Изчакайте да завърши или първо го отменете.",
    "Language": "Език",
    "Automatic (system language)": "Автоматично (език на системата)",
    "Close": "Затваряне",
    "Cancel": "Отказ",
    "Disc name": "Име на диска",
    "Burn…": "Запис…",
    "Icon view": "Икони",
    "List view": "Списък",
    "Compact view": "Компактен изглед",
    "Not everything was added": "Не всичко беше добавено",
    "Save compilation": "Запазване на компилацията",
    "gPyro compilations": "Компилации на gPyro",
    "Replace {name}?": "Да се замени ли {name}?",
    "A compilation with this name is already there.":
        "Вече има компилация с това име.",
    "Replace": "Замяна",
    "Cannot save": "Запазването е невъзможно",
    "Cannot burn": "Записът е невъзможен",
    "Remove from the list?": "Премахване от списъка?",
    "What you unticked or removed inside it is forgotten. Your files "
    "stay on this computer.":
        "Размаркираното или премахнатото в нея се забравя. Файловете ви остават "
        "на този компютър.",
    "Remove": "Премахване",
    "All files": "Всички файлове",
    "Choose a drive…": "Изберете устройство…",
    "Standard (ISO 9660)": "Стандартен (ISO 9660)",
    "DVD (UDF 1.02)": "DVD (UDF 1.02)",
    "Blu-ray (UDF 2.50)": "Blu-ray (UDF 2.50)",
    "Newest (UDF 2.60)": "Най-нов (UDF 2.60)",
    "already on the disc": "вече на диска",
    "Details": "Подробности",
    "Cancel burn": "Отмяна на записа",
    "Burn": "Запис",
    "Done": "Готово",
    "Refresh": "Опресняване",
    "Drive": "Устройство",
    "In the drive": "В устройството",
    "Speed": "Скорост",
    "Disc format": "Формат на диска",
    "Test write with the laser off": "Тестов запис с изключен лазер",
    "Leave the disc open for more files":
        "Оставяне на диска отворен за още файлове",
    "Chosen to suit the disc. The UDF formats add a UDF file system "
    "beside ISO 9660, over the same files.":
        "Избрано според диска. Форматите UDF добавят файлова система UDF до "
        "ISO 9660 върху същите файлове.",
    "Erase and burn": "Изтриване и запис",
    "The {kind} will be erased first.":
        "Дискът {kind} ще бъде изтрит първо.",
    "It only fits if the {kind} is erased first.":
        "Побира се само ако дискът {kind} бъде изтрит първо.",
    "A {kind} needs no UDF: Standard is advised.":
        "Дискът {kind} не се нуждае от UDF: препоръчва се Стандартен.",
    "Suits the {kind} in the drive.":
        "Подхожда на диска {kind} в устройството.",
    "Stopping…": "Спиране…",
    "The drive is being left in a safe state.":
        "Устройството се оставя в безопасно състояние.",
    "No optical drive found.": "Не е намерено оптично устройство.",
    "Cannot run pyro: {error}": "pyro не може да се стартира: {error}",
    "Reading the disc…": "Четене на диска…",
    "Cannot burn yet": "Още не може да се записва",
    "Ready to burn": "Готов за запис",
    "Image: {path}": "Образ: {path}",
    "It is verified after writing.": "Проверява се след записа.",
    "The buffer is low: data is reaching the drive too slowly.":
        "Буферът е нисък: данните стигат до устройството твърде бавно.",
    "Writing at {speed}": "Запис при {speed}",
    "of {size} written": "от {size} записани",
    "of {size} verified": "от {size} проверени",
    "left": "остават",
    "buffer": "буфер",
    "buffer low": "нисък буфер",
    "Bad sectors: {count} from sector {first}.":
        "Лоши сектори: {count} от сектор {first}.",
    "Verifying": "Проверка",
    "Comparing it with what was sent. Do not open the tray.":
        "Сравнение с изпратеното. Не отваряйте тавата.",
    "Cancel verification": "Отмяна на проверката",
    "Waiting for your answer…": "Изчакване на вашия отговор…",
    "Erase this disc?": "Да се изтрие ли този диск?",
    "The files are then burned to it.":
        "След това файловете се записват на него.",
    "Write to the disc?": "Запис на диска?",
    "This disc already has files": "Този диск вече има файлове",
    "The {kind} already holds files. What should happen to them?":
        "Дискът {kind} вече съдържа файлове. Какво да стане с тях?",
    "Keep the old files": "Запазване на старите файлове",
    "The disc shows old and new together. A new file replaces an old "
    "one with the same name.":
        "Дискът показва старите и новите заедно. Нов файл замества стар със "
        "същото име.",
    "Erase the disc first": "Първо изтриване на диска",
    "The old files are gone for good. The whole disc is free again.":
        "Старите файлове изчезват завинаги. Целият диск отново е свободен.",
    "Show only the new files": "Показване само на новите файлове",
    "The old files stay on the disc, hidden, and still use space.":
        "Старите файлове остават на диска, скрити, и пак заемат място.",
    "Cannot unmount the disc": "Дискът не може да се демонтира",
    "Unmount the disc?": "Демонтиране на диска?",
    "It is open at {where} and has to be unmounted before it can be "
    "written.":
        "Монтиран е в {where} и трябва да се демонтира, преди да може да се "
        "записва.",
    "Unmount": "Демонтиране",
    "Preparing…": "Подготовка…",
    "The tray is locked.": "Тавата е заключена.",
    "Erasing the disc…": "Изтриване на диска…",
    "This can take many minutes. The tray is locked.":
        "Това може да отнеме много минути. Тавата е заключена.",
    "Test write finished": "Тестовият запис завърши",
    "Nothing was written to the disc.":
        "На диска не беше записано нищо.",
    "Burned and verified": "Записано и проверено",
    "The disc holds exactly what was sent.":
        "Дискът съдържа точно изпратеното.",
    "The details say what happened.": "Подробностите казват какво се случи.",
    "Verification failed: the disc does not hold what was sent.":
        "Проверката е неуспешна: дискът не съдържа изпратеното.",
    "Written, but the verification was cancelled.":
        "Записано, но проверката беше отменена.",
    "Failed: {error}": "Неуспех: {error}",
    "Insert a disc that can be written, then refresh.":
        "Поставете записваем диск и опреснете.",
    "A {kind} cannot be written.": "Дискът {kind} не може да се записва.",
    "This drive cannot write a {kind}.":
        "Това устройство не може да записва диск {kind}.",
    "The {kind} is closed.": "Дискът {kind} е затворен.",
    "A burn was interrupted on this disc; run `pyro close` first.":
        "Запис на този диск беше прекъснат; първо изпълнете `pyro close`.",
    "The {kind} already holds data: an image needs a blank disc.":
        "Дискът {kind} вече съдържа данни: за образ е нужен празен диск.",
    "It does not fit: {needed} MiB are needed and the {kind} has {free} "
    "MiB free.":
        "Не се побира: нужни са {needed} MiB, а дискът {kind} има {free} MiB "
        "свободни.",
    "Blank {kind}, {free} free": "Празен {kind}, {free} свободни",
    "{kind} in an unknown state": "{kind} в неизвестно състояние",
    "Closed {kind}": "Затворен {kind}",
    "{kind} with files on it, which will be erased. It holds {free}":
        "{kind} с файлове, които ще бъдат изтрити. Побира {free}",
    "{kind} with files on it, {free} free":
        "{kind} с файлове, {free} свободни",
    "under 1 min": "под 1 мин",
    "{minutes} min": "{minutes} мин",
    "Keep this disc": "Запазване на този диск",
    "Kept. Click to follow the files": "Запазен. Натиснете, за да следвате файловете",
    "{count} item": "{count} обект",
    "{count} items": "{count} обекта",
    "counting…": "преброяване…",
    "{size} too big for a {name}.": "{size} в повече за {name}.",
    "Room for {size} on a {name}.": "Място за {size} на {name}.",
    "Fits on a {name}, {size} free.": "Побира се на {name}, {size} свободни.",
    "{kind} (kept)": "{kind} (запазен)",
    "Slowest, the safest choice.": "Най-бавната — най-сигурният избор.",
    "Faster speeds can leave more read errors on the disc.":
        "По-високите скорости може да оставят повече грешки при четене на диска.",
    "The drive does not say what it offers, so 1x is asked for.":
        "Устройството не съобщава скоростите си, затова се иска 1x.",
    "On the disc": "На диска",
    "Off the disc": "Извън диска",
    "Partly on the disc": "Частично на диска",
    "{ticked} of {total}": "{ticked} от {total}",
    "Drop files and folders here": "Пуснете файлове и папки тук",
    "Let go to add them": "Пуснете, за да ги добавите",
    "A compilation or disc image is opened instead":
        "Вместо това се отваря компилация или образ на диск",
    "or add them with": "или ги добавете с",
    "and": "и",
    "above": "горе",
    "Back up": "Нагоре",
    "{name}: the name is not valid UTF-8":
        "{name}: името не е валиден UTF-8",
    "the whole file system cannot be added":
        "цялата файлова система не може да се добави",
    "{name} is already on the disc": "{name} вече е на диска",
    "no longer there: {names}": "вече ги няма: {names}",
    "{path}: made by a newer gPyro": "{path}: създадено от по-нов gPyro",
    "{path}: not a compilation ({error})":
        "{path}: не е компилация ({error})",
    "cannot read {folder}: {error}": "{folder} не може да се прочете: {error}",
    "problem":
        "проблем",
    "problems":
        "проблема",
    "only on the disc":
        "само на диска",
    "of {size} checked":
        "от {size} проверени",
    "The disc’s list of files":
        "Списъкът с файлове на диска",
    "{count} sectors from {first}":
        "{count} сектора от {first}",
    "The disc is not readable":
        "Дискът не се чете",
    "1 file cannot be read back. Burn it to another disc.":
        "1 файл не може да бъде прочетен. Запишете го на друг диск.",
    "{count} files cannot be read back. Burn them to another disc.":
        "{count} файла не могат да бъдат прочетени. Запишете ги на друг диск.",
    "1 file is not as sent. Burn it to another disc.":
        "1 файл не е такъв, какъвто беше изпратен. Запишете го на друг диск.",
    "{count} files are not as sent. Burn them to another disc.":
        "{count} файла не са такива, каквито бяха изпратени. Запишете ги на друг диск.",
    "The disc does not hold what was sent":
        "Дискът не съдържа изпратеното",
    "Recent":
        "Скорошни",
    "on a {disc}":
        "на {disc}",
    "too big for any disc":
        "не се побира на нито един диск",
}

CATALOGS = {"de": DE, "fr": FR, "ru": RU, "bg": BG}
