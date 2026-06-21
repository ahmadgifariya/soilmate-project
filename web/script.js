// ======================
// CONFIG
// ======================

// Kalau web dibuka dari laptop:
// CONFIG_SERVER = http://localhost:5001
//
// Kalau web dibuka dari HP lewat IP laptop:
// CONFIG_SERVER = http://IP_LAPTOP:5001
//
// Jadi pakai window.location.hostname biar otomatis ikut host yang dipakai.
const CONFIG_SERVER = `http://${window.location.hostname}:5001`;

let ESP_IP = "";
let CAMERA_URL = "";
let failedFetchCount = 0;

// ======================
// HELPER
// ======================

function setText(id, value) {
  const element = document.getElementById(id);

  if (element) {
    element.innerText = value;
  }
}

function setConfigStatus(message) {
  setText("configStatus", message);
}

function normalizeEspIp(ip) {
  if (!ip) return "";

  ip = ip.trim();

  // Hapus http/https kalau user keburu masukin lengkap
  ip = ip.replace("http://", "");
  ip = ip.replace("https://", "");

  // Hapus endpoint kalau user masukin /data
  ip = ip.replace("/data", "");

  // Hapus slash di akhir
  while (ip.endsWith("/")) {
    ip = ip.slice(0, -1);
  }

  return ip;
}

function normalizeCameraUrl(url) {
  if (!url) return "";

  url = url.trim();

  if (!url.startsWith("http://") && !url.startsWith("https://")) {
    url = "http://" + url;
  }

  if (url.endsWith("/videofeed") || url.endsWith("/video")) {
    return url;
  }

  while (url.endsWith("/")) {
    url = url.slice(0, -1);
  }

  return url + "/videofeed";
}

function updateCameraView() {
  const cameraFrame = document.getElementById("cameraFrame");
  const cameraLink = document.getElementById("cameraLink");

  if (!CAMERA_URL) {
    if (cameraFrame) cameraFrame.src = "";
    if (cameraLink) cameraLink.href = "#";
    return;
  }

  if (cameraFrame) {
    cameraFrame.src = CAMERA_URL;
  }

  if (cameraLink) {
    cameraLink.href = CAMERA_URL;
  }
}

function setMotionClass(status) {
  const motionElement = document.getElementById("motion");

  if (!motionElement) return;

  motionElement.classList.remove("aman");
  motionElement.classList.remove("bahaya");

  if (status === "GERAKAN TERDETEKSI") {
    motionElement.classList.add("bahaya");
  } else {
    motionElement.classList.add("aman");
  }
}

// ======================
// LOAD CONFIG
// ======================

async function loadConfig() {
  try {
    const response = await fetch(`${CONFIG_SERVER}/config`);

    if (!response.ok) {
      throw new Error("Gagal mengambil config dari Python");
    }

    const config = await response.json();

    ESP_IP = normalizeEspIp(config.esp32_ip || "");
    CAMERA_URL = normalizeCameraUrl(config.camera_url || "");

    const espInput = document.getElementById("esp32Ip");
    const cameraInput = document.getElementById("cameraUrl");

    if (espInput) {
      espInput.value = ESP_IP;
    }

    if (cameraInput) {
      cameraInput.value = CAMERA_URL;
    }

    updateCameraView();

    if (ESP_IP) {
      setConfigStatus("Config berhasil dimuat");
      getData();
    } else {
      setConfigStatus("Masukkan IP ESP32 terlebih dahulu");
      setText("motion", "ESP32 belum diset");
    }

  } catch (error) {
    console.log("Config error:", error);
    setConfigStatus("Python config server belum aktif");
    setText("motion", "Config Error");
  }
}

// ======================
// SAVE CONFIG
// ======================

async function saveConfig() {
  const espInput = document.getElementById("esp32Ip");
  const cameraInput = document.getElementById("cameraUrl");

  const newEspIp = espInput ? normalizeEspIp(espInput.value) : "";
  const newCameraUrl = cameraInput ? normalizeCameraUrl(cameraInput.value) : "";

  if (!newEspIp) {
    setConfigStatus("IP ESP32 tidak boleh kosong");
    return;
  }

  ESP_IP = newEspIp;
  CAMERA_URL = newCameraUrl;

  if (espInput) {
    espInput.value = ESP_IP;
  }

  if (cameraInput) {
    cameraInput.value = CAMERA_URL;
  }

  try {
    const response = await fetch(`${CONFIG_SERVER}/config`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify({
        esp32_ip: ESP_IP,
        camera_url: CAMERA_URL
      })
    });

    if (!response.ok) {
      throw new Error("Gagal menyimpan config");
    }

    failedFetchCount = 0;

    updateCameraView();

    setConfigStatus("Config berhasil disimpan");

    getData();

  } catch (error) {
    console.log("Save config error:", error);
    setConfigStatus("Gagal menyimpan config. Pastikan motion.py aktif.");
  }
}

// ======================
// GET DATA FROM ESP32
// ======================

async function getData() {
  if (!ESP_IP) {
    setText("motion", "ESP32 belum diset");
    return;
  }

  const espDataUrl = `http://${ESP_IP}/data?t=${Date.now()}`;

  try {
    const response = await fetch(espDataUrl);

    if (!response.ok) {
      throw new Error("Gagal mengambil data dari ESP32");
    }

    const data = await response.json();

    failedFetchCount = 0;

    // ======================
    // SUHU
    // ======================

    if (data.suhu === "ERROR") {
      setText("suhu", "Sensor Error");
    } else if (data.suhu !== undefined) {
      setText("suhu", data.suhu + " °C");
    } else {
      setText("suhu", "-");
    }

    // ======================
    // HUMIDITY
    // ======================

    if (data.humidity === "ERROR") {
      setText("humidity", "Sensor Error");
    } else if (data.humidity !== undefined) {
      setText("humidity", data.humidity + " %");
    } else {
      setText("humidity", "-");
    }

    // ======================
    // SOIL MOISTURE
    // ======================

    if (data.soil !== undefined) {
      setText("soil", data.soil + " %");
    } else {
      setText("soil", "-");
    }

    // ======================
    // PH
    // ======================
    // data.ph = pH estimasi
    // data.phRaw = nilai analog mentah

    if (data.ph !== undefined && Number(data.ph) > 0) {
      setText("ph", data.ph + " pH");
    } else {
      setText("ph", "Belum terbaca");
    }

    // ======================
    // MOTION
    // ======================

    const motionStatus = data.motion || "AMAN";

    setText("motion", motionStatus);
    setMotionClass(motionStatus);

  } catch (error) {
    console.log("ESP32 fetch error:", error);
    console.log("URL yang dicoba:", espDataUrl);

    failedFetchCount++;

    if (failedFetchCount >= 3) {
      setText("suhu", "ESP32 ERROR");
      setText("humidity", "ESP32 ERROR");
      setText("soil", "ESP32 ERROR");
      setText("ph", "ESP32 ERROR");
      setText("motion", "ESP32 ERROR");
      setMotionClass("ERROR");
    }
  }
}

// ======================
// AUTO REFRESH DATA
// ======================

setInterval(getData, 2000);

// ======================
// START
// ======================

window.onload = function () {
  loadConfig();
};