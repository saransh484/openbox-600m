/*
 * Minimal, rock-solid 3.3V SPI NOR Flash reader/writer for AI-Thinker ESP32-CAM
 * Target: GigaDevice GD25Q16 (25Q16BSIG, 2 MB, JEDEC ID C8 40 15)
 *
 * Wiring (remove microSD card; desolder 25Q16BSIG for cleanest reads/writes!):
 *   ESP32-CAM IO15  ->  Flash Pin 1 (CS#)         [add 10k pull-up to 3V3 if handy]
 *   ESP32-CAM IO12  ->  Flash Pin 2 (SO / MISO)   [native HSPI; no LED! Unplug IO12 only if ESP32 won't boot]
 *   ESP32-CAM 3V3   ->  Flash Pin 3 (WP#)
 *   ESP32-CAM GND   ->  Flash Pin 4 (GND)
 *   ESP32-CAM IO13  ->  Flash Pin 5 (SI / MOSI)
 *   ESP32-CAM IO14  ->  Flash Pin 6 (SCLK)
 *   ESP32-CAM 3V3   ->  Flash Pin 7 (HOLD#)
 *   ESP32-CAM 3V3   ->  Flash Pin 8 (VCC)
 *
 * Serial protocol @ 115200 baud (driven by esp32_flash_tool.py).
 */
#include <SPI.h>
#include <driver/gpio.h>

static const int PIN_SCK  = 14;
static const int PIN_MISO = 12;
static const int PIN_MOSI = 13;
static const int PIN_CS   = 15;
static const uint32_t SPI_HZ = 100000; // 100 kHz: rock-solid on jumper wires

SPIClass flashSPI(HSPI);
SPISettings spiCfg(SPI_HZ, MSBFIRST, SPI_MODE0);

static inline void csLow()  { digitalWrite(PIN_CS, LOW); }
static inline void csHigh() { digitalWrite(PIN_CS, HIGH); }

static uint8_t readStatus() {
  flashSPI.beginTransaction(spiCfg);
  csLow();
  flashSPI.transfer(0x05);
  uint8_t s = flashSPI.transfer(0x00);
  csHigh();
  flashSPI.endTransaction();
  return s;
}

static void waitBusy(uint32_t minDelayMs = 2) {
  if (minDelayMs) delay(minDelayMs);
  uint8_t okCount = 0;
  uint32_t t0 = millis();
  while (okCount < 3) {
    uint8_t s = readStatus();
    if (s != 0xFF && (s & 0x01) == 0) okCount++;
    else okCount = 0;
    if (okCount < 3) delay(2);
    if (millis() - t0 > 5000) break;
  }
}

static void writeEnable() {
  for (int i = 0; i < 5; i++) {
    flashSPI.beginTransaction(spiCfg);
    csLow();
    flashSPI.transfer(0x06);
    csHigh();
    flashSPI.endTransaction();
    uint8_t s = readStatus();
    if (s != 0xFF && (s & 0x02) != 0) return;
    delay(2);
  }
}

static void sendAddr24(uint32_t addr) {
  flashSPI.transfer((addr >> 16) & 0xFF);
  flashSPI.transfer((addr >> 8) & 0xFF);
  flashSPI.transfer(addr & 0xFF);
}

static void eraseCmd(uint8_t op, uint32_t addr) {
  writeEnable();
  flashSPI.beginTransaction(spiCfg);
  csLow();
  flashSPI.transfer(op);
  sendAddr24(addr);
  csHigh();
  flashSPI.endTransaction();
  // GD25Q16 64KB block erase takes ~150-500ms; never trust an early glitched status read
  waitBusy(op == 0xD8 ? 200 : 40);
}

static bool pageWrite(uint32_t addr, const uint8_t *buf, uint16_t len) {
  for (int attempt = 0; attempt < 3; attempt++) {
    writeEnable();
    flashSPI.beginTransaction(spiCfg);
    csLow();
    flashSPI.transfer(0x02);
    sendAddr24(addr);
    for (uint16_t i = 0; i < len; i++) flashSPI.transfer(buf[i]);
    csHigh();
    flashSPI.endTransaction();
    waitBusy(2);

    bool ok = true;
    flashSPI.beginTransaction(spiCfg);
    csLow();
    flashSPI.transfer(0x03);
    sendAddr24(addr);
    for (uint16_t i = 0; i < len; i++) {
      if (flashSPI.transfer(0x00) != buf[i]) { ok = false; break; }
    }
    csHigh();
    flashSPI.endTransaction();
    if (ok) return true;
    delay(5);
  }
  return false;
}

static uint32_t crc32Update(uint32_t crc, uint8_t b) {
  crc ^= b;
  for (int i = 0; i < 8; i++)
    crc = (crc & 1) ? ((crc >> 1) ^ 0xEDB88320UL) : (crc >> 1);
  return crc;
}

static bool readExact(uint8_t *buf, size_t n, uint32_t timeoutMs = 5000) {
  size_t got = 0;
  uint32_t t0 = millis();
  while (got < n) {
    int av = Serial.available();
    if (av > 0) {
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
  flashSPI.begin(PIN_SCK, PIN_MISO, PIN_MOSI, PIN_CS);
  // Soften GPIO output slew/drive strength to prevent ringing / double-clocking on jumper wires
  gpio_set_drive_capability((gpio_num_t)PIN_SCK,  GPIO_DRIVE_CAP_0);
  gpio_set_drive_capability((gpio_num_t)PIN_MOSI, GPIO_DRIVE_CAP_0);
  gpio_set_drive_capability((gpio_num_t)PIN_CS,   GPIO_DRIVE_CAP_0);
  delay(200);
  Serial.println("READY");
}

void loop() {
  if (!Serial.available()) return;
  String line = Serial.readStringUntil('\n');
  line.trim();
  if (!line.length()) return;

  if (line == "ID") {
    flashSPI.beginTransaction(spiCfg);
    csLow();
    flashSPI.transfer(0x9F);
    uint8_t m = flashSPI.transfer(0x00);
    uint8_t t = flashSPI.transfer(0x00);
    uint8_t c = flashSPI.transfer(0x00);
    csHigh();
    flashSPI.endTransaction();
    Serial.printf("ID %02X %02X %02X\n", m, t, c);
  }
  else if (line.startsWith("ERASE64 ")) {
    uint32_t addr = strtoul(line.c_str() + 8, NULL, 16);
    eraseCmd(0xD8, addr);
    Serial.println("OK");
  }
  else if (line.startsWith("ERASE4 ")) {
    uint32_t addr = strtoul(line.c_str() + 7, NULL, 16);
    eraseCmd(0x20, addr);
    Serial.println("OK");
  }
  else if (line.startsWith("WRITE ")) {
    uint32_t addr = 0, len = 0, chk = 0;
    if (sscanf(line.c_str() + 6, "%x %x %x", &addr, &len, &chk) != 3 || len == 0 || len > 256) {
      Serial.println("ERR ARGS");
      return;
    }
    Serial.println("GO");
    uint8_t buf[256];
    if (!readExact(buf, len)) {
      Serial.println("ERR TIMEOUT");
      return;
    }
    uint32_t sum = 0;
    for (uint32_t i = 0; i < len; i++) sum = (sum + buf[i]) & 0xFFFF;
    if (sum != chk) {
      Serial.printf("ERR SUM %04X!=%04X\n", sum, chk);
      return;
    }
    if (!pageWrite(addr, buf, (uint16_t)len)) {
      Serial.println("ERR VERIFY");
      return;
    }
    Serial.println("OK");
  }
  else if (line.startsWith("CRC ")) {
    uint32_t addr = 0, len = 0;
    if (sscanf(line.c_str() + 4, "%x %x", &addr, &len) != 2) {
      Serial.println("ERR ARGS");
      return;
    }
    uint32_t crc = 0xFFFFFFFFUL;
    flashSPI.beginTransaction(spiCfg);
    csLow();
    flashSPI.transfer(0x03);
    sendAddr24(addr);
    for (uint32_t i = 0; i < len; i++) {
      crc = crc32Update(crc, flashSPI.transfer(0x00));
    }
    csHigh();
    flashSPI.endTransaction();
    Serial.printf("CRC %08X\n", crc ^ 0xFFFFFFFFUL);
  }
  else if (line.startsWith("DUMP ")) {
    uint32_t addr = 0, len = 0;
    if (sscanf(line.c_str() + 5, "%x %x", &addr, &len) != 2 || len > 256) {
      Serial.println("ERR ARGS");
      return;
    }
    flashSPI.beginTransaction(spiCfg);
    csLow();
    flashSPI.transfer(0x03);
    sendAddr24(addr);
    for (uint32_t i = 0; i < len; i++) {
      Serial.printf("%02X", flashSPI.transfer(0x00));
    }
    csHigh();
    flashSPI.endTransaction();
    Serial.println();
  }
  else {
    Serial.println("ERR CMD");
  }
}
