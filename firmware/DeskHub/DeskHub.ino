// Install ArduinoJson 6.x, Adafruit SSD1306, Adafruit GFX Library, and
// Adafruit BusIO using Arduino Library Manager. See README for setup.
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <ArduinoJson.h>
#include "PageController.h"
#include "SerialFrame.h"

// Adjust these for your ESP32 board and display.
constexpr int SDA_PIN = 21;
constexpr int SCL_PIN = 22;
constexpr int BUTTON_PIN = 13;  // Momentary switch between D13/GPIO 13 and GND.
constexpr int OLED_ADDRESS = 0x3C;
constexpr int WIDTH = 128;
constexpr int HEIGHT = 64;
Adafruit_SSD1306 screen(WIDTH, HEIGHT, &Wire, -1);

StaticJsonDocument<4096> data;
StaticJsonDocument<4096> incoming;
String input;
bool discardingFrame = false;
unsigned long lastPacket = 0;
PageController pages;
unsigned long visibleTime[5] = {0};
unsigned long lastFrameTime = 0;
unsigned int lastPage = 0;
String lastReport[2];
const char *titles[] = {"DESKHUB", "SPOTIFY", "ACTIVE APPS", "METAR", "TAF"};

void printLine(int y, const String &value) {
  screen.setCursor(0, y);
  screen.print(value);
}

// Long content advances one row every two seconds, with a short pause
// at each end. Reports resume where they left off on the next visit.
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
  uint32_t rowMs = data["scroll_row_ms"] | 2000UL;
  int first = PageController::firstVisibleLine(lineCount, elapsed, rowMs);
  for (int row = 0; row < VISIBLE_LINES && first + row < lineCount; ++row) {
    int i = first + row;
    printLine(16 + row * 8, report.substring(starts[i], starts[i] + lengths[i]));
  }
}

String marquee(const String &value, unsigned long elapsed, unsigned int columns = 21) {
  if (value.length() <= columns) return value;
  String loop = value + "   " + value;
  unsigned int offset = (elapsed / 350UL) % (value.length() + 3);
  return loop.substring(offset, offset + columns);
}

int hexNibble(char ch) {
  if (ch >= '0' && ch <= '9') return ch - '0';
  if (ch >= 'a' && ch <= 'f') return ch - 'a' + 10;
  if (ch >= 'A' && ch <= 'F') return ch - 'A' + 10;
  return -1;
}

bool drawBitmap16(const String &encoded, int left, int top) {
  if (encoded.length() != 64) return false;
  uint8_t bitmap[32];
  for (int i = 0; i < 32; ++i) {
    int hi = hexNibble(encoded[2 * i]);
    int lo = hexNibble(encoded[2 * i + 1]);
    if (hi < 0 || lo < 0) return false;
    bitmap[i] = (hi << 4) | lo;
  }
  for (int y = 0; y < 16; ++y)
    for (int x = 0; x < 16; ++x)
      if (bitmap[y * 2 + x / 8] & (0x80 >> (x % 8))) screen.drawPixel(left + x, top + y, SSD1306_WHITE);
  return true;
}

String formatTime(unsigned long seconds) {
  char buffer[16];
  snprintf(buffer, sizeof(buffer), "%lu:%02lu", seconds / 60UL, seconds % 60UL);
  return String(buffer);
}

void drawMusic(unsigned long elapsed) {
  bool hasCover = drawBitmap16(String(data["music_cover"] | ""), 0, 16);
  if (hasCover) {
    screen.setCursor(22, 16);
    screen.print(marquee(String(data["music_title"] | "Spotify unavailable"), elapsed, 17));
    screen.setCursor(22, 26);
    screen.print(marquee(String(data["music_artist"] | ""), elapsed, 17));
  } else {
    printLine(16, marquee(String(data["music_title"] | "Spotify unavailable"), elapsed));
    printLine(26, marquee(String(data["music_artist"] | ""), elapsed));
  }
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
  Serial.setRxBufferSize(8192);  // Keep a whole PC packet while the OLED is drawing.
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
      if (!discardingFrame && SerialFrame::valid(input.c_str(), input.length())) {
        DeserializationError error = deserializeJson(incoming, input.c_str() + 10);
        if (!error && incoming["clock"].is<const char *>() && incoming["taf"].is<const char *>()) {
          data.set(incoming);  // Keep the last good page data if a packet is incomplete.
          lastPacket = millis();
        }
      }
      input = "";
      discardingFrame = false;
    } else if (ch != '\r' && !discardingFrame) {
      if (input.length() < 4095) input += ch;
      else discardingFrame = true;  // Ignore the rest until the next newline.
    }
  }
  unsigned long now = millis();
  if (lastFrameTime != 0) visibleTime[lastPage] += now - lastFrameTime;
  lastFrameTime = now;
  pages.setDurations(data["carousel_idle_ms"] | 20000UL, data["carousel_page_ms"] | 15000UL);
  pages.update(now, digitalRead(BUTTON_PIN) == LOW);
  const unsigned int page = pages.currentPage();
  lastPage = page;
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
      if (data["music_title"].isNull()) printLine(16, "Restart PC companion");
      else drawMusic(pageElapsed);
    } else if (page == 2) {
      JsonArrayConst recent = data["recent_apps"].as<JsonArrayConst>();
      if (!recent.isNull() && recent.size() > 0) {
        for (unsigned int i = 0; i < recent.size() && i < 3; ++i) {
          int top = 16 + i * 16;
          drawBitmap16(String(recent[i]["icon"] | ""), 0, top);
          screen.setCursor(20, top);
          screen.print(i == 0 ? ">" : " ");
          screen.setCursor(28, top);
          screen.print(marquee(String(recent[i]["name"] | "--"), pageElapsed, 16));
          screen.setCursor(28, top + 8);
          screen.print(String(recent[i]["runtime"] | "--"));
        }
      } else {
        String app = data["app"] | "--";
        if (drawBitmap16(String(data["app_icon"] | ""), 0, 16)) {
          screen.setCursor(22, 16);
          screen.print(marquee(app, pageElapsed, 17));
        } else {
          drawReport(app, pageElapsed);
        }
      }
    } else {
      String report = data[page == 3 ? "metar" : "taf"] | "--";
      if (report != lastReport[page - 3]) {
        lastReport[page - 3] = report;
        visibleTime[page] = 0;
      }
      drawReport(report, visibleTime[page]);
    }
  }
  screen.display();
  delay(40);
}
