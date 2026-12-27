/* HA Vacuum Interactive Map & Local Map Editor Card (100% local, zero cloud deps).
 * Served automatically by the `havacum` Home Assistant integration at /havacum/havacum-map-card.js.
 */

const I18N = {
  ca: {
    title: "Mapa interactiu",
    editMap: "Editar mapa",
    backToClean: "Mode neteja",
    slamSaved: "SLAM local",
    cleanSelected: "Netejar seleccionades",
    cleanOne: "Netejar habitació",
    clearSel: "Desmarcar",
    tapRoomsHint: "Toca una o diverses habitacions al mapa o als botons per netejar-les juntes.",
    toolNoGo: "No-Go",
    toolNoMop: "No-Mop",
    toolWall: "Paret",
    toolDelete: "Esborrar",
    toolSplit: "Dividir",
    toolMerge: "Fusionar",
    hintNoGo: "Arrossega sobre el mapa per dibuixar una zona prohibida (ni aspirar ni fregar).",
    hintNoMop: "Arrossega sobre el mapa per dibuixar una zona sense fregat (No-Mop).",
    hintWall: "Arrossega sobre el mapa per dibuixar una paret virtual.",
    hintDelete: "Toca qualsevol zona o paret al mapa (o a la llista de sota) per esborrar-la.",
    hintSplit: "Arrossega una línia a través de l'habitació que vols dividir.",
    hintMerge: "Selecciona 2 habitacions al mapa o als botons i prem «Fusionar».",
    saveChanges: "Desar al robot i al mapa",
    undo: "Desfer",
    mergeBtn: "Fusionar",
    renameTitle: "Renombrar habitació",
    renamePlaceholder: "Nom nou...",
    renameBtn: "Renombrar",
    savedOk: "Desat al robot i al mapa SLAM local!",
    cleanSent: "Neteja enviada!",
    splitSent: "Divisió enviada al robot!",
    mergeSent: "Fusió enviada al robot!",
    renameSent: "Nom actualitzat!",
    switchingFloor: "Canviant planta...",
    zonesCount: "Zones",
    wallsCount: "Parets",
    noMap: "Cap mapa .bin trobat a /config/havacum_maps/.",
    loading: "Carregant mapa...",
    confirmSplit: "Vols dividir l'habitació «{room}» per aquesta línia?",
    confirmMerge: "Vols fusionar «{r1}» i «{r2}»?",
    unsaved: "Canvis pendents de desar",
  },
  es: {
    title: "Mapa interactivo",
    editMap: "Editar mapa",
    backToClean: "Modo limpieza",
    slamSaved: "SLAM local",
    cleanSelected: "Limpiar seleccionadas",
    cleanOne: "Limpiar habitación",
    clearSel: "Limpiar selección",
    tapRoomsHint: "Toca una o varias habitaciones en el mapa o en los botones para limpiarlas juntas.",
    toolNoGo: "No-Go",
    toolNoMop: "No-Mop",
    toolWall: "Pared",
    toolDelete: "Borrar",
    toolSplit: "Dividir",
    toolMerge: "Fusionar",
    hintNoGo: "Arrastra sobre el mapa para dibujar una zona restringida (No-Go).",
    hintNoMop: "Arrastra sobre el mapa para dibujar una zona sin fregado (No-Mop).",
    hintWall: "Arrastra sobre el mapa para dibujar una pared virtual.",
    hintDelete: "Toca cualquier zona o pared en el mapa (o en la lista de abajo) para borrarla.",
    hintSplit: "Arrastra una línea cruzando la habitación que quieres dividir.",
    hintMerge: "Selecciona 2 habitaciones en el mapa o botones y pulsa «Fusionar».",
    saveChanges: "Guardar en robot y mapa",
    undo: "Deshacer",
    mergeBtn: "Fusionar",
    renameTitle: "Renombrar habitación",
    renamePlaceholder: "Nuevo nombre...",
    renameBtn: "Renombrar",
    savedOk: "¡Guardado en el robot y en el mapa SLAM local!",
    cleanSent: "¡Limpieza enviada!",
    splitSent: "¡División enviada al robot!",
    mergeSent: "¡Fusión enviada al robot!",
    renameSent: "¡Nombre actualizado!",
    switchingFloor: "Cambiando planta...",
    zonesCount: "Zonas",
    wallsCount: "Paredes",
    noMap: "No se encontró ningún mapa .bin en /config/havacum_maps/.",
    loading: "Cargando mapa...",
    confirmSplit: "¿Dividir la habitación «{room}» por esta línea?",
    confirmMerge: "¿Fusionar «{r1}» y «{r2}»?",
    unsaved: "Cambios sin guardar",
  },
  en: {
    title: "Interactive Map",
    editMap: "Edit map",
    backToClean: "Clean mode",
    slamSaved: "Local SLAM",
    cleanSelected: "Clean selected",
    cleanOne: "Clean room",
    clearSel: "Clear",
    tapRoomsHint: "Tap one or more rooms on the map or chips below to clean them together.",
    toolNoGo: "No-Go",
    toolNoMop: "No-Mop",
    toolWall: "Wall",
    toolDelete: "Delete",
    toolSplit: "Split",
    toolMerge: "Merge",
    hintNoGo: "Drag on the map to draw a restricted No-Go zone.",
    hintNoMop: "Drag on the map to draw a No-Mop zone.",
    hintWall: "Drag on the map to draw a virtual barrier wall.",
    hintDelete: "Tap any zone or virtual wall on the map (or list below) to remove it.",
    hintSplit: "Drag a line across the room you want to split.",
    hintMerge: "Select 2 rooms on the map or chips and press «Merge».",
    saveChanges: "Save to robot & map",
    undo: "Undo",
    mergeBtn: "Merge",
    renameTitle: "Rename room",
    renamePlaceholder: "New name...",
    renameBtn: "Rename",
    savedOk: "Saved to robot & local SLAM archive!",
    cleanSent: "Cleaning command sent!",
    splitSent: "Split command sent!",
    mergeSent: "Merge command sent!",
    renameSent: "Room renamed!",
    switchingFloor: "Switching floor...",
    zonesCount: "Zones",
    wallsCount: "Walls",
    noMap: "No .bin map found in /config/havacum_maps/.",
    loading: "Loading map...",
    confirmSplit: "Split room «{room}» along this line?",
    confirmMerge: "Merge «{r1}» and «{r2}»?",
    unsaved: "Unsaved changes",
  },
};

function pointInPoly(px, py, poly) {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const xi = poly[i][0], yi = poly[i][1];
    const xj = poly[j][0], yj = poly[j][1];
    const intersect = (yi > py) !== (yj > py) && px < ((xj - xi) * (py - yi)) / (yj - yi + 1e-9) + xi;
    if (intersect) inside = !inside;
  }
  return inside;
}

function distToSegment(px, py, x1, y1, x2, y2) {
  const dx = x2 - x1;
  const dy = y2 - y1;
  const len2 = dx * dx + dy * dy;
  if (len2 === 0) return Math.hypot(px - x1, py - y1);
  let t = ((px - x1) * dx + (py - y1) * dy) / len2;
  t = Math.max(0, Math.min(1, t));
  return Math.hypot(px - (x1 + t * dx), py - (y1 + t * dy));
}

class HavacumMapCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._config = {};
    this._hass = null;
    this._data = null;
    this._baseImg = null;
    this._roomGrid = null;
    this._lastStateSig = "";
    this._loading = false;
    this._busy = false;
    this._toast = "";
    this._toastTimer = null;

    // UI state
    this._mode = "clean"; // "clean" | "edit"
    this._tool = "no_go"; // "no_go" | "no_mop" | "wall" | "delete" | "split" | "merge"
    this._selectedRooms = []; // ordered list of room_ids
    this._draftZones = [];
    this._draftWalls = [];
    this._dirty = false;
    this._dragStart = null; // {mx, my}
    this._dragCurr = null;  // {mx, my}
    this._renameRoomId = "";
    this._renameValue = "";
  }

  static getStubConfig() {
    return { title: "Mapa Conga 9590" };
  }

  setConfig(config) {
    this._config = config || {};
    this._renderShell();
  }

  getCardSize() {
    return 6;
  }

  _t(key) {
    const lang = (this._hass && this._hass.language ? this._hass.language : "en").slice(0, 2).toLowerCase();
    const dict = I18N[lang] || I18N.en;
    return dict[key] || I18N.en[key] || key;
  }

  _computeStateSig(hass) {
    if (!hass || !hass.states) return "";
    let sig = "";
    for (const [eid, st] of Object.entries(hass.states)) {
      if (
        (eid.startsWith("select.") && (eid.includes("mapa_planta") || eid.includes("active_map"))) ||
        (eid.startsWith("sensor.") && eid.includes("restricted_zones"))
      ) {
        sig += `${eid}:${st.state}:${JSON.stringify(st.attributes?.zones || [])}:${JSON.stringify(st.attributes?.virtual_walls || [])}|`;
      }
    }
    return sig;
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) {
      this._lastStateSig = this._computeStateSig(hass);
      this._fetchMapData();
      return;
    }
    // Auto-refresh when floor select or restricted_zones sensor changes (unless user has unsaved edits)
    if (!this._dirty) {
      const sig = this._computeStateSig(hass);
      if (sig && sig !== this._lastStateSig) {
        this._lastStateSig = sig;
        this._fetchMapData();
      }
    }
  }

  _showToast(msg) {
    this._toast = msg;
    clearTimeout(this._toastTimer);
    this._toastTimer = setTimeout(() => {
      this._toast = "";
      this._updateUI();
    }, 3000);
    this._updateUI();
  }

  async _fetchMapData() {
    if (!this._hass || this._loading) return;
    this._loading = true;
    try {
      const msg = { type: "havacum/map_data" };
      if (this._config.entry_id) msg.entry_id = this._config.entry_id;
      const data = await this._hass.callWS(msg);
      const prevFloor = this._data ? this._data.active_map : null;
      this._data = data;
      if (prevFloor !== data.active_map) {
        this._selectedRooms = [];
      }
      if (!this._dirty) {
        this._draftZones = JSON.parse(JSON.stringify(data.zones || []));
        this._draftWalls = JSON.parse(JSON.stringify(data.walls || []));
      }
      if (!this._renameRoomId && data.rooms && data.rooms.length) {
        this._renameRoomId = String(data.rooms[0].room_id);
      }
      this._decodeRoomGrid(data);
      if (data.base_png_b64) {
        await this._loadBaseImage(data.base_png_b64);
      } else {
        this._baseImg = null;
      }
    } catch (err) {
      console.error("havacum-map-card fetch error:", err);
      this._showToast(`Error: ${err.message || err}`);
    } finally {
      this._loading = false;
      this._updateUI();
    }
  }

  _decodeRoomGrid(data) {
    if (!data || !data.width || !data.height || !Array.isArray(data.room_rle)) {
      this._roomGrid = null;
      return;
    }
    const total = data.width * data.height;
    const grid = new Uint8Array(total);
    let pos = 0;
    const rle = data.room_rle;
    for (let i = 0; i + 1 < rle.length; i += 2) {
      const rid = rle[i];
      const count = rle[i + 1];
      const end = Math.min(pos + count, total);
      if (rid > 0) grid.fill(rid, pos, end);
      pos = end;
    }
    this._roomGrid = grid;
  }

  _loadBaseImage(b64) {
    return new Promise((resolve) => {
      const img = new Image();
      img.onload = () => {
        this._baseImg = img;
        resolve();
      };
      img.onerror = () => {
        this._baseImg = null;
        resolve();
      };
      img.src = `data:image/png;base64,${b64}`;
    });
  }

  // Coordinate conversions between raw map pixels (mx, my) and robot Tuya coordinates (x, y)
  _robotToMap(x, y) {
    const d = this._data;
    const mx = d.ox + x / d.coord_div;
    const my = d.uses_tenths ? d.oy - y / d.coord_div : d.height - (y / d.coord_div + d.oy);
    return [mx, my];
  }

  _mapToRobot(mx, my) {
    const d = this._data;
    const x = Math.round((mx - d.ox) * d.coord_div);
    const y = Math.round(
      d.uses_tenths ? (d.oy - my) * d.coord_div : (d.height - my - d.oy) * d.coord_div
    );
    return [x, y];
  }

  _pointerToMap(ev) {
    const canvas = this.shadowRoot.getElementById("map-canvas");
    if (!canvas || !this._data || !this._data.width) return null;
    const rect = canvas.getBoundingClientRect();
    const mx = ((ev.clientX - rect.left) / rect.width) * this._data.width;
    const my = ((ev.clientY - rect.top) / rect.height) * this._data.height;
    return {
      mx: Math.max(0, Math.min(this._data.width - 1, mx)),
      my: Math.max(0, Math.min(this._data.height - 1, my)),
    };
  }

  _roomAtPixel(mx, my) {
    if (!this._roomGrid || !this._data) return 0;
    const ix = Math.floor(mx);
    const iy = Math.floor(my);
    if (ix < 0 || iy < 0 || ix >= this._data.width || iy >= this._data.height) return 0;
    const direct = this._roomGrid[iy * this._data.width + ix];
    if (direct > 0) return direct;
    // Small radius fallback for taps near room labels/walls
    for (let r = 1; r <= 4; r++) {
      for (let dy = -r; dy <= r; dy++) {
        for (let dx = -r; dx <= r; dx++) {
          const nx = ix + dx, ny = iy + dy;
          if (nx >= 0 && ny >= 0 && nx < this._data.width && ny < this._data.height) {
            const v = this._roomGrid[ny * this._data.width + nx];
            if (v > 0) return v;
          }
        }
      }
    }
    return 0;
  }

  _toggleRoomSelection(rid) {
    if (!rid) return;
    const idx = this._selectedRooms.indexOf(rid);
    if (idx >= 0) {
      this._selectedRooms.splice(idx, 1);
    } else {
      if (this._mode === "edit" && this._tool === "merge" && this._selectedRooms.length >= 2) {
        this._selectedRooms.shift();
      }
      this._selectedRooms.push(rid);
    }
    this._updateUI();
  }

  _handleDeleteClick(mx, my) {
    // 1. Check zones (polygon hit test)
    for (let i = this._draftZones.length - 1; i >= 0; i--) {
      const pts = (this._draftZones[i].points || []).map(([x, y]) => this._robotToMap(x, y));
      if (pts.length >= 3 && pointInPoly(mx, my, pts)) {
        this._draftZones.splice(i, 1);
        this._dirty = true;
        this._updateUI();
        return;
      }
    }
    // 2. Check virtual walls (distance to segment <= 8 map px)
    for (let i = this._draftWalls.length - 1; i >= 0; i--) {
      const w = this._draftWalls[i];
      const [x1, y1] = this._robotToMap(w.x1, w.y1);
      const [x2, y2] = this._robotToMap(w.x2, w.y2);
      if (distToSegment(mx, my, x1, y1, x2, y2) <= 8) {
        this._draftWalls.splice(i, 1);
        this._dirty = true;
        this._updateUI();
        return;
      }
    }
  }

  _onPointerDown(ev) {
    if (!this._data || !this._data.width) return;
    const pt = this._pointerToMap(ev);
    if (!pt) return;

    if (this._mode === "clean") {
      const rid = this._roomAtPixel(pt.mx, pt.my);
      if (rid) this._toggleRoomSelection(rid);
      return;
    }

    if (this._tool === "merge") {
      const rid = this._roomAtPixel(pt.mx, pt.my);
      if (rid) this._toggleRoomSelection(rid);
      return;
    }

    if (this._tool === "delete") {
      this._handleDeleteClick(pt.mx, pt.my);
      return;
    }

    // Drag tools: no_go, no_mop, wall, split
    ev.preventDefault();
    const canvas = this.shadowRoot.getElementById("map-canvas");
    if (canvas && canvas.setPointerCapture) {
      try { canvas.setPointerCapture(ev.pointerId); } catch (_) {}
    }
    this._dragStart = pt;
    this._dragCurr = pt;
    this._drawCanvas();
  }

  _onPointerMove(ev) {
    if (!this._dragStart) return;
    ev.preventDefault();
    const pt = this._pointerToMap(ev);
    if (pt) {
      this._dragCurr = pt;
      this._drawCanvas();
    }
  }

  async _onPointerUp(ev) {
    if (!this._dragStart || !this._dragCurr) return;
    ev.preventDefault();
    const start = this._dragStart;
    const end = this._pointerToMap(ev) || this._dragCurr;
    this._dragStart = null;
    this._dragCurr = null;

    const dist = Math.hypot(end.mx - start.mx, end.my - start.my);
    if (dist < 4) {
      this._drawCanvas();
      return;
    }

    if (this._tool === "no_go" || this._tool === "no_mop") {
      const minX = Math.min(start.mx, end.mx);
      const maxX = Math.max(start.mx, end.mx);
      const minY = Math.min(start.my, end.my);
      const maxY = Math.max(start.my, end.my);
      const p1 = this._mapToRobot(minX, minY);
      const p2 = this._mapToRobot(maxX, minY);
      const p3 = this._mapToRobot(maxX, maxY);
      const p4 = this._mapToRobot(minX, maxY);
      this._draftZones.push({
        name: "",
        mode: this._tool === "no_mop" ? 2 : 0,
        points: [p1, p2, p3, p4],
      });
      this._dirty = true;
      this._updateUI();
    } else if (this._tool === "wall") {
      const [x1, y1] = this._mapToRobot(start.mx, start.my);
      const [x2, y2] = this._mapToRobot(end.mx, end.my);
      this._draftWalls.push({ x1, y1, x2, y2 });
      this._dirty = true;
      this._updateUI();
    } else if (this._tool === "split") {
      // Detect which room the line crosses (sample midpoint & thirds)
      let rid = 0;
      for (const f of [0.5, 0.35, 0.65, 0.2, 0.8]) {
        rid = this._roomAtPixel(start.mx + (end.mx - start.mx) * f, start.my + (end.my - start.my) * f);
        if (rid) break;
      }
      if (!rid && this._selectedRooms.length === 1) rid = this._selectedRooms[0];
      if (!rid) {
        this._drawCanvas();
        return;
      }
      const roomObj = (this._data.rooms || []).find((r) => r.room_id === rid);
      const rname = roomObj ? roomObj.name : `ID ${rid}`;
      if (!window.confirm(this._t("confirmSplit").replace("{room}", rname))) {
        this._drawCanvas();
        return;
      }
      const [x1, y1] = this._mapToRobot(start.mx, start.my);
      const [x2, y2] = this._mapToRobot(end.mx, end.my);
      await this._callService("split_room", { room: rid, x1, y1, x2, y2 }, this._t("splitSent"));
    }
  }

  async _callService(service, data, okMsg) {
    if (!this._hass || this._busy) return;
    this._busy = true;
    this._updateUI();
    try {
      const payload = { ...data };
      if (this._config.entry_id) payload.entry_id = this._config.entry_id;
      await this._hass.callService("havacum", service, payload);
      if (okMsg) this._showToast(okMsg);
    } catch (err) {
      console.error(`havacum.${service} failed:`, err);
      this._showToast(`Error: ${err.message || err}`);
    } finally {
      this._busy = false;
      this._updateUI();
    }
  }

  async _cleanSelected() {
    if (!this._selectedRooms.length || !this._data) return;
    const rooms = [...this._selectedRooms];
    await this._callService(
      "clean_rooms",
      { rooms, map_name: this._data.active_map },
      this._t("cleanSent")
    );
    this._selectedRooms = [];
    this._updateUI();
  }

  async _saveEdits() {
    if (!this._hass || this._busy) return;
    this._busy = true;
    this._updateUI();
    try {
      const base = this._config.entry_id ? { entry_id: this._config.entry_id } : {};
      await this._hass.callService("havacum", "set_restricted_zones", {
        ...base,
        zones: this._draftZones,
      });
      await this._hass.callService("havacum", "set_virtual_walls", {
        ...base,
        walls: this._draftWalls,
      });
      this._dirty = false;
      this._showToast(this._t("savedOk"));
      setTimeout(() => this._fetchMapData(), 800);
    } catch (err) {
      this._showToast(`Error: ${err.message || err}`);
    } finally {
      this._busy = false;
      this._updateUI();
    }
  }

  async _mergeSelected() {
    if (this._selectedRooms.length !== 2 || !this._data) return;
    const [id1, id2] = this._selectedRooms;
    const r1 = (this._data.rooms || []).find((r) => r.room_id === id1)?.name || `ID ${id1}`;
    const r2 = (this._data.rooms || []).find((r) => r.room_id === id2)?.name || `ID ${id2}`;
    if (!window.confirm(this._t("confirmMerge").replace("{r1}", r1).replace("{r2}", r2))) return;
    await this._callService("merge_rooms", { room_1: id1, room_2: id2 }, this._t("mergeSent"));
    this._selectedRooms = [];
    this._updateUI();
  }

  async _renameRoom() {
    const rid = parseInt(this._renameRoomId, 10);
    const name = (this._renameValue || "").trim();
    if (!rid || !name) return;
    await this._callService("rename_rooms", { rooms: { [String(rid)]: name } }, this._t("renameSent"));
    this._renameValue = "";
    setTimeout(() => this._fetchMapData(), 600);
  }

  async _switchFloor(floorName) {
    if (!this._data || floorName === this._data.active_map) return;
    this._dirty = false;
    this._selectedRooms = [];
    this._showToast(this._t("switchingFloor"));
    await this._callService("switch_map", { map_name: floorName }, "");
    setTimeout(() => this._fetchMapData(), 1500);
  }

  _drawCanvas() {
    const canvas = this.shadowRoot.getElementById("map-canvas");
    if (!canvas || !this._data || !this._data.width || !this._baseImg) return;
    const d = this._data;
    const scale = 3; // Crisp 3x vector rendering resolution
    const cw = d.width * scale;
    const ch = d.height * scale;
    if (canvas.width !== cw || canvas.height !== ch) {
      canvas.width = cw;
      canvas.height = ch;
    }
    const ctx = canvas.getContext("2d");
    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, cw, ch);
    ctx.drawImage(this._baseImg, 0, 0, cw, ch);

    // Highlight selected rooms pixel-perfectly using RLE mask
    if (this._selectedRooms.length && this._roomGrid) {
      const selSet = new Set(this._selectedRooms);
      const off = document.createElement("canvas");
      off.width = d.width;
      off.height = d.height;
      const octx = off.getContext("2d");
      const imgData = octx.createImageData(d.width, d.height);
      const buf = imgData.data;
      for (let i = 0; i < this._roomGrid.length; i++) {
        if (selSet.has(this._roomGrid[i])) {
          const p = i * 4;
          buf[p] = 255;
          buf[p + 1] = 255;
          buf[p + 2] = 255;
          buf[p + 3] = 115;
        }
      }
      octx.putImageData(imgData, 0, 0);
      ctx.imageSmoothingEnabled = false;
      ctx.drawImage(off, 0, 0, cw, ch);
    }

    ctx.imageSmoothingEnabled = true;

    // Draw restricted zones
    const zones = this._mode === "edit" ? this._draftZones : (d.zones || []);
    for (const z of zones) {
      const pts = (z.points || []).map(([x, y]) => this._robotToMap(x, y));
      if (pts.length < 3) continue;
      const isNoMop = Number(z.mode) === 2;
      const stroke = isNoMop ? "#fa8231" : "#eb3b5a";
      const fill = isNoMop ? "rgba(250, 130, 49, 0.30)" : "rgba(235, 59, 90, 0.30)";
      ctx.beginPath();
      ctx.moveTo(pts[0][0] * scale, pts[0][1] * scale);
      for (let i = 1; i < pts.length; i++) {
        ctx.lineTo(pts[i][0] * scale, pts[i][1] * scale);
      }
      ctx.closePath();
      ctx.fillStyle = fill;
      ctx.fill();
      ctx.lineWidth = 3;
      ctx.strokeStyle = stroke;
      ctx.setLineDash([8, 5]);
      ctx.stroke();
      ctx.setLineDash([]);
    }

    // Draw virtual walls
    const walls = this._mode === "edit" ? this._draftWalls : (d.walls || []);
    for (const w of walls) {
      const [x1, y1] = this._robotToMap(w.x1, w.y1);
      const [x2, y2] = this._robotToMap(w.x2, w.y2);
      ctx.beginPath();
      ctx.moveTo(x1 * scale, y1 * scale);
      ctx.lineTo(x2 * scale, y2 * scale);
      ctx.lineWidth = 5;
      ctx.lineCap = "round";
      ctx.strokeStyle = "#ff4757";
      ctx.stroke();
      for (const [px, py] of [[x1, y1], [x2, y2]]) {
        ctx.beginPath();
        ctx.arc(px * scale, py * scale, 5, 0, Math.PI * 2);
        ctx.fillStyle = "#ffffff";
        ctx.fill();
        ctx.lineWidth = 2;
        ctx.strokeStyle = "#ff4757";
        ctx.stroke();
      }
    }

    // Draw live drag preview
    if (this._dragStart && this._dragCurr) {
      const s = this._dragStart;
      const e = this._dragCurr;
      if (this._tool === "no_go" || this._tool === "no_mop") {
        const isNoMop = this._tool === "no_mop";
        const rx = Math.min(s.mx, e.mx) * scale;
        const ry = Math.min(s.my, e.my) * scale;
        const rw = Math.abs(e.mx - s.mx) * scale;
        const rh = Math.abs(e.my - s.my) * scale;
        ctx.fillStyle = isNoMop ? "rgba(250, 130, 49, 0.35)" : "rgba(235, 59, 90, 0.35)";
        ctx.fillRect(rx, ry, rw, rh);
        ctx.lineWidth = 3;
        ctx.strokeStyle = isNoMop ? "#fa8231" : "#eb3b5a";
        ctx.strokeRect(rx, ry, rw, rh);
      } else if (this._tool === "wall" || this._tool === "split") {
        ctx.beginPath();
        ctx.moveTo(s.mx * scale, s.my * scale);
        ctx.lineTo(e.mx * scale, e.my * scale);
        ctx.lineWidth = 4;
        ctx.strokeStyle = this._tool === "split" ? "#1dd1a1" : "#ff4757";
        ctx.setLineDash(this._tool === "split" ? [10, 6] : []);
        ctx.stroke();
        ctx.setLineDash([]);
      }
    }

    // Draw green charging dock marker
    if (d.charge_px && d.charge_px.length === 2) {
      const cx = d.charge_px[0] * scale;
      const cy = d.charge_px[1] * scale;
      ctx.beginPath();
      ctx.arc(cx, cy, 10, 0, Math.PI * 2);
      ctx.fillStyle = "#2ed573";
      ctx.fill();
      ctx.lineWidth = 3;
      ctx.strokeStyle = "#ffffff";
      ctx.stroke();
    }

    // Draw room labels + selection order badges
    const fontSize = Math.max(18, Math.round(cw / 52));
    ctx.font = `600 ${fontSize}px system-ui, -apple-system, sans-serif`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    for (const r of d.rooms || []) {
      if (r.cx == null || r.cy == null) continue;
      const rx = r.cx * scale;
      const ry = r.cy * scale;
      const selIdx = this._selectedRooms.indexOf(r.room_id);
      const label = selIdx >= 0 ? `${selIdx + 1}. ${r.name}` : r.name;
      const metrics = ctx.measureText(label);
      const padX = 10;
      const padY = 5;
      const bw = metrics.width + padX * 2;
      const bh = fontSize + padY * 2;
      const bx = rx - bw / 2;
      const by = ry - bh / 2;

      ctx.beginPath();
      if (ctx.roundRect) {
        ctx.roundRect(bx, by, bw, bh, bh / 2);
      } else {
        ctx.rect(bx, by, bw, bh);
      }
      ctx.fillStyle = selIdx >= 0 ? "rgba(3, 169, 244, 0.92)" : "rgba(18, 22, 30, 0.78)";
      ctx.fill();
      ctx.lineWidth = selIdx >= 0 ? 2.5 : 1.2;
      ctx.strokeStyle = selIdx >= 0 ? "#ffffff" : "rgba(255,255,255,0.28)";
      ctx.stroke();
      ctx.fillStyle = "#ffffff";
      ctx.fillText(label, rx, ry + 1);
    }
  }

  _renderShell() {
    this.shadowRoot.innerHTML = `
      <style>
        :host { display: block; }
        ha-card {
          padding: 14px;
          overflow: hidden;
          color: var(--primary-text-color);
        }
        .header {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 8px;
          flex-wrap: wrap;
          margin-bottom: 10px;
        }
        .title-row {
          display: flex;
          align-items: center;
          gap: 8px;
          font-weight: 600;
          font-size: 16px;
        }
        .badge {
          font-size: 11px;
          padding: 2px 8px;
          border-radius: 999px;
          background: rgba(46, 213, 115, 0.16);
          color: #2ed573;
          border: 1px solid rgba(46, 213, 115, 0.35);
          font-weight: 600;
        }
        .badge.warn {
          background: rgba(250, 130, 49, 0.18);
          color: #fa8231;
          border-color: rgba(250, 130, 49, 0.45);
        }
        .header-actions {
          display: flex;
          align-items: center;
          gap: 6px;
          flex-wrap: wrap;
        }
        .btn {
          appearance: none;
          border: 1px solid var(--divider-color, rgba(255,255,255,0.14));
          background: var(--secondary-background-color, rgba(255,255,255,0.06));
          color: var(--primary-text-color);
          border-radius: 10px;
          padding: 6px 11px;
          font-size: 12.5px;
          font-weight: 600;
          cursor: pointer;
          display: inline-flex;
          align-items: center;
          gap: 5px;
          transition: background 0.15s, border-color 0.15s, transform 0.08s;
        }
        .btn:hover { filter: brightness(1.1); }
        .btn:active { transform: scale(0.97); }
        .btn.active, .btn.primary {
          background: var(--primary-color, #03a9f4);
          border-color: var(--primary-color, #03a9f4);
          color: #fff;
        }
        .btn.danger {
          background: rgba(235, 59, 90, 0.18);
          border-color: rgba(235, 59, 90, 0.5);
          color: #ff6b81;
        }
        .btn.save {
          background: #2ed573;
          border-color: #2ed573;
          color: #0b1f13;
        }
        .btn:disabled {
          opacity: 0.45;
          cursor: not-allowed;
        }
        .canvas-wrap {
          position: relative;
          width: 100%;
          border-radius: 12px;
          overflow: hidden;
          background: #181c24;
          border: 1px solid var(--divider-color, rgba(255,255,255,0.1));
        }
        canvas {
          display: block;
          width: 100%;
          height: auto;
          user-select: none;
          -webkit-user-select: none;
        }
        canvas.editing {
          touch-action: none;
          cursor: crosshair;
        }
        canvas.cleaning {
          cursor: pointer;
        }
        .toolbar {
          display: flex;
          flex-wrap: wrap;
          gap: 6px;
          margin: 10px 0 6px;
        }
        .hint {
          font-size: 12px;
          color: var(--secondary-text-color);
          margin: 6px 0 10px;
        }
        .chips {
          display: flex;
          flex-wrap: wrap;
          gap: 7px;
          margin-top: 10px;
        }
        .chip {
          appearance: none;
          border: 1px solid var(--divider-color, rgba(255,255,255,0.14));
          background: var(--secondary-background-color, rgba(255,255,255,0.05));
          color: var(--primary-text-color);
          border-radius: 999px;
          padding: 6px 11px;
          font-size: 12.5px;
          font-weight: 500;
          cursor: pointer;
          display: inline-flex;
          align-items: center;
          gap: 6px;
          transition: all 0.14s;
        }
        .chip ha-icon {
          --mdc-icon-size: 16px;
          opacity: 0.9;
        }
        .chip .dot {
          width: 8px;
          height: 8px;
          border-radius: 50%;
          flex-shrink: 0;
        }
        .chip.selected {
          background: var(--primary-color, #03a9f4);
          border-color: var(--primary-color, #03a9f4);
          color: #fff;
        }
        .chip .ord {
          background: rgba(0,0,0,0.28);
          border-radius: 50%;
          width: 18px;
          height: 18px;
          display: inline-flex;
          align-items: center;
          justify-content: center;
          font-size: 11px;
          font-weight: 700;
        }
        .action-bar {
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          gap: 8px;
          margin-top: 12px;
        }
        .edit-list {
          display: flex;
          flex-wrap: wrap;
          gap: 6px;
          margin-top: 8px;
        }
        .rename-row {
          display: flex;
          gap: 6px;
          flex-wrap: wrap;
          align-items: center;
          margin-top: 12px;
          padding-top: 10px;
          border-top: 1px solid var(--divider-color, rgba(255,255,255,0.1));
        }
        select, input[type="text"] {
          background: var(--secondary-background-color, rgba(255,255,255,0.08));
          color: var(--primary-text-color);
          border: 1px solid var(--divider-color, rgba(255,255,255,0.18));
          border-radius: 8px;
          padding: 6px 9px;
          font-size: 12.5px;
        }
        .toast {
          margin-top: 8px;
          padding: 7px 11px;
          border-radius: 8px;
          background: rgba(3, 169, 244, 0.16);
          border: 1px solid rgba(3, 169, 244, 0.35);
          font-size: 12.5px;
          font-weight: 500;
        }
        .empty {
          padding: 28px 16px;
          text-align: center;
          color: var(--secondary-text-color);
          font-size: 13px;
        }
      </style>
      <ha-card>
        <div id="root"></div>
      </ha-card>
    `;
    this._updateUI();
  }

  _updateUI() {
    const root = this.shadowRoot.getElementById("root");
    if (!root) return;
    const d = this._data;
    if (!d) {
      root.innerHTML = `<div class="empty">${this._t("loading")}</div>`;
      return;
    }

    const title = this._config.title || d.active_map || this._t("title");
    const floors = d.maps || [];
    const rooms = d.rooms || [];
    const isEdit = this._mode === "edit";

    const floorBtns = floors.length > 1
      ? floors
          .map(
            (fl) =>
              `<button class="btn ${fl === d.active_map ? "active" : ""}" data-floor="${fl}">${fl}</button>`
          )
          .join("")
      : "";

    const slamBadge = d.has_slam_file ? `<span class="badge">💾 ${this._t("slamSaved")}</span>` : "";
    const dirtyBadge = this._dirty ? `<span class="badge warn">● ${this._t("unsaved")}</span>` : "";

    let bodyHtml = "";
    if (!d.base_png_b64) {
      bodyHtml = `<div class="empty">${this._t("noMap")}</div>`;
    } else {
      bodyHtml = `
        <div class="canvas-wrap">
          <canvas id="map-canvas" class="${isEdit ? "editing" : "cleaning"}"></canvas>
        </div>
      `;
    }

    let controlsHtml = "";
    if (!isEdit) {
      const chipsHtml = rooms
        .map((r) => {
          const idx = this._selectedRooms.indexOf(r.room_id);
          const selClass = idx >= 0 ? "selected" : "";
          const iconHtml = r.icon
            ? `<ha-icon icon="${r.icon}"></ha-icon>`
            : `<span class="dot" style="background:${r.color}"></span>`;
          const ordHtml = idx >= 0 ? `<span class="ord">${idx + 1}</span>` : "";
          return `<button class="chip ${selClass}" data-room="${r.room_id}">${ordHtml}${iconHtml}<span>${r.name}</span></button>`;
        })
        .join("");

      const n = this._selectedRooms.length;
      const cleanLabel = n <= 1 ? this._t("cleanOne") : `${this._t("cleanSelected")} (${n})`;
      controlsHtml = `
        <div class="hint">${this._t("tapRoomsHint")}</div>
        <div class="chips">${chipsHtml}</div>
        <div class="action-bar">
          <button class="btn primary" id="btn-clean" ${n === 0 || this._busy ? "disabled" : ""}>▶ ${cleanLabel}</button>
          ${n > 0 ? `<button class="btn" id="btn-clear">${this._t("clearSel")}</button>` : ""}
        </div>
      `;
    } else {
      const tools = [
        ["no_go", `🚫 ${this._t("toolNoGo")}`],
        ["no_mop", `💧 ${this._t("toolNoMop")}`],
        ["wall", `🧱 ${this._t("toolWall")}`],
        ["delete", `🗑️ ${this._t("toolDelete")}`],
        ["split", `✂️ ${this._t("toolSplit")}`],
        ["merge", `🔗 ${this._t("toolMerge")}`],
      ];
      const toolBtns = tools
        .map(
          ([id, lbl]) =>
            `<button class="btn ${this._tool === id ? "active" : ""}" data-tool="${id}">${lbl}</button>`
        )
        .join("");

      const hintKey = {
        no_go: "hintNoGo",
        no_mop: "hintNoMop",
        wall: "hintWall",
        delete: "hintDelete",
        split: "hintSplit",
        merge: "hintMerge",
      }[this._tool];

      const mergeBlock =
        this._tool === "merge"
          ? `
            <div class="chips">
              ${rooms
                .map((r) => {
                  const idx = this._selectedRooms.indexOf(r.room_id);
                  return `<button class="chip ${idx >= 0 ? "selected" : ""}" data-room="${r.room_id}">${r.name}</button>`;
                })
                .join("")}
            </div>
            <div class="action-bar">
              <button class="btn primary" id="btn-merge" ${this._selectedRooms.length !== 2 || this._busy ? "disabled" : ""}>🔗 ${this._t("mergeBtn")} (${this._selectedRooms.length}/2)</button>
            </div>
          `
          : "";

      const itemChips = [
        ...this._draftZones.map(
          (z, i) =>
            `<button class="btn danger" data-del-zone="${i}">${Number(z.mode) === 2 ? "💧 No-Mop" : "🚫 No-Go"} #${i + 1} ✕</button>`
        ),
        ...this._draftWalls.map(
          (_, i) => `<button class="btn danger" data-del-wall="${i}">🧱 ${this._t("toolWall")} #${i + 1} ✕</button>`
        ),
      ].join("");

      const roomOpts = rooms
        .map(
          (r) =>
            `<option value="${r.room_id}" ${String(r.room_id) === String(this._renameRoomId) ? "selected" : ""}>${r.name} (ID ${r.room_id})</option>`
        )
        .join("");

      controlsHtml = `
        <div class="toolbar">${toolBtns}</div>
        <div class="hint">${this._t(hintKey)}</div>
        ${mergeBlock}
        ${itemChips ? `<div class="edit-list">${itemChips}</div>` : ""}
        <div class="action-bar">
          <button class="btn save" id="btn-save" ${!this._dirty || this._busy ? "disabled" : ""}>💾 ${this._t("saveChanges")}</button>
          <button class="btn" id="btn-undo" ${!this._dirty || this._busy ? "disabled" : ""}>↩ ${this._t("undo")}</button>
        </div>
        ${
          rooms.length
            ? `
          <div class="rename-row">
            <select id="sel-rename">${roomOpts}</select>
            <input type="text" id="inp-rename" placeholder="${this._t("renamePlaceholder")}" value="${this._renameValue.replace(/"/g, "&quot;")}" />
            <button class="btn" id="btn-rename" ${this._busy ? "disabled" : ""}>🏷️ ${this._t("renameBtn")}</button>
          </div>
        `
            : ""
        }
      `;
    }

    root.innerHTML = `
      <div class="header">
        <div class="title-row">
          <span>${title}</span>
          ${slamBadge}
          ${dirtyBadge}
        </div>
        <div class="header-actions">
          ${floorBtns}
          <button class="btn ${isEdit ? "active" : ""}" id="btn-toggle-mode">
            ${isEdit ? `← ${this._t("backToClean")}` : `✏️ ${this._t("editMap")}`}
          </button>
        </div>
      </div>
      ${bodyHtml}
      ${controlsHtml}
      ${this._toast ? `<div class="toast">${this._toast}</div>` : ""}
    `;

    this._bindEvents();
    this._drawCanvas();
  }

  _bindEvents() {
    const sr = this.shadowRoot;

    const canvas = sr.getElementById("map-canvas");
    if (canvas) {
      canvas.onpointerdown = (ev) => this._onPointerDown(ev);
      canvas.onpointermove = (ev) => this._onPointerMove(ev);
      canvas.onpointerup = (ev) => this._onPointerUp(ev);
    }

    const modeBtn = sr.getElementById("btn-toggle-mode");
    if (modeBtn) {
      modeBtn.onclick = () => {
        this._mode = this._mode === "edit" ? "clean" : "edit";
        this._selectedRooms = [];
        this._dragStart = null;
        this._dragCurr = null;
        if (this._mode === "edit" && !this._dirty && this._data) {
          this._draftZones = JSON.parse(JSON.stringify(this._data.zones || []));
          this._draftWalls = JSON.parse(JSON.stringify(this._data.walls || []));
        }
        this._updateUI();
      };
    }

    sr.querySelectorAll("[data-floor]").forEach((el) => {
      el.onclick = () => this._switchFloor(el.getAttribute("data-floor"));
    });

    sr.querySelectorAll("[data-room]").forEach((el) => {
      el.onclick = () => this._toggleRoomSelection(parseInt(el.getAttribute("data-room"), 10));
    });

    sr.querySelectorAll("[data-tool]").forEach((el) => {
      el.onclick = () => {
        this._tool = el.getAttribute("data-tool");
        this._selectedRooms = [];
        this._dragStart = null;
        this._dragCurr = null;
        this._updateUI();
      };
    });

    sr.querySelectorAll("[data-del-zone]").forEach((el) => {
      el.onclick = () => {
        this._draftZones.splice(parseInt(el.getAttribute("data-del-zone"), 10), 1);
        this._dirty = true;
        this._updateUI();
      };
    });

    sr.querySelectorAll("[data-del-wall]").forEach((el) => {
      el.onclick = () => {
        this._draftWalls.splice(parseInt(el.getAttribute("data-del-wall"), 10), 1);
        this._dirty = true;
        this._updateUI();
      };
    });

    const cleanBtn = sr.getElementById("btn-clean");
    if (cleanBtn) cleanBtn.onclick = () => this._cleanSelected();

    const clearBtn = sr.getElementById("btn-clear");
    if (clearBtn) {
      clearBtn.onclick = () => {
        this._selectedRooms = [];
        this._updateUI();
      };
    }

    const saveBtn = sr.getElementById("btn-save");
    if (saveBtn) saveBtn.onclick = () => this._saveEdits();

    const undoBtn = sr.getElementById("btn-undo");
    if (undoBtn) {
      undoBtn.onclick = () => {
        this._draftZones = JSON.parse(JSON.stringify(this._data?.zones || []));
        this._draftWalls = JSON.parse(JSON.stringify(this._data?.walls || []));
        this._dirty = false;
        this._updateUI();
      };
    }

    const mergeBtn = sr.getElementById("btn-merge");
    if (mergeBtn) mergeBtn.onclick = () => this._mergeSelected();

    const selRename = sr.getElementById("sel-rename");
    if (selRename) {
      selRename.onchange = () => {
        this._renameRoomId = selRename.value;
      };
    }
    const inpRename = sr.getElementById("inp-rename");
    if (inpRename) {
      inpRename.oninput = () => {
        this._renameValue = inpRename.value;
      };
    }
    const btnRename = sr.getElementById("btn-rename");
    if (btnRename) btnRename.onclick = () => this._renameRoom();
  }
}

if (!customElements.get("havacum-map-card")) {
  customElements.define("havacum-map-card", HavacumMapCard);
}

window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "havacum-map-card")) {
  window.customCards.push({
    type: "havacum-map-card",
    name: "HA Vacuum — Interactive Map & Editor",
    description: "100% local multi-room selector and visual map editor (No-Go, No-Mop, Virtual Walls, Split/Merge).",
    preview: false,
  });
}
