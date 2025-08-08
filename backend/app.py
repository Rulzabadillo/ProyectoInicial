from flask import Flask, jsonify, request
from flask_cors import CORS
import serial
import threading
import time
import logging
from datetime import datetime
import re

# Configuración de logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(levelname)s] %(message)s'
)

app = Flask(__name__)
CORS(app, resources={
    r"/api/*": {
        "origins": "*",
        "methods": ["GET", "POST", "OPTIONS"],
        "allow_headers": ["Content-Type", "Authorization"]
    }
})

# VARIABLES GLOBALES DE DATOS
class DatosSensor:
    def __init__(self):
        self.distancia_actual = None
        self.historial_lecturas = []
        self.total_lecturas = 0
        self.ultima_actualizacion = None
        self.max_historial = 100  # Máximo número de lecturas a guardar
        self.lock = threading.Lock()  

    def agregar_lectura(self, distancia):
        with self.lock:
            self.distancia_actual = distancia
            self.total_lecturas += 1
            timestamp = datetime.now().strftime("%H:%M:%S")
            self.ultima_actualizacion = timestamp
            
            # Agregar al historial
            lectura = {
                'id': self.total_lecturas,
                'distancia': distancia,
                'timestamp': timestamp
            }
            
            self.historial_lecturas.append(lectura)
            
            # Mantener solo las últimas lecturas
            if len(self.historial_lecturas) > self.max_historial:
                self.historial_lecturas = self.historial_lecturas[-self.max_historial:]
            
            logging.info(f"Nueva lectura almacenada: {distancia} cm a las {timestamp}")

    def obtener_datos(self):
        with self.lock:
            return {
                'distancia_actual': self.distancia_actual,
                'historial_lecturas': self.historial_lecturas.copy(),
                'ultima_actualizacion': self.ultima_actualizacion,
                'total_lecturas': self.total_lecturas
            }

    def reiniciar(self):
        with self.lock:
            self.distancia_actual = None
            self.historial_lecturas = []
            self.total_lecturas = 0
            self.ultima_actualizacion = None
            logging.info("Datos del sensor reiniciados")


datos_sensor = DatosSensor()

# CONFIGURACIÓN SERIAL
PUERTO_SERIAL = 'COM9' 
BAUDRATE = 9600
serial_connection = None
lectura_activa = True

def conectar_serial():
    global serial_connection
    try:
        serial_connection = serial.Serial(PUERTO_SERIAL, BAUDRATE, timeout=1)
        logging.info(f"Conectado a {PUERTO_SERIAL}")
        return True
    except Exception as e:
        logging.error(f"No se pudo abrir el puerto serial: {e}")
        serial_connection = None
        return False

def leer_sensor_serial():
    """Función que ejecuta en un hilo separado para leer datos del sensor"""
    global lectura_activa
    
    while lectura_activa:
        try:
            if serial_connection and serial_connection.is_open:
                linea = serial_connection.readline().decode('utf-8').strip()
                
                if linea:
                    match = re.search(r'(\d+\.?\d*)', linea)
                    
                    if match:
                        try:
                            distancia = float(match.group(1))
                            
                            if 0.1 <= distancia <= 400:
                                datos_sensor.agregar_lectura(distancia)
                            else:
                                logging.warning(f"Distancia fuera de rango: {distancia} cm")
                                
                        except ValueError:
                            logging.warning(f"No se pudo convertir a número: {linea}")
                    
            else:
                if not conectar_serial():
                    time.sleep(5) 
                    
        except Exception as e:
            logging.error(f"Error leyendo sensor: {e}")
            time.sleep(1)
        
        time.sleep(0.1)

# RUTAS API
@app.route('/api/distancia', methods=['GET', 'OPTIONS'])
def obtener_distancia():
    if request.method == 'OPTIONS':
        return '', 200
    
    try:
        datos = datos_sensor.obtener_datos()
        
        logging.debug(f"Enviando datos: {datos}")
        
        return jsonify(datos), 200
        
    except Exception as e:
        logging.error(f"Error en /api/distancia: {e}")
        return jsonify({'error': 'Error interno del servidor'}), 500

@app.route('/api/reiniciar', methods=['POST', 'OPTIONS'])
def reiniciar_lecturas():
    if request.method == 'OPTIONS':
        return '', 200
    
    try:
        datos_sensor.reiniciar()
        return jsonify({'mensaje': 'Lecturas reiniciadas correctamente'}), 200
        
    except Exception as e:
        logging.error(f"Error en /api/reiniciar: {e}")
        return jsonify({'error': 'Error al reiniciar'}), 500

@app.route('/api/status', methods=['GET'])
def obtener_status():
    """Endpoint para verificar el estado del servidor y la conexión serial"""
    try:
        estado_serial = serial_connection is not None and serial_connection.is_open
        
        return jsonify({
            'servidor_activo': True,
            'conexion_serial': estado_serial,
            'puerto': PUERTO_SERIAL,
            'lecturas_totales': datos_sensor.total_lecturas,
            'ultima_lectura': datos_sensor.distancia_actual
        }), 200
        
    except Exception as e:
        logging.error(f"Error en /api/status: {e}")
        return jsonify({'error': 'Error obteniendo status'}), 500

# SIMULADOR DE DATOS (PARA PRUEBAS)
def simulador_datos():
    """Simula datos del sensor para pruebas sin hardware"""
    import random
    contador = 0
    
    while lectura_activa:
        time.sleep(3)
        
        distancia_base = 163.0
        variacion = random.uniform(-10, 10)
        distancia_simulada = distancia_base + variacion
        
        if contador % 10 == 0:
            distancia_simulada = random.uniform(4, 8)
        
        datos_sensor.agregar_lectura(round(distancia_simulada, 2))
        contador += 1

# FUNCIONES DE CONFIGURACIÓN IPv6
def obtener_ipv6_info():
    """Obtiene información de IPv6 del sistema"""
    try:
        import socket
        import subprocess
        
        hostname = socket.gethostname()
        ipv6_addresses = []
        
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET6):
            addr = info[4][0]
            if not addr.startswith('fe80'):  
                ipv6_addresses.append(addr)
        
        return ipv6_addresses
    
    except Exception as e:
        logging.warning(f"No se pudo obtener IPv6: {e}")
        return []

def mostrar_info_servidor():
    """Muestra información del servidor al inicio"""
    ipv6_addresses = obtener_ipv6_info()
    
    logging.info("Servidor iniciado en IPv6:")
    logging.info("Local: http://[::1]:5000")
    
    for addr in ipv6_addresses:
        logging.info(f"Red local: http://[{addr}]:5000")
    
    if ipv6_addresses:
        logging.info(f"Tu IPv6 temporal: http://[{ipv6_addresses[0]}]:5000")
    
    logging.info("Asegúrate de configurar tu frontend para usar IPv6")

# INICIALIZACIÓN
if __name__ == '__main__':
    try:
        mostrar_info_servidor()
        
        if conectar_serial():
            hilo_sensor = threading.Thread(target=leer_sensor_serial, daemon=True)
            hilo_sensor.start()
            logging.info("Hilo del sensor iniciado - leyendo datos reales")
        else:
            logging.warning("No se pudo conectar al sensor - usando simulador de datos")
            hilo_simulador = threading.Thread(target=simulador_datos, daemon=True)
            hilo_simulador.start()
            logging.info("Simulador de datos iniciado")
        
        app.run(
            host='::',  # IPv6
            port=5000,
            debug=True,
            threaded=True,
            use_reloader=False 
        )
        
    except KeyboardInterrupt:
        logging.info("Cerrando servidor...")
        lectura_activa = False
        
        if serial_connection:
            serial_connection.close()
            
    except Exception as e:
        logging.error(f"Error iniciando servidor: {e}")
        
    finally:
        lectura_activa = False