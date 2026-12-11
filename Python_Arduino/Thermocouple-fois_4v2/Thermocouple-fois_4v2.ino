// Code créé via chatGPT

#include <Wire.h>
#include "Seeed_MCP9600.h"

static const uint8_t TCA_ADDR = 0x70;   // TCA9548A default address
static const uint8_t MCP_ADDR = 0x60;   // Grove MCP9600 default address
short int nombre_capteurs = 2

MCP9600 mcp(MCP_ADDR);

long int temps=0;

// Sélectionne un canal du TCA9548A (0..7)
// Écrit 1<<channel sur 0x70 : un seul canal actif.
void tcaSelect(uint8_t channel) {
  if (channel > 7) return;
  Wire.beginTransmission(TCA_ADDR);
  Wire.write(1 << channel);
  Wire.endTransmission();
}

void setup() {
  Serial.begin(115200);
  while (!Serial) {}

  Wire.begin();

  // Optionnel : désactiver tous les canaux au démarrage
  Wire.beginTransmission(TCA_ADDR);
  Wire.write(0x00);
  Wire.endTransmission();

  // Initialise chaque MCP9600 sur les canaux 0..3
  for (uint8_t ch = 0; ch < 2; ch++) {
    tcaSelect(ch);
    mcp_err_t err = mcp.init(THER_TYPE_K);
    delay(50);
  }
}

void loop() {
  temps=millis();
  Serial.print(temps);
 
  
  for (uint8_t ch = 0; ch < nombre_capteurs; ch++) {
    tcaSelect(ch);

    float Thot = 0.0;
    mcp_err_t err = mcp.read_hot_junc(&Thot);

    //Serial.print("CH");
    //Serial.print(ch);
    //Serial.print(" : ");

    if (err == NO_ERROR) {
      Serial.print(";");
      Serial.print(Thot, 2);
      
      //Serial.println(" °C");
    } else {
      Serial.print(",nan");
    }
  }
  
  Serial.println();
  delay(1995);
}
