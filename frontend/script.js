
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
        keys: ["heating", "heater"],
    },

    cooling: {
        apiName: "cooling",
        label: "Climatisation",
        room: "Salon",
        icon: "temp",
        on: "ON",
        off: "OFF",
        keys: ["cooling", "air conditioning"]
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
    climate: null,
    climateMode: "AUTO",
    securityAlertActive: false,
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
        if ("state" in v) return v.state;
        if ("value" in v) return v.value;
        if ("status" in v) return v.status;
        if ("temperature" in v) return v.temperature;
    }
    return v;
}

function findValue(data, keys) {
    if (Array.isArray(data)) {
        const item = data.find((d) =>
            keys.includes(String(d.name ?? d.device ?? d.id ?? "").toLowerCase())
        );
        return item ? unwrap(item) : null;
    }

    for (const [k, v] of Object.entries(data || {})) {
        if (keys.includes(k.toLowerCase())) return unwrap(v);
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
    const list = Array.isArray(data)
        ? data
        : Array.isArray(data?.events)
            ? data.events
            : [];

    return list.map((e) => {
        if (typeof e === "string") {
            return { text: e, time: "" };
        }

        const eventText = e.message || e.event || e.description ||
            [e.device, e.state || e.action].filter(Boolean).join(" ? ");

        return {
            text: eventText || JSON.stringify(e),
            time: e.time || e.timestamp || e.date || ""
        };
    });
}

/* ---------- 5. RÉCUPÉRATION DES DONNÉES ---------- */

async function refreshAll() {
    const [dev, mode, ev, climate] = await Promise.allSettled([
        api("/api/devices"),
        api("/api/mode"),
        api("/api/events"),
        api("/api/climate")
    ]);

    if (dev.status === "fulfilled") {
        state.values = parseDevices(dev.value);
        state.loaded = true;
    }

    if (mode.status === "fulfilled") {
        state.mode = String(
            mode.value?.mode ?? mode.value?.state ?? ""
        ).toUpperCase();
        state.securityAlertActive = mode.value?.security_alert_active === true;
    }

    if (ev.status === "fulfilled") {
        state.events = parseEvents(ev.value);
    }

    if (climate.status === "fulfilled") {
        state.climate = climate.value;
        state.climateMode = String(climate.value?.mode ?? "AUTO").toUpperCase();
    }
    const failed = [dev, mode, ev, climate].some(
        (r) => r.status === "rejected"
    );

    setConnection(
        !failed,
        failed ? (dev.reason || mode.reason || ev.reason || climate.reason).message : ""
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


async function setClimateMode(mode) {
    if (state.busy.has("climateMode") || state.climateMode === mode) return;
    state.busy.add("climateMode");
    render();
    try {
        await api("/api/climate/mode", {
            method: "POST",
            body: JSON.stringify({ mode: mode })
        });
        showToast(`Mode climatique ${mode} activé`);
    } catch (err) {
        showToast("Changement du mode climatique impossible : " + err.message, true);
    }
    state.busy.delete("climateMode");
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

        case "cooling":
            return isOn(id)
                ? ["Climatisation active", "blue"]
                : ["Arrêtée", "gray"];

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

    // Calcul du nombre d'appareils actifs
    const active = ["lamp", "heating", "cooling", "motion", "door"].filter(isOn);

    $("activeCount").textContent =
        `${active} actif${active > 1 ? "s" : ""}`;

    document.querySelectorAll(".mode-btn").forEach((b) => {
        b.classList.toggle("active", b.dataset.mode === state.mode);
        b.disabled = state.busy.has("mode");
    });
    document.querySelectorAll(".climate-mode-btn").forEach((b) => {
        b.classList.toggle(
            "active",
            b.dataset.climateMode === state.climateMode
        );
        b.disabled = state.busy.has("climateMode") || !state.loaded;
    });
}


function renderTable() {
    if (!state.loaded) {
        return;
    }

    $("devicesBody").innerHTML = Object.entries(DEVICES).map(([id, cfg]) => {
        const [label, color] = statusOf(id);

        // Les actionneurs et les capteurs simulés sont contrôlables.
        // Seule la température reste en lecture seule.
        const hasControl = ["lamp", "heating", "cooling", "motion", "door"].includes(id);

        const control = hasControl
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

    $("coolingState").textContent = isOn("cooling")
        ? "Actif"
        : "Arrêtée";

    const outdoor = state.climate?.outdoor_temperature;
    $("outdoorTemp").textContent = typeof outdoor === "number"
        ? `${outdoor.toFixed(1)} °C`
        : "-- °C";

    $("climateModeLabel").textContent = state.climateMode || "AUTO";

    $("lampState").textContent = isOn("lamp")
        ? "Allumée"
        : "Éteinte";

    $("secDoor").textContent = isOn("door")
        ? "Ouverte"
        : "Fermée";

    $("secMotion").textContent = isOn("motion")
        ? "Détecté"
        : "Aucun";

    const alert = state.securityAlertActive === true;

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

    const climateMode = e.target.closest("[data-climate-mode]");

    if (climateMode) {
        setClimateMode(climateMode.dataset.climateMode);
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

// ---------- 11. NAVIGATION ENTRE LES SECTIONS ----------

function navigateToPage(page) {
    const validPages = ["dashboard", "devices", "security", "journal"];

    if (!validPages.includes(page)) return;

    document.querySelectorAll("[data-page]").forEach((section) => {
        section.hidden = section.dataset.page !== page;
    });

    const grid = document.querySelector(".grid");
    grid.className = "grid page-" + page;

    const side = document.querySelector(".side");
    side.hidden = !side.querySelector(
        '[data-page="' + page + '"]'
    );

    document.querySelectorAll(".nav a").forEach((link) => {
        const active = link.dataset.pageLink === page;

        link.classList.toggle("active", active);

        if (active) {
            link.setAttribute("aria-current", "page");
        } else {
            link.removeAttribute("aria-current");
        }
    });
}

document.querySelectorAll(".nav a").forEach((link) => {
    link.dataset.pageLink = {
        "#top": "dashboard",
        "#devices": "devices",
        "#security": "security",
        "#events": "journal"
    }[link.getAttribute("href")];
});

document.querySelector(".nav").addEventListener("click", (e) => {
    const link = e.target.closest("a[data-page-link]");

    if (!link) return;

    e.preventDefault();
    navigateToPage(link.dataset.pageLink);
});

navigateToPage("dashboard");
