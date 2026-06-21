# SoilMate - Smart Soil Monitoring System

SoilMate adalah project IoT berbasis ESP32 untuk memantau kondisi tanah dan lingkungan secara real-time. Sistem ini membaca suhu, kelembaban udara, kelembaban tanah, dan pH tanah, lalu menampilkannya melalui LCD 16x2 I2C dan web dashboard.

Project ini juga dilengkapi fitur live camera menggunakan HP sebagai IP camera, serta motion detection menggunakan Python dan OpenCV.

## Fitur

* Monitoring suhu udara menggunakan DHT11
* Monitoring kelembaban udara menggunakan DHT11
* Monitoring kelembaban tanah menggunakan soil moisture sensor
* Estimasi pH tanah menggunakan sensor pH analog
* Tampilan data pada LCD 16x2 I2C
* Web dashboard berbasis HTML, CSS, dan JavaScript
* Live camera menggunakan HP Android sebagai IP camera
* Motion detection menggunakan Python OpenCV
* Konfigurasi ESP32 IP dan Camera URL melalui web dashboard

## Struktur Folder

```txt
soilmate/
│
├── esp32/
│   └── soilmate/
│       └── soilmate.ino
│
├── python/
│   └── motion.py
│
├── web/
│   ├── index.html
│   ├── style.css
│   └── script.js
│
├── index.html
├── requirements.txt
└── README.md
```

Catatan:

* Folder `.venv/` tidak perlu diupload ke GitHub.
* File `python/config.json` tidak perlu diupload karena berisi konfigurasi lokal seperti IP ESP32 dan URL kamera.
* File `config.json` akan dibuat otomatis oleh `motion.py` saat program dijalankan.

## Komponen Hardware

| No | Komponen             | Fungsi                                     |
| -- | -------------------- | ------------------------------------------ |
| 1  | ESP32 DevKit V1      | Mikrokontroler utama dan web server        |
| 2  | DHT11                | Membaca suhu dan kelembaban udara          |
| 3  | Soil Moisture Sensor | Membaca kelembaban tanah                   |
| 4  | Sensor pH Tanah      | Membaca nilai analog pH tanah              |
| 5  | LCD 16x2 I2C         | Menampilkan data sensor secara langsung    |
| 6  | Breadboard           | Media perakitan rangkaian                  |
| 7  | Kabel Jumper         | Menghubungkan komponen                     |
| 8  | HP Android           | Kamera IP untuk live monitoring            |
| 9  | Laptop               | Menjalankan dashboard dan motion detection |

## Library Arduino IDE

Install library berikut di Arduino IDE:

1. DHT sensor library
2. Adafruit Unified Sensor
3. LiquidCrystal I2C

## Library Python

Library Python yang digunakan terdapat pada file `requirements.txt`:

```txt
opencv-python
requests
flask
```

Install library dengan perintah:

```bash
pip install -r requirements.txt
```

Jika menggunakan virtual environment:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Wiring ESP32

### DHT11

```txt
DHT11 +    -> 3V3
DHT11 OUT  -> D4 / GPIO4
DHT11 -    -> GND
```

### Soil Moisture Sensor

```txt
Soil VCC -> 3V3
Soil GND -> GND
Soil AO  -> GPIO34
```

Pin DO tidak digunakan karena project membaca data analog dari pin AO.

### Sensor pH Tanah

```txt
Kabel hitam sensor pH -> GPIO35
Kabel putih sensor pH -> GND
```

Catatan: nilai pH yang ditampilkan merupakan estimasi berdasarkan kalibrasi sederhana. Untuk pengukuran yang lebih akurat, sensor perlu dikalibrasi menggunakan larutan buffer pH standar.

### LCD 16x2 I2C

```txt
LCD VCC -> 3V3
LCD GND -> GND
LCD SDA -> D21 / GPIO21
LCD SCL -> D22 / GPIO22
```

Jika LCD tidak tampil, coba ubah alamat I2C pada kode ESP32:

```cpp
LiquidCrystal_I2C lcd(0x27, 16, 2);
```

menjadi:

```cpp
LiquidCrystal_I2C lcd(0x3F, 16, 2);
```

## Kalibrasi Sensor

### Soil Moisture

Berdasarkan hasil pengujian:

```txt
Udara / kering  -> sekitar 4095
Air / basah     -> sekitar 500 - 700
```

Kalibrasi yang digunakan:

```cpp
#define SOIL_DRY 4095
#define SOIL_WET 600
```

Data soil moisture dikonversi menjadi persentase 0 sampai 100%.

### Sensor pH

Berdasarkan pengujian sederhana:

```txt
Air sabun / basa -> sekitar 40
Air cuka / asam  -> sekitar 300
```

Kalibrasi yang digunakan:

```cpp
#define PH_ADC_BASE 40
#define PH_ADC_ACID 300

#define PH_BASE_VALUE 10.0
#define PH_ACID_VALUE 3.0
```

Dengan kalibrasi ini, nilai pH yang ditampilkan adalah pH estimasi. Nilai analog mentah tetap dikirim sebagai `phRaw` untuk debugging.

## Endpoint ESP32

ESP32 menyediakan endpoint berikut.

### Data Sensor

```txt
http://IP_ESP32/data
```

Contoh hasil JSON:

```json
{
  "suhu": 29.0,
  "humidity": 70.0,
  "soil": 88,
  "soilRaw": 1500,
  "ph": 6.5,
  "phRaw": 170,
  "motion": "AMAN"
}
```

Keterangan:

| Field    | Keterangan                           |
| -------- | ------------------------------------ |
| suhu     | Suhu udara dalam derajat Celsius     |
| humidity | Kelembaban udara dalam persen        |
| soil     | Kelembaban tanah dalam persen        |
| soilRaw  | Nilai analog mentah soil moisture    |
| ph       | Nilai pH estimasi                    |
| phRaw    | Nilai analog mentah sensor pH        |
| motion   | Status gerakan dari motion detection |

### Update Status Motion

Status gerakan terdeteksi:

```txt
http://IP_ESP32/update?motion=1
```

Status aman:

```txt
http://IP_ESP32/update?motion=0
```

## Cara Menjalankan Project

### 1. Upload Program ESP32

Buka file berikut di Arduino IDE:

```txt
esp32/soilmate/soilmate.ino
```

Pastikan SSID dan password WiFi sudah sesuai:

```cpp
const char* ssid = "Agip";
const char* password = "12345678910";
```

Upload program ke ESP32.

Setelah upload selesai, buka Serial Monitor dengan baudrate:

```txt
115200
```

Catat IP ESP32 yang muncul, contoh:

```txt
ESP32 IP: 192.168.1.20
```

IP ini akan digunakan pada web dashboard.

### 2. Jalankan IP Webcam di HP

Buka aplikasi IP Webcam di HP, lalu klik Start Server.

Catat URL kamera yang muncul, contoh:

```txt
http://192.168.1.15:8080
```

Pastikan HP dan laptop berada pada jaringan WiFi yang sama.

### 3. Jalankan motion.py

Buka terminal di folder utama project:

```txt
soilmate/
```

Aktifkan virtual environment jika digunakan:

```bash
.venv\Scripts\activate
```

Jalankan program Python:

```bash
python python/motion.py
```

Jika berhasil, terminal akan menampilkan:

```txt
Motion config server aktif di:
http://localhost:5001/health
http://localhost:5001/config
Menunggu config dari web...
```

Program ini berfungsi untuk:

* menyimpan konfigurasi ESP32 IP dan Camera URL,
* membaca video dari IP Webcam,
* melakukan motion detection,
* mengirim status gerakan ke ESP32.

### 4. Jalankan Web Dashboard

Buka project di VS Code.

Klik kanan file `index.html` di folder utama, lalu pilih:

```txt
Open with Live Server
```

Web dashboard akan terbuka di browser, biasanya melalui:

```txt
http://127.0.0.1:5500
```

atau:

```txt
http://localhost:5500
```

File `index.html` di folder utama akan mengarahkan halaman ke:

```txt
web/index.html
```

### 5. Input Konfigurasi di Dashboard

Pada web dashboard, isi:

```txt
ESP32 IP
Camera URL
```

Contoh:

```txt
ESP32 IP: 192.168.1.20
Camera URL: http://192.168.1.15:8080
```

Klik tombol:

```txt
Simpan Config
```

Setelah konfigurasi disimpan:

* web akan mengambil data sensor dari ESP32,
* kamera akan tampil di dashboard,
* motion.py akan membaca kamera,
* status motion akan dikirim ke ESP32,
* status motion akan tampil di web dashboard.

## Urutan Menjalankan Saat Demo

Gunakan urutan berikut agar sistem berjalan dengan benar:

1. Nyalakan ESP32.
2. Buka Serial Monitor dan catat IP ESP32.
3. Jalankan IP Webcam di HP dan catat Camera URL.
4. Jalankan `motion.py`.
5. Buka web dashboard menggunakan Live Server.
6. Masukkan ESP32 IP dan Camera URL.
7. Klik Simpan Config.
8. Cek tampilan data sensor, live camera, dan motion status.

## Tampilan LCD

LCD menampilkan data utama secara ringkas:

```txt
Suhu:29C Hum:70%
Soil:88% pH:6.5
```

Keterangan:

| Tampilan | Keterangan                    |
| -------- | ----------------------------- |
| Suhu     | Suhu udara                    |
| Hum      | Kelembaban udara              |
| Soil     | Kelembaban tanah dalam persen |
| pH       | Nilai pH estimasi             |

Kamera dan motion detection tidak ditampilkan di LCD. Kamera dan motion detection ditampilkan pada web dashboard.

## Troubleshooting

### Web Menampilkan ESP32 ERROR

Cek beberapa hal berikut:

* ESP32 sudah menyala.
* ESP32 sudah terhubung ke WiFi.
* IP ESP32 sudah benar.
* Laptop dan ESP32 berada di jaringan yang sama.
* Endpoint berikut bisa dibuka di browser:

```txt
http://IP_ESP32/data
```

Jika endpoint tersebut tidak terbuka, kemungkinan IP ESP32 salah atau ESP32 belum terhubung ke WiFi.

### Web Gagal Menyimpan Config

Cek apakah `motion.py` sudah berjalan.

Buka di browser:

```txt
http://localhost:5001/health
```

Jika tidak bisa dibuka, berarti `motion.py` belum aktif atau terjadi error di terminal.

### Kamera Tidak Tampil di Web

Cek beberapa hal berikut:

* IP Webcam di HP sudah aktif.
* Camera URL benar.
* Laptop dan HP berada di jaringan yang sama.
* URL kamera bisa dibuka langsung di browser.

Contoh:

```txt
http://192.168.1.15:8080
```

### Motion Detection Tidak Jalan

Cek beberapa hal berikut:

* `motion.py` sedang berjalan.
* Camera URL sudah disimpan dari web dashboard.
* Window OpenCV muncul.
* Endpoint ESP32 `/update` bisa diakses.

Test manual:

```txt
http://IP_ESP32/update?motion=1
```

Jika web berubah menjadi GERAKAN TERDETEKSI, berarti ESP32 dan web dashboard sudah berjalan.

### LCD Tidak Tampil

Cek beberapa hal berikut:

* SDA terhubung ke D21 / GPIO21.
* SCL terhubung ke D22 / GPIO22.
* VCC terhubung ke 3V3.
* GND terhubung ke GND.
* Coba alamat I2C 0x27 atau 0x3F.
* Putar potensiometer kecil pada module I2C untuk mengatur kontras.

### DHT11 Terbaca Sensor Error

Cek beberapa hal berikut:

* VCC terhubung ke 3V3.
* GND terhubung ke GND.
* OUT terhubung ke D4 / GPIO4.
* Pastikan sensor tidak rusak.

Jika DHT11 error, sistem tetap dapat berjalan karena sudah memiliki error handling.

### Nilai Soil atau pH Tidak Stabil

Nilai sensor analog dapat berubah-ubah karena kondisi media, kualitas sambungan kabel, dan karakteristik sensor. Untuk hasil yang lebih stabil, gunakan pembacaan rata-rata dan pastikan sambungan kabel tidak longgar.

Nilai pH pada project ini merupakan estimasi, bukan hasil pengukuran laboratorium.

## Catatan Penting

* Gunakan 3V3 untuk sensor yang output-nya masuk langsung ke ESP32.
* Jangan memberikan sinyal 5V langsung ke pin ESP32.
* Semua GND harus tersambung pada ground yang sama.
* IP ESP32 dan IP kamera bisa berubah saat berpindah jaringan.
* Jika IP berubah, input ulang ESP32 IP dan Camera URL dari dashboard.
* Kamera HP tidak tersambung langsung ke ESP32.
* Kamera dibaca oleh laptop melalui IP Webcam dan diproses oleh `motion.py`.

## File yang Tidak Perlu Diupload ke GitHub

File dan folder berikut tidak perlu diupload ke GitHub:

```txt
.venv/
__pycache__/
python/config.json
```

Gunakan `requirements.txt` untuk menyimpan daftar library Python yang dibutuhkan.

## Contoh .gitignore

```txt
.venv/
__pycache__/
*.pyc
python/config.json
```

## Status Project

Project ini dibuat sebagai prototype Smart Soil Monitoring System berbasis ESP32. Sistem sudah dapat membaca sensor, menampilkan data pada LCD dan web dashboard, serta mendeteksi gerakan melalui kamera HP dan Python OpenCV.
