int counter = 0;
String command = "";
unsigned long lastHeartbeat = 0;
bool pythonConnected = false;

void setup() {
  Serial.begin(9600);
  Serial.println("Arduino Counter Ready");
  Serial.println("Commands: INCREMENT, DECREMENT, RESET, GET, PING");
  lastHeartbeat = millis();
}

void loop() {
  // Check for Python connection heartbeat
  if (millis() - lastHeartbeat > 5000) {
    pythonConnected = false;
  }
  
  if (Serial.available() > 0) {
    command = Serial.readStringUntil('\n');
    command.trim();
    
    if (command == "INCREMENT") {
      counter++;
      Serial.println("COUNTER:" + String(counter));
      Serial.println("ACTION:INCREMENT");
    }
    else if (command == "DECREMENT") {
      counter--;
      Serial.println("COUNTER:" + String(counter));
      Serial.println("ACTION:DECREMENT");
    }
    else if (command == "RESET") {
      counter = 0;
      Serial.println("COUNTER:" + String(counter));
      Serial.println("ACTION:RESET");
    }
    else if (command == "GET") {
      Serial.println("COUNTER:" + String(counter));
    }
    else if (command == "PING") {
      lastHeartbeat = millis();
      pythonConnected = true;
      Serial.println("PONG");
    }
  }
  
  // Send status every 2 seconds
  static unsigned long lastStatus = 0;
  if (millis() - lastStatus > 2000) {
    Serial.println("STATUS:" + String(pythonConnected ? "CONNECTED" : "DISCONNECTED"));
    Serial.println("COUNTER:" + String(counter));
    lastStatus = millis();
  }
  
  delay(100);
}