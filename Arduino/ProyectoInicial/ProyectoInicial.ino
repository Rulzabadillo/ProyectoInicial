#define TRIG_PIN 7
#define ECHO_PIN 8

void setup() {
  Serial.begin(9600);      
  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);
  Serial.println("Iniciando sensor HC-SR04...");
}

void loop() {
  long duration;
  float distance;

  digitalWrite(TRIG_PIN, LOW);
  delayMicroseconds(2);
  digitalWrite(TRIG_PIN, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);

  duration = pulseIn(ECHO_PIN, HIGH);

  // Calcular distancia en cm
  distance = duration * 0.034 / 2;

  Serial.print("Distancia medida: ");
  Serial.print(distance);
  Serial.println(" cm");

  Serial.print("{\"distancia\":");
  Serial.print(distance);
  Serial.println("}");


  delay(5000);
}
