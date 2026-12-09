# OpenMQB

Programma gratuito per Windows per le auto del gruppo VW su piattaforma **MQB / MQB Evo** (Golf 8, Octavia IV,
Leon IV, A3 8Y e simili). Fa quattro cose in un'unica interfaccia, che si usa dal browser:

| Scheda | Cosa fa |
|---|---|
| **Diagnosi** (presa OBD) | cerca le centraline, legge identificazione e codici guasto, cancella i guasti, legge e scrive la **codifica** e qualsiasi **DID** (adattamenti), con **backup automatico** e ripristino |
| **Dati live** | traffico CAN in tempo reale con i **nomi dei messaggi e dei segnali** (velocità, giri, angolo volante, freno, frecce, porte…), valori convertiti in unità reali, **grafici** |
| **Reverse engineering** | registra più catture a riposo e più catture durante un'azione, le confronta, propone i bit candidati e li **salva nel database** con un clic |
| **Database** | ricerca tra circa 1200 segnali, **export DBC** per SavvyCAN, CANoe e altri strumenti |

> **Versione 0.2, da provare.** Finora è stato provato solo con il simulatore incluso, non su un'auto vera.
> Leggi [GUIDA_TESTER.md](GUIDA_TESTER.md) prima di collegarlo alla tua auto.

## Sicurezza

- **Scrittura disattivata di default.** Per scrivere codifiche o DID bisogna impostare `allow_write: true` in `config.yaml`.
- **Prima di ogni scrittura** il valore attuale viene salvato in `backups/`, insieme a codice ricambio, versione
  software e telaio. **Dopo la scrittura** il valore viene riletto e confrontato.
- **Conferma esplicita**: per ogni scrittura bisogna digitare `SCRIVI`.
- **Ripristino**: con un clic da *Diagnosi → Backup*. Il programma controlla che il codice ricambio della centralina
  sia lo stesso del backup.
- **SFD**: le centraline protette rifiutano la scrittura e il programma spiega il motivo. OpenMQB **non aggira** l'SFD né
  altri accessi protetti: serve lo sblocco ufficiale, per esempio tramite OBDeleven, VCDS o ODIS.
- **Modalità solo ascolto** (`mode: listen`) per i bus interni: il programma non trasmette niente. Lo impedisce sia
  l'adattatore sia il software.

## Hardware

| Cosa | Consiglio | Note |
|---|---|---|
| Adattatore | **PEAK PCAN-USB FD** | driver Windows ufficiali, modalità solo ascolto via hardware. Il modello **FD** serve per i bus interni delle MQB Evo, che usano CAN FD (messaggi fino a 64 byte) |
| Alternativa economica | CANable 2.0 (firmware slcan) | solo CAN classico: va bene per la diagnosi OBD, non per i bus CAN FD |
| Cavo OBD | OBD-II → DB9 compatibile PEAK | pin 6 = CAN-H, pin 14 = CAN-L, pin 4/5 = massa |
| Bus interni | cablaggio a Y per il gateway J533 | per ascoltare i bus dietro il gateway senza tagliare fili |

## Installazione su Windows

Serve **Python 3.11 o più recente** da python.org (durante l'installazione spunta *Add Python to PATH*),
più i **driver PEAK** ("PEAK-System Driver Setup" da peak-system.com) se usi un adattatore PCAN.

- **`Avvia simulatore.bat`**: prova tutto senza auto né adattatore
- **`Avvia OpenMQB.bat`**: uso normale
- **`Crea EXE.bat`**: crea `dist\OpenMQB\OpenMQB.exe`, che non ha più bisogno di Python

Il primo avvio richiede qualche minuto e internet. Poi il browser si apre da solo su http://127.0.0.1:8000.
Per uscire chiudi la finestra nera. Windows Defender potrebbe avvisarti perché l'eseguibile non è firmato.

Da riga di comando:

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m openmqb --sim          :: simulatore
python -m openmqb                :: interfaccia web
python -m openmqb scan           :: centraline presenti
python -m openmqb info 19        :: identificazione del gateway
python -m openmqb dtc            :: codici guasto di tutte le centraline
python -m openmqb sniff          :: traffico CAN nel terminale
```

## Configurazione (`config.yaml`)

| Voce | Valore |
|---|---|
| `interface.type` | `pcan`, `slcan` o `virtual` |
| `interface.channel` | `PCAN_USBBUS1` oppure la porta COM per slcan |
| `interface.fd` | `false` per la presa OBD, `true` per ascoltare i bus CAN FD |
| `mode` | `diag` (presa OBD, il programma trasmette) oppure `listen` (bus interni, solo ascolto) |
| `bus` | bus a cui sei collegato, per dare un nome ai messaggi (oggi `ext`) |
| `diagnostics.allow_write` | `false` di default |

## Database

```
db/mqb_evo/ecus.yml               centraline e ID CAN di diagnosi
db/mqb_evo/dids.yml               identificatori UDS letti
db/mqb_evo/buses.yml              bus del veicolo
db/mqb_evo/buses/<bus>/<ID>.yml   un messaggio per file, con i suoi segnali
```

I messaggi del bus `ext` vengono da [opendbc](https://github.com/commaai/opendbc) (comma.ai, licenza MIT,
vedi `db/mqb_evo/licenses/`). Sono quelli osservati sulle MQB Evo dal connettore della telecamera di assistenza.
I nomi dei segnali sono quelli VW, in tedesco; i principali hanno anche una descrizione in italiano.
Tutto è segnato `verified: false` finché qualcuno non lo conferma su un'auto vera.

Il formato è ispirato a [PSA-RE](https://github.com/prototux/PSA-RE): YAML leggibile, un file per messaggio.
La posizione dei segnali segue i DBC: `start` e `length` in bit, `byte_order: little_endian` (Intel, il caso
normale sulle VW). Il confronto delle catture usa la notazione `byte.bit` (byte da 1, bit da 0 a 7):
byte *b* e bit *k* corrispondono a `start = (b−1)×8 + k`.

Per aggiornare dal DBC originale:

```bat
python tools\import_dbc.py vw_mqbevo.dbc --bus ext --source "opendbc (vw_mqbevo.dbc, MIT)"
```

L'importazione non sovrascrive i messaggi verificati (`verified: true`) né quelli modificati a mano.

## Segnalare un bug

Allega il file `logs\openmqb.log`, che contiene tutte le richieste diagnostiche. Descrivi auto, anno, adattatore,
cosa hai fatto e cosa è successo. Il modello è in [GUIDA_TESTER.md](GUIDA_TESTER.md).

## Test

```bat
pip install -r requirements-dev.txt
python -m pytest
```

## Licenze e marchi

Il database incluso deriva in parte da opendbc (MIT). VW, Skoda, Seat, Cupra e Audi sono marchi dei rispettivi
proprietari: OpenMQB è un progetto indipendente, non collegato né approvato dal gruppo Volkswagen.
