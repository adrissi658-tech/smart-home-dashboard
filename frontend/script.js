
const API_URL = "http://127.0.0.1:5000";

async function loadDevices() {
    try {
        const response = await fetch(`${API_URL}/api/devices`);
        const devices = await response.json();

        document.getElementById("lampState").textContent =
            devices.lamp.state;

        document.getElementById("heatingState").textContent =
            devices.heating.state;

        document.getElementById("temperatureValue").textContent =
            devices.temperature.value + " °C";

        document.getElementById("motionState").textContent =
            devices.motion.state;

        document.getElementById("doorState").textContent =
            devices.door.state;

        const modeResponse = await fetch(`${API_URL}/api/mode`);
        const modeData = await modeResponse.json();

        document.getElementById("homeMode").textContent =
            modeData.mode;

    } catch (error) {
        console.error("Error loading devices:", error);
    }
}


async function controlDevice(device, command) {
    try {
        const response = await fetch(
            `${API_URL}/api/devices/${device}`,
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({ command: command })
            }
        );

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error);
        }

        await loadDevices();
        await loadEvents();

    } catch (error) {
        alert("Error: " + error.message);
    }
}


async function setMode(mode) {
    try {
        const response = await fetch(`${API_URL}/api/mode`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ mode: mode })
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error);
        }

        await loadDevices();
        await loadEvents();

    } catch (error) {
        alert("Mode error: " + error.message);
    }
}


async function loadEvents() {
    try {
        const response = await fetch(`${API_URL}/api/events`);
        const events = await response.json();

        const list = document.getElementById("eventsList");
        list.innerHTML = "";

        if (events.length === 0) {
            list.innerHTML = "<li>No events yet</li>";
            return;
        }

        events.forEach(event => {
            const item = document.createElement("li");
            item.textContent = event;
            list.appendChild(item);
        });

    } catch (error) {
        console.error("Error loading events:", error);
    }
}


loadDevices();
loadEvents();

setInterval(() => {
    loadDevices();
    loadEvents();
}, 3000);
