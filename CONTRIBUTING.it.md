# Contribuire a OpenMQB

🇬🇧 [English](CONTRIBUTING.md) · 🇮🇹 Italiano. Le issue e le pull request si possono scrivere in italiano o in inglese.

Grazie per voler aiutare! OpenMQB è stato creato da **Pirrotto** ed è open source (licenza GPL-3.0).
Ogni modifica passa da una **pull request** e viene inserita solo dopo l'approvazione del manutentore.

## Segnalazioni

Bug, idee e verifiche dei segnali si segnalano **solo su GitHub**, nella sezione
[Issues](https://github.com/Pirrotto/openmqb/issues), usando i modelli proposti.
Non verranno seguite le segnalazioni arrivate per altre strade (gruppi, messaggi privati, email): così tutti
vedono cosa è già noto e cosa è già stato risolto.

**Non pubblicare il numero di telaio (VIN) completo** nei log, negli screenshot o nei file di backup (anche la cartella `backups/` lo contiene): sostituiscilo prima con `XXXXX`.

## Pull request

1. Fai un fork del repository e crea un branch (`git checkout -b correzione-qualcosa`)
2. Fai la modifica e controlla che i test passino: `pip install -r requirements-dev.txt` e poi `python -m pytest`
3. Provala con il simulatore: `python -m openmqb --sim`
4. Apri la pull request compilando il modello, compresa la casella dell'accordo qui sotto

Si accettano volentieri:

- **segnali verificati** su un'auto vera (indica modello, anno e come l'hai verificato)
- **nuovi segnali** trovati con il reverse engineering
- **ID diagnostici** delle centraline confermati
- **codifiche provate** per il [database delle codifiche](codings/), solo quelle che hai provato tu
- correzioni, traduzioni, miglioramenti dell'interfaccia e della documentazione

Non si accettano:

- **dati proprietari** copiati da ODX, ODIS, VCDS, ElsaPro, ETKA o simili
- funzioni per **aggirare SFD**, immobilizzatore o altre protezioni, per **modificare il contachilometri** o per
  programmare chiavi o centraline (flash)

### Stile

- Codice Python leggibile, commenti e messaggi per l'utente in italiano
- Nel database: nomi dei segnali come nella fonte; `label.it` per la descrizione in italiano; `verified: true`
  solo se verificato su un'auto vera

## Accordo per i contributori (CLA)

Aprendo una pull request, o inviando una segnalazione "Tested coding", e spuntando la casella dell'accordo, dichiari che:

1. il contributo è opera tua, oppure hai il diritto di inviarlo, e non contiene materiale coperto da diritti di terzi
   incompatibili con questo accordo;
2. il contributo viene pubblicato nel progetto con la licenza **GPL-3.0**, tranne i contributi al database delle
   codifiche (cartella `codings/` e segnalazioni "Tested coding"), pubblicati con la licenza **CC BY-NC-SA 4.0**;
3. concedi a **Pirrotto**, autore e manutentore di OpenMQB, una licenza perpetua, mondiale, gratuita, non esclusiva
   e irrevocabile per usare, modificare, distribuire e **concedere in licenza il tuo contributo anche con licenze
   diverse dalla GPL-3.0 e dalla CC BY-NC-SA 4.0**, comprese licenze commerciali;
4. mantieni tutti i diritti sul tuo contributo: puoi continuare a usarlo come vuoi.

Il punto 3 serve perché l'autore possa, in futuro, offrire anche una versione commerciale del programma accanto
a quella open source, che resta disponibile con la licenza GPL-3.0.
