
/* =========================================================
   Novara – Smart Home Dashboard
   Communication avec Flask API
   ========================================================= */

/* ---------- 1. CONFIGURATION ---------- */

const API_URL = "http://127.0.0.1:5000";
const REFRESH_MS = 4000;

const DEVICES = {
    lamp: {
        apiName: "lamp",
        label: "Lampe",
        room: "Salon",
        icon: "lamp",
        on: "ON",
        off: "OFF",
        keys: ["lamp", "light"]
    },

    heating: {
        apiName: "heating",
        label: "Chauffage",
        room: "Salon",
        icon: "flame",
        on: "ON",
        off: "OFF",
        keys: ["heating", "heater"]
    },

    temp: {
        apiName: null,
        label: "Capteur température",
        room: "Salon",
        icon: "temp",
        keys: ["temperature", "temp", "temperature_sensor", "temperature sensor"]
    },

    motion: {
        apiName: "motion",
        label: "Détecteur mouvement",
        room: "Entrée",
        icon: "motion",
        on: "DETECTED",
        off: "CLEAR",
        keys: ["motion", "motion_sensor", "motion sensor"]
    },

    door: {
        apiName: "door",
        label: "Porte principale",
        room: "Entrée",
        icon: "door",
        on: "OPEN",
        off: "CLOSED",
        keys: ["door", "main_door", "main door", "maindoor"]
    }
};


/* ---------- 2. ÉTAT ---------- */

const state = {
    values: {},
    mode: null,
    events: [],
    busy: new Set(),
    loaded: false
};

const $ = (id) => document.getElementById(id);


/* ---------- 3. COMMUNICATION AVEC API ---------- */

async function api(path, options = {}) {
    const res = await fetch(API_URL + path, {
        headers: {
            "Content-Type": "application/json"
        },
        ...options
    });

    if (!res.ok) {
        throw new Error(`HTTP ${res.status} sur ${path}`);
    }

    const text = await res.text();

    return text ? JSON.parse(text) : {};
}


/* ---------- 4. NORMALISATION ---------- */

function unwrap(v) {
    if (v && typeof v === "object") {
        return v.state ?? v.value ?? v.status ?? v.temperature ?? null;
    }

    return v;
}


function findValue(data, keys) {
    if (Array.isArray(data)) {
        const item = data.find((d) =>
            keys.includes(
                String(d.name ?? d.device ?? d.id ?? "").toLowerCase()
            )
        );

        return item ? unwrap(item) : null;
    }

    for (const [k, v] of Object.entries(data || {})) {
        if (keys.includes(k.toLowerCase())) {
            return unwrap(v);
        }
    }

    return null;
}


function parseDevices(data) {
    const out = {};

    for (const [id, cfg] of Object.entries(DEVICES)) {
        const raw = findValue(data, cfg.keys);

        out[id] = raw === null
            ? null
            : (id === "temp" ? parseFloat(raw) : String(raw).toUpperCase());
    }

    return out;
}


function parseEvents(data) {
    const list = Array.isArray(data) ? data : data?.events ?? [];

    return list.map((e) => {
        if (typeof e === "string") {
            return { text: e, time: "" };
        }

        const text =
            e.message ??
            e.event ??
            e.description ??
            [e.device, e.state ?? e.action].filter(Boolean).join(" → ");

        return {
            text: text || JSON.stringify(e),
            time: e.time ?? e.timestamp ?? e.date ?? ""
        };
    });
}


/* ---------- 5. RÉCUPÉRATION DES DONNÉES ---------- */

async function refreshAll() {
    const [dev, mode, ev] = await Promise.allSettled([
        api("/api/devices"),
        api("/api/mode"),
        api("/api/events")
    ]);

    if (dev.status === "fulfilled") {
        state.values = parseDevices(dev.value);
        state.loaded = true;
    }

    if (mode.status === "fulfilled") {
        state.mode = String(
            unwrap(mode.value?.mode ?? mode.value) ?? ""
        ).toUpperCase();
    }

    if (ev.status === "fulfilled") {
        state.events = parseEvents(ev.value);
    }

    const failed = [dev, mode, ev].some(
        (r) => r.status === "rejected"
    );

    setConnection(
        !failed,
        failed ? (dev.reason || mode.reason || ev.reason).message : ""
    );

    render();
}


/* ---------- 6. ACTIONS ---------- */

async function sendCommand(id, command) {
    const cfg = DEVICES[id];

    if (!cfg.apiName || state.busy.has(id)) {
        return;
    }

    state.busy.add(id);
    render();

    try {
        await api(`/api/devices/${cfg.apiName}`, {
            method: "POST",
            body: JSON.stringify({
                command: command,
                state: command,
                value: command
            })
        });

        showToast(`${cfg.label} : ${command}`);

    } catch (err) {
        showToast("Commande impossible : " + err.message, true);
    }

    state.busy.delete(id);

    await refreshAll();
}


async function setMode(mode) {
    if (state.busy.has("mode") || state.mode === mode) {
        return;
    }

    state.busy.add("mode");
    render();

    try {
        await api("/api/mode", {
            method: "POST",
            body: JSON.stringify({
                mode: mode,
                state: mode,
                value: mode
            })
        });

        showToast(`Mode ${mode} activé`);

    } catch (err) {
        showToast("Changement de mode impossible : " + err.message, true);
    }

    state.busy.delete("mode");

    await refreshAll();
}


/* ---------- 7. AFFICHAGE ---------- */

// Correction importante :
// Le Backend retourne "MOTION DETECTED"
// alors que la commande envoyée est "DETECTED".

const isOn = (id) => {
    if (id === "motion") {
        return (
            state.values.motion === "MOTION DETECTED" ||
            state.values.motion === "DETECTED"
        );
    }

    return state.values[id] === DEVICES[id].on;
};


function statusOf(id) {
    const v = state.values[id];

    if (v === null || v === undefined || Number.isNaN(v)) {
        return ["Inconnu", "gray"];
    }

    switch (id) {
        case "lamp":
            return isOn(id)
                ? ["Allumée", "green"]
                : ["Éteinte", "gray"];

        case "heating":
            return isOn(id)
                ? ["Chauffe", "orange"]
                : ["Arrêté", "gray"];

        case "motion":
            return isOn(id)
                ? ["Détecté", "red"]
                : ["Aucun", "green"];

        case "door":
            return isOn(id)
                ? ["Ouverte", "orange"]
                : ["Fermée", "green"];

        case "temp":
            return [`${v.toFixed(1)} °C`, "green"];
    }
}


function render() {
    renderTable();
    renderToggles();
    renderSummary();
    renderEvents();

    document.querySelectorAll(".mode-btn").forEach((b) => {
        b.classList.toggle("active", b.dataset.mode === state.mode);
        b.disabled = state.busy.has("mode");
    });
}


function renderTable() {
    if (!state.loaded) {
        return;
    }

    $("devicesBody").innerHTML = Object.entries(DEVICES).map(([id, cfg]) => {
        const [label, color] = statusOf(id);

        const control = cfg.apiName
            ? `<button type="button" class="switch" data-device="${id}" aria-label="${cfg.label}"></button>`
            : `<span class="no-control">Lecture seule</span>`;

        return `
            <tr>
                <td>
                    <div class="dev-name">
                        <span class="dev-ico">
                            <svg class="ico">
                                <use href="#i-${cfg.icon}"/>
                            </svg>
                        </span>

                        <div>
                            <b>${cfg.label}</b>
                            <small>${cfg.room}</small>
                        </div>
                    </div>
                </td>

                <td>
                    <span class="status s-${color}">${label}</span>
                </td>

                <td class="right">
                    ${control}
                </td>
            </tr>
        `;
    }).join("");

    const active = ["lamp", "heating", "motion", "door"].filter(isOn).length;

    $("activeCount").textContent =
        `${active} actif${active > 1 ? "s" : ""}`;
}


// Mise à jour des interrupteurs

function renderToggles() {
    document.querySelectorAll("[data-device]").forEach((el) => {
        const id = el.dataset.device;

        el.classList.toggle("on", isOn(id));
        el.disabled = state.busy.has(id) || !state.loaded;
    });
}


function renderSummary() {
    if (!state.loaded) {
        return;
    }

    const t = state.values.temp;
    const hasT = typeof t === "number" && !Number.isNaN(t);

    $("badgeTemp").textContent = hasT
        ? `${t.toFixed(1)} °C`
        : "--";

    $("badgeHeat").textContent = isOn("heating")
        ? "Chauffage actif"
        : "Chauffage arrêté";

    $("badgeMotion").textContent = isOn("motion")
        ? "Mouvement"
        : "Calme";

    $("gaugeTemp").textContent = hasT
        ? `${Math.round(t)}°`
        : "--°";

    $("gaugeLabel").textContent = !hasT
        ? "--"
        : t < 18
            ? "Frais"
            : t <= 25
                ? "Confortable"
                : "Chaud";

    const pct = hasT
        ? Math.min(100, Math.max(0, ((t - 10) / 25) * 100))
        : 0;

    $("gaugeFill").style.strokeDasharray = `${pct} 100`;

    $("heatingState").textContent = isOn("heating")
        ? "Actif"
        : "Arrêté";

    $("lampState").textContent = isOn("lamp")
        ? "Allumée"
        : "Éteinte";

    $("secDoor").textContent = isOn("door")
        ? "Ouverte"
        : "Fermée";

    $("secMotion").textContent = isOn("motion")
        ? "Détecté"
        : "Aucun";

    const alert = isOn("door") || isOn("motion");

    const sec = $("securityState");

    sec.textContent = alert
        ? "Attention : activité détectée"
        : "Tout est sécurisé";

    sec.classList.toggle("warn", alert);
}


function renderEvents() {
    const list = $("eventList");

    $("eventCount").textContent = state.events.length
        ? `${state.events.length} événements`
        : "";

    if (!state.events.length) {
        list.innerHTML = `
            <li class="loading">
                Aucun événement pour le moment.
            </li>
        `;
        return;
    }

    const esc = (s) =>
        String(s).replace(/[&<>"]/g, (c) => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;"
        }[c]));

    list.innerHTML = state.events.slice(-30).reverse()
        .map((e) =>
            `<li>${esc(e.text)}${e.time ? `<time>${esc(e.time)}</time>` : ""}</li>`
        )
        .join("");
}


/* ---------- 8. CONNEXION ET NOTIFICATIONS ---------- */

function setConnection(ok, message) {
    $("connTitle").textContent = ok
        ? "Système connecté"
        : "Serveur injoignable";

    $("connSub").textContent = ok
        ? `Dernière mise à jour : ${new Date().toLocaleTimeString("fr-FR")}`
        : "Nouvelle tentative automatique…";

    $("connDot").parentElement.className =
        "status-line " + (ok ? "ok" : "error");

    $("lastUpdate").textContent =
        new Date().toLocaleTimeString("fr-FR");

    const banner = $("errorBanner");

    banner.hidden = ok;

    if (!ok) {
        banner.textContent =
            `Impossible de joindre l'API Flask sur ${API_URL}. Vérifiez que le serveur tourne. Détail : ${message}`;
    }
}


let toastTimer;

function showToast(msg, isError = false) {
    const t = $("toast");

    t.textContent = msg;
    t.className = "toast show" + (isError ? " error" : "");

    clearTimeout(toastTimer);

    toastTimer = setTimeout(() => {
        t.className = "toast";
    }, 2800);
}


/* ---------- 9. ÉVÉNEMENTS UTILISATEUR ---------- */

document.addEventListener("click", (e) => {
    const dev = e.target.closest("[data-device]");

    if (dev) {
        const id = dev.dataset.device;

        const command = isOn(id)
            ? DEVICES[id].off
            : DEVICES[id].on;

        sendCommand(id, command);
        return;
    }

    const mode = e.target.closest("[data-mode]");

    if (mode) {
        setMode(mode.dataset.mode);
    }
});


/* ---------- 10. DÉMARRAGE ---------- */

const hour = new Date().getHours();

$("greeting").textContent =
    hour < 6 || hour >= 18 ? "Bonsoir," : "Bonjour,";

render();

refreshAll();

setInterval(refreshAll, REFRESH_MS);
