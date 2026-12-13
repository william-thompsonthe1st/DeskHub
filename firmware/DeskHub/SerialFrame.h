#pragma once
#include <stddef.h>
#include <stdint.h>

// Wire format: @ + eight hexadecimal CRC-32 digits + space + ASCII JSON.
namespace SerialFrame {
inline uint32_t crc32(const char *data, size_t length) {
  uint32_t crc = 0xFFFFFFFFu;
  for (size_t i = 0; i < length; ++i) {
    crc ^= static_cast<uint8_t>(data[i]);
    for (int bit = 0; bit < 8; ++bit)
      crc = (crc >> 1) ^ ((crc & 1u) ? 0xEDB88320u : 0u);
  }
  return ~crc;
}

inline bool valid(const char *line, size_t length) {
  if (length < 10 || line[0] != '@' || line[9] != ' ') return false;
  uint32_t expected = 0;
  for (size_t i = 1; i < 9; ++i) {
    char ch = line[i];
    uint32_t digit;
    if (ch >= '0' && ch <= '9') digit = ch - '0';
    else if (ch >= 'A' && ch <= 'F') digit = ch - 'A' + 10;
    else if (ch >= 'a' && ch <= 'f') digit = ch - 'a' + 10;
    else return false;
    expected = (expected << 4) | digit;
  }
  return crc32(line + 10, length - 10) == expected;
}
}  // namespace SerialFrame
