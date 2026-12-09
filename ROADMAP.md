# Roadmap

OpenMQB is in **alpha**: the main features are there, but none has been tested on a real car yet.

Each next step has its own issue with the [`roadmap` label](https://github.com/Pirrotto/openmqb/issues?q=is%3Aissue+is%3Aopen+label%3Aroadmap):
comment there to give ideas or to help.

## Done

- UDS diagnostics from the OBD port: ECU scan, identification, fault codes
- Coding and DIDs with backup, verification and restore
- Live data with a database of about 1200 MQB Evo and 1300 MQB signals, charts, DBC export
- Reverse engineering: comparison of several captures, saving the signals found
- MQB Evo and MQB platforms, selectable from the interface
- English and Italian interface
- Coding database (CC BY-NC-SA 4.0) shown in the Coding tab, test reports and compatibility list
- PCAN, CANable and J2534 adapters (including VAS interfaces with a J2534 driver)
- Simulator, 64- and 32-bit Windows executables, logs for bug reports

## Next steps

### 1. Tests on real cars (top priority)
- Confirm the ECU diagnostic IDs on more models
- Verify the database signals and mark them `verified: true`
- Fix the bugs found by testers

### 2. More complete diagnostics
- **Standard OBD-II** (services 01, 02, 03, 09): RPM, temperatures, load, readiness, freeze frame. Works on any
  petrol car from 2001 and diesel from 2004
- **Fault code descriptions**: generic SAE codes (P0xxx) are public. For VW-specific codes, a list built with the community
- **Autoscan with report**: all ECUs, fault codes and coding in an HTML/PDF file to save or share
- **Full car backup**: all coding of all ECUs in one click, before any change
- **Measuring values** per ECU (live data DIDs), with a community-built database

### 3. Service functions (very carefully, ECU by ECU)
- Service interval reset
- New battery registration
- Basic settings and actuator tests (UDS routines 0x31 and 0x2F)
- More codings in the [coding database](codings/), collected from the community

### 4. More cars and more adapters
- Other platforms: MLB and PQ (opendbc already has starting files). MQB and MQB Evo are already in
- candleLight/gs_usb, Kvaser, Vector adapters. ELM327 for basic diagnostics only
- **VAS interfaces through the D-PDU API (ISO 22900-2)**: needed for the VAS 6154A and VAS interfaces without a
  J2534 driver. The D-PDU API also supports CAN FD and DoIP. First step done: `OpenMQB.exe interfaces --report`
  collects what the driver installs; we need a 6154A owner to send the report and then test
- Several buses at once (several adapters)

### 5. Convenience
- More interface languages (German, Spanish…) and English descriptions for more signals
- Raspberry Pi logger and phone dashboard
- Linux and macOS packages
- Signed executable and automatic updates

## What OpenMQB will not do

- Bypass **SFD**, the immobilizer or other manufacturer protections
- Alter the **odometer**: it is a crime in Italy and in many other countries
- Program keys or rewrite ECU software (flashing, tuning)
- Include proprietary VW data (ODX, ODIS, ElsaPro)
