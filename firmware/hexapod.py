# Python env   : MicroPython v1.29.0 / ESP32-C3
# -*- coding: utf-8 -*-
# @Time    : 2026/12/16
# @Author  : Codex
# @File    : hexapod.py
# @Description : 六足双关节舵机控制与交替三足步态
# @License : MIT

__version__ = "1.0.0"
__author__ = "Codex"
__license__ = "MIT"
__platform__ = "MicroPython v1.29.0 / ESP32-C3"

# 步态参考 https://github.com/pokitoz/hexapod-ium
# ======================================== 导入相关模块 ========================================

import time
from pca9685 import PCA9685

# ======================================== 全局变量 ========================================

# 左前、左中、左后、右前、右中、右后，每对为摆腿、抬腿。
CHANNELS = ((5, 11), (6, 10), (7, 9), (1, 13), (2, 14), (3, 15))
CENTERS = ((1500, 1500),) * 6
DIRECTIONS = ((1, 1),) * 3 + ((-1, -1),) * 3

# ======================================== 自定义类 ========================================


class Hexapod:
    """单片 PCA9685 独占模式。CH0～7 与电机桥共用，断开 MOTOR_VCC 后使用。

    传入 I2C(0, scl=Pin(9), sda=Pin(10), freq=400000)，默认地址 0x40。
    centers 为站姿脉宽（微秒），directions 定义向前、向上的脉宽变化方向。
    腿序采用 12 月 16 日实装方向。I2C 错误向调用方传播，写入中断时可能只更新部分通道。
    先用 set_leg 单腿校准，再调用 stand() 和 walk()。动作阻塞，结束后保持姿态。
    """

    def __init__(self, i2c: object, address: int = 0x40, channels: tuple = CHANNELS,
                 centers: tuple = CENTERS, directions: tuple = DIRECTIONS) -> None:
        if type(address) is not int or not 0x40 <= address <= 0x4F:
            raise ValueError("Expected board address in 0x40..0x4F")
        if any(len(group) != 6 or any(len(pair) != 2 for pair in group)
               for group in (channels, centers, directions)):
            raise ValueError("Expected six pairs per setting")
        pins = [ch for pair in channels for ch in pair]
        if len(set(pins)) != 12 or any(type(ch) is not int or not 0 <= ch <= 15 for ch in pins):
            raise ValueError("Expected 12 distinct channels in 0..15")
        if any(sign not in (-1, 1) for pair in directions for sign in pair):
            raise ValueError("Directions must be -1 or 1")
        if any(not 1000 <= us <= 2000 for pair in centers for us in pair):
            raise ValueError("Center pulse outside 1000..2000 us")
        self.channels = channels
        self.centers = centers
        self.directions = directions
        self._pose = [(0, 0)] * 6
        # 先关闭所有旧输出，再由项目的 PCA9685 驱动设置整片频率。
        i2c.writeto_mem(address, 0xFD, b"\x10")
        self._pca = PCA9685(i2c, address)
        self._pca.freq(50)

    def _write_leg(self, leg: int, swing: float, lift: float) -> None:
        for joint, angle in enumerate((swing, lift)):
            us = self.centers[leg][joint] + self.directions[leg][joint] * angle * (1000 / 90)
            if not 1000 <= us <= 2000:
                us = max(1000, min(2000, us))
                applied = (us - self.centers[leg][joint]) * self.directions[leg][joint] * 0.09
                if joint == 0:
                    swing = applied
                else:
                    lift = applied
            self._pca.duty(self.channels[leg][joint], round(us * 4096 / 20000))
        # 中位偏移时，限幅后的命令角才是下次插值起点，不代表位置反馈。
        self._pose[leg] = (swing, lift)

    def set_leg(self, leg: int, swing: float = 0, lift: float = 0) -> None:
        """腿号 1～6，角度相对站姿，正值向前、向上，脉宽限制在 1～2 ms。"""
        if type(leg) is not int or not 1 <= leg <= 6:
            raise ValueError("Leg must be 1..6")
        if not -45 <= swing <= 45 or not -45 <= lift <= 45:
            raise ValueError("Joint angle outside -45..45 degrees")
        self._write_leg(leg - 1, swing, lift)

    def _move(self, target: list, duration_ms: int) -> None:
        start = self._pose[:]
        frames = max(1, duration_ms // 20)
        deadline = time.ticks_ms()
        for frame in range(1, frames + 1):
            t = frame / frames
            t = t * t * (3 - 2 * t)
            for leg in range(6):
                a, b = start[leg]
                x, y = target[leg]
                self._write_leg(leg, a + (x - a) * t, b + (y - b) * t)
            due = time.ticks_add(deadline, duration_ms * frame // frames)
            time.sleep_ms(max(0, time.ticks_diff(due, time.ticks_ms())))

    def stand(self) -> None:
        """六腿回到标定站姿并保持。"""
        self._move([(0, 0)] * 6, 300)

    def lift_leg(self, leg: int, angle: float = 18, hold_ms: int = 1000) -> None:
        """从站姿抬腿 angle 度，保持 hold_ms 整数毫秒后落回站姿。"""
        if (type(leg) is not int or not 1 <= leg <= 6 or not 0 < angle <= 27
                or type(hold_ms) is not int or hold_ms < 0):
            raise ValueError("Invalid leg, lift angle or hold time")
        pose = [(0, 0)] * 6
        pose[leg - 1] = (0, angle)
        self._move(pose, 350)
        time.sleep_ms(hold_ms)
        self.stand()

    def walk(self, cycles: int = 1, stride: float = 15, lift: float = 18,
             turn: float = 0, phase_ms: int = 200) -> None:
        """每周期两组三足各迈一次。stride 负值后退，turn 正值右转。

        stride、turn 和 lift 单位为度，转向效果需实测。phase_ms 为每个抬、摆、落阶段的毫秒数。
        """
        if type(cycles) is not int or cycles < 1 or type(phase_ms) is not int or phase_ms < 20:
            raise ValueError("Expected positive cycles and phase_ms >= 20")
        if not 0 < lift <= 45 or not abs(stride) + abs(turn) <= 45:
            raise ValueError("Joint excursion exceeds 45 degrees")
        travel = (stride + turn,) * 3 + (stride - turn,) * 3
        self.stand()
        for step in range(cycles * 2):
            # 左前、左后、右中与其余三腿轮流支撑。
            heights = [lift if i % 2 == step % 2 else 0 for i in range(6)]
            self._move([(self._pose[i][0], heights[i]) for i in range(6)], phase_ms)
            if step == cycles * 2 - 1:
                swings = [0] * 6
            else:
                swings = [travel[i] if heights[i] else -travel[i] for i in range(6)]
            self._move([(swings[i], heights[i]) for i in range(6)], phase_ms)
            self._move([(x, 0) for x in swings], phase_ms)

    def release(self) -> None:
        """关闭舵机脉冲，停止保持扭矩，不关闭调用方的 I2C。"""
        for pair in self.channels:
            for channel in pair:
                self._pca.duty(channel, 0)
