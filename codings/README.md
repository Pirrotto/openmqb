# Coding database · Database delle codifiche

🇬🇧 Codings tested by OpenMQB users on real cars. 🇮🇹 Codifiche provate dagli utenti di OpenMQB su auto vere.

> [!IMPORTANT]
> **License: [CC BY-NC-SA 4.0](LICENSE)**, not GPL. You may use, copy and share this database **for free**, citing
> OpenMQB, and share modified versions under the same license. **Selling it or using it commercially is not allowed.**
>
> **Licenza: [CC BY-NC-SA 4.0](LICENSE)**, non GPL. Puoi usare, copiare e condividere questo database **gratis**,
> citando OpenMQB, e condividerne versioni modificate con la stessa licenza. **È vietato venderlo o usarlo per
> scopi commerciali.**
>
> © 2026 Pirrotto and the OpenMQB contributors · https://github.com/Pirrotto/openmqb

> [!WARNING]
> A coding that works on one car may not work on another: it depends on the ECU part number and software.
> Always make a backup (OpenMQB does it automatically) and check the `tested` list.
> Una codifica che funziona su un'auto può non funzionare su un'altra: dipende da codice ricambio e software della
> centralina. Fai sempre un backup (OpenMQB lo fa da solo) e guarda l'elenco `tested`.

## Send a tested coding · Invia una codifica provata

Use the [**Tested coding** form](https://github.com/Pirrotto/openmqb/issues/new?template=coding.yml) (English or Italian).
Only codings you have **tried yourself**. No data copied from paid tools, ODIS, ElsaPro or paid coding lists.

## Format · Formato

One file per ECU: `codings/<platform>/<address>.yml`, for example `codings/mqb_evo/09.yml`.

```yaml
ecu: '09'            # VW address
did: 0x0600          # long coding
entries:
  - id: comfort_indicators_5     # unique name
    byte: 3                      # byte, from 0 as in OpenMQB
    bit: 2                       # single bit (on = 1) ...
    # mask: 0x06                 # ... or a group of bits
    # value: 0x04
    name: {it: 'Frecce comfort: 5 lampeggi', en: 'Comfort indicators: 5 flashes'}
    effect: {it: '...', en: '...'}
    risk: low                    # low | medium | high (airbag, brakes, driver assistance...)
    part_numbers: ['5WA937084']  # optional: only for these part numbers (prefix)
    tested:
      - {car: 'Octavia IV 2021', part_number: '5WA937084C', software: '0050', result: works, by: github-user, issue: 12}
```

`result`: `works`, `partly`, `does_not_work`. Entries with `risk: high` need an extra confirmation in OpenMQB before writing.

`codings/_simulator/` contains **fake examples** used only by the simulator.
