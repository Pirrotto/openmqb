# Componenti di terze parti

OpenMQBevo usa queste librerie e questi dati, ognuno con la propria licenza:

| Componente | Uso | Licenza |
|---|---|---|
| [opendbc](https://github.com/commaai/opendbc) (comma.ai) | origine dei database `db/mqb_evo/buses/ext` (file `vw_mqbevo.dbc`) e `db/mqb/buses/ext` (file `vw_mqb.dbc`) | MIT, testo in `db/<piattaforma>/licenses/opendbc-LICENSE.txt` |
| [python-can](https://github.com/hardbyte/python-can) | comunicazione con l'adattatore CAN | LGPL-3.0 |
| [can-isotp](https://github.com/pylessard/python-can-isotp) | trasporto ISO-TP | MIT |
| [udsoncan](https://github.com/pylessard/python-udsoncan) | protocollo diagnostico UDS | MIT |
| [FastAPI](https://github.com/fastapi/fastapi), [Starlette](https://github.com/encode/starlette), [Pydantic](https://github.com/pydantic/pydantic) | interfaccia web | MIT / BSD-3-Clause |
| [Uvicorn](https://github.com/encode/uvicorn) | server web | BSD-3-Clause |
| [PyYAML](https://github.com/yaml/pyyaml) | lettura del database | MIT |
| [pySerial](https://github.com/pyserial/pyserial) | adattatori seriali (slcan) | BSD-3-Clause |
| [PyInstaller](https://github.com/pyinstaller/pyinstaller) | creazione dell'eseguibile (solo build) | GPL-2.0 con eccezione per i programmi creati |

Il formato del database è ispirato a [PSA-RE](https://github.com/prototux/PSA-RE). Da PSA-RE non sono stati copiati dati.

VW, Volkswagen, Skoda, Seat, Cupra e Audi sono marchi dei rispettivi proprietari. OpenMQBevo è un progetto
indipendente, non collegato né approvato dal gruppo Volkswagen.
