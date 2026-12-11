#include <Wire.h>

#define MUX_ADDR 0x70

void tcaSelect(uint8_t channel) {
  if (channel > 7) return;
  Wire.beginTransmission(MUX_ADDR);
  Wire.write(1 << channel);
  Wire.endTransmission();
}

void setup() {
  Wire.begin();
  Serial.begin(115200);
  while (!Serial);

  Serial.println("\n--- Scan I2C par canal TCA9548A ---");

  for (uint8_t channel = 0; channel < 8; channel++) {
    tcaSelect(channel);
    Serial.print("Canal ");
    Serial.print(channel);
    Serial.print(" : ");

    uint8_t devicesFound = 0;
    for (uint8_t address = 1; address < 127; address++) {
      if (address == MUX_ADDR) continue; // Ignore l'adresse du multiplexeur

      Wire.beginTransmission(address);
      uint8_t error = Wire.endTransmission();

      if (error == 0) {
        Serial.print("0x");
        if (address < 16) Serial.print("0");
        Serial.print(address, HEX);
        Serial.print(" ");
        devicesFound++;
      }
    }

    if (devicesFound == 0) {
      Serial.print("aucun peripherique");
    }
    Serial.println();
  }
  Serial.println("--- Fin du scan ---");
}

void loop() {}