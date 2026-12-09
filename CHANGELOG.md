# Novità

## 0.2.0-alpha

Prima versione pubblica. Provata solo con il simulatore.

- Diagnosi UDS dalla presa OBD: ricerca centraline, identificazione, codici guasto (lettura e cancellazione)
- Codifica lunga (DID 0600) bit per bit e scrittura di qualsiasi DID, con backup automatico, verifica e ripristino.
  Scrittura disattivata di default
- Dati live con database di 136 messaggi e circa 1200 segnali MQB Evo (da opendbc), descrizioni in italiano,
  grafici, filtro dei messaggi sconosciuti
- Reverse engineering: confronto di più catture, ordinamento dei candidati, salvataggio dei segnali nel database
- Ricerca nel database ed export DBC
- Modalità solo ascolto per i bus interni, supporto CAN FD con PCAN-USB FD
- Interfacce **J2534 / PassThru**, comprese le VAS se il loro driver ha la parte J2534 (la VAS 6154A probabilmente no). Comando `interfaces` per elencarle; eseguibile anche a 32 bit per i driver a 32 bit
- Piattaforme **MQB Evo** (Golf 8, Octavia IV…) e **MQB** (Golf 7, Octavia III…, 113 messaggi da opendbc
  `vw_mqb.dbc`), da scegliere nell'interfaccia, in `config.yaml` (`platform`) o con `--platform`
- `interfaces --report`: rapporto su interfacce J2534 e D-PDU API installate, per aggiungere la VAS 6154A e altre
- Simulatore, avvio con doppio clic, eseguibile Windows, log per le segnalazioni
