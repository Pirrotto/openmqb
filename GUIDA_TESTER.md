# Guida per chi prova OpenMQB

🇬🇧 [English](TESTING.md) · 🇮🇹 Italiano

Grazie per l'aiuto! Questa versione è stata provata **solo con il simulatore**: il tuo test sull'auto vera è il
primo. Segui le prove **in ordine**: le prime leggono soltanto, le ultime scrivono.

## Prima di iniziare

- Usa una batteria carica, o meglio un mantenitore di carica. Quadro acceso, **motore spento**, auto ferma.
- Lascia `allow_write: false` in `config.yaml` finché non arrivi alla prova 6.
- In alto nell'interfaccia scegli la piattaforma: **MQB Evo** (Golf 8, Octavia IV…) o **MQB** (Golf 7, Octavia III…).
- Annota auto, anno, motore, piattaforma, adattatore e versione di OpenMQB (in alto nel file `logs\openmqb.log`).

## Prove

### 0. Simulatore (a casa, senza auto)
- [ ] `Avvia simulatore.bat` apre il browser e funzionano tutte e quattro le schede

### 1. Collegamento (presa OBD, `mode: diag`)
- [ ] Il programma si avvia senza errori con l'adattatore collegato
- [ ] **Con una VAS o un'altra interfaccia J2534**: esegui `OpenMQB.exe interfaces` e annota cosa compare (nome e 32/64 bit).
      In `config.yaml` imposta `type: j2534` e `channel: VAS` (o parte del nome). Se il driver è a 32 bit usa la versione x86
- [ ] **Con una VAS 6154A o un'interfaccia che non compare**: esegui `OpenMQB.exe interfaces --report` e allega il file
      `logs\interfacce-<data>.txt` a una segnalazione di tipo "Interface support"

### 2. Ricerca centraline
- [ ] *Cerca centraline*: annota quali rispondono
- [ ] Confronta con VCDS od OBDeleven, se li hai: mancano centraline? ce ne sono di troppo?
- [ ] Se una centralina usa ID CAN diversi da quelli indicati, segnalalo

### 3. Identificazione
- [ ] Apri ogni centralina che risponde: codice ricambio, software e codifica sono uguali a quelli di VCDS od OBDeleven?

### 4. Codici guasto
- [ ] I codici letti coincidono con VCDS od OBDeleven?
- [ ] (facoltativo) Cancellazione di un codice che sai essere innocuo

### 5. Dati live (solo se hai un cablaggio al gateway e un PCAN-USB FD)
- [ ] `mode: listen` e `fd: true` in `config.yaml`
- [ ] I messaggi compaiono? Quanti ID diversi?
- [ ] I nomi hanno senso? Per esempio, la velocità, i giri e l'angolo del volante mostrano valori realistici?
- [ ] Se vedi un valore assurdo, annota messaggio, segnale e valore

### 6. Scrittura (solo se te la senti: è la parte più delicata)
- [ ] Imposta `allow_write: true`
- [ ] Scegli una modifica che conosci bene e che sai ripristinare, per esempio una codifica che hai già cambiato con VCDS od OBDeleven
- [ ] Prima, salva la codifica originale anche con il tuo programma abituale
- [ ] Scrivi con OpenMQB, poi controlla che il backup sia comparso in *Diagnosi → Backup*
- [ ] Ripristina il backup e verifica con VCDS od OBDeleven che il valore sia tornato quello originale
- [ ] Su una centralina protetta da SFD, il messaggio di rifiuto è chiaro?

### 7. Reverse engineering (dati live)
- [ ] Registra 2 catture a riposo e 2 premendo più volte un pulsante (per esempio il riscaldamento sedile)
- [ ] Il confronto trova il bit giusto?

## Come segnalare un problema

Le segnalazioni si fanno **solo su GitHub**: <https://github.com/Pirrotto/openmqb/issues/new/choose>

- **Test report**: alla fine delle prove, che auto e cosa funziona o no (finisce nell'[elenco di compatibilità](COMPATIBILITY.md))
- **Segnala un bug**: qualcosa non funziona o dà un risultato sbagliato
- **Segnale verificato o sbagliato**: hai controllato un segnale del database sulla tua auto

Compila il modulo e allega `logs\openmqb.log`. **Togli il numero di telaio completo** dal log e dagli screenshot. Anche i file nella cartella `backups\` contengono il telaio: se condividi un backup, sostituiscilo con `XXXXX`.
Le segnalazioni arrivate per altre strade (gruppi, messaggi privati) non verranno seguite: così tutti vedono
cosa è già noto.

Se un segnale del database risulta **giusto** sulla tua auto, segnalalo comunque: serve per segnarlo come verificato.
