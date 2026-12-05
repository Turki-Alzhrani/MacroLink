#include <WiFi.h>
#include <HTTPClient.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

const char* ssid = "YOUR_WIFI_NAME";
const char* password = "YOUR_WIFI_PASSWORD";
const char* key = "YOUR_PAIRING_KEY";
const char* baseURL = "http://YOUR_PC_IP:5000";
const int buttons[] = {25,26,27,32};
const int count = 4;
Adafruit_SSD1306 display(128,64,&Wire,-1);
bool raw[count], stable[count];
unsigned long changed[count];
unsigned long lastBeat=0,lastRetry=0;
bool wasConnected=false, serverOnline=false;

void screen(String a,String b,String c){
  display.clearDisplay(); display.setTextColor(SSD1306_WHITE); display.setTextWrap(false);
  display.setTextSize(1); display.setCursor(0,0); display.print("MacroLink V1.1");
  display.drawLine(0,11,127,11,SSD1306_WHITE);
  display.setCursor(0,18); display.print(a);
  display.setTextSize(b.length()>10?1:2); display.setCursor(0,31); display.print(b);
  display.setTextSize(1); display.setCursor(0,55); display.print(c); display.display();
}
int sendPost(const char* path, String data, String &reply){
  HTTPClient http;
  if(!http.begin(String(baseURL)+path)) return -1;
  http.setConnectTimeout(1500); http.setTimeout(2000);
  http.addHeader("X-MacroLink-Key",key);
  http.addHeader("Content-Type","application/x-www-form-urlencoded");
  int code=http.POST(data);
  if(code>0) reply=http.getString();
  http.end(); return code;
}
void setup(){
  Serial.begin(115200);
  for(int i=0;i<count;i++){
    pinMode(buttons[i],INPUT_PULLUP); raw[i]=stable[i]=digitalRead(buttons[i]); changed[i]=millis();
  }
  Wire.begin(21,22);
  if(!display.begin(SSD1306_SWITCHCAPVCC,0x3C)){Serial.println("OLED failed"); while(true) delay(100);}
  screen("Starting...","MACROLINK","Eng.Turki07");
  WiFi.mode(WIFI_STA); WiFi.setAutoReconnect(true); WiFi.begin(ssid,password);
  screen("WiFi","Connecting","Please wait");
}
void loop(){
  unsigned long now=millis();
  bool connected=WiFi.status()==WL_CONNECTED;
  if(!connected){
    if(wasConnected){screen("WiFi disconnected","OFFLINE","Reconnecting..."); serverOnline=false;}
    if(now-lastRetry>=10000){lastRetry=now; WiFi.reconnect();}
  }else{
    if(!wasConnected){screen("WiFi connected","Connecting",WiFi.localIP().toString()); lastBeat=now-5000;}
    if(now-lastBeat>=5000){
      lastBeat=now; String reply; int code=sendPost("/heartbeat","",reply);
      bool ok=code==200;
      if(ok&&!serverOnline) screen("Server connected","READY",WiFi.localIP().toString());
      if(!ok&&(serverOnline||!wasConnected)) screen("Server unavailable","OFFLINE",code==401?"Check pairing key":"Check PC app");
      serverOnline=ok;
    }
  }
  wasConnected=connected;
  for(int i=0;i<count;i++){
    bool v=digitalRead(buttons[i]); now=millis();
    if(v!=raw[i]){raw[i]=v;changed[i]=now;}
    if(v!=stable[i] && now-changed[i]>=40){
      stable[i]=v;
      if(v==LOW){
        if(!connected){screen("WiFi disconnected","ERROR","Reconnecting...");continue;}
        String label="Button "+String(i+1); screen(label,"Sending","Please wait");
        String reply; int code=sendPost("/button","button="+String(i+1),reply);
        Serial.println(code);
        if(code==200){reply.trim();serverOnline=true;screen(label,reply,"Status: SUCCESS");}
        else{screen(label,"ERROR",code==401?"Check pairing key":"Code: "+String(code));}
      }
    }
  }
  delay(5);
}
