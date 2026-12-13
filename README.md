# MDIS TRL4: Membrane Distillation Intelligent Supervision (lab scale)

Real-time monitoring and supervision software for an **Air Gap Membrane Distillation (AGMD)** test rig at **TRL 4** (laboratory scale). It reads the plant's sensors, computes performance indicators online, detects abnormal behaviour with a Self-Organizing Map (SOM), and serves everything on a web dashboard.

Part of the SmartSense IA research work on produced-water treatment by membrane distillation (LabMEMS, PEM/COPPE/UFRJ).

## What it does

- **Data acquisition** from field instruments over **Modbus RTU** (serial) and USB serial.
- **Online indicators**, each smoothed with a short moving average:
  - `FP`: permeate flux, from the permeate level/pressure reading
  - `GOR`: Gained Output Ratio
  - `SEC`: Specific Energy Consumption
  - `CALOR`: thermal power, with brine density and specific heat as functions of salinity
- **Anomaly detection** with a Mahalanobis-based SOM; the model lives in `ALGORITHMS_AND_DATA/MODEL/`.
- **Alarms** on GPIO outputs when measurements leave configured limits (`alarm_gpio.py`).
- **IP camera** stream (RTSP) of the rig, shown on the dashboard (`CameraRTSP.py`).
- **REST API** (FastAPI) storing measurements in a SQL database (SQLite by default).
- **Web dashboard** (React + TypeScript + Vite) with telemetry, alerts and authentication.
- Optional remote access through a **Cloudflare Tunnel**.

## Architecture

```
sensors (Modbus RTU / serial)
        │
        ▼
main.py ──► ALGORITHMS_AND_DATA/  (FP, GOR, SEC, CALOR, SOM, alarms)
        │                │
        │                ▼
        └──────►  FASTAPI/ (REST API + database)  ◄──  REACT/frontend (dashboard)
                                   │
                         Cloudflare Tunnel (optional)
```

## Repository layout

| Path | Content |
|---|---|
| `main.py` | Orchestrator: acquisition loop, indicators, SOM service, API, tunnel |
| `ALGORITHMS_AND_DATA/` | Indicators, Modbus/serial configuration, SOM inference, alarms, camera |
| `ALGORITHMS_AND_DATA/MODEL/` | Trained SOM and scaler artifacts |
| `ALGORITHMS_AND_DATA/TESTES/` | Test and debugging scripts |
| `FASTAPI/` | Backend API (`app/api`, `app/db`, `app/core`) |
| `REACT/frontend/` | Dashboard source code |
| `DOCKER/`, `docker-compose.yml` | Containers for frontend (nginx), backend and worker |
| `cloudflared_config.yml` | Cloudflare Tunnel ingress rules |
| `tmux.sh`, `readme_tmux.txt` | Starting the services in a tmux session |

## Running

**With Docker**

```bash
docker compose up -d --build
```

**Without Docker** (e.g. on the Raspberry Pi / edge computer)

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cd REACT/frontend && npm install && npm run build && cd ../..
python main.py
```

Or start everything in tmux:

```bash
chmod +x tmux.sh && ./tmux.sh
tmux attach -t conexao_monstrinho
```

Main environment variables: `ASSET_ID` (default `MD01BR01`) and `LOOP_SECONDS` (default `1.0`). Modbus addresses and serial ports are set in `ALGORITHMS_AND_DATA/Config_modbus.py` and `Config_serial.py`.

## Related repositories

- [`mdis`](https://github.com/smartsenseia/mdis): the same platform for the **TRL 6 pilot plant**
- [`smarthcpv`](https://github.com/smartsenseia/smarthcpv): an earlier variant of this stack

## Author

Ramon de Paoli Mendes, PEM/COPPE/UFRJ
