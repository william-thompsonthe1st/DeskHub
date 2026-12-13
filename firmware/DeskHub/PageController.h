#pragma once
#include <stdint.h>

// Pass a pressed=true signal when the active-low button is connected to ground.
class PageController {
 public:
  static constexpr uint32_t DEBOUNCE_MS = 35;
  static constexpr uint32_t IDLE_MS = 180000;
  static constexpr uint32_t ROTATE_MS = 10000;
  static constexpr uint8_t PAGE_COUNT = 5;

  void begin(uint32_t now, bool pressed) {
    rawPressed = stablePressed = pressed;
    changedAt = lastInteraction = pageStarted = now;
    page = 0;
  }

  void update(uint32_t now, bool pressed) {
    if (pressed != rawPressed) {
      rawPressed = pressed;
      changedAt = now;
    }
    if (rawPressed != stablePressed && now - changedAt >= DEBOUNCE_MS) {
      stablePressed = rawPressed;
      if (stablePressed) {
        lastInteraction = now;
        advance(now);
        return;
      }
    }
    if (now - lastInteraction >= IDLE_MS && now - pageStarted >= ROTATE_MS) {
      advance(now);
    }
  }

  uint8_t currentPage() const { return page; }
  uint32_t elapsedOnPage(uint32_t now) const { return now - pageStarted; }

 private:
  void advance(uint32_t now) {
    page = (page + 1) % PAGE_COUNT;
    pageStarted = now;
  }

  bool rawPressed = false;
  bool stablePressed = false;
  uint8_t page = 0;
  uint32_t changedAt = 0;
  uint32_t lastInteraction = 0;
  uint32_t pageStarted = 0;
};
