<p align="center">
  <img src="custom_components/havacum/brand/icon.png" alt="HA Vacuum" width="128" height="128" />
</p>

<p align="center">
  <b>🇬🇧 English</b> &nbsp;|&nbsp;
  <a href="README.ca.md"><b>Català</b></a> &nbsp;|&nbsp;
  <a href="README.es.md"><b>🇪🇸 Español</b></a>
</p>

# HA Vacuum (`havacum`)

**100% local (zero-cloud)** Home Assistant custom integration for Tuya-based laser (LiDAR) robot vacuums. Works completely offline over your local network — even with the robot blocked from the internet and without the Smart Life / Cecotec app.

Full UI, entity states, 30 fault codes, options flow, and the built-in interactive map card are natively translated into **English**, **Catalan (Català)**, and **Spanish (Español)**.

---

## 📋 Table of Contents

1. [Tested Hardware & Compatibility](#1-tested-hardware--compatibility)
2. [Key Features](#2-key-features)
3. [Step 1 — Prerequisites & Local Credentials](#3-step-1--prerequisites--local-credentials)
4. [Step 2 — Install in Home Assistant](#4-step-2--install-in-home-assistant)
5. [Step 3 — Export Your Maps Once (100% Offline Forever)](#5-step-3--export-your-maps-once-100-offline-forever)
6. [Step 4 — Configure Floors, Rooms & HA Areas (Zero JSON)](#6-step-4--configure-floors-rooms--ha-areas-zero-json)
7. [Step 5 — Interactive Map Card & Dashboard](#7-step-5--interactive-map-card--dashboard)
8. [Entities, Services & Fault Events Reference](#8-entities-services--fault-events-reference)
9. [Automation Examples](#9-automation-examples)
10. [CLI Tools (Testing & New Robot Models)](#10-cli-tools-testing--new-robot-models)
11. [Troubleshooting & FAQ](#11-troubleshooting--faq)
12. [Project Status & License](#12-project-status--license)

---

## 1. Tested Hardware & Compatibility

### ✅ Verified & Tested Robot

| Parameter | Tested Value |
| :--- | :--- |
| **Brand & Model** | **Cecotec Conga 9590 Spin Revolution Ultra Power** |
| **Tuya Model ID** | `fgp7cc` |
| **Hardware / Firmware** | `h381v50_1` |
| **Tuya Local Protocol** | `v3.3` (TCP port `6668`) |
| **Laser Protocol Framing** | Version `1` (`DP 15` / `command_trans`) |
| **Charging Dock** | Standard charging dock *(optional auto-empty / mop-wash / mop-dry dock entities are also included — see note below)* |
| **Home Assistant** | `2025.1.0+` (includes official `vacuum.clean_area` & `Segment` API) |

> **Note about self-emptying / mop-washing docks:** Optional base-station entities (*Wash mops*, *Dry mops*, *Auto-empty dustbin*, *Mop wash intensity*, *Auto-empty frequency*) are supported by the protocol and **disabled by default** so users with a standard charging dock don't get clutter. If your variant includes an auto-empty or mop-washing station, simply enable them in **Settings → Devices & Services → HA Vacuum → Device → Entities**.

### 🔎 Other Tuya Laser / LiDAR Vacuums

This integration implements the standard Tuya Local LAN protocol (`v3.3`, `v3.4`, `v3.5`) and the Tuya Laser Vacuum `DP 15` (`command_trans`) binary protocol (framing versions `0` and `1`). Other **Cecotec Conga** or **Tuya-based LiDAR vacuums** using the same DP layout may work out of the box or with minor adjustments.

Before installing on another model, you can safely inspect its Data Points in read-only mode using [`tools/test_connection.py`](tools/test_connection.py) and [`tools/capture_dps.py`](tools/capture_dps.py) (see [Section 10](#10-cli-tools-testing--new-robot-models)).

---

## 2. Key Features

- **100% Local LAN Control (TCP 6668):** Real-time *local push* + automatic reconnection, with zero external Python dependencies (uses `cryptography`, already bundled with Home Assistant). Keeps working with the robot's internet access completely blocked at your router.
- **Official Home Assistant `vacuum.clean_area` API:** Implements `VacuumEntityFeature.CLEAN_AREA`, `Segment`, `async_get_segments()`, and `async_clean_segments()`, with an **active-floor safety guard** so you can never accidentally start rooms belonging to another floor.
- **Built-in Interactive Map Card & Visual Map Editor (`custom:havacum-map-card`):** Automatically registered when you install the integration (no external HACS frontend plugin needed):
  - **Zoom & Pan** (buttons, mouse wheel, or two-finger pinch).
  - **Multi-room selection** by tapping directly on the map or on the room chips (automatically showing your **Home Assistant Area icons**).
  - **Live cleaning room highlight** in green + **Cleaning now** (`current_room`) sensor.
  - **100% local visual map editor:** draw or delete **No-Go** zones, **No-Mop** zones, and **Virtual Walls**, **split** or **merge** rooms, and **rename** rooms — with **automatic persistence inside your local `*_slam.bin` archive** (`AreaSetting`).
- **100% Offline Multi-Floor Switching (`havacum.switch_map`):** Built-in local HTTP server (`/api/havacum/maps/<file>.bin`) serves your exported SLAM archives (`*_slam.bin`) directly from Home Assistant to the robot over LAN — no cloud or Smart Life needed.
- **Full Cleaning Controls:** Sweep only / Mop only / Sweep & Mop (`work_mode`), native suction power dropdown (`suction`), water level (`water_level`), Twice mode (`x2`), intensive Y-pattern mop, carpet mode & auto-boost, cleaning pattern, voice volume, DND, child lock, and consumable tracking.
- **Translated Fault Diagnostics & History:** Sensor **Active fault** (`fault_detail`) decodes all **30 official DP 28 fault codes** in EN / CA / ES, stores a persistent history of the last 50 faults, and fires a `havacum_fault` event for instant push notifications.
- **One-Call Advanced Service (`havacum.clean_rooms`):** Combine rooms + cleaning mode + suction + water level + passes in a single automation action (automatically respects the *Twice x2* switch when `passes` is omitted).

---

## 3. Step 1 — Prerequisites & Local Credentials

To talk directly to the robot over your LAN without cloud servers, you need **3 values** (obtained only once):

1. **Local IP Address** (e.g. `192.168.1.100`)
   - Assign a **static IP (DHCP reservation)** to the robot in your router settings so its IP never changes.
2. **Tuya Device ID (Virtual ID)** (e.g. `bf1234567890abcdef1234`)
3. **Tuya Local Key** (16-character encryption key)

### How to get your Device ID & Local Key (one-time setup)

If you don't already have them from Tuya Local / LocalTuya:

1. Pair your robot with the **Smart Life** (or Tuya Smart) mobile app. *(Tip: inside the app, Device Info → Virtual ID already shows your Device ID.)*
2. Create a free developer account at [iot.tuya.com](https://iot.tuya.com) → **Cloud → Development → Create Cloud Project** (choose the Data Center matching your region, e.g. *Central Europe* for `eu`).
3. Subscribe the project to **IoT Core**, **Device Status Notification**, and (if you also want to export your saved maps in Step 3) **Sweeping Robot Open Service** / **Robot Vacuum Open APIs**.
4. In your project, go to **Devices → Link Tuya App Account** and scan the QR code with Smart Life.
5. Retrieve your `local_key` either:
   - From the Tuya IoT **API Explorer** → *Device Management → Query Device Details* using your Device ID, **or**
   - By running [`tinytuya wizard`](https://github.com/jasonacox/tinytuya) on any computer with your Tuya `Access ID` and `Access Secret`.

> ⚠️ **Important — Only ONE Local Tuya Client at a Time:**
> Tuya devices only accept **one** local TCP connection on port `6668`. Before adding the robot to `havacum`, disable or remove it from `tuya-local` / `localtuya` (or any other script holding the socket).
>
> ⚠️ **Note about Local Key changes:** Re-pairing or factory-resetting the robot in Smart Life generates a new `Local Key`. As long as you don't remove/re-pair it in the app, the key stays valid forever — even offline!

---

## 4. Step 2 — Install in Home Assistant

### Option A: HACS (Recommended)

1. Open **HACS** in Home Assistant.
2. Click the **`⋮`** menu (top right) → **Custom repositories**.
3. Add repository URL:
   ```text
   https://github.com/eloimuns/havacum
   ```
   Select Category: **Integration** → click **Add**.
4. Search for **HA Vacuum** in HACS and click **Download**.
5. **Restart Home Assistant**.

### Option B: Manual Installation

1. Download this repository (Code → Download ZIP) and extract it.
2. Copy the folder `custom_components/havacum` into your Home Assistant config directory so it lives at:
   ```text
   /config/custom_components/havacum/
   ```
3. **Restart Home Assistant**.

### Add the Integration

1. Go to **Settings → Devices & Services → Add Integration**.
2. Search for **HA Vacuum** and select it.
3. Fill in the form:
   - **Device Name:** e.g. `Conga 9590`
   - **Local IP Address:** your robot's static LAN IP (e.g. `192.168.1.100`)
   - **Tuya Device ID (Virtual ID):** your robot's ID
   - **Tuya Local Key:** your 16-character Local Key
   - **Tuya Protocol Version:** `3.3` *(verified for Conga 9590; `3.4` and `3.5` are also available for other models)*
4. Click **Submit**. Home Assistant will test the local TCP connection and create all entities immediately.

---

## 5. Step 3 — Export Your Maps Once (100% Offline Forever)

If you only need basic start/stop/suction/water/mode controls, you can already use the robot right after Step 2.

To unlock the **interactive floorplan map**, **visual room selection**, **map editor**, and **100% offline multi-floor switching**, export your saved maps from Tuya Cloud **one single time**:

### Understanding the two `.bin` map files

| File | What it is | Used for |
| :--- | :--- | :--- |
| **`floor_<id>_<area>.bin`** *(Visual map)* | Standard Tuya map binary containing the floorplan bitmap, room polygons, room IDs, and dock position. | Rendered by Home Assistant (`image` entity & `custom:havacum-map-card`) and used to auto-import all rooms in one click. |
| **`floor_<id>_slam.bin`** *(Robot SLAM archive, `.tar.gz`)* | The robot's real internal SLAM map package (including `AreaSetting`). | **Optional** — needed for **100% offline multi-floor switching (`0x2E`)** and to persist No-Go / No-Mop zones & room renames locally inside the archive. |

### One-time export procedure

1. Make sure your floors are already mapped and saved in Smart Life.
2. *(Only if you have multiple floors and want offline floor switching)*: Open Smart Life and **switch once to each floor** (so Tuya Cloud logs record the recent `0x2E` SLAM archive URLs).
3. Clone or download this repository on any computer with Python 3.
4. Copy `.env.example` to `.env` (`.env` is gitignored and **never** committed):
   ```bash
   cp .env.example .env
   ```
5. Edit `.env` with your credentials:
   ```dotenv
   CONGA_IP=192.168.1.100
   CONGA_DEVICE_ID=your_tuya_device_id
   CONGA_LOCAL_KEY=your_16_char_local_key
   CONGA_PROTOCOL_VERSION=3.3

   # Needed only once for export_maps_once.py
   TUYA_ACCESS_ID=your_tuya_iot_access_id
   TUYA_ACCESS_SECRET=your_tuya_iot_access_secret
   TUYA_REGION=eu
   ```
6. Run the one-time exporter (uses Python's standard library — zero pip installs required):
   ```bash
   python3 tools/export_maps_once.py
   ```
7. Check `captures/maps/`. You will find:
   - `floor_<id>_<area>.bin` (visual map) + `.png` preview so you can visually recognize each floor!
   - `floor_<id>_slam.bin` (real robot SLAM archive, if `0x2E` logs were found).
   - *(Tip: you may rename the files cleanly, e.g. `downstairs.bin` + `downstairs_slam.bin` and `upstairs.bin` + `upstairs_slam.bin`.)*
8. Copy the `.bin` (and optional `*_slam.bin`) files into your Home Assistant folder:
   ```text
   /config/havacum_maps/
   ```
   *(The folder `/config/havacum_maps/` is created automatically by the integration. You can upload files via Samba, Studio Code Server, File Editor, or `scp`.)*

> 🔒 **Going 100% Offline:** Once your maps are in `/config/havacum_maps/` and verified in Step 4, you can **block the robot's WAN/internet access** on your router (keeping LAN access to Home Assistant open). Everything will keep working 100% locally!

---

## 6. Step 4 — Configure Floors, Rooms & HA Areas (Zero JSON)

Everything is configured visually from the Home Assistant UI:

Go to **Settings → Devices & Services → HA Vacuum → Configure**.

### 1. Add each floor / map
Select **Add or edit a floor / map**:
- **Floor / Map name:** e.g. `Downstairs` (or `Upstairs`).
- **Local map file (`/config/havacum_maps/`):** Select the **visual** `.bin` file (e.g. `downstairs.bin`). *(Note: `*_slam.bin` files are automatically hidden from this dropdown to prevent accidentally using a SLAM archive as a visual image.)*
- **Auto-import rooms from `.bin` file:** Keep **checked** ✅ — automatically imports the `Map ID` and every room ID/name!
- **Map ID:** Leave at `0` to read it automatically from the `.bin` file.
- **Optional local URL override:**
  - If you only have **1 floor** (or don't need offline floor switching): leave **empty**.
  - If you want **100% offline multi-floor switching** and copied a `*_slam.bin` file: enter:
    ```text
    /api/havacum/maps/downstairs_slam.bin
    ```
    *(or the full LAN HTTP URL: `http://<YOUR_HA_IP>:8123/api/havacum/maps/downstairs_slam.bin`)*.
    > ⚠️ **Important:** Make sure Home Assistant's **Local network URL** is set to plain `http://<HA_IP>:8123` under **Settings → System → Network** (or enter the full `http://...` URL here), because the robot downloads `*_slam.bin` over local HTTP. **Never** put the visual `.bin` in this URL field (the integration also includes a built-in safety guard against that).

Repeat for every floor (e.g. `Upstairs`).

### 2. Link rooms to Home Assistant Areas (Recommended!)
From the Configure menu, select **Link floor rooms to Home Assistant Areas (all at once)**:
- Pick a floor and match each detected room with your existing Home Assistant Areas on a single screen (matching names are pre-selected automatically!).
- **Why do this?**
  1. Unlocks Home Assistant's official `vacuum.clean_area` action (voice assistants, Assist, native HA automations).
  2. Automatically displays your **Home Assistant Area icons** directly on the interactive map card chips!

### 3. Rename rooms or manage restricted zones
- **Rename all rooms on a floor:** Quickly rename all rooms or add custom IDs (`ID=Name`).
- **Manage restricted zones:** Add/remove No-Go / No-Mop zones by coordinates (or use the much easier **visual editor directly on the map card** in Step 5!).
- **Advanced protocol settings:** Change laser framing version (`0` or `1`, default `1` for Conga 9590).

---

## 7. Step 5 — Interactive Map Card & Dashboard

### Built-in Interactive Card (`custom:havacum-map-card`)

The interactive map card is **bundled inside the integration** and registered automatically with Home Assistant — **you do not need to install any separate Lovelace plugin or HACS frontend resource**.

*(After installing or updating `havacum`, do a hard browser refresh — `Ctrl+Shift+R` / `Cmd+Shift+R` — or reload the Home Assistant mobile app cache.)*

Add a **Manual** card to any dashboard:

```yaml
type: custom:havacum-map-card
```

*(Optional: you can add `title: My Vacuum` if you want a custom header; otherwise it automatically displays the active floor name or localized title.)*

#### What you can do directly on the card
- **Clean Mode (default):**
  - Tap **one or multiple rooms** directly on the map or on the room chips (numbered in cleaning order) → press **Clean**.
  - **Zoom & Pan:** use the `+` / `-` / `⟲` buttons, mouse wheel, or two-finger pinch to zoom into small rooms.
  - **Live feedback:** the room currently being cleaned glows in **green** with a live status badge.
  - **Multi-floor tabs:** switch floors directly from the card header when 2+ floors are configured.
- **Edit Map Mode (`✏️ Edit map`):**
  - ✋ **Pan** — move around while zoomed in.
  - 🚫 **No-Go** — drag a rectangle to keep the robot completely out.
  - 💧 **No-Mop** — drag a rectangle to sweep only (no mopping).
  - 🧱 **Wall** — drag a line to draw a virtual barrier wall.
  - 🗑️ **Delete** — tap any zone/wall on the map or its chip below to remove it.
  - ✂️ **Split** — drag a cut line across a room to split it into two.
  - 🔗 **Merge** — select 2 adjacent rooms and merge them.
  - 🏷️ **Rename** — rename any room directly on the robot.
  - 💾 **Save to robot & map** — sends changes locally via `DP 15` AND automatically persists them into your local `*_slam.bin` (`AreaSetting`) so they survive offline floor switches!

### Ready-to-Use Complete Dashboard Templates

Copy-pasteable complete dashboards (Main controls + Interactive map + 6 clean dropdowns + Quick switches + Live telemetry) are included in all 3 languages:

- 🇬🇧 English: [`examples/dashboard_card.yaml`](examples/dashboard_card.yaml)
- Català: [`examples/dashboard_card.ca.yaml`](examples/dashboard_card.ca.yaml)
- 🇪🇸 Español: [`examples/dashboard_card.es.yaml`](examples/dashboard_card.es.yaml)

> **Tip:** Replace `conga_9590` in the example YAML with the entity slug matching the **Device Name** you entered in Step 2.

---

## 8. Entities, Services & Fault Events Reference

### Entities Created

| Platform | Entity Key | Description | DP / Notes |
| :--- | :--- | :--- | :--- |
| **Vacuum** | `vacuum` | Start, pause, stop, return to dock, locate, fan speed, `vacuum.clean_area` | DPs 1, 2, 3, 4, 5, 9, 11, 15 |
| **Image** | `map_image` | Rendered floorplan PNG with rooms, zones, walls & dock | Local `.bin` + live DP 15 |
| **Select** | `work_mode` | Sweep & Mop / Sweep only / Mop only | DP 41 |
| **Select** | `suction` | Off / Gentle / Normal / Strong / Max | DP 9 |
| **Select** | `water_level` | Off / Low / Medium / High | DP 10 |
| **Select** | `cleaning_way` | Smart / Twice x2 / Scrubbing / Edges / Spiral / Square spiral | DP 105 |
| **Select** | `carpet_mode` | Avoid carpets / Adaptive / Ignore | DP 44 *(Config)* |
| **Select** | `active_map` | Active floor / map selector | Appears when ≥1 floor configured |
| **Select** | `self_clean_strength` | Mop wash intensity (Fast / Daily / Deep) | DP 52 *(Optional dock — disabled by default)* |
| **Switch** | `twice_mode` | Twice mode (`x2` passes for room/area cleaning) | Local coordinator setting |
| **Switch** | `y_mop` | Intensive Y-pattern mopping | DP 104 |
| **Switch** | `auto_boost` | Carpet suction auto-boost | DP 45 |
| **Switch** | `sound_switch` | Voice prompts | DP 108 *(Config)* |
| **Switch** | `do_not_disturb` | Do not disturb | DP 25 *(Config)* |
| **Switch** | `resume_cleaning` | Resume cleaning after recharge | DP 27 *(Config)* |
| **Switch** | `child_lock` | Child lock | DP 47 *(Config)* |
| **Switch** | `self_clean` | Wash mops | DP 49 *(Optional dock — disabled by default)* |
| **Switch** | `drying` | Dry mops | DP 50 *(Optional dock — disabled by default)* |
| **Switch** | `dust_collection` | Auto-empty dustbin | DP 38 *(Optional dock — disabled by default)* |
| **Number** | `volume` | Voice volume (`0–100`) | DP 26 *(Config)* |
| **Number** | `dust_collection_freq` | Auto-empty frequency (`0–10`) | DP 37 *(Optional dock — disabled by default)* |
| **Sensor** | `battery` | Battery level (`%`) | DP 8 |
| **Sensor** | `status` | Detailed robot status (19 translated states) | DP 5 |
| **Sensor** | `current_room` | **Cleaning now** — live active room(s) | DP 15 (`0x59`) + active clean |
| **Sensor** | `fault_detail` | **Active fault** — 30 translated fault codes + `fault_history` (last 50) | DP 28 |
| **Sensor** | `clean_time` / `clean_area` | Current session duration (`min`) & area (`m²`) | DPs 6, 7 |
| **Sensor** | `clean_area_total` / `clean_time_total` / `clean_count_total` | Lifetime totals (`m²`, `min`, count) | DPs 29, 31, 30 |
| **Sensor** | `side_brush_life` / `main_brush_life` / `filter_life` / `mop_life` | Remaining consumable life (`min`) | DPs 17, 19, 21, 23 |
| **Sensor** | `discovered_rooms` | Count + attributes (`room_ids`, `room_names`, `last_room_clean`) | Passive DP 15 discovery |
| **Sensor** | `restricted_zones` | Count + attributes (`zones`, `virtual_walls`) | DP 15 (`0x39` / `0x13`) |
| **Binary Sensor** | `mop_installed` | Whether the mop pad/module is attached | DP 40 |
| **Binary Sensor** | `fault` | Problem indicator (`on` when any fault is active) + fault attributes | DP 28 |

### Services (Actions)

| Service | Description |
| :--- | :--- |
| `vacuum.clean_area` | Official Home Assistant action to clean linked HA Areas (with active-floor safety guard). |
| `havacum.clean_rooms` | Clean rooms by name or numeric ID with optional overrides: `work_mode`, `suction`, `water_level`, `passes` (`1–3`, respects *Twice x2* when omitted), `map_name`. |
| `havacum.switch_map` | Switch active floor map locally (`map_name`, optional `map_id` and `url`). |
| `havacum.set_restricted_zones` | Set No-Go / No-Mop zones on the active map (empty list clears all). |
| `havacum.set_virtual_walls` | Set virtual barrier walls on the active map (empty list clears all). |
| `havacum.split_room` | Split a room along line `(x1, y1)-(x2, y2)` (`0x1C`). |
| `havacum.merge_rooms` | Merge two adjacent rooms (`0x1E`). |
| `havacum.rename_rooms` | Save room names directly onto the robot (`0x24`). |
| `havacum.set_room_order` | Set preferred room cleaning sequence (`0x26`). |
| `havacum.send_raw_command` | Send a raw hex frame to `DP 15` (advanced protocol testing). |

### Custom Event: `havacum_fault`

Whenever the robot reports a non-zero fault (`DP 28`), `havacum` fires the event `havacum_fault`:

```yaml
event_type: havacum_fault
data:
  entry_id: "..."
  device_name: "Conga 9590"
  fault_code: 4096
  faults: ["middle_sweep"]
  primary_fault: "middle_sweep"
  time: "2026-12-27T10:15:32+01:00"
```

---

## 9. Automation Examples

### Clean linked Home Assistant Areas (`vacuum.clean_area`)

```yaml
action: vacuum.clean_area
target:
  entity_id: vacuum.conga_9590
data:
  cleaning_area_id:
    - kitchen
    - living_room
```

### Monday: Mop Kitchen & Living Room (single action)

```yaml
alias: "Monday: Mop kitchen and living room"
triggers:
  - trigger: time
    at: "10:00:00"
conditions:
  - condition: time
    weekday: [mon]
actions:
  - action: havacum.clean_rooms
    data:
      rooms:
        - Kitchen
        - Living Room
      work_mode: only_mop
      water_level: high
      passes: 1
```

### Tuesday: Sweep Kitchen at Strong suction

```yaml
alias: "Tuesday: Sweep kitchen"
triggers:
  - trigger: time
    at: "10:00:00"
conditions:
  - condition: time
    weekday: [tue]
actions:
  - action: havacum.clean_rooms
    data:
      rooms:
        - Kitchen
      work_mode: only_sweep
      suction: strong
      passes: 1
```

### Instant phone notification on any robot fault (`havacum_fault`)

```yaml
alias: "Vacuum fault alert"
triggers:
  - trigger: event
    event_type: havacum_fault
actions:
  - action: notify.mobile_app_my_phone
    data:
      title: "⚠️ {{ trigger.event.data.device_name }}"
      message: "Fault detected: {{ trigger.event.data.faults | join(', ') }}"
```

---

## 10. CLI Tools (Testing & New Robot Models)

The `tools/` directory includes standalone Python scripts for verifying local connectivity, exporting maps once, or reverse-engineering another Tuya laser robot model.

1. Copy `.env.example` to `.env` and fill in your local credentials (`.env` is gitignored and never pushed).
2. **Read-only connection test** (lists all live DPs):
   ```bash
   python3 tools/test_connection.py
   ```
3. **Live DP monitor & `DP 15` binary frame decoder** (watch real-time frames while using Smart Life):
   ```bash
   python3 tools/capture_dps.py --duration 300
   ```
4. **One-time map & SLAM archive exporter** (downloads `.bin` + `*_slam.bin` + `.png` previews):
   ```bash
   python3 tools/export_maps_once.py
   ```
5. **Interactive local command verification** (`room_0x58`, `map_0x2e`, `query_map_info`, `dock`):
   ```bash
   python3 tools/test_local_commands.py query_map_info
   ```

---

## 11. Troubleshooting & FAQ

- **"Could not connect to the vacuum over LAN" (`cannot_connect`):**
  1. Check that the robot is powered on and connected to Wi-Fi, and verify its IP address (set a static DHCP reservation in your router).
  2. Make sure **no other integration** (`tuya-local`, `localtuya`, or a running CLI tool) is connected to the robot on TCP port `6668`.
  3. Double-check the `Device ID`, `Local Key` (remember it changes if you re-pair the device in Smart Life), and protocol version (`3.3` for Conga 9590; try `3.4` or `3.5` for newer Tuya models).

- **The `custom:havacum-map-card` doesn't appear or shows "Custom element doesn't exist":**
  - Clear your browser cache / do a hard reload (`Ctrl+Shift+R` or `Cmd+Shift+R`). On the Home Assistant mobile app, go to **Settings → Companion App → Troubleshooting → Reset frontend cache**.

- **Map card says "No `.bin` map found in `/config/havacum_maps/`":**
  - Make sure you copied the visual `.bin` file exported in [Step 3](#5-step-3--export-your-maps-once-100-offline-forever) into `/config/havacum_maps/` and selected it in **Settings → Devices & Services → HA Vacuum → Configure → Add or edit a floor / map**.

- **Offline floor switching doesn't change the map on the robot:**
  1. Confirm you exported the real **SLAM archive (`*_slam.bin`)** (it is a `.tar.gz` archive, not the visual map `.bin`) and copied it to `/config/havacum_maps/`.
  2. In **Configure → Add or edit floor / map**, confirm **Optional local URL** points to `/api/havacum/maps/<floor>_slam.bin` (or `http://<HA_IP>:8123/api/havacum/maps/<floor>_slam.bin`).
  3. Ensure Home Assistant is reachable over plain **HTTP** from the robot's LAN subnet (most vacuums cannot validate self-signed HTTPS certificates).

- **Why are auto-empty / mop-washing switches missing?**
  - They are disabled by default for standard-dock models. Enable them under **Settings → Devices & Services → HA Vacuum → Device → Entities**.

---

## 12. Project Status & License

- [x] 100% local Tuya LAN v3.3 / v3.4 / v3.5 client with real-time push & automatic reconnection
- [x] Verified DP mapping for **Cecotec Conga 9590 Spin Revolution Ultra Power** (`fgp7cc` / `h381v50_1`)
- [x] Official Home Assistant `vacuum.clean_area` (`Segment`) API + active-floor safety guard + **EN / CA / ES** translations
- [x] Live-verified `DP 15` binary protocol: room cleaning (`0x58`/`0x59`), restricted zones (`0x38`/`0x39`), virtual walls (`0x12`/`0x13`), split/merge/rename/order (`0x1C`/`0x1E`/`0x24`/`0x26`)
- [x] 100% offline local SLAM map server (`0x2E`/`0x2F`) + automatic `AreaSetting` persistence inside `*_slam.bin`
- [x] Built-in interactive Lovelace card `custom:havacum-map-card` (zoom/pan, multi-room selection with HA Area icons, live green cleaning highlight, visual map editor)
- [x] 30 translated fault codes (`fault_detail` + persisted 50-fault history + `havacum_fault` event) and live `current_room` sensor

### License

[MIT](LICENSE)
