# MicroPython v1.29.0 / ESP32-C3
# 六足单次演示，直流电机供电断开，舵机独立供电并共地。
import time
from machine import I2C, Pin
from hexapod import Hexapod


def run():
    bus = I2C(0, scl=Pin(9), sda=Pin(10), freq=400000)
    robot = Hexapod(bus, address=0x40)
    try:
        robot.stand()
        print("Stand")
        time.sleep_ms(2500)
        for leg in (2, 5):
            print("Lift", leg)
            robot.lift_leg(leg, angle=22, hold_ms=1200)
            time.sleep_ms(600)
        print("Walk")
        robot.walk(cycles=3, stride=10, lift=22, phase_ms=260)
    finally:
        robot.stand()
        bus.deinit()
    print("Stand")


if __name__ == "__main__":
    run()
