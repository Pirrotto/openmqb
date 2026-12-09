# Roadmap

OpenMQBevo è in **alpha**: le funzioni principali ci sono, ma nessuna è ancora stata provata su un'auto vera.

## Fatto (0.2.0-alpha)

- Diagnosi UDS dalla presa OBD: ricerca centraline, identificazione, codici guasto
- Codifica e DID con backup, verifica e ripristino
- Dati live con database di circa 1200 segnali MQB Evo e 1300 MQB, grafici, export DBC
- Reverse engineering: confronto di più catture, salvataggio dei segnali trovati
- Adattatori PCAN, CANable e interfacce J2534 (comprese le VAS con driver J2534)
- Simulatore, eseguibile Windows a 64 e 32 bit, log per le segnalazioni

## Prossimi passi

### 1. Prove sulle auto vere (priorità assoluta)
- Confermare gli ID diagnostici delle centraline su più modelli
- Verificare i segnali del database e segnarli `verified: true`
- Correggere i bug trovati dai tester

### 2. Diagnosi più completa
- **OBD-II standard** (servizi 01, 02, 03, 09): giri, temperature, carico, readiness, freeze frame. Funziona su
  qualsiasi auto benzina dal 2001 e diesel dal 2004
- **Descrizione dei codici guasto**: i codici SAE generici (P0xxx) sono pubblici. Per i codici specifici VW si
  costruisce un elenco con la community
- **Autoscan con report**: tutte le centraline, codici guasto e codifiche in un file HTML/PDF da salvare o condividere
- **Backup completo dell'auto**: tutte le codifiche di tutte le centraline con un clic, prima di qualsiasi modifica
- **Valori di misura** per centralina (DID dei dati live), con un database costruito dalla community

### 3. Funzioni di servizio (con molta cautela, centralina per centralina)
- Azzeramento dell'intervallo di manutenzione
- Registrazione della batteria nuova
- Impostazioni di base e test degli attuatori (routine UDS 0x31 e 0x2F)
- Aiuto per la codifica: descrizione dei byte e dei bit, raccolta dalla community

### 4. Più auto e più adattatori
- Altre piattaforme: MLB e PQ (opendbc ha già i file di partenza). MQB e MQB Evo ci sono già
- Adattatori candleLight/gs_usb, Kvaser, Vector. ELM327 per la sola diagnosi di base
- **Interfacce VAS tramite D-PDU API (ISO 22900-2)**: serve per la VAS 6154A e per le VAS senza driver J2534.
  La D-PDU API supporta anche CAN FD e DoIP. Primo passo fatto: `OpenMQBevo.exe interfaces --report` raccoglie
  cosa installa il driver; serve chi ha una 6154A per inviare il rapporto e poi provare
- Più bus contemporaneamente (più adattatori)

### 5. Comodità
- Logger su Raspberry Pi e dashboard sul telefono
- Linux e macOS
- Eseguibile firmato e aggiornamento automatico
- Interfaccia in altre lingue

## Cosa OpenMQBevo non farà

- Aggirare **SFD**, l'immobilizzatore o altre protezioni del costruttore
- Modificare il **contachilometri**: in Italia è reato
- Programmare chiavi o riscrivere il software delle centraline (flash, tuning)
- Includere dati proprietari VW (ODX, ODIS, ElsaPro)
