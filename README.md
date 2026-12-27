<p align="center">
  <img src="custom_components/havacum/brand/icon.png" alt="HA Vacuum" width="128" height="128" />
</p>

# HA Vacuum (`havacum`)

Integración personalizada **100% local (sin nube)** para Home Assistant orientada a robots aspiradores láser basados en Tuya, desarrollada y probada inicialmente con el **Cecotec Conga 9590 Spin Revolution** (`h381v50_1` / Tuya v3.3).

## Qué añade frente a `tuya-local`

- **API oficial de Home Assistant (`vacuum` + `vacuum.clean_area`):** implementa `VacuumEntityFeature.CLEAN_AREA`, `Segment`, `async_get_segments()` y `async_clean_segments()`. Puedes mapear las habitaciones del robot (agrupadas por planta: *Piso abajo* / *Piso arriba*) directamente a tus **Áreas de Home Assistant** desde los ajustes de la entidad, igual que cualquier robot nativo.
- **Botón individual por habitación (`button`):** genera un botón *"Limpiar <Habitación>"* por cada estancia configurada, que puedes asignar a cada Área de Home Assistant junto a tus sensores de temperatura.
- **Comunicación 100% local por LAN (TCP 6668)** con *local push* en tiempo real y sin dependencias externas (solo `cryptography`, ya incluido en Home Assistant).
- **Modos de limpieza completos:** Barrer, Fregar o Barrer y Fregar (`work_mode`), potencia de aspirado (`suction`), caudal de agua (`water_level`), fregado en Y, modo alfombras, volumen y pasadas.
- **Servicio avanzado `havacum.clean_rooms`** para combinar habitaciones + modo + potencia + nivel de agua en una sola acción de automatización.
- **Gestión multi-planta / multi-mapa 100% offline (`havacum.switch_map`)** y servidor HTTP local integrado (`/api/havacum/maps/<archivo>.bin`) para servir los archivos SLAM (`*_slam.bin`) al robot dentro de tu red local sin internet ni Smart Life.
- **Tarjeta interactiva y Editor de Mapas integrado (`custom:havacum-map-card`):** se registra automáticamente al instalar la integración (sin plugins extra). Permite seleccionar varias habitaciones tocando el mapa o los chips (con los iconos de tus Áreas de HA), cambiar de planta y dibujar/borrar zonas **No-Go**, **No-Mop**, **paredes virtuales**, dividir/fusionar y renombrar habitaciones con **persistencia automática dentro del `*_slam.bin`** (`AreaSetting`).

## Instalación en Home Assistant (HACS o manual)

### Manual
1. Copia la carpeta `custom_components/havacum` dentro de `/config/custom_components/havacum` en tu Home Assistant.
2. Reinicia Home Assistant.
3. Ve a **Ajustes → Dispositivos y servicios → Añadir integración → HA Vacuum**.
4. Introduce IP local, Device ID, Local Key y versión de protocolo (`3.3`).

### HACS (repositorio personalizado)
1. En HACS → menú `⋮` → **Repositorios personalizados** → añade la URL de este repositorio con categoría **Integración**.
2. Instala **HA Vacuum** y reinicia Home Assistant.

## Ejemplo de automatizaciones

### Con la acción oficial de Home Assistant (`vacuum.clean_area`)
Una vez mapeados los segmentos a tus Áreas de Home Assistant (desde los ajustes de la entidad `vacuum`):
```yaml
action: vacuum.clean_area
target:
  entity_id: vacuum.conga_9590
data:
  cleaning_area_id:
    - cocina
    - comedor
```

### Lunes: fregar Cocina y Comedor (con modo y agua en una sola llamada)
```yaml
automation:
  - alias: "Lunes: Fregar cocina y comedor"
    trigger:
      - platform: time
        at: "10:00:00"
    condition:
      - condition: time
        weekday: [mon]
    action:
      - service: havacum.clean_rooms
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
automation:
  - alias: "Martes: Solo barrer cocina"
    trigger:
      - platform: time
        at: "10:00:00"
    condition:
      - condition: time
        weekday: [tue]
    action:
      - service: havacum.clean_rooms
        data:
          rooms:
            - Cocina
          work_mode: only_sweep
          suction: strong
          passes: 1
```

## Herramientas de captura local (desarrollo / ingeniería inversa)

1. Copia `.env.example` a `.env` y rellena las credenciales locales de tu robot (`.env` está en `.gitignore` y **nunca** se sube a git).
2. Comprueba la conexión en modo solo lectura:
   ```bash
   python3 tools/test_connection.py
   ```
3. Escucha todos los cambios de DPs y decodifica tramas binarias `DP 15` en tiempo real mientras usas Smart Life:
   ```bash
   python3 tools/capture_dps.py --duration 300
   ```

## Estado del proyecto

- [x] Cliente Tuya LAN v3.3/v3.4/v3.5 100% local con *push* + reconexión automática
- [x] Mapeo de DPs confirmados del Conga 9590 Spin Revolution (`h381v50_1`)
- [x] Integración Home Assistant + API oficial `vacuum.clean_area` (`Segment`) + botones por habitación + traducciones ES/EN
- [x] Protocolo `DP 15` verificado en vivo: limpieza selectiva por habitaciones (`0x58`/`0x59`), zonas restringidas (`0x38`/`0x39`), paredes virtuales (`0x12`/`0x13`), dividir/unir/renombrar/ordenar (`0x1C`/`0x1E`/`0x24`/`0x26`)
- [x] Auto-descubrimiento en vivo de IDs de habitación, nombres (`0x25`) y zonas restringidas activas (`0x39`)
- [ ] Validación de servidor local de mapas `.bin` (`0x2E`/`0x2F`) y renderizado visual del mapa en HA

## Licencia

MIT
