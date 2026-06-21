import cv2
import requests
import json
import os
import time
import threading
from flask import Flask, request, jsonify
from urllib.parse import urlparse

# ======================
# CONFIG
# ======================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "config.json")

config = {
    "esp32_ip": "",
    "camera_url": ""
}

config_lock = threading.Lock()

# ======================
# FLASK SERVER
# ======================

app = Flask(__name__)

@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response

# ======================
# URL HELPER
# ======================

def normalize_esp32_ip(ip):
    if ip is None:
        return ""

    ip = ip.strip()

    ip = ip.replace("http://", "")
    ip = ip.replace("https://", "")

    ip = ip.replace("/data", "")
    ip = ip.replace("/update", "")

    return ip.rstrip("/")


def normalize_base_url(url):
    if url is None:
        return ""

    url = url.strip()

    if url == "":
        return ""

    if not url.startswith("http://") and not url.startswith("https://"):
        url = "http://" + url

    return url.rstrip("/")


def get_camera_stream_url(camera_url):
    camera_url = normalize_base_url(camera_url)

    if camera_url == "":
        return ""

    # Kalau user sudah input endpoint stream langsung
    if camera_url.endswith("/videofeed") or camera_url.endswith("/video"):
        return camera_url

    # Default IP Webcam Android
    return camera_url + "/videofeed"


def is_valid_url(url):
    try:
        parsed = urlparse(url)
        return parsed.scheme in ["http", "https"] and parsed.netloc != ""
    except:
        return False

# ======================
# LOAD / SAVE CONFIG
# ======================

def load_config():
    global config

    if not os.path.exists(CONFIG_FILE):
        save_config()
        return

    try:
        with open(CONFIG_FILE, "r") as file:
            data = json.load(file)

        with config_lock:
            config["esp32_ip"] = normalize_esp32_ip(data.get("esp32_ip", ""))
            config["camera_url"] = normalize_base_url(data.get("camera_url", ""))

        print("Config loaded:", config)

    except Exception as e:
        print("ERROR load config:", e)


def save_config():
    try:
        with config_lock:
            data = {
                "esp32_ip": config["esp32_ip"],
                "camera_url": config["camera_url"]
            }

        with open(CONFIG_FILE, "w") as file:
            json.dump(data, file, indent=2)

    except Exception as e:
        print("ERROR save config:", e)

# ======================
# API: GET CONFIG
# ======================

@app.route("/config", methods=["GET"])
def get_config():
    with config_lock:
        return jsonify(config)

# ======================
# API: UPDATE CONFIG
# ======================

@app.route("/config", methods=["POST", "OPTIONS"])
def update_config():
    global config

    if request.method == "OPTIONS":
        return jsonify({
            "status": "ok"
        })

    try:
        data = request.get_json()

        if data is None:
            return jsonify({
                "status": "error",
                "message": "Body JSON kosong"
            }), 400

        esp32_ip = normalize_esp32_ip(data.get("esp32_ip", ""))
        camera_url = normalize_base_url(data.get("camera_url", ""))

        if esp32_ip == "":
            return jsonify({
                "status": "error",
                "message": "ESP32 IP belum diisi"
            }), 400

        if camera_url == "":
            return jsonify({
                "status": "error",
                "message": "Camera URL belum diisi"
            }), 400

        if not is_valid_url(camera_url):
            return jsonify({
                "status": "error",
                "message": "Camera URL tidak valid"
            }), 400

        with config_lock:
            config["esp32_ip"] = esp32_ip
            config["camera_url"] = camera_url

        save_config()

        print("Config updated:", config)

        return jsonify({
            "status": "ok",
            "message": "Config berhasil disimpan",
            "config": config
        })

    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500

# ======================
# API: HEALTH CHECK
# ======================

@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "motion.py aktif"
    })

# ======================
# START FLASK SERVER
# ======================

def run_flask():
    app.run(
        host="0.0.0.0",
        port=5001,
        debug=False,
        use_reloader=False
    )

# ======================
# SEND STATUS TO ESP32
# ======================

last_motion_value = None
last_send_time = 0

def send_motion_to_esp32(motion_detected):
    global last_motion_value
    global last_send_time

    with config_lock:
        esp32_ip = normalize_esp32_ip(config["esp32_ip"])

    if esp32_ip == "":
        print("ESP32 IP belum diisi")
        return False

    motion_value = "1" if motion_detected else "0"

    now = time.time()

    # Kirim kalau status berubah atau minimal tiap 2 detik
    if motion_value == last_motion_value and now - last_send_time < 2:
        return True

    url = f"http://{esp32_ip}/update?motion={motion_value}"

    try:
        response = requests.get(url, timeout=1)

        if response.status_code == 200:
            last_motion_value = motion_value
            last_send_time = now
            return True

        print("ESP32 response error:", response.status_code)
        print("URL:", url)
        return False

    except Exception as e:
        print("ESP32 ERROR:", e)
        print("URL:", url)
        return False

# ======================
# MOTION DETECTION
# ======================

def motion_detection_loop():
    cap = None
    active_camera_url = ""
    frame1 = None
    frame2 = None

    while True:

        with config_lock:
            camera_url = config["camera_url"]

        stream_url = get_camera_stream_url(camera_url)

        if stream_url == "":
            print("Camera URL belum diisi. Menunggu input dari web...")
            time.sleep(2)
            continue

        # Kalau URL kamera berubah, reconnect
        if stream_url != active_camera_url:
            print("Camera URL berubah / baru:", stream_url)

            if cap is not None:
                cap.release()
                cv2.destroyAllWindows()

            cap = cv2.VideoCapture(stream_url, cv2.CAP_FFMPEG)

            if not cap.isOpened():
                print("ERROR: Kamera gagal dibuka. Cek IP camera / jaringan.")
                active_camera_url = ""
                time.sleep(3)
                continue

            ret1, frame1 = cap.read()
            ret2, frame2 = cap.read()

            if not ret1 or not ret2:
                print("ERROR: Frame awal gagal dibaca.")
                cap.release()
                cap = None
                active_camera_url = ""
                time.sleep(3)
                continue

            active_camera_url = stream_url
            print("Kamera berhasil dibuka")

        if cap is None:
            time.sleep(1)
            continue

        # ======================
        # MOTION PROCESSING
        # ======================

        try:
            diff = cv2.absdiff(frame1, frame2)

            gray = cv2.cvtColor(diff, cv2.COLOR_BGR2GRAY)

            blur = cv2.GaussianBlur(gray, (5, 5), 0)

            _, thresh = cv2.threshold(
                blur,
                20,
                255,
                cv2.THRESH_BINARY
            )

            dilated = cv2.dilate(
                thresh,
                None,
                iterations=3
            )

            contours, _ = cv2.findContours(
                dilated,
                cv2.RETR_TREE,
                cv2.CHAIN_APPROX_SIMPLE
            )

            motion_detected = False

            for contour in contours:
                area = cv2.contourArea(contour)

                if area < 1500:
                    continue

                motion_detected = True

                x, y, w, h = cv2.boundingRect(contour)

                cv2.rectangle(
                    frame1,
                    (x, y),
                    (x + w, y + h),
                    (0, 255, 0),
                    2
                )

            # ======================
            # SEND STATUS
            # ======================

            esp_ok = send_motion_to_esp32(motion_detected)

            if motion_detected:
                status = "GERAKAN TERDETEKSI"
                color = (0, 0, 255)
            else:
                status = "AMAN"
                color = (0, 255, 0)

            if not esp_ok:
                status = status + " | ESP32 ERROR"

            cv2.putText(
                frame1,
                status,
                (20, 50),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                color,
                2
            )

            cv2.imshow("SoilMate Motion Detection", frame1)

            # Update frame
            frame1 = frame2

            ret, frame2 = cap.read()

            if not ret:
                print("ERROR: Frame kamera putus. Reconnecting...")
                cap.release()
                cap = None
                active_camera_url = ""
                time.sleep(2)
                continue

            if cv2.waitKey(1) & 0xFF == ord("q"):
                print("Motion detection dihentikan")
                break

        except Exception as e:
            print("ERROR motion loop:", e)

            if cap is not None:
                cap.release()

            cap = None
            active_camera_url = ""
            time.sleep(3)

    if cap is not None:
        cap.release()

    cv2.destroyAllWindows()

# ======================
# MAIN
# ======================

if __name__ == "__main__":
    load_config()

    flask_thread = threading.Thread(
        target=run_flask,
        daemon=True
    )

    flask_thread.start()

    print("Motion config server aktif di:")
    print("http://localhost:5001/health")
    print("http://localhost:5001/config")
    print("Menunggu config dari web...")

    motion_detection_loop()