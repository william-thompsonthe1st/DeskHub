#pragma once
#include <stdint.h>

// Pass a pressed=true signal when the active-low button is connected to ground.
class PageController {
 public:
  static constexpr uint32_t DEBOUNCE_MS = 35;
  static constexpr uint32_t IDLE_MS = 20000;
  static constexpr uint32_t ROTATE_MS = 15000;
  static constexpr uint8_t PAGE_COUNT = 5;

  void begin(uint32_t now, bool pressed) {
    rawPressed = stablePressed = pressed;
    automatic = false;
    changedAt = lastInteraction = pageStarted = now;
    page = 0;
  }

  void setDurations(uint32_t idleMs, uint32_t pageMs) {
    idleDuration = (idleMs >= 1000 && idleMs <= 600000) ? idleMs : IDLE_MS;
    pageDuration = (pageMs >= 1000 && pageMs <= 600000) ? pageMs : ROTATE_MS;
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
        automatic = false;
        advance(now);
        return;
      }
    }
    if (!automatic && now - lastInteraction >= idleDuration) {
      automatic = true;
      advance(now);
    } else if (automatic && now - pageStarted >= pageDuration) {
      advance(now);
    }
  }

  static uint16_t firstVisibleLine(uint16_t lineCount, uint32_t elapsed, uint32_t rowMs = 2000) {
    const uint16_t visible = 6;
    if (lineCount <= visible) return 0;
    if (rowMs < 1000 || rowMs > 60000) rowMs = 2000;
    const uint32_t holdMs = rowMs;
    const uint16_t last = lineCount - visible;
    const uint32_t travel = last * rowMs;
    const uint32_t phase = elapsed % (holdMs + travel + holdMs);
    if (phase >= holdMs + travel) return last;
    if (phase >= holdMs) return 1 + (phase - holdMs) / rowMs;
    return 0;
  }

  uint8_t currentPage() const { return page; }
  uint32_t elapsedOnPage(uint32_t now) const { return now - pageStarted; }

 private:
  void advance(uint32_t now) {
    page = (page + 1) % PAGE_COUNT;
    pageStarted = now;
  }

  bool automatic = false;
  bool rawPressed = false;
  bool stablePressed = false;
  uint8_t page = 0;
  uint32_t idleDuration = IDLE_MS;
  uint32_t pageDuration = ROTATE_MS;
  uint32_t changedAt = 0;
  uint32_t lastInteraction = 0;
  uint32_t pageStarted = 0;
};
