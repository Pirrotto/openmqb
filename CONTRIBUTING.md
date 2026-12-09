# Contributing to OpenMQB

🇬🇧 English · 🇮🇹 [Italiano](CONTRIBUTING.it.md). Issues and pull requests can be written in English or Italian.

Thanks for wanting to help! OpenMQB was created by **Pirrotto** and is open source (GPL-3.0 license).
Every change goes through a **pull request** and is merged only after the maintainer's approval.

## Reports

Bugs, ideas and signal checks are reported **only on GitHub**, in
[Issues](https://github.com/Pirrotto/openmqb/issues), using the provided templates.
Reports sent any other way (groups, private messages, email) will not be followed up: this way everyone can see
what is already known and what has already been fixed.

**Never publish your car's VIN** (the 17-character chassis number) in logs, screenshots or backup files (the `backups/` folder contains it too): replace it with `XXXXX` first.

## Pull requests

1. Fork the repository and create a branch (`git checkout -b fix-something`)
2. Make your change and check that the tests pass: `pip install -r requirements-dev.txt`, then `python -m pytest`
3. Try it with the simulator: `python -m openmqb --sim`
4. Open the pull request filling in the template, including the agreement checkbox below

Gladly accepted:

- **signals verified** on a real car (state model, year and how you verified it)
- **new signals** found with reverse engineering
- confirmed ECU **diagnostic IDs**
- **tested codings** for the [coding database](codings/), only ones you have tried yourself
- fixes, translations, improvements to the interface and the documentation

Not accepted:

- **proprietary data** copied from ODX, ODIS, VCDS, ElsaPro, ETKA or similar
- features to **bypass SFD**, the immobilizer or other protections, to **alter the odometer**, or to program keys
  or ECUs (flashing)

### Style

- Readable Python code. Messages shown to the user are currently in Italian; comments may be in English or Italian
- In the database: signal names as in the source; `label.it` / `label.en` for descriptions; `verified: true`
  only if verified on a real car

## Contributor License Agreement (CLA)

By opening a pull request, or sending a "Tested coding" issue, and ticking the agreement checkbox, you declare that:

1. the contribution is your own work, or you have the right to submit it, and it contains no third-party material
   under rights incompatible with this agreement;
2. the contribution is published in the project under the **GPL-3.0** license, except contributions to the coding
   database (`codings/` folder and "Tested coding" issues), which are published under the **CC BY-NC-SA 4.0** license;
3. you grant **Pirrotto**, author and maintainer of OpenMQB, a perpetual, worldwide, royalty-free, non-exclusive and
   irrevocable license to use, modify, distribute and **license your contribution also under licenses other than
   GPL-3.0 and CC BY-NC-SA 4.0**, including commercial licenses;
4. you keep all rights to your contribution: you can keep using it as you wish.

Point 3 lets the author offer, in the future, a commercial version of the program alongside the open source one,
which stays available under the GPL-3.0 license.
