<p align="center">
  <img src="custom_components/havacum/brand/icon.png" alt="HA Vacuum" width="128" height="128" />
</p>

<p align="center">
  <a href="README.md"><b>🇬🇧 English</b></a> &nbsp;|&nbsp;
  <b>Català</b> &nbsp;|&nbsp;
  <a href="README.es.md"><b>🇪🇸 Español</b></a>
</p>

# HA Vacuum (`havacum`)

Integració personalitzada **100% local (sense núvol)** per a Home Assistant orientada a robots aspiradors làser (LiDAR) basats en Tuya. Funciona completament fora de línia per xarxa local — fins i tot amb el robot **bloquejat a internet** al router i sense necessitat de l'app Smart Life / Cecotec.

Tota la interfície, els estats, els 30 codis d'error, l'assistent de configuració i la targeta de mapa interactiu integrada estan traduïts de forma nativa al **Català**, **Castellà** i **Anglès**.

---

## 📋 Índex

1. [Robot provat i compatibilitat](#1-robot-provat-i-compatibilitat)
2. [Funcionalitats principals](#2-funcionalitats-principals)
3. [Pas 1 — Requisits previs i credencials locals](#3-pas-1--requisits-previs-i-credencials-locals)
4. [Pas 2 — Instal·lació a Home Assistant](#4-pas-2--installació-a-home-assistant)
5. [Pas 3 — Exportar els mapes un sol cop (100% offline per sempre)](#5-pas-3--exportar-els-mapes-un-sol-cop-100-offline-per-sempre)
6. [Pas 4 — Configurar plantes, habitacions i Àrees de HA (sense JSON)](#6-pas-4--configurar-plantes-habitacions-i-àrees-de-ha-sense-json)
7. [Pas 5 — Targeta de mapa interactiu i Tauler (Dashboard)](#7-pas-5--targeta-de-mapa-interactiu-i-tauler-dashboard)
8. [Referència d'entitats, serveis i esdeveniments d'error](#8-referència-dentitats-serveis-i-esdeveniments-derror)
9. [Exemples d'automatitzacions](#9-exemples-dautomatitzacions)
10. [Eines de terminal (proves i altres models de robot)](#10-eines-de-terminal-proves-i-altres-models-de-robot)
11. [Resolució de problemes (FAQ)](#11-resolució-de-problemes-faq)
12. [Estat del projecte i Llicència](#12-estat-del-projecte-i-llicència)

---

## 1. Robot provat i compatibilitat

### ✅ Robot verificat i provat en producció

| Paràmetre | Valor verificat |
| :--- | :--- |
| **Marca i model** | **Cecotec Conga 9590 Spin Revolution Ultra Power** |
| **Model ID de Tuya** | `fgp7cc` |
| **Maquinari / Firmware** | `h381v50_1` |
| **Protocol Tuya Local** | `v3.3` (port TCP `6668`) |
| **Trama protocol làser** | Versió `1` (`DP 15` / `command_trans`) |
| **Base de càrrega** | Base de càrrega estàndard *(les entitats opcionals de base d'autobuidatge / rentat / assecat de mopes també hi són incloses — vegeu nota a sota)* |
| **Home Assistant** | `2025.1.0+` (inclou l'API oficial `vacuum.clean_area` i `Segment`) |

> **Nota sobre bases d'autobuidatge / rentat de mopes:** Les entitats opcionals de base avançada (*Rentar mopes*, *Assecar mopes*, *Buidatge automàtic de pols*, *Intensitat rentat de mopes*, *Freqüència de buidatge*) estan suportades pel protocol però venen **desactivades per defecte** per no embrutar la interfície als usuaris amb base normal. Si el teu model té base d'autobuidatge o rentat de mopes, només cal activar-les a **Ajustos → Dispositius i serveis → HA Vacuum → Dispositiu → Entitats**.

### 🔎 Altres robots aspiradors làser (LiDAR) basats en Tuya

Aquesta integració implementa el protocol estàndard Tuya Local LAN (`v3.3`, `v3.4`, `v3.5`) i el protocol binari làser `DP 15` (`command_trans`) en versions de trama `0` i `1`. Altres models **Cecotec Conga** o **robots làser Tuya** amb el mateix esquema de DPs poden funcionar directament o amb petits ajustos.

Abans d'instal·lar-ho en un altre model, pots comprovar els seus *Data Points* de manera segura en mode només lectura amb [`tools/test_connection.py`](tools/test_connection.py) i [`tools/capture_dps.py`](tools/capture_dps.py) (vegeu [Secció 10](#10-eines-de-terminal-proves-i-altres-models-de-robot)).

---

## 2. Funcionalitats principals

- **Comunicació 100% local per LAN (TCP 6668):** *Local push* en temps real + reconnexió automàtica, sense cap dependència externa de Python (fa servir `cryptography`, que ja ve amb Home Assistant). Funciona fins i tot amb el robot bloquejat a internet des del router.
- **API oficial `vacuum.clean_area` de Home Assistant:** Implementa `VacuumEntityFeature.CLEAN_AREA`, `Segment`, `async_get_segments()` i `async_clean_segments()`, amb **protecció de planta activa** per evitar enviar per error habitacions d'un altre pis.
- **Targeta interactiva i Editor visual de mapes integrat (`custom:havacum-map-card`):** Es registra automàticament en instal·lar la integració (sense plugins externs de HACS):
  - **Zoom i desplaçament (Pan)** amb botons, roda del ratolí o pessic amb dos dits al mòbil.
  - **Selecció múltiple d'habitacions** tocant directament el mapa o els botons/xips (mostrant automàticament les **icones de les teves Àrees de Home Assistant**).
  - **Ressaltat en verd en directe** de l'habitació que s'està netejant + sensor **Netejant ara** (`current_room`).
  - **Editor local de mapes:** dibuixa o esborra zones **No-Go**, **No-Mop** i **parets virtuals**, **divideix** o **fusiona** habitacions i **canvia'ls el nom**, amb **persistència automàtica dins del teu fitxer local `*_slam.bin`** (`AreaSetting`).
- **Canvi de planta / mapa 100% offline (`havacum.switch_map`):** Servidor HTTP local integrat (`/api/havacum/maps/<fitxer>.bin`) que serveix els fitxers SLAM (`*_slam.bin`) directament de Home Assistant al robot per LAN, sense núvol ni Smart Life.
- **Control complet de neteja:** Només escombrar / Només fregar / Escombrar i fregar (`work_mode`), desplegable natiu de potència d'aspiració (`suction`), nivell d'aigua (`water_level`), Mode Twice (`x2`), fregat intensiu en Y, mode catifes i turbo catifes, patró de neteja, volum, no molestar, bloqueig infantil i vida útil de consumibles.
- **Diagnòstic d'errors traduït i historial persistent:** El sensor **Error actiu** (`fault_detail`) tradueix els **30 codis oficials de DP 28** (CA / ES / EN), desa un historial persistent dels últims 50 errors i dispara l'esdeveniment `havacum_fault` per rebre notificacions al mòbil.
- **Servei avançat `havacum.clean_rooms`:** Combina habitacions + mode + potència + aigua + passades en una sola acció d'automatització (respecta automàticament l'interruptor *Mode Twice x2* si no s'indica `passes`).

---

## 3. Pas 1 — Requisits previs i credencials locals

Per comunicar-te directament amb el robot per la teva xarxa local sense núvol, necessites **3 dades** (només s'han d'obtenir un sol cop):

1. **Adreça IP local** (ex. `192.168.1.100`)
   - Assigna una **IP estàtica (reserva DHCP)** al robot des del teu router perquè la IP no canviï mai.
2. **Tuya Device ID (ID virtual)** (ex. `bf1234567890abcdef1234`)
3. **Tuya Local Key** (clau de xifratge de 16 caràcters)

### Com obtenir el Device ID i la Local Key (un sol cop)

Si encara no els tens de Tuya Local / LocalTuya:

1. Vincula el robot a l'app mòbil **Smart Life** (o Tuya Smart). *(Consell: dins de l'app, a Informació del dispositiu → ID virtual ja pots veure el Device ID.)*
2. Crea un compte gratuït de desenvolupador a [iot.tuya.com](https://iot.tuya.com) → **Cloud → Development → Create Cloud Project** (tria el centre de dades de la teva regió, ex. *Central Europe* per a `eu`).
3. Subscriu el projecte a **IoT Core**, **Device Status Notification** i (si també vols exportar els mapes al Pas 3) **Sweeping Robot Open Service** / **Robot Vacuum Open APIs**.
4. Dins el projecte, ves a **Devices → Link Tuya App Account** i escaneja el codi QR amb Smart Life.
5. Obtén la `local_key`:
   - Des de l'**API Explorer** de Tuya IoT → *Device Management → Query Device Details* posant el teu Device ID, **o bé**
   - Executant [`tinytuya wizard`](https://github.com/jasonacox/tinytuya) a qualsevol ordinador amb el teu `Access ID` i `Access Secret` de Tuya.

> ⚠️ **Important — Només UN client Tuya Local alhora:**
> Els dispositius Tuya només accepten **una única** connexió TCP local al port `6668`. Abans d'afegir el robot a `havacum`, desactiva'l o elimina'l de `tuya-local` / `localtuya` (o qualsevol script que el tingui obert).
>
> ⚠️ **Nota sobre la Local Key:** Si elimines i tornes a vincular el robot a Smart Life, es genera una nova `Local Key`. Mentre no el desvinculis de l'app, la clau serveix per sempre — fins i tot sense internet!

---

## 4. Pas 2 — Instal·lació a Home Assistant

### Opció A: HACS (Recomanat)

1. Obre **HACS** a Home Assistant.
2. Prem el menú **`⋮`** (a dalt a la dreta) → **Repositoris personalitzats**.
3. Afegeix la URL del repositori:
   ```text
   https://github.com/eloimuns/havacum
   ```
   Tria Categoria: **Integració** → prem **Afegir**.
4. Cerca **HA Vacuum** dins de HACS i prem **Descarregar**.
5. **Reinicia Home Assistant**.

### Opció B: Instal·lació manual

1. Descarrega aquest repositori (Code → Download ZIP) i descomprimeix-lo.
2. Copia la carpeta `custom_components/havacum` dins la carpeta de configuració de Home Assistant perquè quedi a:
   ```text
   /config/custom_components/havacum/
   ```
3. **Reinicia Home Assistant**.

### Afegir la integració

1. Ves a **Ajustos → Dispositius i serveis → Afegir integració**.
2. Cerca **HA Vacuum** i selecciona'l.
3. Omple el formulari:
   - **Nom del dispositiu:** ex. `Conga 9590`
   - **Adreça IP local:** la IP fixa del robot a la teva xarxa (ex. `192.168.1.100`)
   - **ID de dispositiu Tuya (ID virtual):** l'ID del teu robot
   - **Clau local (Local Key):** la clau de 16 caràcters
   - **Versió del protocol Tuya:** `3.3` *(verificat per al Conga 9590; `3.4` i `3.5` disponibles per a altres models)*
4. Prem **Enviar**. Home Assistant comprovarà la connexió local TCP i crearà totes les entitats a l'instant.

---

## 5. Pas 3 — Exportar els mapes un sol cop (100% offline per sempre)

Si només vols control bàsic (iniciar, pausar, base, aspiració, aigua, modes), ja pots utilitzar el robot tot just acabar el Pas 2.

Per activar el **mapa interactiu**, la **selecció visual d'habitacions**, l'**editor de zones** i el **canvi de planta 100% offline**, exporta els teus mapes des del núvol de Tuya **un sol cop**:

### Els dos tipus de fitxers `.bin`

| Fitxer | Què és | Per a què serveix |
| :--- | :--- | :--- |
| **`floor_<id>_<area>.bin`** *(Mapa visual)* | Fitxer binari de mapa Tuya amb el plànol, els polígons de les habitacions, els seus IDs/noms i la posició de la base. | El dibuixa Home Assistant (entitat `image` i targeta `custom:havacum-map-card`) i serveix per auto-importar totes les habitacions en un clic. |
| **`floor_<id>_slam.bin`** *(Arxiu SLAM del robot, `.tar.gz`)* | El paquet intern real del mapa SLAM del robot (inclou `AreaSetting`). | **Opcional** — necessari per **canviar de planta 100% offline (`0x2E`)** i desar localment les zones No-Go / No-Mop i noms d'habitacions dins l'arxiu. |

### Procés d'exportació (un sol cop)

1. Assegura't que el robot ja ha escanejat i desat les teves plantes a Smart Life.
2. *(Només si tens diverses plantes i vols canviar de pis sense internet)*: Obre Smart Life i **canvia un cop a cada planta** (així el registre de Tuya desa les comandes `0x2E` recents amb les URLs dels arxius SLAM).
3. Clona o descarrega aquest repositori en qualsevol ordinador amb Python 3.
4. Copia `.env.example` a `.env` (`.env` és al `.gitignore` i **mai** es puja a git):
   ```bash
   cp .env.example .env
   ```
5. Edita `.env` amb les teves dades:
   ```dotenv
   CONGA_IP=192.168.1.100
   CONGA_DEVICE_ID=el_teu_device_id
   CONGA_LOCAL_KEY=la_teva_local_key_16_chars
   CONGA_PROTOCOL_VERSION=3.3

   # Només necessari un sol cop per executar export_maps_once.py
   TUYA_ACCESS_ID=el_teu_tuya_access_id
   TUYA_ACCESS_SECRET=el_teu_tuya_access_secret
   TUYA_REGION=eu
   ```
6. Executa l'exportador (només usa llibreria estàndard de Python, no cal instal·lar res amb pip):
   ```bash
   python3 tools/export_maps_once.py
   ```
7. Revisa la carpeta `captures/maps/`. Hi trobaràs:
   - `floor_<id>_<area>.bin` (mapa visual) + una imatge `.png` de previsualització per identificar cada pis fàcilment!
   - `floor_<id>_slam.bin` (arxiu SLAM real del robot, si s'han trobat registres `0x2E`).
   - *(Consell: pots reanomenar-los de forma clara, ex. `planta_baixa.bin` + `planta_baixa_slam.bin` i `atic.bin` + `atic_slam.bin`.)*
8. Copia els fitxers `.bin` (i els `*_slam.bin` opcionals) dins del teu Home Assistant a la carpeta:
   ```text
   /config/havacum_maps/
   ```
   *(La integració crea `/config/havacum_maps/` automàticament. Pots pujar-los per Samba, Studio Code Server, File Editor o `scp`.)*

> 🔒 **Mode 100% Offline:** Quan tinguis els mapes a `/config/havacum_maps/` i comprovats al Pas 4, ja pots **bloquejar l'accés a internet (WAN) del robot** al router (mantenint la xarxa local cap a Home Assistant). Tot continuarà funcionant 100% en local!

---

## 6. Pas 4 — Configurar plantes, habitacions i Àrees de HA (sense JSON)

Tot es configura visualment des de la interfície de Home Assistant:

Ves a **Ajustos → Dispositius i serveis → HA Vacuum → Configura**.

### 1. Afegir cada planta / mapa
Tria **Afegir o editar planta / mapa**:
- **Nom de la planta:** ex. `Planta baixa` (o `Àtic`).
- **Fitxer de mapa local (`/config/havacum_maps/`):** Tria el fitxer **visual** `.bin` (ex. `planta_baixa.bin`). *(Els fitxers `*_slam.bin` s'oculten automàticament d'aquest desplegable per evitar confusions.)*
- **Auto-importar totes les habitacions del fitxer `.bin`:** Deixa-ho **marcat** ✅ — importa automàticament l'`ID del mapa` i totes les habitacions!
- **ID del mapa:** Deixa-ho a `0` per llegir-lo automàticament del `.bin`.
- **URL local personalitzada:**
  - Si només tens **1 planta** (o no necessites canviar de planta offline): deixa-ho **buit**.
  - Si vols **canviar de planta 100% offline** i has copiat el fitxer `*_slam.bin`: escriu:
    ```text
    /api/havacum/maps/planta_baixa_slam.bin
    ```
    *(o bé la URL completa local: `http://<IP_DEL_TEU_HA>:8123/api/havacum/maps/planta_baixa_slam.bin`)*.
    > ⚠️ **Important:** Assegura't que la **URL de xarxa local** de Home Assistant estigui definida en `http://<IP_HA>:8123` a **Ajustos → Sistema → Xarxa** (o posa aquí la URL completa `http://...`), ja que el robot descarrega el `*_slam.bin` per HTTP local. **No posis mai** el `.bin` visual en aquest camp (la integració també porta protecció automàtica contra això).

Repeteix el procés per a cada planta (ex. `Àtic`).

### 2. Vincular habitacions amb les Àrees de Home Assistant (Recomanat!)
Al menú de configuració, tria **Vincular totes les habitacions d'una planta amb Àrees de HA**:
- Selecciona una planta i vincula cada habitació amb la seva Àrea de Home Assistant en una sola pantalla (les que coincideixen pel nom ja venen preseleccionades!).
- **Per què és molt útil?**
  1. Activa l'acció oficial `vacuum.clean_area` de Home Assistant (assistents de veu, Assist, automatitzacions natives).
  2. Porta automàticament les **icones de les teves Àrees de HA** als botons de la targeta del mapa interactiu!

### 3. Reanomenar habitacions o gestionar zones restringides
- **Reanomenar totes les habitacions d'una planta:** Canvia tots els noms de cop o afegeix IDs manuals (`ID=Nom`).
- **Gestionar zones restringides:** Afegeix/esborra zones per coordenades (tot i que és molt més còmode fer-ho **dibuixant directament al mapa interactiu** del Pas 5!).
- **Ajustos avançats del protocol:** Permet canviar la versió de trama làser (`0` o `1`, per defecte `1` per al Conga 9590).

---

## 7. Pas 5 — Targeta de mapa interactiu i Tauler (Dashboard)

### Targeta interactiva integrada (`custom:havacum-map-card`)

La targeta de mapa interactiu ve **integrada dins de `havacum`** i es registra automàticament a Home Assistant — **no cal instal·lar cap plugin extra de HACS**.

*(Després d'instal·lar o actualitzar `havacum`, fes una recàrrega forçada del navegador — `Ctrl+Shift+R` / `Cmd+Shift+R` — o neteja la memòria cau de l'app mòbil de Home Assistant.)*

Afegeix una targeta **Manual** a qualsevol tauler:

```yaml
type: custom:havacum-map-card
```

*(Opcional: pots afegir `title: Mapa interactiu` si vols un títol personalitzat; si no, mostra automàticament el nom de la planta activa o el títol traduït.)*

#### Què pots fer directament des de la targeta
- **Mode neteja (per defecte):**
  - Toca **una o diverses habitacions** sobre el mapa o als botons (numerats segons l'ordre de neteja) → prem **Netejar**.
  - **Zoom i desplaçament:** botons `+` / `-` / `⟲`, roda del ratolí o pessic amb dos dits per seleccionar habitacions petites amb precisió.
  - **Estat en directe:** l'habitació que s'està netejant ara mateix es ressalta en **verd** amb una etiqueta en temps real.
  - **Pestanyes de planta:** canvia de planta des de la capçalera de la targeta quan tens 2 o més pisos configurats.
- **Mode Editar mapa (`✏️ Editar mapa`):**
  - ✋ **Moure** — desplaça't pel mapa ampliat.
  - 🚫 **No-Go** — arrossega un rectangle per prohibir el pas al robot.
  - 💧 **No-Mop** — arrossega un rectangle per només escombrar (sense fregar).
  - 🧱 **Paret** — arrossega una línia per crear una paret virtual.
  - 🗑️ **Esborrar** — toca qualsevol zona o paret (al mapa o a la llista de sota) per eliminar-la.
  - ✂️ **Dividir** — traça una línia creuant una habitació per dividir-la en dues.
  - 🔗 **Fusionar** — selecciona 2 habitacions adjacents i uneix-les.
  - 🏷️ **Renombrar** — canvia el nom d'una habitació directament al robot.
  - 💾 **Desar al robot i al mapa** — envia els canvis en local via `DP 15` i els desa automàticament dins del teu `*_slam.bin` (`AreaSetting`) perquè no es perdin en canviar de planta offline!

### Plantilles completes de Tauler (Dashboard) llestes per copiar

Tens exemples complets i simètrics (Control principal + Mapa interactiu + 6 desplegables + Interruptors ràpids + Telemetria en directe) als 3 idiomes:

- Català: [`examples/dashboard_card.ca.yaml`](examples/dashboard_card.ca.yaml)
- 🇪🇸 Español: [`examples/dashboard_card.es.yaml`](examples/dashboard_card.es.yaml)
- 🇬🇧 English: [`examples/dashboard_card.yaml`](examples/dashboard_card.yaml)

> **Consell:** Substitueix `conga_9590` al YAML d'exemple pel prefix d'entitat que correspongui al **Nom del dispositiu** que hagis posat al Pas 2.

---

## 8. Referència d'entitats, serveis i esdeveniments d'error

### Entitats creades

| Plataforma | Clau d'entitat | Descripció | DP / Notes |
| :--- | :--- | :--- | :--- |
| **Vacuum** | `vacuum` | Iniciar, pausar, aturar, tornar a la base, localitzar, potència, `vacuum.clean_area` | DPs 1, 2, 3, 4, 5, 9, 11, 15 |
| **Image** | `map_image` | Plànol PNG amb habitacions, zones restringides, parets i base | `.bin` local + DP 15 en viu |
| **Select** | `work_mode` | Escombrar i fregar / Només escombrar / Només fregar | DP 41 |
| **Select** | `suction` | Apagat / Suau / Normal / Fort / Màxim | DP 9 |
| **Select** | `water_level` | Sense aigua / Baix / Mitjà / Alt | DP 10 |
| **Select** | `cleaning_way` | Intel·ligent / Escombrar x2 / Fregat profund / Cantonades / Espiral / Espiral quadrada | DP 105 |
| **Select** | `carpet_mode` | Evitar catifes / Adaptatiu / Ignorar | DP 44 *(Config)* |
| **Select** | `active_map` | Selector de planta / mapa actiu | Apareix amb ≥1 planta configurada |
| **Select** | `self_clean_strength` | Intensitat rentat de mopes (Ràpid / Diari / Profund) | DP 52 *(Base opcional — desactivada per defecte)* |
| **Switch** | `twice_mode` | Mode Twice (`x2` passades per neteja d'habitacions/àrees) | Configuració local del coordinador |
| **Switch** | `y_mop` | Fregat intensiu (en Y) | DP 104 |
| **Switch** | `auto_boost` | Turbo en catifes | DP 45 |
| **Switch** | `sound_switch` | Avisos de veu | DP 108 *(Config)* |
| **Switch** | `do_not_disturb` | No molestar | DP 25 *(Config)* |
| **Switch** | `resume_cleaning` | Reprendre després de carregar | DP 27 *(Config)* |
| **Switch** | `child_lock` | Bloqueig infantil | DP 47 *(Config)* |
| **Switch** | `self_clean` | Rentar mopes | DP 49 *(Base opcional — desactivada per defecte)* |
| **Switch** | `drying` | Assecar mopes | DP 50 *(Base opcional — desactivada per defecte)* |
| **Switch** | `dust_collection` | Buidatge automàtic de pols | DP 38 *(Base opcional — desactivada per defecte)* |
| **Number** | `volume` | Volum de veu (`0–100`) | DP 26 *(Config)* |
| **Number** | `dust_collection_freq` | Freqüència de buidatge (`0–10`) | DP 37 *(Base opcional — desactivada per defecte)* |
| **Sensor** | `battery` | Nivell de bateria (`%`) | DP 8 |
| **Sensor** | `status` | Estat detallat del robot (19 estats traduïts) | DP 5 |
| **Sensor** | `current_room` | **Netejant ara** — habitació(ns) en neteja activa | DP 15 (`0x59`) + neteja activa |
| **Sensor** | `fault_detail` | **Error actiu** — 30 codis traduïts + atribut `fault_history` (últims 50) | DP 28 |
| **Sensor** | `clean_time` / `clean_area` | Temps (`min`) i àrea (`m²`) de la sessió actual | DPs 6, 7 |
| **Sensor** | `clean_area_total` / `clean_time_total` / `clean_count_total` | Totals acumulats (`m²`, `min`, nombre de neteges) | DPs 29, 31, 30 |
| **Sensor** | `side_brush_life` / `main_brush_life` / `filter_life` / `mop_life` | Vida restant dels consumibles (`min`) | DPs 17, 19, 21, 23 |
| **Sensor** | `discovered_rooms` | Recompte + atributs (`room_ids`, `room_names`, `last_room_clean`) | Detecció passiva DP 15 |
| **Sensor** | `restricted_zones` | Recompte + atributs (`zones`, `virtual_walls`) | DP 15 (`0x39` / `0x13`) |
| **Binary Sensor** | `mop_installed` | Indica si la mopa està instal·lada | DP 40 |
| **Binary Sensor** | `fault` | Indicador de problema (`on` si hi ha error) + atributs d'error | DP 28 |

### Serveis (Accions)

| Servei | Descripció |
| :--- | :--- |
| `vacuum.clean_area` | Acció oficial de Home Assistant per netejar Àrees vinculades (amb protecció de planta activa). |
| `havacum.clean_rooms` | Neteja habitacions per nom o ID numèric podent forçar `work_mode`, `suction`, `water_level`, `passes` (`1–3`, respecta *Twice x2* si s'omet) i `map_name`. |
| `havacum.switch_map` | Canvia la planta / mapa actiu en local (`map_name`, opcionalment `map_id` i `url`). |
| `havacum.set_restricted_zones` | Defineix zones No-Go / No-Mop al mapa actiu (llista buida les esborra totes). |
| `havacum.set_virtual_walls` | Defineix parets virtuals al mapa actiu (llista buida les esborra totes). |
| `havacum.split_room` | Divideix una habitació per la línia `(x1, y1)-(x2, y2)` (`0x1C`). |
| `havacum.merge_rooms` | Uneix dues habitacions adjacents (`0x1E`). |
| `havacum.rename_rooms` | Desa els noms d'habitacions directament al robot (`0x24`). |
| `havacum.set_room_order` | Estableix l'ordre preferit de neteja d'habitacions (`0x26`). |
| `havacum.send_raw_command` | Envia una trama hexadecimal en cru a `DP 15` (proves avançades). |

### Esdeveniment personalitzat: `havacum_fault`

Cada vegada que el robot informa d'un error (`DP 28` diferent de zero), `havacum` dispara l'esdeveniment `havacum_fault`:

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

## 9. Exemples d'automatitzacions

### Netejar Àrees vinculades de Home Assistant (`vacuum.clean_area`)

```yaml
action: vacuum.clean_area
target:
  entity_id: vacuum.conga_9590
data:
  cleaning_area_id:
    - cuina
    - menjador
```

### Dilluns: fregar Cuina i Menjador (en una sola acció)

```yaml
alias: "Dilluns: Fregar cuina i menjador"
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
        - Cuina
        - Menjador
      work_mode: only_mop
      water_level: high
      passes: 1
```

### Dimarts: només escombrar Cuina a potència forta

```yaml
alias: "Dimarts: Només escombrar cuina"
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
        - Cuina
      work_mode: only_sweep
      suction: strong
      passes: 1
```

### Notificació instantània al mòbil si el robot té un error (`havacum_fault`)

```yaml
alias: "Avís d'error del robot aspirador"
triggers:
  - trigger: event
    event_type: havacum_fault
actions:
  - action: notify.mobile_app_el_meu_mobil
    data:
      title: "⚠️ {{ trigger.event.data.device_name }}"
      message: "Error detectat: {{ trigger.event.data.faults | join(', ') }}"
```

---

## 10. Eines de terminal (proves i altres models de robot)

La carpeta `tools/` inclou scripts independents de Python per verificar la connexió local, exportar mapes un sol cop o analitzar el protocol d'un altre model de robot làser Tuya.

1. Copia `.env.example` a `.env` i omple les credencials locals (`.env` és al `.gitignore` i mai es puja).
2. **Prova de connexió en mode només lectura** (mostra tots els DPs en directe):
   ```bash
   python3 tools/test_connection.py
   ```
3. **Monitor en viu de DPs i descodificador binari `DP 15`** (observa les trames en temps real mentre fas servir Smart Life):
   ```bash
   python3 tools/capture_dps.py --duration 300
   ```
4. **Exportador de mapes i arxius SLAM (un sol cop)** (descarrega `.bin` + `*_slam.bin` + previsualitzacions `.png`):
   ```bash
   python3 tools/export_maps_once.py
   ```
5. **Verificació interactiva de comandes locals** (`room_0x58`, `map_0x2e`, `query_map_info`, `dock`):
   ```bash
   python3 tools/test_local_commands.py query_map_info
   ```

---

## 11. Resolució de problemes (FAQ)

- **"No s'ha pogut connectar amb el robot per xarxa local" (`cannot_connect`):**
  1. Comprova que el robot estigui encès i connectat al Wi-Fi, i verifica la seva IP (posa una reserva DHCP fixa al router).
  2. Assegura't que **cap altra integració** (`tuya-local`, `localtuya` o cap script de terminal) tingui oberta la connexió TCP al port `6668`.
  3. Revisa el `Device ID`, la `Local Key` (recorda que canvia si tornes a vincular el robot a Smart Life) i la versió del protocol (`3.3` per al Conga 9590; prova `3.4` o `3.5` en models Tuya més recents).

- **La targeta `custom:havacum-map-card` no apareix o mostra "Custom element doesn't exist":**
  - Neteja la memòria cau del navegador (`Ctrl+Shift+R` o `Cmd+Shift+R`). A l'app mòbil de Home Assistant: **Ajustos → Aplicació complementària → Resolució de problemes → Restablir memòria cau del frontend**.

- **La targeta diu "Cap mapa `.bin` trobat a `/config/havacum_maps/`":**
  - Comprova que hagis copiat el fitxer visual `.bin` exportat al [Pas 3](#5-pas-3--exportar-els-mapes-un-sol-cop-100-offline-per-sempre) dins de `/config/havacum_maps/` i l'hagis seleccionat a **Ajustos → Dispositius i serveis → HA Vacuum → Configura → Afegir o editar planta / mapa**.

- **El canvi de planta offline no canvia el mapa dins del robot:**
  1. Comprova que hagis exportat l'**arxiu SLAM real (`*_slam.bin`)** (és un arxiu `.tar.gz`, no el mapa visual `.bin`) i l'hagis copiat a `/config/havacum_maps/`.
  2. A **Configura → Afegir o editar planta / mapa**, assegura't que **URL local personalitzada** apunta a `/api/havacum/maps/<planta>_slam.bin` (o `http://<IP_HA>:8123/api/havacum/maps/<planta>_slam.bin`).
  3. Assegura't que Home Assistant sigui accessible per **HTTP** pla des de la xarxa local del robot (els robots no solen acceptar certificats HTTPS autosignats).

- **Per què no apareixen els interruptors d'autobuidatge o rentat de mopes?**
  - Venen desactivats per defecte per a models amb base normal. Els pots activar a **Ajustos → Dispositius i serveis → HA Vacuum → Dispositiu → Entitats**.

---

## 12. Estat del projecte i Llicència

- [x] Client Tuya LAN v3.3 / v3.4 / v3.5 100% local amb *push* en temps real i reconnexió automàtica
- [x] Mapeig de DPs verificat per al **Cecotec Conga 9590 Spin Revolution Ultra Power** (`fgp7cc` / `h381v50_1`)
- [x] API oficial `vacuum.clean_area` (`Segment`) de Home Assistant + protecció de planta activa + traduccions **CA / ES / EN**
- [x] Protocol binari `DP 15` verificat en viu: neteja d'habitacions (`0x58`/`0x59`), zones restringides (`0x38`/`0x39`), parets virtuals (`0x12`/`0x13`), dividir/fusionar/renombrar/ordenar (`0x1C`/`0x1E`/`0x24`/`0x26`)
- [x] Servidor local de mapes SLAM 100% offline (`0x2E`/`0x2F`) + persistència automàtica a `AreaSetting` dins `*_slam.bin`
- [x] Targeta Lovelace interactiva integrada `custom:havacum-map-card` (zoom/pan, selecció multi-habitació amb icones d'Àrees de HA, ressaltat verd en viu i editor visual de mapes)
- [x] 30 codis d'error traduïts (`fault_detail` + historial persistent de 50 errors + esdeveniment `havacum_fault`) i sensor en viu `current_room`

### Llicència

[MIT](LICENSE)
