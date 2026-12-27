<p align="center">
  <img src="custom_components/havacum/brand/icon.png" alt="HA Vacuum" width="128" height="128" />
</p>

<p align="center">
  <a href="README.md"><b>🇬🇧 English</b></a> &nbsp;|&nbsp;
  <a href="README.ca.md"><b>Català</b></a> &nbsp;|&nbsp;
  <b>🇪🇸 Español</b>
</p>

# HA Vacuum (`havacum`)

Integración personalizada **100% local (sin nube)** para Home Assistant orientada a robots aspiradores láser (LiDAR) basados en Tuya. Funciona completamente sin conexión a través de tu red local — incluso con el robot **bloqueado a internet** en el router y sin necesidad de la app Smart Life / Cecotec.

Toda la interfaz, los estados, los 30 códigos de error, el asistente de configuración y la tarjeta de mapa interactivo integrada están traducidos de forma nativa al **Español**, **Catalán (Català)** e **Inglés (English)**.

---

## 📋 Índice

1. [Robot probado y compatibilidad](#1-robot-probado-y-compatibilidad)
2. [Características principales](#2-características-principales)
3. [Paso 1 — Requisitos previos y credenciales locales](#3-paso-1--requisitos-previos-y-credenciales-locales)
4. [Paso 2 — Instalación en Home Assistant](#4-paso-2--instalación-en-home-assistant)
5. [Paso 3 — Exportar tus mapas una sola vez (100% offline para siempre)](#5-paso-3--exportar-tus-mapas-una-sola-vez-100-offline-para-siempre)
6. [Paso 4 — Configurar plantas, habitaciones y Áreas de HA (sin JSON)](#6-paso-4--configurar-plantas-habitaciones-y-áreas-de-ha-sin-json)
7. [Paso 5 — Tarjeta de mapa interactivo y Panel (Dashboard)](#7-paso-5--tarjeta-de-mapa-interactivo-y-panel-dashboard)
8. [Referencia de entidades, servicios y eventos de error](#8-referencia-de-entidades-servicios-y-eventos-de-error)
9. [Ejemplos de automatizaciones](#9-ejemplos-de-automatizaciones)
10. [Herramientas de terminal (pruebas y otros modelos de robot)](#10-herramientas-de-terminal-pruebas-y-otros-modelos-de-robot)
11. [Solución de problemas (FAQ)](#11-solución-de-problemas-faq)
12. [Estado del proyecto y Licencia](#12-estado-del-proyecto-y-licencia)

---

## 1. Robot probado y compatibilidad

### ✅ Robot verificado y probado en producción

| Parámetro | Valor verificado |
| :--- | :--- |
| **Marca y modelo** | **Cecotec Conga 9590 Spin Revolution Ultra Power** |
| **Model ID de Tuya** | `fgp7cc` |
| **Hardware / Firmware** | `h381v50_1` |
| **Protocolo Tuya Local** | `v3.3` (puerto TCP `6668`) |
| **Trama protocolo láser** | Versión `1` (`DP 15` / `command_trans`) |
| **Base de carga** | Base de carga estándar *(las entidades opcionales de base con autovaciado / lavado / secado de mopas también están incluidas — ver nota abajo)* |
| **Home Assistant** | `2025.1.0+` (incluye la API oficial `vacuum.clean_area` y `Segment`) |

> **Nota sobre bases de autovaciado / lavado de mopas:** Las entidades opcionales de estación avanzada (*Lavar mopas*, *Secar mopas*, *Autovaciado de polvo*, *Intensidad lavado de mopas*, *Frecuencia de autovaciado*) están soportadas por el protocolo pero vienen **desactivadas por defecto** para no llenar la interfaz a usuarios con base normal. Si tu modelo incluye base de autovaciado o lavado de mopas, basta con activarlas en **Ajustes → Dispositivos y servicios → HA Vacuum → Dispositivo → Entidades**.

### 🔎 Otros robots aspiradores láser (LiDAR) basados en Tuya

Esta integración implementa el protocolo estándar Tuya Local LAN (`v3.3`, `v3.4`, `v3.5`) y el protocolo binario láser `DP 15` (`command_trans`) en versiones de trama `0` y `1`. Otros modelos **Cecotec Conga** o **robots láser Tuya** con el mismo esquema de DPs pueden funcionar directamente o con pequeños ajustes.

Antes de instalarlo en otro modelo, puedes comprobar sus *Data Points* de forma segura en modo solo lectura con [`tools/test_connection.py`](tools/test_connection.py) y [`tools/capture_dps.py`](tools/capture_dps.py) (ver [Sección 10](#10-herramientas-de-terminal-pruebas-y-otros-modelos-de-robot)).

---

## 2. Características principales

- **Comunicación 100% local por LAN (TCP 6668):** *Local push* en tiempo real + reconexión automática, sin dependencias externas de Python (usa `cryptography`, ya incluido en Home Assistant). Funciona incluso con el robot bloqueado a internet desde el router.
- **API oficial `vacuum.clean_area` de Home Assistant:** Implementa `VacuumEntityFeature.CLEAN_AREA`, `Segment`, `async_get_segments()` y `async_clean_segments()`, con **protección de planta activa** para evitar enviar por error habitaciones de otro piso.
- **Tarjeta interactiva y Editor visual de mapas integrado (`custom:havacum-map-card`):** Se registra automáticamente al instalar la integración (sin plugins extra de HACS):
  - **Zoom y desplazamiento (Pan)** con botones, rueda del ratón o pellizco con dos dedos en el móvil.
  - **Selección múltiple de habitaciones** tocando directamente el mapa o los botones/chips (mostrando automáticamente los **iconos de tus Áreas de Home Assistant**).
  - **Resaltado en verde en directo** de la habitación que se está limpiando + sensor **Limpiando ahora** (`current_room`).
  - **Editor local de mapas:** dibuja o borra zonas **No-Go**, **No-Mop** y **paredes virtuales**, **divide** o **fusiona** habitaciones y **renómbralas**, con **persistencia automática dentro de tu archivo local `*_slam.bin`** (`AreaSetting`).
- **Cambio de planta / mapa 100% offline (`havacum.switch_map`):** Servidor HTTP local integrado (`/api/havacum/maps/<archivo>.bin`) que sirve tus archivos SLAM (`*_slam.bin`) directamente desde Home Assistant al robot por LAN, sin nube ni Smart Life.
- **Control completo de limpieza:** Solo barrer / Solo fregar / Barrer y fregar (`work_mode`), desplegable nativo de potencia de aspiración (`suction`), nivel de agua (`water_level`), Modo Twice (`x2`), fregado intensivo en Y, modo alfombras y turbo alfombras, patrón de limpieza, volumen, no molestar, bloqueo infantil y vida útil de consumibles.
- **Diagnóstico de errores traducido e historial persistente:** El sensor **Error activo** (`fault_detail`) traduce los **30 códigos oficiales de DP 28** (ES / CA / EN), guarda un historial persistente de los últimos 50 fallos y dispara el evento `havacum_fault` para recibir notificaciones en el móvil.
- **Servicio avanzado `havacum.clean_rooms`:** Combina habitaciones + modo + potencia + agua + pasadas en una sola acción de automatización (respeta automáticamente el interruptor *Modo Twice x2* cuando no se especifica `passes`).

---

## 3. Paso 1 — Requisitos previos y credenciales locales

Para comunicarte directamente con el robot por tu red local sin servidores en la nube, necesitas **3 datos** (solo hay que obtenerlos una vez):

1. **Dirección IP local** (ej. `192.168.1.100`)
   - Asigna una **IP estática (reserva DHCP)** al robot en tu router para que su IP no cambie nunca.
2. **Tuya Device ID (ID virtual)** (ej. `bf1234567890abcdef1234`)
3. **Tuya Local Key** (clave de cifrado de 16 caracteres)

### Cómo obtener tu Device ID y Local Key (una sola vez)

Si todavía no los tienes de Tuya Local / LocalTuya:

1. Vincula tu robot en la app móvil **Smart Life** (o Tuya Smart). *(Consejo: dentro de la app, en Información del dispositivo → ID virtual ya puedes ver el Device ID.)*
2. Crea una cuenta gratuita de desarrollador en [iot.tuya.com](https://iot.tuya.com) → **Cloud → Development → Create Cloud Project** (elige el centro de datos de tu región, ej. *Central Europe* para `eu`).
3. Suscribe el proyecto a **IoT Core**, **Device Status Notification** y (si también quieres exportar tus mapas en el Paso 3) **Sweeping Robot Open Service** / **Robot Vacuum Open APIs**.
4. Dentro del proyecto, ve a **Devices → Link Tuya App Account** y escanea el código QR con Smart Life.
5. Obtén la `local_key`:
   - Desde el **API Explorer** de Tuya IoT → *Device Management → Query Device Details* introduciendo tu Device ID, **o bien**
   - Ejecutando [`tinytuya wizard`](https://github.com/jasonacox/tinytuya) en cualquier ordenador con tu `Access ID` y `Access Secret` de Tuya.

> ⚠️ **Importante — Solo UN cliente Tuya Local a la vez:**
> Los dispositivos Tuya solo aceptan **una única** conexión TCP local en el puerto `6668`. Antes de añadir el robot a `havacum`, desactívalo o elimínalo de `tuya-local` / `localtuya` (o cualquier script que mantenga el socket abierto).
>
> ⚠️ **Nota sobre cambios de Local Key:** Si eliminas y vuelves a emparejar el robot en Smart Life se genera una nueva `Local Key`. Mientras no lo desvincules de la app, la clave seguirá funcionando para siempre — ¡incluso sin internet!

---

## 4. Paso 2 — Instalación en Home Assistant

### Opción A: HACS (Recomendado)

1. Abre **HACS** en Home Assistant.
2. Pulsa el menú **`⋮`** (arriba a la derecha) → **Repositorios personalizados**.
3. Añade la URL del repositorio:
   ```text
   https://github.com/eloimuns/havacum
   ```
   Selecciona Categoría: **Integración** → pulsa **Añadir**.
4. Busca **HA Vacuum** en HACS y pulsa **Descargar**.
5. **Reinicia Home Assistant**.

### Opción B: Instalación manual

1. Descarga este repositorio (Code → Download ZIP) y descomprímelo.
2. Copia la carpeta `custom_components/havacum` dentro del directorio de configuración de Home Assistant para que quede en:
   ```text
   /config/custom_components/havacum/
   ```
3. **Reinicia Home Assistant**.

### Añadir la integración

1. Ve a **Ajustes → Dispositivos y servicios → Añadir integración**.
2. Busca **HA Vacuum** y selecciónalo.
3. Rellena el formulario:
   - **Nombre del dispositivo:** ej. `Conga 9590`
   - **Dirección IP local:** la IP fija del robot en tu red (ej. `192.168.1.100`)
   - **ID de dispositivo Tuya (ID virtual):** el ID de tu robot
   - **Clave local (Local Key):** tu clave de 16 caracteres
   - **Versión del protocolo Tuya:** `3.3` *(verificado para el Conga 9590; `3.4` y `3.5` disponibles para otros modelos)*
4. Pulsa **Enviar**. Home Assistant probará la conexión local TCP y creará todas las entidades al instante.

---

## 5. Paso 3 — Exportar tus mapas una sola vez (100% offline para siempre)

Si solo necesitas control básico (iniciar, pausar, base, aspiración, agua, modos), ya puedes usar el robot justo al terminar el Paso 2.

Para activar el **mapa interactivo**, la **selección visual de habitaciones**, el **editor de zonas** y el **cambio de planta 100% offline**, exporta tus mapas desde Tuya Cloud **una sola vez**:

### Los dos tipos de archivos `.bin`

| Archivo | Qué es | Para qué sirve |
| :--- | :--- | :--- |
| **`floor_<id>_<area>.bin`** *(Mapa visual)* | Archivo binario de mapa Tuya con el plano, polígonos de habitaciones, sus IDs/nombres y la posición de la base. | Lo dibuja Home Assistant (entidad `image` y tarjeta `custom:havacum-map-card`) y sirve para auto-importar todas las habitaciones en un clic. |
| **`floor_<id>_slam.bin`** *(Archivo SLAM del robot, `.tar.gz`)* | El paquete interno real del mapa SLAM del robot (incluye `AreaSetting`). | **Opcional** — necesario para **cambiar de planta 100% offline (`0x2E`)** y guardar localmente las zonas No-Go / No-Mop y nombres de habitaciones dentro del archivo. |

### Proceso de exportación (una sola vez)

1. Asegúrate de que el robot ya ha escaneado y guardado tus plantas en Smart Life.
2. *(Solo si tienes varias plantas y quieres cambiar de piso sin internet)*: Abre Smart Life y **cambia una vez a cada planta** (así el registro de Tuya guarda los comandos `0x2E` recientes con las URLs de los archivos SLAM).
3. Clona o descarga este repositorio en cualquier ordenador con Python 3.
4. Copia `.env.example` a `.env` (`.env` está en `.gitignore` y **nunca** se sube a git):
   ```bash
   cp .env.example .env
   ```
5. Edita `.env` con tus datos:
   ```dotenv
   CONGA_IP=192.168.1.100
   CONGA_DEVICE_ID=tu_device_id
   CONGA_LOCAL_KEY=tu_local_key_16_chars
   CONGA_PROTOCOL_VERSION=3.3

   # Solo necesario una vez para ejecutar export_maps_once.py
   TUYA_ACCESS_ID=tu_tuya_access_id
   TUYA_ACCESS_SECRET=tu_tuya_access_secret
   TUYA_REGION=eu
   ```
6. Ejecuta el exportador (solo usa la librería estándar de Python, no requiere instalar nada con pip):
   ```bash
   python3 tools/export_maps_once.py
   ```
7. Revisa la carpeta `captures/maps/`. Encontrarás:
   - `floor_<id>_<area>.bin` (mapa visual) + una imagen `.png` de vista previa para identificar cada piso fácilmente.
   - `floor_<id>_slam.bin` (archivo SLAM real del robot, si se encontraron registros `0x2E`).
   - *(Consejo: puedes renombrarlos con nombres claros, ej. `piso_abajo.bin` + `piso_abajo_slam.bin` y `piso_arriba.bin` + `piso_arriba_slam.bin`.)*
8. Copia los archivos `.bin` (y los `*_slam.bin` opcionales) dentro de tu Home Assistant en la carpeta:
   ```text
   /config/havacum_maps/
   ```
   *(La integración crea `/config/havacum_maps/` automáticamente. Puedes subirlos por Samba, Studio Code Server, File Editor o `scp`.)*

> 🔒 **Modo 100% Offline:** Cuando tengas los mapas en `/config/havacum_maps/` y comprobados en el Paso 4, ya puedes **bloquear el acceso a internet (WAN) del robot** en tu router (manteniendo el acceso en red local hacia Home Assistant). ¡Todo seguirá funcionando 100% en local!

---

## 6. Paso 4 — Configurar plantas, habitaciones y Áreas de HA (sin JSON)

Todo se configura visualmente desde la interfaz de Home Assistant:

Ve a **Ajustes → Dispositivos y servicios → HA Vacuum → Configurar**.

### 1. Añadir cada planta / mapa
Elige **Añadir o editar planta / mapa**:
- **Nombre de la planta:** ej. `Piso abajo` (o `Piso arriba`).
- **Archivo de mapa local (`/config/havacum_maps/`):** Elige el archivo **visual** `.bin` (ej. `piso_abajo.bin`). *(Los archivos `*_slam.bin` se ocultan automáticamente de este desplegable para evitar confusiones.)*
- **Auto-importar todas las habitaciones del archivo `.bin`:** Déjalo **marcado** ✅ — importa automáticamente el `ID del mapa` y todas las habitaciones.
- **ID del mapa:** Déjalo en `0` para leerlo automáticamente del `.bin`.
- **URL local personalizada:**
  - Si solo tienes **1 planta** (o no necesitas cambiar de planta offline): déjalo **vacío**.
  - Si quieres **cambiar de planta 100% offline** y copiaste el archivo `*_slam.bin`: escribe:
    ```text
    /api/havacum/maps/piso_abajo_slam.bin
    ```
    *(o bien la URL completa local: `http://<IP_DE_TU_HA>:8123/api/havacum/maps/piso_abajo_slam.bin`)*.
    > ⚠️ **Importante:** Asegúrate de que la **URL de red local** de Home Assistant esté configurada en `http://<IP_HA>:8123` en **Ajustes → Sistema → Red** (o escribe aquí la URL completa `http://...`), ya que el robot descarga el `*_slam.bin` por HTTP local. **Nunca** pongas el `.bin` visual en este campo (la integración también incluye protección automática contra ello).

Repite el proceso para cada planta (ej. `Piso arriba`).

### 2. Vincular habitaciones con tus Áreas de Home Assistant (¡Recomendado!)
En el menú de configuración, elige **Vincular todas las habitaciones de una planta con Áreas de HA**:
- Selecciona una planta y asocia cada habitación con su Área de Home Assistant en una sola pantalla (¡las que coinciden por nombre ya vienen preseleccionadas!).
- **¿Por qué conviene hacerlo?**
  1. Activa la acción oficial `vacuum.clean_area` de Home Assistant (asistentes de voz, Assist, automatizaciones nativas).
  2. Trae automáticamente los **iconos de tus Áreas de HA** a los botones de la tarjeta de mapa interactivo.

### 3. Renombrar habitaciones o gestionar zonas restringidas
- **Renombrar todas las habitaciones de una planta:** Cambia todos los nombres de golpe o añade IDs manuales (`ID=Nombre`).
- **Gestionar zonas restringidas:** Añade/borra zonas por coordenadas (¡aunque es mucho más cómodo hacerlo **dibujando directamente en el mapa interactivo** del Paso 5!).
- **Ajustes avanzados del protocolo:** Permite cambiar la versión de trama láser (`0` o `1`, por defecto `1` para el Conga 9590).

---

## 7. Paso 5 — Tarjeta de mapa interactivo y Panel (Dashboard)

### Tarjeta interactiva integrada (`custom:havacum-map-card`)

La tarjeta de mapa interactivo viene **integrada dentro de `havacum`** y se registra automáticamente en Home Assistant — **no hace falta instalar ningún plugin extra de HACS**.

*(Después de instalar o actualizar `havacum`, haz una recarga forzada del navegador — `Ctrl+Shift+R` / `Cmd+Shift+R` — o limpia la caché de la app móvil de Home Assistant.)*

Añade una tarjeta **Manual** a cualquier panel:

```yaml
type: custom:havacum-map-card
```

*(Opcional: puedes añadir `title: Mapa interactivo` si quieres un título personalizado; si no, muestra automáticamente el nombre de la planta activa o el título traducido.)*

#### Qué puedes hacer directamente desde la tarjeta
- **Modo limpieza (por defecto):**
  - Toca **una o varias habitaciones** sobre el mapa o en los botones (numerados en el orden de limpieza) → pulsa **Limpiar**.
  - **Zoom y desplazamiento:** botones `+` / `-` / `⟲`, rueda del ratón o pellizco con dos dedos para seleccionar habitaciones pequeñas con precisión.
  - **Estado en directo:** la habitación que se está limpiando ahora mismo se resalta en **verde** con una etiqueta en tiempo real.
  - **Pestañas de planta:** cambia de planta desde la cabecera de la tarjeta cuando hay 2 o más pisos configurados.
- **Modo Editar mapa (`✏️ Editar mapa`):**
  - ✋ **Mover** — desplázate por el mapa con zoom.
  - 🚫 **No-Go** — arrastra un rectángulo para prohibir el paso al robot.
  - 💧 **No-Mop** — arrastra un rectángulo para solo barrer (sin fregar).
  - 🧱 **Pared** — arrastra una línea para crear una pared virtual.
  - 🗑️ **Borrar** — toca cualquier zona o pared (en el mapa o en la lista de abajo) para eliminarla.
  - ✂️ **Dividir** — traza una línea cruzando una habitación para dividirla en dos.
  - 🔗 **Fusionar** — selecciona 2 habitaciones adyacentes y únelas.
  - 🏷️ **Renombrar** — cambia el nombre de una habitación directamente en el robot.
  - 💾 **Guardar en robot y mapa** — envía los cambios en local vía `DP 15` y los guarda automáticamente dentro de tu `*_slam.bin` (`AreaSetting`) para que no se pierdan al cambiar de planta offline.

### Plantillas completas de Panel (Dashboard) listas para copiar

Tienes ejemplos completos y simétricos (Control principal + Mapa interactivo + 6 desplegables + Interruptores rápidos + Telemetría en directo) en los 3 idiomas:

- 🇪🇸 Español: [`examples/dashboard_card.es.yaml`](examples/dashboard_card.es.yaml)
- Català: [`examples/dashboard_card.ca.yaml`](examples/dashboard_card.ca.yaml)
- 🇬🇧 English: [`examples/dashboard_card.yaml`](examples/dashboard_card.yaml)

> **Consejo:** Sustituye `conga_9590` en el YAML de ejemplo por el prefijo de entidad correspondiente al **Nombre del dispositivo** que introdujiste en el Paso 2.

---

## 8. Referencia de entidades, servicios y eventos de error

### Entidades creadas

| Plataforma | Clave de entidad | Descripción | DP / Notas |
| :--- | :--- | :--- | :--- |
| **Vacuum** | `vacuum` | Iniciar, pausar, detener, volver a la base, localizar, potencia, `vacuum.clean_area` | DPs 1, 2, 3, 4, 5, 9, 11, 15 |
| **Image** | `map_image` | Plano PNG con habitaciones, zonas restringidas, paredes y base | `.bin` local + DP 15 en vivo |
| **Select** | `work_mode` | Barrer y fregar / Solo barrer / Solo fregar | DP 41 |
| **Select** | `suction` | Apagado / Suave / Normal / Fuerte / Máximo | DP 9 |
| **Select** | `water_level` | Sin agua / Bajo / Medio / Alto | DP 10 |
| **Select** | `cleaning_way` | Inteligente / Barrer x2 / Fregado profundo / Esquinas / Espiral / Espiral cuadrada | DP 105 |
| **Select** | `carpet_mode` | Evitar alfombras / Adaptativo / Ignorar | DP 44 *(Config)* |
| **Select** | `active_map` | Selector de planta / mapa activo | Aparece con ≥1 planta configurada |
| **Select** | `self_clean_strength` | Intensidad lavado de mopas (Rápido / Diario / Profundo) | DP 52 *(Base opcional — desactivada por defecto)* |
| **Switch** | `twice_mode` | Modo Twice (`x2` pasadas para limpieza de habitaciones/áreas) | Ajuste local del coordinador |
| **Switch** | `y_mop` | Fregado intensivo (en Y) | DP 104 |
| **Switch** | `auto_boost` | Turbo en alfombras | DP 45 |
| **Switch** | `sound_switch` | Avisos de voz | DP 108 *(Config)* |
| **Switch** | `do_not_disturb` | No molestar | DP 25 *(Config)* |
| **Switch** | `resume_cleaning` | Reanudar tras carga | DP 27 *(Config)* |
| **Switch** | `child_lock` | Bloqueo infantil | DP 47 *(Config)* |
| **Switch** | `self_clean` | Lavar mopas | DP 49 *(Base opcional — desactivada por defecto)* |
| **Switch** | `drying` | Secar mopas | DP 50 *(Base opcional — desactivada por defecto)* |
| **Switch** | `dust_collection` | Autovaciado de polvo | DP 38 *(Base opcional — desactivada por defecto)* |
| **Number** | `volume` | Volumen de voz (`0–100`) | DP 26 *(Config)* |
| **Number** | `dust_collection_freq` | Frecuencia de autovaciado (`0–10`) | DP 37 *(Base opcional — desactivada por defecto)* |
| **Sensor** | `battery` | Nivel de batería (`%`) | DP 8 |
| **Sensor** | `status` | Estado detallado del robot (19 estados traducidos) | DP 5 |
| **Sensor** | `current_room` | **Limpiando ahora** — habitación(es) en limpieza activa | DP 15 (`0x59`) + limpieza activa |
| **Sensor** | `fault_detail` | **Error activo** — 30 códigos traducidos + atributo `fault_history` (últimos 50) | DP 28 |
| **Sensor** | `clean_time` / `clean_area` | Tiempo (`min`) y área (`m²`) de la sesión actual | DPs 6, 7 |
| **Sensor** | `clean_area_total` / `clean_time_total` / `clean_count_total` | Totales acumulados (`m²`, `min`, número de limpiezas) | DPs 29, 31, 30 |
| **Sensor** | `side_brush_life` / `main_brush_life` / `filter_life` / `mop_life` | Vida restante de consumibles (`min`) | DPs 17, 19, 21, 23 |
| **Sensor** | `discovered_rooms` | Conteo + atributos (`room_ids`, `room_names`, `last_room_clean`) | Detección pasiva DP 15 |
| **Sensor** | `restricted_zones` | Conteo + atributos (`zones`, `virtual_walls`) | DP 15 (`0x39` / `0x13`) |
| **Binary Sensor** | `mop_installed` | Indica si la mopa está instalada | DP 40 |
| **Binary Sensor** | `fault` | Indicador de problema (`on` si hay fallo) + atributos de error | DP 28 |

### Servicios (Acciones)

| Servicio | Descripción |
| :--- | :--- |
| `vacuum.clean_area` | Acción oficial de Home Assistant para limpiar Áreas vinculadas (con protección de planta activa). |
| `havacum.clean_rooms` | Limpia habitaciones por nombre o ID numérico pudiendo forzar `work_mode`, `suction`, `water_level`, `passes` (`1–3`, respeta *Twice x2* si se omite) y `map_name`. |
| `havacum.switch_map` | Cambia la planta / mapa activo en local (`map_name`, opcionalmente `map_id` y `url`). |
| `havacum.set_restricted_zones` | Define zonas No-Go / No-Mop en el mapa activo (lista vacía borra todas). |
| `havacum.set_virtual_walls` | Define paredes virtuales en el mapa activo (lista vacía borra todas). |
| `havacum.split_room` | Divide una habitación por la línea `(x1, y1)-(x2, y2)` (`0x1C`). |
| `havacum.merge_rooms` | Une dos habitaciones adyacentes (`0x1E`). |
| `havacum.rename_rooms` | Guarda los nombres de habitaciones directamente en el robot (`0x24`). |
| `havacum.set_room_order` | Establece el orden preferido de limpieza de habitaciones (`0x26`). |
| `havacum.send_raw_command` | Envía una trama hexadecimal en crudo a `DP 15` (pruebas avanzadas). |

### Evento personalizado: `havacum_fault`

Cada vez que el robot informa de un fallo (`DP 28` distinto de cero), `havacum` dispara el evento `havacum_fault`:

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

## 9. Ejemplos de automatizaciones

### Limpiar Áreas vinculadas de Home Assistant (`vacuum.clean_area`)

```yaml
action: vacuum.clean_area
target:
  entity_id: vacuum.conga_9590
data:
  cleaning_area_id:
    - cocina
    - comedor
```

### Lunes: fregar Cocina y Comedor (en una sola acción)

```yaml
alias: "Lunes: Fregar cocina y comedor"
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
        - Cocina
        - Comedor
      work_mode: only_mop
      water_level: high
      passes: 1
```

### Martes: solo barrer Cocina a potencia fuerte

```yaml
alias: "Martes: Solo barrer cocina"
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
        - Cocina
      work_mode: only_sweep
      suction: strong
      passes: 1
```

### Notificación instantánea al móvil si el robot tiene un error (`havacum_fault`)

```yaml
alias: "Aviso de error del robot aspirador"
triggers:
  - trigger: event
    event_type: havacum_fault
actions:
  - action: notify.mobile_app_mi_movil
    data:
      title: "⚠️ {{ trigger.event.data.device_name }}"
      message: "Error detectado: {{ trigger.event.data.faults | join(', ') }}"
```

---

## 10. Herramientas de terminal (pruebas y otros modelos de robot)

La carpeta `tools/` incluye scripts independientes de Python para verificar la conexión local, exportar mapas una sola vez o analizar el protocolo de otro modelo de robot láser Tuya.

1. Copia `.env.example` a `.env` y rellena las credenciales locales (`.env` está en `.gitignore` y nunca se sube).
2. **Prueba de conexión en modo solo lectura** (muestra todos los DPs en directo):
   ```bash
   python3 tools/test_connection.py
   ```
3. **Monitor en vivo de DPs y decodificador binario `DP 15`** (observa las tramas en tiempo real mientras usas Smart Life):
   ```bash
   python3 tools/capture_dps.py --duration 300
   ```
4. **Exportador de mapas y archivos SLAM (una sola vez)** (descarga `.bin` + `*_slam.bin` + vistas previas `.png`):
   ```bash
   python3 tools/export_maps_once.py
   ```
5. **Verificación interactiva de comandos locales** (`room_0x58`, `map_0x2e`, `query_map_info`, `dock`):
   ```bash
   python3 tools/test_local_commands.py query_map_info
   ```

---

## 11. Solución de problemas (FAQ)

- **"No se pudo conectar con el robot por red local" (`cannot_connect`):**
  1. Comprueba que el robot esté encendido y conectado al Wi-Fi, y verifica su IP (pon una reserva DHCP fija en el router).
  2. Asegúrate de que **ninguna otra integración** (`tuya-local`, `localtuya` o algún script de terminal) tenga abierta la conexión TCP al puerto `6668`.
  3. Revisa el `Device ID`, la `Local Key` (recuerda que cambia si vuelves a vincular el robot en Smart Life) y la versión del protocolo (`3.3` para el Conga 9590; prueba `3.4` o `3.5` en modelos Tuya más recientes).

- **La tarjeta `custom:havacum-map-card` no aparece o muestra "Custom element doesn't exist":**
  - Limpia la caché del navegador (`Ctrl+Shift+R` o `Cmd+Shift+R`). En la app móvil de Home Assistant: **Ajustes → Aplicación complementaria → Solución de problemas → Restablecer caché del frontend**.

- **La tarjeta dice "No se encontró ningún mapa `.bin` en `/config/havacum_maps/`":**
  - Comprueba que hayas copiado el archivo visual `.bin` exportado en el [Paso 3](#5-paso-3--exportar-tus-mapas-una-sola-vez-100-offline-para-siempre) dentro de `/config/havacum_maps/` y lo hayas seleccionado en **Ajustes → Dispositivos y servicios → HA Vacuum → Configurar → Añadir o editar planta / mapa**.

- **El cambio de planta offline no cambia el mapa en el robot:**
  1. Comprueba que hayas exportado el **archivo SLAM real (`*_slam.bin`)** (es un archivo `.tar.gz`, no el mapa visual `.bin`) y lo hayas copiado a `/config/havacum_maps/`.
  2. En **Configurar → Añadir o editar planta / mapa**, asegúrate de que **URL local personalizada** apunta a `/api/havacum/maps/<planta>_slam.bin` (o `http://<IP_HA>:8123/api/havacum/maps/<planta>_slam.bin`).
  3. Asegúrate de que Home Assistant sea accesible por **HTTP** plano desde la red local del robot (los robots normalmente no aceptan certificados HTTPS autofirmados).

- **¿Por qué no aparecen los interruptores de autovaciado o lavado de mopas?**
  - Vienen desactivados por defecto para modelos con base normal. Puedes activarlos en **Ajustes → Dispositivos y servicios → HA Vacuum → Dispositivo → Entidades**.

---

## 12. Estado del proyecto y Licencia

- [x] Cliente Tuya LAN v3.3 / v3.4 / v3.5 100% local con *push* en tiempo real y reconexión automática
- [x] Mapeo de DPs verificado para el **Cecotec Conga 9590 Spin Revolution Ultra Power** (`fgp7cc` / `h381v50_1`)
- [x] API oficial `vacuum.clean_area` (`Segment`) de Home Assistant + protección de planta activa + traducciones **ES / CA / EN**
- [x] Protocolo binario `DP 15` verificado en vivo: limpieza de habitaciones (`0x58`/`0x59`), zonas restringidas (`0x38`/`0x39`), paredes virtuales (`0x12`/`0x13`), dividir/fusionar/renombrar/ordenar (`0x1C`/`0x1E`/`0x24`/`0x26`)
- [x] Servidor local de mapas SLAM 100% offline (`0x2E`/`0x2F`) + persistencia automática en `AreaSetting` dentro de `*_slam.bin`
- [x] Tarjeta Lovelace interactiva integrada `custom:havacum-map-card` (zoom/pan, selección multi-habitación con iconos de Áreas de HA, resaltado verde en vivo y editor visual de mapas)
- [x] 30 códigos de error traducidos (`fault_detail` + historial persistente de 50 fallos + evento `havacum_fault`) y sensor en vivo `current_room`

### Licencia

[MIT](LICENSE)
