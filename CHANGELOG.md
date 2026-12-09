# Changelog

## 0.3.0-alpha

- **English interface**: choose English or Italian at the top of the page (saved in `config.yaml` as `language`).
  Error messages, fault code status and the main signal descriptions are translated too
- **Back up now** button (Diagnostics → Backup): saves the current coding whenever you want, even with writing disabled.
  A reminder to back up appears when you open an ECU, and before a write OpenMQB warns if the current value has no backup
- Write confirmation accepts `WRITE` as well as `SCRIVI`
- Signals saved from reverse engineering keep their description in the interface language
- **Coding database** (`codings/`, license CC BY-NC-SA 4.0: free, no commercial use): the Coding tab shows the
  codings tested by the community, with risk, tests and part number check; extra confirmation for high-risk codings.
  New "Tested coding" form on GitHub
- **Test reports** and [compatibility list](COMPATIBILITY.md) of the cars OpenMQB has been tried on

## 0.2.0-alpha

First public version. Tested only with the simulator.

- UDS diagnostics from the OBD port: ECU scan, identification, fault codes (read and clear)
- Long coding (DID 0600) bit by bit and writing of any DID, with automatic backup, verification and restore.
  Writing disabled by default
- Live data with a database of 136 messages and about 1200 MQB Evo signals (from opendbc), Italian descriptions,
  charts, filter for unknown messages
- **MQB Evo** (Golf 8, Octavia IV…) and **MQB** (Golf 7, Octavia III…, 113 messages from opendbc `vw_mqb.dbc`)
  platforms, selectable in the interface, in `config.yaml` (`platform`) or with `--platform`
- Reverse engineering: comparison of several captures, candidate ranking, saving signals to the database
- Database search and DBC export
- Listen-only mode for internal buses, CAN FD support with PCAN-USB FD
- **J2534 / PassThru** interfaces, including VAS interfaces whose driver has the J2534 part (the VAS 6154A
  probably not). `interfaces` command to list them; 32-bit executable for 32-bit drivers
- `interfaces --report`: report on the installed J2534 and D-PDU API interfaces, to add the VAS 6154A and others
- Simulator, double-click start, Windows executable, logs for bug reports
