# OpenMQB

**Diagnosi, codifiche, dati CAN live e reverse engineering per le auto del gruppo VW su piattaforma MQB e MQB Evo, in un unico programma gratuito e open source.**

![Stato: alpha](https://img.shields.io/badge/stato-alpha-orange)
![Licenza: GPL-3.0](https://img.shields.io/badge/licenza-GPL--3.0-blue)
![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB)

Creato da **[Pirrotto](https://github.com/Pirrotto)** · Open source con licenza [GPL-3.0](LICENSE)

🇬🇧 [English](README.md) · 🇮🇹 Italiano

> [!WARNING]
> **Versione alpha.** Tutte le funzioni sono state provate **solo con il simulatore incluso**, non ancora su
> un'auto vera. Usalo a tuo rischio, leggi la [guida per i tester](GUIDA_TESTER.md) e tieni la scrittura
> disattivata finché non hai provato la lettura. Il programma è fornito senza alcuna garanzia (vedi [LICENSE](LICENSE)).

---

## Cosa fa

OpenMQB è pensato per le auto del gruppo VW su piattaforma **MQB Evo** (Golf 8, Skoda Octavia IV, Seat/Cupra Leon IV,
Audi A3 8Y…) e **MQB** (Golf 7, Skoda Octavia III, Leon III, Audi A3 8V, Passat B8, Tiguan II…). La piattaforma si
sceglie in alto nell'interfaccia. Si usa dal browser, in italiano o in inglese (si sceglie in alto), e mette insieme quattro strumenti:

| | |
|---|---|
| 🔧 **Diagnosi** (presa OBD) | Ricerca delle centraline, identificazione (codice ricambio, software, telaio), codici guasto con stato, cancellazione dei guasti |
| ⚙️ **Codifiche e adattamenti** | Codifica lunga bit per bit, lettura e scrittura di qualsiasi DID, **backup automatico prima di ogni scrittura**, verifica e ripristino con un clic |
| 📈 **Dati live** | Traffico CAN in tempo reale con i nomi di messaggi e segnali (velocità, giri, angolo volante, freno, frecce, porte, temperature…), valori in unità reali, grafici |
| 🔍 **Reverse engineering** | Registra più catture a riposo e durante un'azione, le confronta, trova i bit giusti e li salva nel database |
| 🗂️ **Database** | Circa 1200 segnali MQB Evo e 1300 MQB, ricerca, **export DBC** per SavvyCAN, CANoe e altri strumenti |

| Diagnosi e codifica | Dati live e grafici |
|---|---|
| ![Codifica](docs/img/codifica.png) | ![Dati live](docs/img/dati-live.png) |
| **Reverse engineering** | **Database** |
| ![Reverse engineering](docs/img/reverse-engineering.png) | ![Database](docs/img/database.png) |

🎥 **Video dimostrativo**: [docs/openmqb-demo.mp4](docs/openmqb-demo.mp4) (2 minuti e mezzo, con l'auto simulata)

## Sicurezza

- **Scrittura disattivata di default**: per scrivere codifiche o DID bisogna attivarla apposta in `config.yaml`
- **Backup prima di ogni scrittura** in `backups/`, insieme a codice ricambio, versione software e telaio (nascondi il telaio prima di condividere un backup)
- **Verifica**: dopo la scrittura il valore viene riletto e confrontato
- **Conferma esplicita**: per ogni scrittura bisogna digitare `SCRIVI` (`WRITE` in inglese)
- **Ripristino** con un clic, solo sulla stessa centralina (stesso codice ricambio)
- **Solo ascolto** sui bus interni: il programma non trasmette niente. Lo impedisce sia l'adattatore sia il software
- **Nessun aggiramento di SFD**: le centraline protette rifiutano la scrittura e il programma spiega il motivo.
  Per sbloccarle serve lo sblocco ufficiale, per esempio tramite ODIS, OBDeleven o VCDS

## Cosa serve

| | Consiglio | Note |
|---|---|---|
| Computer | Windows 10 o 11 | Linux funziona da sorgente |
| Adattatore | **[PEAK PCAN-USB FD](https://www.peak-system.com/PCAN-USB-FD.365.0.html)** | Driver ufficiali, modalità solo ascolto via hardware. Il modello **FD** serve per i bus interni delle MQB Evo, che usano CAN FD |
| Alternativa economica | CANable 2.0 con firmware slcan | Solo CAN classico: va bene per la diagnosi OBD, non per i bus interni |
| Interfacce VAS | Interfacce **J2534 / PassThru**: VAS 5054A e VAS 6154 se il loro driver ha la parte J2534, Tactrix OpenPort, Mongoose, VCX… | Diagnosi, codifiche e reverse engineering sui bus CAN classici. Niente CAN FD (limite di J2534). **VAS 6154A: probabilmente non funziona**, perché il suo driver non risulta avere la parte J2534 (vedi sotto) |
| Cavo | OBD-II → DB9 compatibile PEAK | Pin 6 = CAN-H, pin 14 = CAN-L, pin 4/5 = massa |
| Bus interni (facoltativo) | Cablaggio a Y per il gateway J533 | Per i dati live, senza tagliare fili |

Per provare il programma **non serve niente**: c'è un simulatore incluso.

## Installazione

### Metodo 1: eseguibile (consigliato)

1. Scarica lo zip dalla pagina **[Releases](https://github.com/Pirrotto/openmqb/releases)**:
   - **`OpenMQB-windows-x64.zip`**: per PCAN, CANable e interfacce J2534 con driver a 64 bit (consigliato)
   - **`OpenMQB-windows-x86.zip`**: per le interfacce J2534 con driver a **32 bit** (per esempio alcune VAS)
2. Estrai lo zip dove vuoi, per esempio sul desktop
3. Installa il driver dell'adattatore:
   - **PEAK**: "PEAK-System Driver Setup" da peak-system.com
   - **VAS / J2534**: il driver dell'interfaccia, con la parte J2534 (PassThru)
4. Fai doppio clic su:
   - **`OpenMQB - simulatore.bat`** per provarlo senza auto
   - **`OpenMQB.exe`** per l'uso normale

Il browser si apre da solo su http://127.0.0.1:8000. Per uscire chiudi la finestra nera.
Windows Defender potrebbe avvisarti perché l'eseguibile non è firmato: clicca *Ulteriori informazioni → Esegui comunque*.

### Metodo 2: da sorgente

Serve [Python 3.11 o più recente](https://www.python.org/downloads/): durante l'installazione spunta *Add Python to PATH*.

Scarica il codice (*Code → Download ZIP*, oppure `git clone https://github.com/Pirrotto/openmqb.git`), poi fai
doppio clic su **`Avvia simulatore.bat`** o **`Avvia OpenMQB.bat`**. Il primo avvio richiede qualche minuto,
perché scarica le librerie.

`Crea EXE.bat` crea l'eseguibile in `dist\OpenMQB\`.

Da riga di comando, anche su Linux:

```bash
python -m venv .venv
.venv\Scripts\activate          # Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m openmqb --sim      # con il simulatore
python -m openmqb            # con l'adattatore
```

## Uso

### 1. Diagnosi e codifiche (presa OBD)

1. In `config.yaml`: `mode: diag` e il tipo di adattatore:
   - `type: pcan` per PEAK
   - `type: slcan` con `channel: COM5` (la tua porta) per CANable
   - `type: j2534` con `channel: VAS` per le interfacce VAS e le altre J2534 (vedi sotto)
2. Collega l'adattatore alla presa OBD e **accendi il quadro** (motore spento)
3. Scheda **Diagnosi → Cerca centraline**, poi apri una centralina:
   - **Identificazione**: codice ricambio, software, numero di serie, file ODX, codifica
   - **Codici guasto**: lettura e cancellazione, con conferma
   - **Codifica**: *Leggi codifica*, cambia i bit, *Scrivi codifica*
   - **DID / adattamenti**: lettura e scrittura di qualsiasi identificatore
   - **Backup**: elenco dei backup e ripristino

Per scrivere bisogna impostare `allow_write: true` in `config.yaml`.

Comandi da terminale:

```bat
OpenMQB.exe scan        :: centraline presenti
OpenMQB.exe info 19     :: identificazione del gateway
OpenMQB.exe dtc         :: codici guasto di tutte le centraline
OpenMQB.exe sniff       :: traffico CAN nel terminale
OpenMQB.exe interfaces  :: interfacce VAS / J2534 installate
```

Da sorgente, usa `python -m openmqb` al posto di `OpenMQB.exe`.

### Interfacce VAS e J2534

Le interfacce VAS funzionano **solo se il loro driver installa la parte J2534 (PassThru)**, come qualsiasi altra
interfaccia J2534. Per VAS 5054A e VAS 6154 dipende dal driver: `OpenMQB.exe interfaces` mostra se c'è.
La **VAS 6154A** usa i driver di ODIS (D-PDU API) e non risulta avere un driver J2534: probabilmente non comparirà.
Se ce l'hai, puoi aiutare ad aggiungerla: vedi [Aiutaci a supportare la tua interfaccia](#aiutaci-a-supportare-la-tua-interfaccia-vas-6154a).
Nessuna di queste combinazioni è ancora stata provata: se hai una VAS, [segnala il risultato](https://github.com/Pirrotto/openmqb/issues/new/choose).

1. Installa il driver dell'interfaccia, con la parte J2534
2. Apri un terminale nella cartella di OpenMQB ed esegui `OpenMQB.exe interfaces`: compaiono le interfacce installate,
   con l'architettura del driver (32 o 64 bit)
3. Se il driver è a **32 bit**, usa **OpenMQB-windows-x86**. Il comando te lo indica
4. In `config.yaml`: `type: j2534` e `channel:` con una parte del nome, per esempio `VAS`.
   Se il driver non è registrato in Windows, indica il percorso della DLL in `dll:`

Limiti di J2534: niente CAN FD, quindi per i bus interni delle MQB Evo serve comunque un PCAN-USB FD. Inoltre non esiste
una modalità solo ascolto hardware: l'interfaccia conferma (ACK) i messaggi ricevuti, anche se OpenMQB non trasmette
niente. Con ODIS le VAS usano anche la D-PDU API, che OpenMQB per ora non supporta: se il driver non ha la parte
J2534, l'interfaccia non compare.

### Aiutaci a supportare la tua interfaccia (VAS 6154A)

Per aggiungere un'interfaccia che non funziona ancora, come la VAS 6154A, serve sapere cosa installa il suo driver.
Sul PC dove l'interfaccia funziona con ODIS:

1. Apri un terminale nella cartella di OpenMQB ed esegui `OpenMQB.exe interfaces --report`
2. Il programma scrive un file `logs/interfacce-<data>.txt` con: le interfacce J2534 e D-PDU API registrate in Windows,
   le DLL e i nomi delle loro funzioni, i protocolli e i parametri dichiarati nei file del driver, i programmi di
   diagnosi installati. Non apre l'interfaccia, non legge l'auto e non invia niente; il nome utente di Windows viene
   nascosto
3. Controlla il file e allegalo a una [segnalazione di tipo "Interface support"](https://github.com/Pirrotto/openmqb/issues/new?template=interface.yml)

Con queste informazioni si può scrivere il supporto; poi servirà chi la prova sull'auto con le versioni di prova.
Non allegare DLL, file di ODIS o altri file protetti da copyright: bastano i nomi che il rapporto raccoglie.

### 2. Dati live (bus interni)

Dalla presa OBD si vede solo la diagnosi: il gateway non lascia passare il traffico interno dell'auto.

1. Collegati a un bus dietro il gateway, con il cablaggio a Y
2. In `config.yaml`: **`mode: listen`**. Sulle MQB Evo anche **`fd: true`** (serve un PCAN-USB FD); sulle MQB
   il CAN è classico e `fd` resta `false`
3. Scheda **Dati live**: clicca un messaggio per vederne i segnali, e 📈 per il grafico

### 3. Reverse engineering

1. Scheda **Reverse engineering**: registra **2 o più catture a riposo**, senza toccare niente
2. Registra **2 o più catture** facendo **una sola azione**, ripetuta almeno 3 volte (per esempio il riscaldamento sedile)
3. Seleziona le catture e premi **Confronta**: in alto i bit che cambiano solo con l'azione
4. **Salva come segnale**: il segnale entra nel database e da quel momento compare nei dati live

### 4. Database

Scheda **Database**: cerca un segnale (per esempio "porta" o "velocità") ed esporta il DBC.

## Configurazione

Tutto è in `config.yaml`, accanto all'eseguibile:

| Voce | Valori |
|---|---|
| `interface.type` | `pcan`, `slcan`, `j2534` (VAS e altre PassThru), `virtual` |
| `interface.channel` | `PCAN_USBBUS1`, la porta COM per slcan (es. `COM5`), o parte del nome per j2534 (es. `VAS`) |
| `interface.dll` | solo j2534, facoltativo: percorso della DLL se il driver non è registrato |
| `interface.fd` | `false` per la presa OBD, `true` per i bus interni CAN FD |
| `language` | `it` o `en`. Si cambia anche in alto nell'interfaccia |
| `mode` | `diag` (presa OBD) oppure `listen` (solo ascolto) |
| `platform` | `mqb_evo` (Golf 8, Octavia IV…) o `mqb` (Golf 7, Octavia III…). Si cambia anche dall'interfaccia, o con `--platform mqb` |
| `bus` | bus a cui sei collegato, per dare un nome ai messaggi (oggi `ext`) |
| `diagnostics.allow_write` | `false` di default; `true` per scrivere codifiche e DID |

## Database

Un database per piattaforma: `db/mqb_evo/` (MQB Evo) e `db/mqb/` (MQB), con la stessa struttura:

```
db/<piattaforma>/ecus.yml               centraline e ID CAN di diagnosi
db/<piattaforma>/dids.yml               identificatori UDS di identificazione
db/<piattaforma>/buses.yml              bus del veicolo
db/<piattaforma>/buses/<bus>/<ID>.yml   un messaggio per file, con i suoi segnali
```

- **Origine dei messaggi**: quelli del bus `ext` vengono da [opendbc](https://github.com/commaai/opendbc)
  (comma.ai, licenza MIT), che li ha osservati dal connettore della telecamera di assistenza (`vw_mqbevo.dbc` per le MQB Evo, `vw_mqb.dbc` per le MQB)
- **Nomi**: i segnali hanno i nomi VW, in tedesco. I principali hanno una descrizione in italiano
- **Verifica**: tutto è segnato `verified: false` finché qualcuno non lo conferma su un'auto vera.
  Se lo fai tu, [segnalalo](https://github.com/Pirrotto/openmqb/issues/new?template=signal.yml)
- **Formato**: è ispirato a [PSA-RE](https://github.com/prototux/PSA-RE). Posizione come nei DBC: `start` e
  `length` in bit, `byte_order: little_endian`. Il confronto usa la notazione `byte.bit` (byte da 1):
  byte *b* e bit *k* corrispondono a `start = (b−1)×8 + k`

## Database delle codifiche

La scheda **Codifica** mostra le codifiche provate dalla community per quella centralina: cosa fa ogni bit, il
rischio e su quali auto è stata provata (con un avviso se il tuo codice ricambio è diverso). Le codifiche ad alto
rischio (airbag, freni, assistenza alla guida) chiedono una conferma in più prima di scrivere.

Il database è nella cartella [`codings/`](codings/) e ha licenza **[CC BY-NC-SA 4.0](codings/LICENSE)**: gratis per
tutti, **è vietato venderlo o usarlo per scopi commerciali**. Hai provato una codifica che funziona?
[Inviala](https://github.com/Pirrotto/openmqb/issues/new?template=coding.yml).

## Auto provate

Le auto su cui è stato provato OpenMQB sono nell'**[elenco di compatibilità](COMPATIBILITY.md)**.
L'hai provato sulla tua? [Invia un report di prova](https://github.com/Pirrotto/openmqb/issues/new?template=test-report.yml)
(anche in italiano): che auto, cosa funziona, cosa no e cosa miglioreresti.

## Bug e segnalazioni

**Bug, idee e verifiche dei segnali si segnalano solo qui su GitHub**, nella sezione
**[Issues](https://github.com/Pirrotto/openmqb/issues/new/choose)**, usando i modelli proposti.
Le segnalazioni arrivate per altre strade (gruppi, messaggi privati, email) non verranno seguite.

Allega sempre il file `logs/openmqb.log`, ma **togli il numero di telaio completo**.

Anche i file nella cartella `backups/` contengono il numero di telaio. Se devi condividere un backup, aprilo e
sostituisci il telaio con `XXXXX` prima di inviarlo.

## Contribuire

Le **pull request sono benvenute**: correzioni, segnali verificati, nuovi segnali, traduzioni, documentazione.
Ogni modifica viene inserita solo dopo l'approvazione del manutentore.
Leggi **[CONTRIBUTING.it.md](CONTRIBUTING.it.md)**: contiene anche l'accordo per i contributori, da accettare nella pull request.

Le prossime funzioni previste sono nella **[roadmap](ROADMAP.md)**.

Per sviluppare:

```bash
pip install -r requirements-dev.txt
python -m pytest
```

## Licenza

OpenMQB © 2026 Pirrotto, distribuito con licenza **[GNU GPL-3.0](LICENSE)**: puoi usarlo, studiarlo,
modificarlo e ridistribuirlo. Le versioni modificate che distribuisci devono restare open source con la stessa
licenza.

Il **database delle codifiche** nella cartella [`codings/`](codings/) ha una licenza diversa, **[CC BY-NC-SA 4.0](codings/LICENSE)**:
uso e condivisione gratuiti citando la fonte, vietato l'uso commerciale, stesse condizioni per le versioni modificate.
© 2026 Pirrotto e i contributori di OpenMQB.

Componenti e dati di terze parti sono elencati in [THIRD_PARTY.md](THIRD_PARTY.md).

VW, Volkswagen, Skoda, Seat, Cupra e Audi sono marchi dei rispettivi proprietari. OpenMQB è un progetto
indipendente, non collegato né approvato dal gruppo Volkswagen.
