import network
import socket
from machine import Pin, PWM

# Motor pins
in1 = Pin(26, Pin.OUT)
in2 = Pin(27, Pin.OUT)
in3 = Pin(14, Pin.OUT)
in4 = Pin(12, Pin.OUT)

ena = PWM(Pin(25), freq=1000)
enb = PWM(Pin(13), freq=1000)

# Helper function for differential drive
def drive(forward_val, steer_val):
    # Normalize inputs: speed -100~100, steer -100~100
    f = max(-100, min(100, forward_val)) / 100
    s = max(-100, min(100, steer_val)) / 100

    # Circular scaling for smooth diagonal
    magnitude = (f**2 + s**2)**0.5
    if magnitude > 1:
        f /= magnitude
        s /= magnitude

    left_speed = f + s
    right_speed = f - s

    left_speed = max(-1, min(1, left_speed))
    right_speed = max(-1, min(1, right_speed))

    ena.duty_u16(int(abs(left_speed)*65535))
    enb.duty_u16(int(abs(right_speed)*65535))

    in1.value(1 if left_speed > 0 else 0)
    in2.value(0 if left_speed > 0 else 1)
    in3.value(1 if right_speed > 0 else 0)
    in4.value(0 if right_speed > 0 else 1)

def stop():
    ena.duty_u16(0)
    enb.duty_u16(0)
    in1.value(0); in2.value(0); in3.value(0); in4.value(0)

# Wi-Fi AP
ap = network.WLAN(network.AP_IF)
ap.active(True)
ap.config(essid="Car-ESP32", password="12345678")

# Basic HTML page (optional fallback)
html = "<h2>ESP32 Car Control</h2><p>Use the HTML station</p>"

# Start server
addr = socket.getaddrinfo('0.0.0.0', 80)[0][-1]
s = socket.socket()
s.bind(addr)
s.listen(1)

print("WiFi: Car-ESP32 / Password: 12345678")
print("Open browser at http://192.168.4.1")

while True:
    cl, addr = s.accept()
    request = cl.recv(1024).decode()
    try:
        # Parse query
        path = request.split(" ")[1]
        if "?" in path:
            query = path.split("?")[1]
            params = {}
            for p in query.split("&"):
                k,v = p.split("=")
                params[k] = v

            dir_cmd = params.get("dir","stop")
            speed_val = int(params.get("speed","50"))
            steer_val = int(params.get("steer","0"))

            # Map commands to forward/backward/left/right
            if dir_cmd=="forward":
                drive(speed_val, steer_val)
            elif dir_cmd=="backward":
                drive(-speed_val, steer_val)
            elif dir_cmd=="left":
                drive(speed_val//2, -50)    # example curve
            elif dir_cmd=="right":
                drive(speed_val//2, 50)     # example curve
            else:
                stop()
        else:
            stop()
    except:
        stop()

    cl.send("HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n\r\n")
    cl.send(html)
    cl.close()