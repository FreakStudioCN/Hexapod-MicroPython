# MicroPython 小六足机器人

[12 月 31 日扩孔版总装（当前选用）](mechanical/2026-12-31/六足_微雪开发板总装_下板开口23.5x12.4mm.step.zip) · [12 月 30 日原总装](mechanical/2026-12-30/六足_微雪开发板总装.step.zip) · [ESP32-S3-Touch-LCD-2 独立模型](mechanical/2026-12-30/esp32-s3-touch-lcd-2_20241108.stp) · [嘉立创 EDA 工程](hardware/T28/EDA/) · [硬件选版](hardware/README.md) · [逐版记录](docs/history/versions.md)

## 先选用途

- **看最新 CAD**：解压 12 月 31 日总装，用 STEP 查看器打开。因实际舵机型号与参考设计不同，下板六处开口改为 23.5 × 12.4 mm。[配套腿部支架](mechanical/exports/2026-12-16/六足_腿部舵机支架_23.5x12.4mm.step)单独提供，未装入示意总装。原屏幕占位已换为微雪开发板，保留法兰，板背暂按 10 mm 安装间距布置。项目交接提及约 1.7 mm 的模型余量，六足对应测点待核。模型只有 3 个舵机示意，缺整臂、含元件的绿色音频扩展底板 STEP、整套线束及新版实装照片。未验证装配和运动间隙。
- **运行旧实物演示**：使用 12 月 16 日 ESP32-C3 和 PCA9685 共享驱动板。微雪 S3 是后来的屏幕板模型，不是本例运行目标。[旧版侧面照](images/2026-12-16/assembled-side.jpg) · [旧版演示](videos/hexapod-demo.mp4) · [动作记录](tests/serial-2026-12-16/1825.txt)。当时能站立、抬腿和交替行走，直行会偏转。
- **查制造资料**：[机械原件范围](mechanical/source/README.md) · [历史 STEP](mechanical/exports/) · [打印件](mechanical/print/) · [图片](images/) · 机械臂独立项目 `FreakStudioCN/Mr-Robot-Arm` 的 `mechanical/`（需仓库权限）。旧实物和独立台架都不能证明新总装已落地。

## 从干净目录运行旧版演示

电脑需要 Git 和 Python 3，板上需有 ESP32-C3 MicroPython v1.29.0。使用源码，无需编译或安装板端第三方库。以下为 Windows PowerShell 命令。若使用尚未推送的本地提交，请直接在交付的仓库根目录开始，跳过克隆和切换目录两行。

```powershell
git clone https://github.com/FreakStudioCN/Hexapod-MicroPython.git
Set-Location Hexapod-MicroPython
python -m pip install mpremote
python -m mpremote connect list
```

断电接线。I2C0 的 GPIO9 接 SCL，GPIO10 接 SDA，400 kHz，PCA9685 地址 0x40、50 Hz。舵机独立供电并与主控共地，按板上 GND、电源、信号标识接线。CH0–7 与电机桥共用，断开 MOTOR_VCC。驱动初始化会关闭整片旧输出并改频率，不能同时控制其他负载。

按 12 月 16 日机头，通道顺序均为摆腿、抬腿。左前 5/11、左中 6/10、左后 7/9，右前 1/13、右中 2/14、右后 3/15。正角为前摆或上抬，左侧增脉宽、右侧减脉宽。12 月 17 日校准机的机头相反，见[两版对应关系](docs/history/versions.md#机头和校准)。该机不要直接覆盖原驱动。

先架空机身。将示例 COM66 换成实际端口。复制会覆盖目标板根目录同名文件，只在已确认可覆盖的演示板上执行。

```powershell
python -m mpremote connect COM66 fs cp firmware/pca9685.py :pca9685.py
python -m mpremote connect COM66 fs cp firmware/hexapod.py :hexapod.py
```

先读[动作接口](firmware/hexapod.py)和[总线驱动](firmware/pca9685.py)。默认站姿均为 1500 μs，1–2 ms 为软件限制。先确认中位、方向和机械行程适合实机。下条命令会立即运动，在有支撑和可切断舵机电源的条件下运行。

```powershell
python -m mpremote connect COM66 run examples/hexapod_demo.py
```

[单次示例](examples/hexapod_demo.py)依次输出 Stand、Lift 2、Lift 5、Walk、Stand。抬腿 22°，行走 3 周期，摆幅 10°、阶段 260 ms。正常结束保持站姿。动作阻塞，无独立急停。中断或 I2C 故障后输出可能保持在上次写入位置。总线关闭不等于舵机断电。

## 排查

串口拒绝访问时先断开网页和其他终端。I2C 报错时断电核查共地、引脚和地址。方向异常先核机头再核舵机中位。发生干涉时切断舵机供电，勿继续加大摆幅。[历史试验与判读限制](tests/README.md)列出哪些动作尚无复验。
