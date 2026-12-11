#include <DHT.h>
#include <WiFiNINA.h>
#include <avr/wdt.h>   // Watchdog AVR pour le reset logiciel

// Capteurs eau
#include "OneWire.h"
#include <DallasTemperature.h>

#define BUS_EAU_PARABOLE 2
#define BUS_EAU_BOITE 3

OneWire oneWirePara(BUS_EAU_PARABOLE);
OneWire oneWireBoite(BUS_EAU_BOITE);

DallasTemperature capteurPara(&oneWirePara);
DallasTemperature capteurBoite(&oneWireBoite);

const bool WIFI_LYCEE = false;

// ── DHT22 ──────────────────────────────────

#include <Wire.h>
#include <Adafruit_I2CDevice.h>
#include <Adafruit_I2CRegister.h>
#include "Adafruit_MCP9600.h"

#define I2C_ADDRESS (0x60)
Adafruit_MCP9600 mcp;
Ambient_Resolution ambientRes = RES_ZERO_POINT_0625;

float temp; //Stores temperature value

void setupMCP();

// ── Configuration WiFi WPA2 ──────────────────────────────────
const char* WIFI_WPA2_SSID = "CCN_AIX_HOME+";
const char* WIFI_WPA2_USER = "ahoresnyi";
const char* WIFI_WPA2_PASS = "Prisc2605";

// ── Configuration WiFi Ouvert & portail ──────────────────────
const char* WIFI_SSID    = "WIFI-LYCEE";
const char* PORTAIL_HOST = "10.45.10.1";   // IP du routeur
const int   PORTAIL_PORT = 80;
const char* PORTAIL_PATH = "/";     // À adapter (voir README)
const char* PORTAIL_USER = "donatien.horesnyi";
const char* PORTAIL_PASS = "qocwax-1vuzqa-xeqnyG,";

// ── Serveur de réception sur l'ordi ─────────────────────────
const char* SERVER_IP   = "10.45.10.68";
const int   SERVER_PORT = 4000;

// ── Intervalle d'envoi (ms) ──────────────────────────────────
const unsigned long SEND_INTERVAL = 2000;
String message;

// ── Variables globales ───────────────────────────────────────
WiFiClient client;
unsigned long lastSend = 0;
bool portalDone = false;

// ============================================================
void setup() {
  Serial.begin(115200);
  while (!Serial && millis() < 3000);

  Serial.println(F("=== Arduino UNO WiFi R2 – Démarrage ==="));

  // connecterWiFiOuvert();

   /* Initialise the driver with I2C_ADDRESS and the default I2C bus. */
  setupMCP();

  message = "T_eau_parabole (en°C); H_air_boîte (en %); T_air_boîte (en °C); T_eau_boîte (en °C);Temps (en ms)";
  // envoyerMessage(message);
  Serial.println(message);

  capteurPara.begin();
  capteurBoite.begin();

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

    message = String(infoEau(capteurPara)) +";"+ String(mcp.readADC()) + "/" + String(mcp.readThermocouple()) + "/" + String(mcp.readAmbient()) + ";" + String(infoEau(capteurBoite)) + ";" + String(millis());
    // envoyerMessage(message);
    Serial.println(message);
  }
}

void setupMCP() {
    Serial.begin(115200);
    while (!Serial) delay(10);

    if (!mcp.begin(I2C_ADDRESS)) {
        Serial.println("Capteur non trouvé !");
        while (1);
    }

    mcp.setADCresolution(MCP9600_ADCRESOLUTION_18);
    mcp.setThermocoupleType(MCP9600_TYPE_T);
    mcp.setFilterCoefficient(3);
    mcp.enable(true);
}

// ============================================================
// Obtenir informations 
// ============================================================

String infoEau(DallasTemperature& capteur){
  capteur.requestTemperatures();
  temp = capteur.getTempCByIndex(0);
  return(String(temp));
}

// ============================================================
// Reset logiciel via watchdog AVR (remplace NVMCTRL)
// ============================================================

void resetArduino() {
  Serial.println(F("[Sys] Reset dans 1s..."));
  delay(1000);
  wdt_enable(WDTO_15MS);
  while (1); // Le watchdog déclenche le reset
}

// ============================================================
// 1.1 Connexion au WiFi sécurisé (WPA2)
// ============================================================
void connecterWiFiWPA2() {
  Serial.print(F("[WiFi] Connexion à "));
  Serial.println(WIFI_WPA2_SSID);

  // Connexion avec le SSID et le mot de passe WPA2
  WiFi.beginEnterprise(WIFI_WPA2_SSID, WIFI_WPA2_SSID, WIFI_WPA2_PASS);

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
    Serial.println(F("[WiFi] Échec de connexion au réseau. Reset..."));
    // resetArduino();
  }
}

// ============================================================
// 1.2 Connexion au WiFi ouvert
// ============================================================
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

// ============================================================
// 2. Authentification sur le portail captif
// ============================================================
// ⚠ Adapter PORTAIL_PATH et les noms de champs à TON portail.
// Sur un ordi du lycée : F12 → Network → soumettre le formulaire
// → repérer la requête POST pour voir le chemin et les champs.
// ============================================================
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

// ============================================================
// 3. Envoi d'un message TCP vers l'ordi
// ============================================================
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
