# Testing guide

🇬🇧 English · 🇮🇹 [Italiano](GUIDA_TESTER.md)

Thanks for helping! This version has been tested **only with the simulator**: your test on a real car is the first
one. Follow the tests **in order**: the first ones only read, the last ones write.

At the top of the page you can switch the interface to English. Button names below are the English ones.

## Before you start

- Use a charged battery, or better a battery maintainer. Ignition on, **engine off**, car standing still.
- Keep `allow_write: false` in `config.yaml` until you reach test 6.
- At the top of the interface choose the platform: **MQB Evo** (Golf 8, Octavia IV…) or **MQB** (Golf 7, Octavia III…).
- Write down car, year, engine, platform, adapter and OpenMQB version (at the top of `logs\openmqb.log`).

## Tests

### 0. Simulator (at home, no car)
- [ ] `Avvia simulatore.bat` (or `OpenMQB - simulatore.bat`) opens the browser and all four tabs work

### 1. Connection (OBD port, `mode: diag`)
- [ ] The program starts without errors with the adapter connected
- [ ] **With a VAS or another J2534 interface**: run `OpenMQB.exe interfaces` and write down what appears (name and 32/64 bit).
      In `config.yaml` set `type: j2534` and `channel: VAS` (or part of the name). If the driver is 32-bit use the x86 version
- [ ] **With a VAS 6154A or an interface that does not appear**: run `OpenMQB.exe interfaces --report` and attach the file
      `logs\interfacce-<date>.txt` to an "Interface support" issue

### 2. ECU scan
- [ ] *Scan ECUs*: write down which ones answer
- [ ] Compare with VCDS or OBDeleven if you have them: are ECUs missing? are there extra ones?
- [ ] If an ECU uses CAN IDs other than those shown, report it

### 3. Identification
- [ ] Open every ECU that answers: are part number, software and coding the same as in VCDS or OBDeleven?

### 4. Fault codes
- [ ] Do the codes read match VCDS or OBDeleven?
- [ ] (optional) Clear a code you know is harmless

### 5. Live data (only with a gateway harness; on MQB Evo a PCAN-USB FD)
- [ ] `mode: listen` in `config.yaml`, plus `fd: true` on MQB Evo
- [ ] Do messages appear? How many different IDs?
- [ ] Do the names make sense? For example, do speed, RPM and steering angle show realistic values?
- [ ] If you see an absurd value, write down message, signal and value

### 6. Writing (only if you feel confident: this is the most delicate part)
- [ ] Set `allow_write: true`
- [ ] Choose a change you know well and know how to undo, for example a coding you have already changed with VCDS or OBDeleven
- [ ] First, save the original coding with your usual tool as well
- [ ] Press *Back up now* in *Diagnostics → Backup* and check that a new row appears
- [ ] Write with OpenMQB, then check that the backup appears in *Diagnostics → Backup*
- [ ] Restore the backup and check with VCDS or OBDeleven that the value is back to the original
- [ ] On an SFD-protected ECU, is the refusal message clear?

### 7. Reverse engineering (live data)
- [ ] Record 2 captures at rest and 2 pressing a button several times (for example seat heating)
- [ ] Does the comparison find the right bit?

## How to report a problem

Reports are made **only on GitHub**: <https://github.com/Pirrotto/openmqb/issues/new/choose>

- **Test report**: at the end of your tests, which car and what works or not (goes into the [compatibility list](COMPATIBILITY.md))
- **Bug report**: something does not work or gives a wrong result
- **Signal check**: you checked a database signal on your car

Fill in the form and attach the log file `logs\openmqb.log`. **Before attaching it, hide your car's VIN** (the
17-character chassis number): open the file in a text editor, replace the VIN with `XXXXX` and save. Do the same
in screenshots and in any file from the `backups/` folder you share: backups contain the VIN too.
Reports sent any other way (groups, private messages) will not be followed up: this way everyone can see
what is already known.

If a database signal turns out to be **correct** on your car, report it anyway: it is needed to mark it as verified.
