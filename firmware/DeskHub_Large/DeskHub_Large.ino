// Install ArduinoJson 6.x and U8g2 using Arduino Library Manager.
// See README for setup and the required ESP32 board package.
#include <Wire.h>
#include <U8g2lib.h>
#include <ArduinoJson.h>
#include "PageController.h"

// 2.42-inch 128x64 SSD1309 I2C display. Check your module before wiring.
constexpr int SDA_PIN = 21;
constexpr int SCL_PIN = 22;
constexpr int BUTTON_PIN = 13;  // Momentary switch between D13/GPIO 13 and GND.
constexpr int OLED_ADDRESS = 0x3C;
constexpr int WIDTH = 128;
constexpr int HEIGHT = 64;
U8G2_SSD1309_128X64_NONAME0_F_HW_I2C screen(U8G2_R0, U8X8_PIN_NONE, SCL_PIN, SDA_PIN);

StaticJsonDocument<4096> data;
String input;
unsigned long lastPacket = 0;
PageController pages;
const char *titles[] = {"DESKHUB", "SPOTIFY", "ACTIVE APP", "METAR", "TAF"};

void printLine(int y, const String &value) {
  screen.setCursor(0, y + 7);
  screen.print(value);
}

void drawReport(const String &report, unsigned long elapsed) {
  // Six 21-character rows; show each complete block for five seconds.
  unsigned int blocks = (report.length() + 125U) / 126U;
  if (blocks == 0) blocks = 1;
  unsigned int offset = ((elapsed / 5000) % blocks) * 126;
  for (int row = 0; row < 6; ++row) {
    unsigned int start = offset + row * 21;
    if (start < report.length()) printLine(16 + row * 8, report.substring(start, start + 21));
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  pages.begin(millis(), digitalRead(BUTTON_PIN) == LOW);
  Wire.begin(SDA_PIN, SCL_PIN);
  screen.setI2CAddress(OLED_ADDRESS << 1);  // U8g2 uses an 8-bit address.
  screen.begin();
  screen.setFont(u8g2_font_6x10_tf);
  input.reserve(4096);
}

void loop() {
  while (Serial.available()) {
    char ch = Serial.read();
    if (ch == '\n') {
      if (!deserializeJson(data, input)) lastPacket = millis();
      input = "";
    } else if (ch != '\r') {
      if (input.length() < 4095) input += ch;
      else input = "";
    }
  }
  unsigned long now = millis();
  pages.update(now, digitalRead(BUTTON_PIN) == LOW);
  const unsigned int page = pages.currentPage();
  const unsigned long pageElapsed = pages.elapsedOnPage(now);
  screen.clearBuffer();
  if (lastPacket == 0 || now - lastPacket > 10000) {
    printLine(0, "DESKHUB");
    printLine(16, "Waiting for PC...");
  } else {
    printLine(0, titles[page]);
    screen.drawHLine(0, 10, WIDTH);
    if (page == 0) {
      printLine(16, String(data["clock"] | "--"));
      printLine(28, String(data["weather"] | "--"));
      printLine(40, String(data["temps"] | "--"));
    } else if (page == 1) {
      drawReport(String(data["music"] | "--"), pageElapsed);
    } else if (page == 2) {
      drawReport(String(data["app"] | "--"), pageElapsed);
    } else {
      drawReport(String(data[page == 3 ? "metar" : "taf"] | "--"), pageElapsed);
    }
  }
  screen.sendBuffer();
  delay(40);
}
