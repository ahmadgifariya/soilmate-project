#include <WiFi.h>
#include <WebServer.h>
#include <Wire.h>
#include <LiquidCrystal_I2C.h>
#include "DHT.h"

// ======================
// WIFI
// ======================

const char* ssid = "Agip";
const char* password = "12345678910";

// ======================
// DHT11
// ======================

#define DHTPIN 4
#define DHTTYPE DHT11

DHT dht(DHTPIN, DHTTYPE);

// ======================
// SENSOR PIN
// ======================

#define SOIL_PIN 34
#define PH_PIN 35

// ======================
// SOIL CALIBRATION
// ======================
// Berdasarkan hasil testing:
// Udara/kering  = sekitar 4095
// Air/basah     = sekitar 500-700
// Dipakai 600 sebagai nilai basah

#define SOIL_DRY 4095
#define SOIL_WET 600

// ======================
// pH CALIBRATION
// ======================
// Berdasarkan testing sederhana:
// Air sabun / basa  = sekitar 40
// Air cuka / asam   = sekitar 300
//
// Catatan:
// Ini adalah pH estimasi, bukan pH akurat laboratorium.

#define PH_ADC_BASE 40
#define PH_ADC_ACID 300

#define PH_BASE_VALUE 10.0
#define PH_ACID_VALUE 3.0

// ======================
// LCD I2C
// ======================
// Kalau LCD tidak muncul, coba ganti 0x27 jadi 0x3F

LiquidCrystal_I2C lcd(0x27, 16, 2);

// ======================
// WEB SERVER
// ======================

WebServer server(80);

// ======================
// GLOBAL DATA
// ======================

float suhu = 0;
float humidity = 0;

int soilValue = 0;       // nilai analog mentah
int soilPercent = 0;     // nilai persen 0-100%

int phValue = 0;         // nilai analog mentah pH
float phEstimate = 0;    // nilai pH estimasi

String motionStatus = "AMAN";

unsigned long lastReadTime = 0;
unsigned long lastSerialTime = 0;
unsigned long lastLCDTime = 0;

// ======================
// HELPER
// ======================

float mapFloat(float x, float in_min, float in_max, float out_min, float out_max) {
  return (x - in_min) * (out_max - out_min) / (in_max - in_min) + out_min;
}

int readAverageAnalog(int pin) {
  long total = 0;
  int sampleCount = 20;

  for (int i = 0; i < sampleCount; i++) {
    total += analogRead(pin);
    delay(5);
  }

  return total / sampleCount;
}

// ======================
// LCD HELPER
// ======================

void printLCDLine(int row, String text) {
  lcd.setCursor(0, row);

  if (text.length() > 16) {
    text = text.substring(0, 16);
  }

  while (text.length() < 16) {
    text += " ";
  }

  lcd.print(text);
}

// ======================
// HANDLE JSON
// ======================

void handleData() {
  server.sendHeader("Access-Control-Allow-Origin", "*");

  String suhuStr;
  String humidityStr;

  if (isnan(suhu) || isnan(humidity)) {
    suhuStr = "\"ERROR\"";
    humidityStr = "\"ERROR\"";
  } else {
    suhuStr = String(suhu, 1);
    humidityStr = String(humidity, 1);
  }

  String json = "{";

  json += "\"suhu\":" + suhuStr + ",";
  json += "\"humidity\":" + humidityStr + ",";
  json += "\"soil\":" + String(soilPercent) + ",";
  json += "\"soilRaw\":" + String(soilValue) + ",";

  // ph = pH estimasi
  // phRaw = nilai analog mentah sensor pH
  json += "\"ph\":" + String(phEstimate, 1) + ",";
  json += "\"phRaw\":" + String(phValue) + ",";

  json += "\"motion\":\"" + motionStatus + "\"";

  json += "}";

  server.send(200, "application/json", json);
}

// ======================
// HANDLE MOTION
// ======================

void handleMotion() {
  server.sendHeader("Access-Control-Allow-Origin", "*");

  if (server.hasArg("motion")) {
    String value = server.arg("motion");

    if (value == "1") {
      motionStatus = "GERAKAN TERDETEKSI";
    } else {
      motionStatus = "AMAN";
    }
  }

  server.send(200, "text/plain", "OK");
}

// ======================
// BACA SENSOR
// ======================

void readSensors() {
  suhu = dht.readTemperature();
  humidity = dht.readHumidity();

  // Baca soil moisture
  soilValue = analogRead(SOIL_PIN);

  soilPercent = map(soilValue, SOIL_DRY, SOIL_WET, 0, 100);
  soilPercent = constrain(soilPercent, 0, 100);

  // Baca pH dengan average supaya tidak terlalu fluktuatif
  phValue = readAverageAnalog(PH_PIN);

  // Kalau sensor pH di udara / tidak kena media, biasanya terbaca 0
  // Supaya tidak terlalu ngaco, nilai sangat kecil dianggap belum terbaca
  if (phValue < 10) {
    phEstimate = 0.0;
  } else {
    // ADC rendah = basa = pH tinggi
    // ADC tinggi = asam = pH rendah
    phEstimate = mapFloat(
      phValue,
      PH_ADC_BASE,
      PH_ADC_ACID,
      PH_BASE_VALUE,
      PH_ACID_VALUE
    );

    phEstimate = constrain(phEstimate, 0.0, 14.0);
  }
}

// ======================
// UPDATE LCD
// ======================

void updateLCD() {
  String line1;
  String line2;

  if (isnan(suhu) || isnan(humidity)) {
    line1 = "Suhu:ERR Hum:ERR";
  } else {
    line1 = "Suhu:" + String(suhu, 0) + "C Hum:" + String(humidity, 0) + "%";
  }

  if (phEstimate <= 0.0) {
    line2 = "Soil:" + String(soilPercent) + "% pH:--";
  } else {
    line2 = "Soil:" + String(soilPercent) + "% pH:" + String(phEstimate, 1);
  }

  printLCDLine(0, line1);
  printLCDLine(1, line2);
}

// ======================
// PRINT SERIAL
// ======================

void printSerialData() {
  Serial.print("Suhu: ");
  Serial.println(suhu);

  Serial.print("Humidity: ");
  Serial.println(humidity);

  Serial.print("Soil Raw: ");
  Serial.println(soilValue);

  Serial.print("Soil Percent: ");
  Serial.print(soilPercent);
  Serial.println(" %");

  Serial.print("pH Raw: ");
  Serial.println(phValue);

  Serial.print("pH Estimasi: ");
  if (phEstimate <= 0.0) {
    Serial.println("Belum terbaca / probe di udara");
  } else {
    Serial.println(phEstimate, 2);
  }

  Serial.print("Motion: ");
  Serial.println(motionStatus);

  Serial.print("ESP32 IP: ");
  Serial.println(WiFi.localIP());

  Serial.println("----------------");
}

// ======================
// SETUP
// ======================

void setup() {
  Serial.begin(115200);

  dht.begin();

  // LCD I2C ESP32 default:
  // SDA = D21 / GPIO21
  // SCL = D22 / GPIO22
  Wire.begin(21, 22);

  lcd.init();
  lcd.backlight();

  printLCDLine(0, "SoilMate Start");
  printLCDLine(1, "Connecting WiFi");

  WiFi.begin(ssid, password);

  Serial.println("Connecting WiFi...");

  int wifiTry = 0;

  while (WiFi.status() != WL_CONNECTED && wifiTry < 30) {
    delay(500);
    Serial.print(".");
    wifiTry++;
  }

  Serial.println();

  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("WiFi Connected");

    Serial.print("ESP32 IP: ");
    Serial.println(WiFi.localIP());

    printLCDLine(0, "WiFi Connected");
    printLCDLine(1, WiFi.localIP().toString());

    server.on("/data", handleData);
    server.on("/update", handleMotion);

    server.begin();

    Serial.println("Server Started");
  } else {
    Serial.println("WiFi Failed");
    Serial.println("Cek SSID/password/hotspot");

    printLCDLine(0, "WiFi Failed");
    printLCDLine(1, "Check Hotspot");
  }

  delay(2000);
}

// ======================
// LOOP
// ======================

void loop() {
  if (WiFi.status() == WL_CONNECTED) {
    server.handleClient();
  }

  unsigned long now = millis();

  if (now - lastReadTime >= 1000) {
    lastReadTime = now;
    readSensors();
  }

  if (now - lastLCDTime >= 1000) {
    lastLCDTime = now;
    updateLCD();
  }

  if (now - lastSerialTime >= 2000) {
    lastSerialTime = now;
    printSerialData();
  }
}