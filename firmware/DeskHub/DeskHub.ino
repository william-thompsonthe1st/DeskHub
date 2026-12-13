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

// The visible area contains six 21-character rows. Long content makes a
// complete top-to-bottom pass in ten seconds, then starts again at the top.
void drawReport(const String &report, unsigned long elapsed) {
  constexpr int CHARS_PER_LINE = 21;
  constexpr int VISIBLE_LINES = 6;
  constexpr int MAX_LINES = 48;
  uint16_t starts[MAX_LINES];
  uint8_t lengths[MAX_LINES];
  int lineCount = 0;
  unsigned int pos = 0;
  while (pos < report.length() && lineCount < MAX_LINES) {
    unsigned int start = pos;
    while (pos < report.length() && report[pos] != '\n' && pos - start < CHARS_PER_LINE) ++pos;
    starts[lineCount] = start;
    lengths[lineCount] = pos - start;
    ++lineCount;
    if (pos < report.length() && report[pos] == '\n') ++pos;
  }
  int first = 0;
  if (lineCount > VISIBLE_LINES) {
    unsigned long phase = elapsed % 10000UL;
    int last = lineCount - VISIBLE_LINES;
    first = phase >= 9000UL ? last : (last * phase) / 9000UL;
  }
  for (int row = 0; row < VISIBLE_LINES && first + row < lineCount; ++row) {
    int i = first + row;
    printLine(16 + row * 8, report.substring(starts[i], starts[i] + lengths[i]));
  }
}

String marquee(const String &value, unsigned long elapsed) {
  if (value.length() <= 21) return value;
  String loop = value + "   " + value;
  unsigned int offset = (elapsed / 350UL) % (value.length() + 3);
  return loop.substring(offset, offset + 21);
}

String formatTime(unsigned long seconds) {
  char buffer[16];
  snprintf(buffer, sizeof(buffer), "%lu:%02lu", seconds / 60UL, seconds % 60UL);
  return String(buffer);
}

void drawMusic(unsigned long elapsed) {
  printLine(16, marquee(String(data["music_title"] | "Spotify unavailable"), elapsed));
  printLine(26, marquee(String(data["music_artist"] | ""), elapsed));
  printLine(36, marquee(String(data["music_album"] | ""), elapsed));
  unsigned long position = data["music_position"] | 0UL;
  unsigned long duration = data["music_duration"] | 0UL;
  if (duration > 0) {
    if (position > duration) position = duration;
    printLine(46, formatTime(position) + " / " + formatTime(duration));
  } else {
    printLine(46, "--:-- / --:--");
  }
  screen.drawRect(0, 56, 128, 7, SSD1306_WHITE);
  if (duration > 0) {
    int fillWidth = (uint64_t(position) * 126U) / duration;
    if (fillWidth > 0) screen.fillRect(1, 57, fillWidth, 5, SSD1306_WHITE);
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
      String dashboard = String(data["clock"] | "--") + "\n" +
                         String(data["weather"] | "--") + "\n" +
                         String(data["temps"] | "--");
      drawReport(dashboard, pageElapsed);
    } else if (page == 1) {
      screen.setCursor(110, 0);
      String state = data["music_state"] | "unknown";
      screen.print(state == "paused" ? "||" : state == "playing" ? ">" : "--");
      drawMusic(pageElapsed);
    } else if (page == 2) {
      drawReport(String(data["app"] | "--"), pageElapsed);
    } else {
      drawReport(String(data[page == 3 ? "metar" : "taf"] | "--"), pageElapsed);
    }
  }
  screen.display();
  delay(40);
}
