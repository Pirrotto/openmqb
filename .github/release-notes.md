> **Versione alpha**: provata solo con il simulatore incluso. Usala a tuo rischio e leggi la [guida per i tester](https://github.com/Pirrotto/openmqbevo/blob/main/GUIDA_TESTER.md).

## Installazione

1. Scarica lo zip qui sotto ed estrailo:
   - **OpenMQBevo-windows-x64.zip**: per PCAN, CANable e per le interfacce J2534 con driver a 64 bit
   - **OpenMQBevo-windows-x86.zip**: per le interfacce J2534 con driver a 32 bit (per esempio alcune VAS).
     Se non sai quale serve, prova `OpenMQBevo.exe interfaces`: te lo dice
2. Doppio clic su **`OpenMQBevo - simulatore.bat`** per provarlo senza auto, oppure su **`OpenMQBevo.exe`** con l'adattatore collegato
3. Il browser si apre su http://127.0.0.1:8000

Funziona con le auto **MQB Evo** (Golf 8, Octavia IV, Leon IV, A3 8Y…) e **MQB** (Golf 7, Octavia III, Leon III,
A3 8V, Passat B8…): la piattaforma si sceglie in alto nell'interfaccia.

Hai una **VAS 6154A**? Per ora probabilmente non funziona: esegui `OpenMQBevo.exe interfaces --report` e allega il
rapporto a una segnalazione, così possiamo aggiungerla.

Windows potrebbe avvisarti perché l'eseguibile non è firmato: *Ulteriori informazioni → Esegui comunque*.

Novità: vedi [CHANGELOG.md](https://github.com/Pirrotto/openmqbevo/blob/main/CHANGELOG.md).
Bug e segnalazioni: solo nelle [Issues](https://github.com/Pirrotto/openmqbevo/issues/new/choose).

Creato da **Pirrotto** · open source, licenza GPL-3.0
