// Install ArduinoJson 6.x, Adafruit SSD1306, Adafruit GFX Library, and
// Adafruit BusIO using Arduino Library Manager. See README for setup.
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <ArduinoJson.h>
#include "PageController.h"

// Adjust these for your ESP32 board and display.
constexpr int SDA_PIN = 21;
constexpr int SCL_PIN = 22;
constexpr int BUTTON_PIN = 13;  // Momentary switch between D13/GPIO 13 and GND.
constexpr int OLED_ADDRESS = 0x3C;
constexpr int WIDTH = 128;
constexpr int HEIGHT = 64;
Adafruit_SSD1306 screen(WIDTH, HEIGHT, &Wire, -1);

StaticJsonDocument<4096> data;
String input;
unsigned long lastPacket = 0;
PageController pages;
const char *titles[] = {"DESKHUB", "SPOTIFY", "ACTIVE APP", "METAR", "TAF"};

void printLine(int y, const String &value) {
  screen.setCursor(0, y);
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
  if (!screen.begin(SSD1306_SWITCHCAPVCC, OLED_ADDRESS)) {
    Serial.println("OLED initialization failed; check wiring and address.");
    for (;;) delay(1000);
  }
  screen.setTextColor(SSD1306_WHITE);
  screen.setTextSize(1);
  screen.setTextWrap(false);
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
  screen.clearDisplay();
  if (lastPacket == 0 || now - lastPacket > 10000) {
    printLine(0, "DESKHUB");
    printLine(16, "Waiting for PC...");
  } else {
    printLine(0, titles[page]);
    screen.drawFastHLine(0, 10, WIDTH, SSD1306_WHITE);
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
  screen.display();
  delay(40);
}
