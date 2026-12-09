> **Alpha version**: tested only with the built-in simulator. Use it at your own risk and read the [testing guide](https://github.com/Pirrotto/openmqb/blob/main/TESTING.md).
> The interface is available in English and Italian (choose it at the top of the page).

## Installation

1. Download a zip below and extract it:
   - **OpenMQB-windows-x64.zip**: for PCAN, CANable and J2534 interfaces with 64-bit drivers
   - **OpenMQB-windows-x86.zip**: for J2534 interfaces with 32-bit drivers (for example some VAS interfaces).
     If you are not sure which one you need, run `OpenMQB.exe interfaces`: it tells you
2. Double-click **`OpenMQB - simulatore.bat`** to try it without a car, or **`OpenMQB.exe`** with the adapter connected
3. Your browser opens http://127.0.0.1:8000

Works with **MQB Evo** cars (Golf 8, Octavia IV, Leon IV, A3 8Y…) and **MQB** cars (Golf 7, Octavia III, Leon III,
A3 8V, Passat B8…): choose the platform at the top of the interface.

Own a **VAS 6154A**? It probably does not work yet: run `OpenMQB.exe interfaces --report` and attach the report to
an issue, so we can add it.

Windows may warn you because the executable is not signed: *More info → Run anyway*.

Changes: see [CHANGELOG.md](https://github.com/Pirrotto/openmqb/blob/main/CHANGELOG.md).
Bugs and reports: only in [Issues](https://github.com/Pirrotto/openmqb/issues/new/choose).

🇮🇹 Istruzioni in italiano: [README.it.md](https://github.com/Pirrotto/openmqb/blob/main/README.it.md)

Created by **Pirrotto** · open source, GPL-3.0 license
