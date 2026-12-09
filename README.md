# OpenMQB

**Diagnostics, coding, live CAN data and reverse engineering for Volkswagen Group cars on the MQB and MQB Evo platforms, in one free and open source program.**

![Status: alpha](https://img.shields.io/badge/status-alpha-orange)
![License: GPL-3.0](https://img.shields.io/badge/license-GPL--3.0-blue)
![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB)

Created by **[Pirrotto](https://github.com/Pirrotto)** · Open source under the [GPL-3.0](LICENSE) license

🇬🇧 English · 🇮🇹 [Italiano](README.it.md)

> [!WARNING]
> **Alpha version.** Every feature has been tested **only with the built-in simulator**, not yet on a real car.
> Use it at your own risk, read the [testing guide](TESTING.md) and keep writing disabled until you have tried
> reading. The program comes with no warranty of any kind (see [LICENSE](LICENSE)).

> [!NOTE]
> The interface is available in **English and Italian**: choose the language at the top of the page.
> Issues and pull requests are welcome in English or Italian.

---

## What it does

OpenMQB is made for Volkswagen Group cars on the **MQB Evo** platform (Golf 8, Skoda Octavia IV, Seat/Cupra Leon IV,
Audi A3 8Y…) and the **MQB** platform (Golf 7, Skoda Octavia III, Leon III, Audi A3 8V, Passat B8, Tiguan II…).
You pick the platform and the language (English / Italian) at the top of the interface. It runs in your browser and combines four tools:

| | |
|---|---|
| 🔧 **Diagnostics** (OBD port) | ECU scan, identification (part number, software, VIN), fault codes with status, clearing faults |
| ⚙️ **Coding and adaptations** | Bit-by-bit long coding, read and write any DID, **automatic backup before every write**, verification and one-click restore |
| 📈 **Live data** | Real-time CAN traffic with message and signal names (speed, RPM, steering angle, brake, indicators, doors, temperatures…), values in real units, charts |
| 🔍 **Reverse engineering** | Record several captures at rest and during an action, compare them, find the right bits and save them to the database |
| 🗂️ **Database** | About 1200 MQB Evo and 1300 MQB signals, search, **DBC export** for SavvyCAN, CANoe and other tools |

| Diagnostics and coding | Live data and charts |
|---|---|
| ![Coding](docs/img/codifica.png) | ![Live data](docs/img/dati-live.png) |
| **Reverse engineering** | **Database** |
| ![Reverse engineering](docs/img/reverse-engineering.png) | ![Database](docs/img/database.png) |

🎥 **Demo video**: [docs/openmqb-demo.mp4](docs/openmqb-demo.mp4) (2½ minutes, with the simulated car, Italian interface and captions)

## Safety

- **Writing is disabled by default**: to write coding or DIDs you have to enable it on purpose in `config.yaml`
- **Back up now** button, plus a reminder and a warning before writing if the current value has no backup
- **Backup before every write** in `backups/`, together with part number, software version and VIN (hide the VIN before sharing a backup)
- **Verification**: after writing, the value is read back and compared
- **Explicit confirmation**: every write requires typing `WRITE` (`SCRIVI` in Italian)
- **One-click restore**, only on the same ECU (same part number)
- **Listen-only** on internal buses: the program transmits nothing. Both the adapter and the software enforce it
- **No SFD bypass**: protected ECUs refuse writes and the program explains why.
  Unlocking them needs the official unlock, for example through ODIS, OBDeleven or VCDS

## What you need

| | Recommended | Notes |
|---|---|---|
| Computer | Windows 10 or 11 | Linux works from source |
| Adapter | **[PEAK PCAN-USB FD](https://www.peak-system.com/PCAN-USB-FD.365.0.html)** | Official drivers, hardware listen-only mode. The **FD** model is needed for the MQB Evo internal buses, which use CAN FD |
| Cheap alternative | CANable 2.0 with slcan firmware | Classic CAN only: fine for OBD diagnostics, not for the MQB Evo internal buses |
| VAS interfaces | **J2534 / PassThru** interfaces: VAS 5054A and VAS 6154 if their driver includes J2534, Tactrix OpenPort, Mongoose, VCX… | Diagnostics, coding and reverse engineering on classic CAN buses. No CAN FD (a J2534 limit). **VAS 6154A: probably does not work**, because its driver does not appear to include J2534 (see below) |
| Cable | OBD-II → DB9, PEAK pinout | Pin 6 = CAN-H, pin 14 = CAN-L, pin 4/5 = ground |
| Internal buses (optional) | Y-harness for the J533 gateway | For live data, without cutting wires |

To try the program **you need nothing**: a simulator is included.

## Installation

### Option 1: executable (recommended)

1. Download the zip from the **[Releases](https://github.com/Pirrotto/openmqb/releases)** page:
   - **`OpenMQB-windows-x64.zip`**: for PCAN, CANable and J2534 interfaces with 64-bit drivers (recommended)
   - **`OpenMQB-windows-x86.zip`**: for J2534 interfaces with **32-bit** drivers (for example some VAS interfaces)
2. Extract the zip anywhere, for example on the desktop
3. Install the adapter driver:
   - **PEAK**: "PEAK-System Driver Setup" from peak-system.com
   - **VAS / J2534**: the interface driver, including the J2534 (PassThru) part
4. Double-click:
   - **`OpenMQB - simulatore.bat`** to try it without a car
   - **`OpenMQB.exe`** for normal use

Your browser opens http://127.0.0.1:8000 by itself. To quit, close the black window.
Windows Defender may warn you because the executable is not signed: click *More info → Run anyway*.

### Option 2: from source

You need [Python 3.11 or newer](https://www.python.org/downloads/): during installation tick *Add Python to PATH*.

Download the code (*Code → Download ZIP*, or `git clone https://github.com/Pirrotto/openmqb.git`), then
double-click **`Avvia simulatore.bat`** (simulator) or **`Avvia OpenMQB.bat`** (normal use). The first start takes a
few minutes because it downloads the libraries.

`Crea EXE.bat` builds the executable in `dist\OpenMQB\`.

From the command line, Linux included:

```bash
python -m venv .venv
.venv\Scripts\activate          # Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m openmqb --sim         # with the simulator
python -m openmqb               # with the adapter
```

## Usage

### 1. Diagnostics and coding (OBD port)

1. In `config.yaml`: `mode: diag` and the adapter type:
   - `type: pcan` for PEAK
   - `type: slcan` with `channel: COM5` (your port) for CANable
   - `type: j2534` with `channel: VAS` for VAS and other J2534 interfaces (see below)
2. Plug the adapter into the OBD port and **switch the ignition on** (engine off)
3. **Diagnostics** tab → **Scan ECUs**, then open an ECU:
   - **Identification**: part number, software, serial number, ODX file, coding
   - **Fault codes**: read and clear fault codes, with confirmation
   - **Coding**: *Read coding*, change the bits, *Write coding*
   - **DID / adaptations**: read and write any identifier
   - **Backup**: *Back up now* button, list of backups and restore

To write, set `allow_write: true` in `config.yaml`.

Command line:

```bat
OpenMQB.exe scan        :: ECUs present
OpenMQB.exe info 19     :: gateway identification
OpenMQB.exe dtc         :: fault codes of all ECUs
OpenMQB.exe sniff       :: CAN traffic in the terminal
OpenMQB.exe interfaces  :: installed VAS / J2534 interfaces
OpenMQB.exe --platform mqb   :: start with the MQB platform (Golf 7, Octavia III…)
```

From source, use `python -m openmqb` instead of `OpenMQB.exe`.

### VAS and J2534 interfaces

VAS interfaces work **only if their driver installs the J2534 (PassThru) part**, like any other J2534 interface.
For the VAS 5054A and VAS 6154 it depends on the driver: `OpenMQB.exe interfaces` shows whether it is there.
The **VAS 6154A** uses the ODIS drivers (D-PDU API) and does not appear to have a J2534 driver: it will probably not show up.
If you own one, you can help add it: see [Help us support your interface](#help-us-support-your-interface-vas-6154a).
None of these combinations has been tested yet: if you have a VAS interface, [report the result](https://github.com/Pirrotto/openmqb/issues/new/choose).

1. Install the interface driver, including the J2534 part
2. Open a terminal in the OpenMQB folder and run `OpenMQB.exe interfaces`: it lists the installed interfaces
   and the driver architecture (32 or 64 bit)
3. If the driver is **32-bit**, use **OpenMQB-windows-x86**. The command tells you
4. In `config.yaml`: `type: j2534` and `channel:` with part of the name, for example `VAS`.
   If the driver is not registered in Windows, put the DLL path in `dll:`

J2534 limits: no CAN FD, so the MQB Evo internal buses still need a PCAN-USB FD. There is also no hardware
listen-only mode: the interface acknowledges (ACK) received frames even though OpenMQB transmits nothing.
With ODIS, VAS interfaces also use the D-PDU API, which OpenMQB does not support yet: if the driver has no J2534
part, the interface does not show up.

### Help us support your interface (VAS 6154A)

To add an interface that does not work yet, such as the VAS 6154A, we need to know what its driver installs.
On the PC where the interface works with ODIS:

1. Open a terminal in the OpenMQB folder and run `OpenMQB.exe interfaces --report`
2. The program writes a file `logs/interfacce-<date>.txt` with: the J2534 and D-PDU API interfaces registered in
   Windows, their DLLs and function names, the protocols and parameters declared in the driver files, and the
   installed diagnostic programs. It does not open the interface, does not read the car and sends nothing;
   your Windows user name is hidden
3. Check the file and attach it to an ["Interface support" issue](https://github.com/Pirrotto/openmqb/issues/new?template=interface.yml)

With this information the support can be written; then someone will need to test it on a car with preview builds.
Do not attach DLLs, ODIS files or other copyrighted files: the names collected by the report are enough.

### 2. Live data (internal buses)

From the OBD port you only see diagnostics: the gateway does not forward the car's internal traffic.

1. Connect to a bus behind the gateway with a Y-harness
2. In `config.yaml`: **`mode: listen`**. On MQB Evo also **`fd: true`** (needs a PCAN-USB FD); on MQB the CAN is
   classic and `fd` stays `false`
3. **Live data** tab: click a message to see its signals, and 📈 for the chart

### 3. Reverse engineering

1. **Reverse engineering** tab: record **2 or more captures at rest**, touching nothing
2. Record **2 or more captures** doing **one single action**, repeated at least 3 times (for example seat heating)
3. Select the captures and press **Compare**: the bits that change only with the action come first
4. **Save as signal**: the signal goes into the database and from then on appears in live data

### 4. Database

**Database** tab: search for a signal (for example "door" or "speed") and export the DBC. VW signal names
(German) work too. The main signals have English and Italian descriptions; the others keep their VW name.

## Configuration

Everything is in `config.yaml`, next to the executable:

| Key | Values |
|---|---|
| `interface.type` | `pcan`, `slcan`, `j2534` (VAS and other PassThru), `virtual` |
| `interface.channel` | `PCAN_USBBUS1`, the COM port for slcan (e.g. `COM5`), or part of the name for j2534 (e.g. `VAS`) |
| `interface.dll` | j2534 only, optional: DLL path if the driver is not registered |
| `interface.fd` | `false` for the OBD port, `true` for the MQB Evo CAN FD internal buses |
| `language` | `en` or `it`. Can also be changed at the top of the interface |
| `mode` | `diag` (OBD port) or `listen` (listen-only) |
| `platform` | `mqb_evo` (Golf 8, Octavia IV…) or `mqb` (Golf 7, Octavia III…). Can also be changed from the interface, or with `--platform mqb` |
| `bus` | the bus you are connected to, used to name the messages (currently `ext`) |
| `diagnostics.allow_write` | `false` by default; `true` to write coding and DIDs |

## Database

One database per platform: `db/mqb_evo/` (MQB Evo) and `db/mqb/` (MQB), with the same structure:

```
db/<platform>/ecus.yml               ECUs and diagnostic CAN IDs
db/<platform>/dids.yml               UDS identification identifiers
db/<platform>/buses.yml              vehicle buses
db/<platform>/buses/<bus>/<ID>.yml   one message per file, with its signals
```

- **Origin of the messages**: the `ext` bus messages come from [opendbc](https://github.com/commaai/opendbc)
  (comma.ai, MIT license), which observed them at the driver-assistance camera connector (`vw_mqbevo.dbc` for MQB Evo,
  `vw_mqb.dbc` for MQB)
- **Names**: signals keep their VW names, in German. The main ones have an English and an Italian description
  (`label.en`, `label.it`); more translations are welcome
- **Verification**: everything is marked `verified: false` until someone confirms it on a real car.
  If you do, [report it](https://github.com/Pirrotto/openmqb/issues/new?template=signal.yml)
- **Format**: inspired by [PSA-RE](https://github.com/prototux/PSA-RE). Positions as in DBC files: `start` and
  `length` in bits, `byte_order: little_endian`. The comparison uses `byte.bit` notation (bytes from 1):
  byte *b* and bit *k* correspond to `start = (b−1)×8 + k`

## Coding database

The **Coding** tab shows the codings tested by the community for that ECU: what each bit does, the risk, and on
which cars it was tested (with a warning if your part number is different). High-risk codings (airbag, brakes,
driver assistance) need an extra confirmation before writing.

The database is in [`codings/`](codings/) and is licensed **[CC BY-NC-SA 4.0](codings/LICENSE)**: free for everyone,
**selling it or using it commercially is not allowed**. Tried a coding that works?
[Send it](https://github.com/Pirrotto/openmqb/issues/new?template=coding.yml).

## Tested cars

The cars on which OpenMQB has been tried are in the **[compatibility list](COMPATIBILITY.md)**.
Tried it on yours? [Send a test report](https://github.com/Pirrotto/openmqb/issues/new?template=test-report.yml):
which car, what works, what does not and what you would improve.

## Bugs and reports

**Bugs, ideas and signal checks are reported only here on GitHub**, in
**[Issues](https://github.com/Pirrotto/openmqb/issues/new/choose)**, using the provided templates.
Reports sent any other way (groups, private messages, email) will not be followed up.

Please attach the log file `logs/openmqb.log` to your report. **Before attaching it, hide your car's VIN**
(the 17-character chassis number): open the file in a text editor, replace the VIN with `XXXXX` and save.
The report is public, so never post the real VIN.

The files in the `backups/` folder also contain the VIN. If you are asked to share a backup, open the file and
replace the VIN with `XXXXX` first.

## Contributing

**Pull requests are welcome**: fixes, verified signals, new signals, translations, documentation.
Every change is merged only after the maintainer's approval.
Read **[CONTRIBUTING.md](CONTRIBUTING.md)**: it also contains the contributor license agreement, to be accepted in
the pull request.

Planned features are in the **[roadmap](ROADMAP.md)**.

For development:

```bash
pip install -r requirements-dev.txt
python -m pytest
```

## License

OpenMQB © 2026 Pirrotto, released under the **[GNU GPL-3.0](LICENSE)** license: you can use, study, modify and
redistribute it. Modified versions you distribute must stay open source under the same license.

The **coding database** in [`codings/`](codings/) has a different license, **[CC BY-NC-SA 4.0](codings/LICENSE)**:
free to use and share with attribution, no commercial use, share-alike. © 2026 Pirrotto and the OpenMQB contributors.

Third-party components and data are listed in [THIRD_PARTY.md](THIRD_PARTY.md).

VW, Volkswagen, Skoda, Seat, Cupra and Audi are trademarks of their respective owners. OpenMQB is an independent
project, not affiliated with or endorsed by the Volkswagen Group.
