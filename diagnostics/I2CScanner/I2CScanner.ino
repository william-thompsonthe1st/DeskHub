#include <Wire.h>

// Temporary diagnostic for the LAFVIN ESP32 wiring used by DeskHub.
constexpr int SDA_PIN = 21;
constexpr int SCL_PIN = 22;

void setup() {
  Serial.begin(115200);
  Wire.begin(SDA_PIN, SCL_PIN);
  Serial.println("DeskHub I2C scanner: SDA=21, SCL=22");
}

void loop() {
  unsigned int found = 0;
  Serial.println("Scanning I2C bus...");
  for (uint8_t address = 1; address < 127; ++address) {
    Wire.beginTransmission(address);
    if (Wire.endTransmission() == 0) {
      Serial.print("Device found at 0x");
      if (address < 16) Serial.print('0');
      Serial.println(address, HEX);
      ++found;
    }
  }
  if (found == 0) Serial.println("No I2C devices found.");
  Serial.println("Scanning again in 5 seconds.");
  delay(5000);
}
