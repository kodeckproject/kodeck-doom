// SPDX-License-Identifier: GPL-2.0-or-later
#include <Arduino.h>
#include <LittleFS.h>
#include <Kodeck.h>
#include <ESP_I2S.h>
#include <DoomGlue.h>
#include <DoomSound.h>
extern "C" {
#include <doomgeneric_fs.h>
#include <w_file_esp32.h>
}

namespace {
constexpr int AMP_EN=kd::PIN_AMP_SD;
static auto& lcd=kodeck.lcd;

class Panel final : public IDoomDisplay {
public:
  bool begin() override {
    if (!kodeck.begin(false)) return false; // DOOM owns I2S.
    kodeck.brightness(255);
    kodeck.screen.deleteSprite(); // Renderer sends rows directly to the LCD.
    lcd.setColorDepth(16);
    return lcd.width()==320 && lcd.height()==240;
  }
  void beginFrame() override {
    lcd.startWrite();
    lcd.setAddrWindow(0,0,320,240);
  }
  void writeRow(int, int, const uint16_t *pixels, int count) override {
    lcd.writePixels(pixels,count,true); // Native-endian RGB565.
  }
  void endFrame() override { lcd.endWrite(); }
  int width() const override { return lcd.width(); }
  int height() const override { return lcd.height(); }
};

class Controls final : public IDoomInput {
public:
  void begin() override {}
  void update() override {
    prev=cur;
    kodeck.update();
    const auto& s=kodeck.stick;
    cur=(s.up()?1u:0u)|(s.down()?2u:0u)|(s.left()?4u:0u)|(s.right()?8u:0u);
    static constexpr KodeckButton buttons[]={BUTTON_A,BUTTON_B,BUTTON_Y,BUTTON_X,BUTTON_L,BUTTON_R};
    for (unsigned i=0;i<6;++i) {
      if (kodeck.held(buttons[i])) cur|=uint16_t(1u<<(i+4));
    }
  }
  bool down(DoomButton b) override { return cur&buttonMask(b); }
  bool pressed(DoomButton b) override { return (cur&~prev)&buttonMask(b); }
  bool released(DoomButton b) override { return (prev&~cur)&buttonMask(b); }
private:
  static uint16_t buttonMask(DoomButton b){return uint16_t(1u<<static_cast<unsigned>(b));}
  uint16_t cur=0,prev=0;
};

class Speaker final : public IDoomPCMOutput {
public:
  bool begin(uint32_t rate) override {
    bus.setPins(kd::PIN_I2S_BCLK,kd::PIN_I2S_LRC,kd::PIN_I2S_DIN);
    ready=bus.begin(I2S_MODE_STD,rate,I2S_DATA_BIT_WIDTH_16BIT,I2S_SLOT_MODE_STEREO);
    if(ready) digitalWrite(AMP_EN,HIGH);
    else Serial.println("I2S init failed; check audio");
    return ready;
  }
  void write(const int16_t *samples,size_t count) override {
    if(!ready) return;
    while(count){
      size_t n=count>128?128:count;
      for(size_t i=0;i<n;++i) stereo[2*i]=stereo[2*i+1]=samples[i];
      bus.write(reinterpret_cast<uint8_t*>(stereo),n*4);
      count-=n; samples+=n;
    }
  }
  void end() override { digitalWrite(AMP_EN,LOW); if(ready)bus.end(); ready=false; }
private:
  I2SClass bus;
  bool ready=false;
  int16_t stereo[256];
};

Panel panel;
Controls controls;
Speaker speaker;
bool running=false;

void status(const char* line1,const char* line2="") {
  Serial.println(line1); Serial.println(line2);
  lcd.fillScreen(BLACK);
  lcd.setCursor(12,48);
  lcd.setTextSize(2);
  lcd.setTextColor(WHITE);
  lcd.println("KODECK DOOM");
  lcd.setCursor(12,86);
  lcd.println(line1);
  lcd.setCursor(12,112);
  lcd.setTextSize(1);
  lcd.println(line2);
}

}

void setup(){
  Serial.begin(115200);
  if(!panel.begin()) return;
  if(!psramFound() || ESP.getFreePsram() < 7u*1024u*1024u){
    status("Enable OPI PSRAM","ESP32-S3 N16R8: 8 MB Octal PSRAM");
    return;
  }
  static const char *path="/doom1.wad";
  if(!DG_InitFlashWad()){
    status("Game data missing","Run the Kodeck DOOM installer again.");
    return;
  }
  if(!LittleFS.begin(true,"/doom",10,"dsave")){
    status("Save storage error","Keep your backup and rerun the installer.");
    return;
  }
  status("Loading DOOM...","Leave the stick centered while starting.");
  controls.begin();
  DG_FS=&LittleFS;
  DG_Display=&panel;
  DG_Input=&controls;
  DG_PCM=&speaker;
  DoomSound_Init();
  DoomGlue_Begin(path);
  running=true;
}

void loop(){if(running) DoomGlue_Tick(); else delay(100);}
