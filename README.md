# MicroPython 小六足机器人

2026 年 12 月 16 日，整机装配和 12 路舵机调试完成。ESP32-C3 通过 PCA9685 控制六条腿，每条腿用两个舵机分别摆腿和抬脚。实机已能站立、单腿抬脚和交替迈步。

## 实机演示

[观看站立、左右抬腿和行走演示（约 18 秒，静音）](https://raw.githubusercontent.com/FreakStudioCN/Hexapod-MicroPython/main/videos/hexapod-demo.mp4)

[hexapod_demo.py](hexapod_demo.py) 先让机器人站稳，再依次抬起左中腿和右中腿，随后用两组三足交替支撑，走完三个步态周期后恢复站姿。

## 当前限制

直行时机身仍会偏转。还需逐腿校准舵机中位，调整两侧摆腿幅度，再检查连续行走时的方向偏差。

[hexapod.py](hexapod.py) 中的 `CHANNELS` 记录实机通道映射，`CENTERS` 设置各关节站姿中位。V2.0 板上的部分舵机通道与直流电机驱动共用，演示时断开 MOTOR_VCC，舵机独立供电并与主控共地。
