# Third-party components

OpenMQB uses these libraries and data, each under its own license:

| Component | Used for | License |
|---|---|---|
| [opendbc](https://github.com/commaai/opendbc) (comma.ai) | source of the `db/mqb_evo/buses/ext` (file `vw_mqbevo.dbc`) and `db/mqb/buses/ext` (file `vw_mqb.dbc`) databases | MIT, text in `db/<platform>/licenses/opendbc-LICENSE.txt` |
| [python-can](https://github.com/hardbyte/python-can) | communication with the CAN adapter | LGPL-3.0 |
| [can-isotp](https://github.com/pylessard/python-can-isotp) | ISO-TP transport | MIT |
| [udsoncan](https://github.com/pylessard/python-udsoncan) | UDS diagnostic protocol | MIT |
| [FastAPI](https://github.com/fastapi/fastapi), [Starlette](https://github.com/encode/starlette), [Pydantic](https://github.com/pydantic/pydantic) | web interface | MIT / BSD-3-Clause |
| [Uvicorn](https://github.com/encode/uvicorn) | web server | BSD-3-Clause |
| [PyYAML](https://github.com/yaml/pyyaml) | reading the database | MIT |
| [pySerial](https://github.com/pyserial/pyserial) | serial adapters (slcan) | BSD-3-Clause |
| [PyInstaller](https://github.com/pyinstaller/pyinstaller) | building the executable (build only) | GPL-2.0 with an exception for the programs it builds |

The database format is inspired by [PSA-RE](https://github.com/prototux/PSA-RE). No data was copied from PSA-RE.

VW, Volkswagen, Skoda, Seat, Cupra and Audi are trademarks of their respective owners. OpenMQB is an independent
project, not affiliated with or endorsed by the Volkswagen Group.
