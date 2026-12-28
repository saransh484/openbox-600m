/*
 * 3.3V SPI NOR Flash reader/writer for Arduino Uno (with 5V->3.3V dividers on outputs!)
 * Target: GigaDevice GD25Q16 (25Q16BSIG, 2 MB, JEDEC ID C8 40 15)
 *
 * CRITICAL WIRING (desolder 25Q16BSIG first!):
 *   Uno D10 (SS)   ──[R1 1k]──┬── Flash Pin 1 (CS#)   (divider to GND: [R2 2k/2.2k])
 *   Uno D12 (MISO) ────────────── Flash Pin 2 (SO)    (direct! 3.3V->5V input is safe)
 *   Uno 3.3V       ────────────── Flash Pin 3 (WP#)
 *   Uno GND        ────────────── Flash Pin 4 (GND)
 *   Uno D11 (MOSI) ──[R1 1k]──┬── Flash Pin 5 (SI)    (divider to GND: [R2 2k/2.2k])
 *   Uno D13 (SCK)  ──[R1 1k]──┬── Flash Pin 6 (SCLK)  (divider to GND: [R2 2k/2.2k])
 *   Uno 3.3V       ────────────── Flash Pin 7 (HOLD#)
 *   Uno 3.3V       ────────────── Flash Pin 8 (VCC)
 *
 * SPI clock set to 500 kHz so edges stay sharp through 1k/2k resistor dividers.
 * Uses the exact same serial protocol as esp32_flash_tool.py (64-byte writes fit Uno's RX buffer).
 */
#include <SPI.h>

static const int PIN_CS = 10;
static const uint32_t SPI_HZ = 500000; // 500 kHz: clean edges through resistor dividers

SPISettings spiCfg(SPI_HZ, MSBFIRST, SPI_MODE0);

static inline void csLow()  { digitalWrite(PIN_CS, LOW); }
static inline void csHigh() { digitalWrite(PIN_CS, HIGH); }

static uint8_t readStatus() {
  SPI.beginTransaction(spiCfg);
  csLow();
  SPI.transfer(0x05);
  uint8_t s = SPI.transfer(0x00);
  csHigh();
  SPI.endTransaction();
  return s;
}

static void waitBusy() {
  while (readStatus() & 0x01) delay(1);
}

static void writeEnable() {
  SPI.beginTransaction(spiCfg);
  csLow();
  SPI.transfer(0x06);
  csHigh();
  SPI.endTransaction();
}

static void sendAddr24(uint32_t addr) {
  SPI.transfer((addr >> 16) & 0xFF);
  SPI.transfer((addr >> 8) & 0xFF);
  SPI.transfer(addr & 0xFF);
}

static void eraseCmd(uint8_t op, uint32_t addr) {
  writeEnable();
  SPI.beginTransaction(spiCfg);
  csLow();
  SPI.transfer(op);
  sendAddr24(addr);
  csHigh();
  SPI.endTransaction();
  waitBusy();
}

static void pageWrite(uint32_t addr, const uint8_t *buf, uint16_t len) {
  writeEnable();
  SPI.beginTransaction(spiCfg);
  csLow();
  SPI.transfer(0x02);
  sendAddr24(addr);
  for (uint16_t i = 0; i < len; i++) SPI.transfer(buf[i]);
  csHigh();
  SPI.endTransaction();
  waitBusy();
}

static uint32_t crc32Update(uint32_t crc, uint8_t b) {
  crc ^= b;
  for (uint8_t i = 0; i < 8; i++)
    crc = (crc & 1) ? ((crc >> 1) ^ 0xEDB88320UL) : (crc >> 1);
  return crc;
}

static bool readExact(uint8_t *buf, uint16_t n, uint32_t timeoutMs = 5000) {
  uint16_t got = 0;
  uint32_t t0 = millis();
  while (got < n) {
    if (Serial.available() > 0) {
      buf[got++] = (uint8_t)Serial.read();
      t0 = millis();
    } else if (millis() - t0 > timeoutMs) {
      return false;
    }
  }
  return true;
}

void setup() {
  pinMode(PIN_CS, OUTPUT);
  csHigh();
  Serial.begin(115200);
  SPI.begin();
  delay(50);
  Serial.println(F("READY UNO"));
}

void loop() {
  if (!Serial.available()) return;
  char line[64];
  uint8_t idx = 0;
  while (idx < sizeof(line) - 1) {
    while (!Serial.available()) {}
    char c = (char)Serial.read();
    if (c == '\n') break;
    if (c != '\r') line[idx++] = c;
  }
  line[idx] = '\0';
  if (idx == 0) return;

  if (strcmp(line, "ID") == 0) {
    SPI.beginTransaction(spiCfg);
    csLow();
    SPI.transfer(0x9F);
    uint8_t m = SPI.transfer(0x00);
    uint8_t t = SPI.transfer(0x00);
    uint8_t c = SPI.transfer(0x00);
    csHigh();
    SPI.endTransaction();
    char out[24];
    snprintf(out, sizeof(out), "ID %02X %02X %02X", m, t, c);
    Serial.println(out);
  }
  else if (strncmp(line, "ERASE64 ", 8) == 0) {
    uint32_t addr = strtoul(line + 8, NULL, 16);
    eraseCmd(0xD8, addr);
    Serial.println(F("OK"));
  }
  else if (strncmp(line, "ERASE4 ", 7) == 0) {
    uint32_t addr = strtoul(line + 7, NULL, 16);
    eraseCmd(0x20, addr);
    Serial.println(F("OK"));
  }
  else if (strncmp(line, "WRITE ", 6) == 0) {
    uint32_t addr = 0, len = 0, chk = 0;
    if (sscanf(line + 6, "%lx %lx %lx", &addr, &len, &chk) != 3 || len == 0 || len > 128) {
      Serial.println(F("ERR ARGS"));
      return;
    }
    Serial.println(F("GO"));
    uint8_t buf[128];
    if (!readExact(buf, (uint16_t)len)) {
      Serial.println(F("ERR TIMEOUT"));
      return;
    }
    uint32_t sum = 0;
    for (uint16_t i = 0; i < len; i++) sum = (sum + buf[i]) & 0xFFFF;
    if (sum != chk) {
      char out[32];
      snprintf(out, sizeof(out), "ERR SUM %04lX!=%04lX", sum, chk);
      Serial.println(out);
      return;
    }
    pageWrite(addr, buf, (uint16_t)len);
    Serial.println(F("OK"));
  }
  else if (strncmp(line, "CRC ", 4) == 0) {
    uint32_t addr = 0, len = 0;
    if (sscanf(line + 4, "%lx %lx", &addr, &len) != 2) {
      Serial.println(F("ERR ARGS"));
      return;
    }
    uint32_t crc = 0xFFFFFFFFUL;
    SPI.beginTransaction(spiCfg);
    csLow();
    SPI.transfer(0x03);
    sendAddr24(addr);
    for (uint32_t i = 0; i < len; i++) {
      crc = crc32Update(crc, SPI.transfer(0x00));
    }
    csHigh();
    SPI.endTransaction();
    char out[24];
    snprintf(out, sizeof(out), "CRC %08lX", crc ^ 0xFFFFFFFFUL);
    Serial.println(out);
  }
  else {
    Serial.println(F("ERR CMD"));
  }
}
