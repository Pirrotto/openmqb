# Octavia Lab

Un unico strumento per la Skoda Octavia IV (piattaforma VW **MQB Evo**) che fa tre cose:

1. **Diagnosi** via presa OBD: cerca le centraline, legge l'identificazione (codice ricambio, software, VIN, codifica) e i codici guasto, cancella i codici guasto
2. **Dati live**: mostra il traffico CAN in tempo reale, evidenzia i byte che cambiano
3. **Reverse engineering**: registra una cattura a riposo e una durante un'azione (freno, frecce...), le confronta e indica quali bit sono cambiati

Tutto passa da un **database YAML** (`db/mqb_evo/`) ispirato al formato DBMUXEv di [PSA-RE](https://github.com/prototux/PSA-RE).

> **Stato: fase 1.** Il tool **non scrive** codifiche né adattamenti (arriveranno nella fase 4, con backup obbligatorio).
> L'unica operazione che modifica l'auto è la cancellazione dei codici guasto, che chiede conferma.

## Hardware

| Cosa | Consiglio | Note |
|---|---|---|
| Adattatore | **PEAK PCAN-USB FD** | driver Windows ufficiali, CAN FD, modalità solo ascolto via hardware. Funziona anche il PCAN-USB normale (senza FD) |
| Alternativa economica | CANable 2.0 con firmware slcan | solo CAN classico, niente CAN FD. Va bene per la diagnosi OBD |
| Cavo OBD | cavo OBD-II → DB9 compatibile PEAK | pin 6 = CAN-H, pin 14 = CAN-L, pin 4/5 = massa |
| Per i bus interni (dopo) | cablaggio a Y per il gateway J533 MQB | permette di ascoltare i bus dietro il gateway senza tagliare fili |

## Installazione su Windows

Serve **Python 3.11 o più recente** da python.org (durante l'installazione spunta *Add Python to PATH*),
più i **driver PEAK** ("PEAK-System Driver Setup" da peak-system.com) quando avrai l'adattatore.

### Il modo più semplice: doppio clic

- **`Avvia simulatore.bat`**: prova il programma senza auto né adattatore
- **`Avvia Octavia Lab.bat`**: uso normale con l'adattatore collegato

Il primo avvio richiede qualche minuto e internet, perché scarica le librerie. Poi il browser si apre da solo su
http://127.0.0.1:8000. Per uscire chiudi la finestra nera.

### Creare l'eseguibile OctaviaLab.exe

Fai doppio clic su **`Crea EXE.bat`**: una volta sola, serve internet. Alla fine si apre la cartella
`dist\OctaviaLab` con:

- `OctaviaLab.exe`: il programma, che non ha più bisogno di Python
- `Octavia Lab - simulatore.bat`: avvio con l'auto simulata
- `config.yaml`, `db\`, `captures\`: configurazione, database e catture, modificabili

Puoi spostare quella cartella dove vuoi, per esempio sul desktop.
Windows Defender potrebbe avvisarti perché l'eseguibile non è firmato: è normale per i programmi creati in proprio.

### Da riga di comando (per sviluppare)

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m octavialab --sim
```

## Uso sull'auto

### Diagnosi (presa OBD)

1. In `config.yaml` lascia `mode: diag` e `type: pcan`
2. Collega l'adattatore alla presa OBD e **accendi il quadro** (il motore può restare spento)
3. Avvia l'interfaccia web con `python -m octavialab`, oppure usa la riga di comando:

Da riga di comando, con `OctaviaLab.exe` al posto di `python -m octavialab` se usi l'eseguibile:

```bat
python -m octavialab scan        :: centraline presenti
python -m octavialab info 19     :: identificazione del gateway
python -m octavialab dtc         :: codici guasto di tutte le centraline
python -m octavialab dtc 09      :: codici guasto della BCM
```

Dalla presa OBD si vede solo la diagnosi: il gateway non inoltra il traffico interno dell'auto.

### Dati live e reverse engineering (bus interni)

1. Collega l'adattatore al bus da studiare (cablaggio al gateway)
2. In `config.yaml` imposta **`mode: listen`**: il tool non trasmette niente. Lo garantisce sia la modalità solo ascolto dell'adattatore PCAN sia un blocco nel software
3. Scheda **Dati live**: premi "Azzera bit cambiati", fai un'azione e guarda cosa si accende
4. Scheda **Reverse engineering**: registra "riposo", poi "freno" premendo il freno più volte, poi confronta

Il confronto può mostrare anche falsi positivi, cioè segnali che variano lentamente (giri motore, temperature).
Ripeti con catture più lunghe e tieni solo i bit che compaiono ogni volta.

Le catture sono salvate in `captures/` nel formato candump (`.log`), leggibile anche da SavvyCAN.

## Database

- `db/mqb_evo/ecus.yml`: centraline con indirizzo VW e ID CAN di diagnosi
- `db/mqb_evo/dids.yml`: identificatori UDS letti

Gli ID CAN delle centraline sono quelli noti dalla comunità VW, segnati `verified: false`.
Quando li confermi sulla tua auto, mettili a `true`.

## Limiti da sapere

- **SFD (Schutz Fahrzeug Diagnose)**: sulle MQB Evo le centraline protette rifiutano la scrittura senza sblocco ufficiale VW. La lettura funziona. Questo tool non aggira l'SFD
- **CAN FD**: alcuni bus delle MQB Evo potrebbero usarlo. Va verificato prima di impostare `fd: true`
- Cancellare un codice guasto non ripara il guasto: annotalo prima

## Prossime fasi

2. Database dei frame e segnali in formato DBMUXEv, import dei DBC MQB di opendbc, decodifica live con nomi e unità
3. Dal confronto al database: salvare un segnale trovato con un clic, grafici dei segnali
4. Lettura e scrittura di codifiche e adattamenti, con backup automatico e ripristino

## Test

```bat
pip install -r requirements-dev.txt
python -m pytest
```
