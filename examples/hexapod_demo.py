# MicroPython v1.29.0 / ESP32-C3
# 六足单次演示，直流电机供电断开，舵机独立供电并共地。
import time
from machine import I2C, Pin
from hexapod import Hexapod


def run():
    bus = I2C(0, scl=Pin(9), sda=Pin(10), freq=400000)
    try:
        robot = Hexapod(bus, address=0x40)
        robot.stand()
        print("Stand")
        time.sleep_ms(2500)
        for leg in (2, 5):
            print("Lift", leg)
            robot.lift_leg(leg, angle=22, hold_ms=1200)
            time.sleep_ms(600)
        print("Walk")
        robot.walk(cycles=3, stride=10, lift=22, phase_ms=260)
        robot.stand()
    finally:
        # 总线故障或人为中断后不再发送动作；释放总线不会关闭 PCA9685 输出。
        if hasattr(bus, "deinit"):
            bus.deinit()
    print("Stand")


if __name__ == "__main__":
    run()
