#include "Seeed_MCP9600.h"
#include "OneWire.h"
#include <DallasTemperature.h>

#include <DHT.h>
#include <WiFiNINA.h>
#include <avr/wdt.h>   // Watchdog AVR pour le reset logiciel

const unsigned long SEND_INTERVAL = 1000; // intervalle d'envoi (ms)
unsigned long lastSend = 0;

// ============================================================
// Capteur air
// ============================================================

#ifdef SEEED_XIAO_M0
    #define SERIAL Serial
#elif defined(ARDUINO_SAMD_VARIANT_COMPLIANCE)
    #define SERIAL SerialUSB
#else
    #define SERIAL Serial
#endif

MCP9600 sensor;

mcp_err_t sensor_basic_config() {
    mcp_err_t ret = NO_ERROR;
    CHECK_RESULT(ret, sensor.set_filt_coefficients(FILT_MID));
    CHECK_RESULT(ret, sensor.set_cold_junc_resolution(COLD_JUNC_RESOLUTION_0_25));
    CHECK_RESULT(ret, sensor.set_ADC_meas_resolution(ADC_14BIT_RESOLUTION));
    CHECK_RESULT(ret, sensor.set_burst_mode_samp(BURST_32_SAMPLE));
    CHECK_RESULT(ret, sensor.set_sensor_mode(NORMAL_OPERATION));
    return ret;
}

mcp_err_t get_temperature(float* value) {
    mcp_err_t ret = NO_ERROR;
    float hot_junc = 0;
    float junc_delta = 0;
    float cold_junc = 0;
    CHECK_RESULT(ret, sensor.read_hot_junc(&hot_junc));
    CHECK_RESULT(ret, sensor.read_junc_temp_delta(&junc_delta));

    CHECK_RESULT(ret, sensor.read_cold_junc(&cold_junc));

    *value = hot_junc;

    return ret;
}

// ============================================================
// Capteurs eau
// ============================================================

#define BUS_EAU_PARABOLE 2
#define BUS_EAU_BOITE 3

OneWire oneWirePara(BUS_EAU_PARABOLE);
OneWire oneWireBoite(BUS_EAU_BOITE);

DallasTemperature capteurPara(&oneWirePara);
DallasTemperature capteurBoite(&oneWireBoite);

String infoEau(DallasTemperature& capteur){
  capteur.requestTemperatures();
  return(String(capteur.getTempCByIndex(0)));
}

// ============================================================
// Configuration WiFi
// ============================================================

// ── Configuration WiFi Ouvert & portail ─────────────────────
const char* WIFI_SSID    = "WIFI-LYCEE";
const char* PORTAIL_HOST = "10.212.71.254";   // IP du routeur
const int   PORTAIL_PORT = 80;
const char* PORTAIL_PATH = "/";     // À adapter (voir README)
const char* PORTAIL_USER = "donatien.horesnyi";
const char* PORTAIL_PASS = "qocwax-1vuzqa-xeqnyG,";

// ── Serveur de réception sur l'ordi ─────────────────────────
const char* SERVER_IP   = "10.212.65.112";
const int   SERVER_PORT = 4000;

WiFiClient client;
bool portalDone = false;

void resetArduino() {
  Serial.println(F("[Sys] Reset dans 1s..."));
  delay(1000);
  wdt_enable(WDTO_15MS);
  while (1); // Le watchdog déclenche le reset
}


// ── 1. Connexion au WiFi ouvert ─────────────────────────────

void connecterWiFiOuvert() {
  Serial.print(F("[WiFi] Connexion à "));
  Serial.println(WIFI_SSID);

  // Réseau ouvert → WiFi.begin sans mot de passe
  WiFi.begin(WIFI_SSID);

  int tentatives = 0;
  while (WiFi.status() != WL_CONNECTED && tentatives < 20) {
    delay(500);
    Serial.print(F("."));
    tentatives++;
  }
  Serial.println();

  if (WiFi.status() == WL_CONNECTED) {
    Serial.print(F("[WiFi] Connecté ! IP : "));
    Serial.println(WiFi.localIP());
  } else {
    Serial.println(F("[WiFi] Échec. Reset..."));
    resetArduino();
  }
}

// ── 2. Authentification sur le portail captif ───────────────

void authentifierPortail() {
  if (portalDone) return;

  Serial.println(F("[Portail] Authentification..."));

  String corps = "username=";
  corps += PORTAIL_USER;
  corps += "&password=";
  corps += PORTAIL_PASS;

  if (!client.connect(PORTAIL_HOST, PORTAIL_PORT)) {
    Serial.println(F("[Portail] Portail injoignable. Continue quand même."));
    portalDone = true;
    return;
  }

  client.println("POST " + String(PORTAIL_PATH) + " HTTP/1.0");
  client.println("Host: " + String(PORTAIL_HOST));
  client.println(F("Content-Type: application/x-www-form-urlencoded"));
  client.print(F("Content-Length: "));
  client.println(corps.length());
  client.println(F("Connection: close"));
  client.println();
  client.print(corps);

  // Lecture de la réponse (timeout 5s)
  unsigned long debut = millis();
  String premiereLigne = "";
  bool premiereLigneLue = false;

  while (client.connected() && millis() - debut < 5000) {
    if (client.available()) {
      char c = client.read();
      if (!premiereLigneLue) {
        if (c == '\n') premiereLigneLue = true;
        else premiereLigne += c;
      }
    }
  }
  client.stop();

  Serial.print(F("[Portail] Réponse : "));
  Serial.println(premiereLigne);

  // Un 200 ou un 302 (redirection après login) = succès probable
  if (premiereLigne.indexOf("200") >= 0 || premiereLigne.indexOf("302") >= 0) {
    Serial.println(F("[Portail] Authentification OK !"));
  } else {
    Serial.println(F("[Portail] Code inattendu – vérifie PORTAIL_PATH et les champs."));
  }

  portalDone = true;
  delay(1500);
}

// ── 3. Envoi d'un message TCP vers l'ordi ───────────────────

void envoyerMessage(String msg) {
  Serial.print(F("[TCP] → "));
  Serial.println(msg);

  if (!client.connect(SERVER_IP, SERVER_PORT)) {
    Serial.println(F("[TCP] Serveur injoignable. Session portail expirée ?"));
    portalDone = false;
    return;
  }

  client.println(msg);
  client.stop();
  Serial.println(F("[TCP] OK"));
}

// ========================================================================================================================
//
// ========================================================================================================================

void setup() {
  Serial.begin(115200);
  while (!Serial && millis() < 3000);

  // connecterWiFiOuvert();

  Serial.println(F("=== Arduino UNO WiFi R2 – Démarrage ==="));
  String message = "T_eau_parabole (en°C); T_air_boîte (en °C); T_eau_boîte (en °C);Temps (en ms)";
  Serial.println(message);
  // envoyerMessage(message);

  capteurPara.begin();
  capteurBoite.begin();

  if (sensor.init(THER_TYPE_K)) {
        SERIAL.println("sensor init failed!!");
    }
  sensor_basic_config();

}

// ============================================================

void loop() {

  // if (WiFi.status() != WL_CONNECTED) {
  //   Serial.println(F("[WiFi] Connexion perdue, reconnexion..."));
  //   portalDone = false;
  //   connecterWiFiOuvert();
  // }

  if (millis() - lastSend >= SEND_INTERVAL) {
    lastSend = millis();
    float temp_air = 0;
    get_temperature(&temp_air);

    String message = String(infoEau(capteurPara)) + ";" + String(infoEau(capteurBoite)) + ";" + String(millis());
    Serial.println(message);
    // envoyerMessage(message);
  }
  
}