import time
import math
import random

def parse_mpu6050(port, baudrate):
    """
    Simulates a realistic workout cadence:
    Active movement for 2 seconds, followed by 1 second of rest.
    """
    print(f"[MOCK MODE] Connected to virtual sensor on {port}...")
    
    step = 0
    while True:
        cycle = step % 60  
        
        if cycle < 40:
            envelope = math.sin((cycle / 40.0) * math.pi)
            wave = math.sin(cycle * 0.5) * 6.0 * envelope
        else:
            # Rest Phase (1 second)
            wave = 0.0
            
        noise = random.uniform(-0.15, 0.15)
        

        x = (wave * 0.4) + noise
        y = (wave * 0.4) + noise
        z = 1.0 + wave + noise 
        
        yield {
            "accel": {
                "x": x,
                "y": y,
                "z": z
            }
        }
        
        step += 1
        time.sleep(0.05) 