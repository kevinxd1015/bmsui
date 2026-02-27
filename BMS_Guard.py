import sys
import serial
import serial.tools.list_ports
from PySide6.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QComboBox, QLabel, QTextEdit, QWidget, 
                             QGridLayout, QFrame, QProgressBar, QSpinBox, QDoubleSpinBox,
                             QTabWidget, QGroupBox)
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QFont

class BMSGuardFull(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("BMS Guard PC - 专业版")
        self.resize(1200, 850)
        self.serial_port = None
        self.setStyleSheet("QMainWindow { background-color: #121212; } QLabel { color: #E0E0E0; }")
        
        self.init_ui()
        
        self.timer = QTimer()
        self.timer.timeout.connect(self.comm_task)

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)

        # --- 左侧控制栏 ---
        side_bar = QVBoxLayout()
        side_bar.setContentsMargins(10, 10, 10, 10)
        
        title = QLabel("BMS GUARD\nPRO")
        title.setFont(QFont("Arial", 20, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        side_bar.addWidget(title)

        side_bar.addSpacing(20)
        
        self.port_selector = QComboBox()
        self.refresh_ports()
        side_bar.addWidget(QLabel("通讯端口:"))
        side_bar.addWidget(self.port_selector)

        self.btn_connect = QPushButton("连接设备")
        self.btn_connect.setStyleSheet("QPushButton { background-color: #1DB954; color: white; font-weight: bold; padding: 10px; border-radius: 5px; }")
        self.btn_connect.clicked.connect(self.toggle_connection)
        side_bar.addWidget(self.btn_connect)

        side_bar.addSpacing(20)
        
        # 快速操作区
        side_bar.addWidget(QLabel("快速操作:"))
        btn_refresh = QPushButton("刷新串口")
        btn_refresh.clicked.connect(self.refresh_ports)
        side_bar.addWidget(btn_refresh)

        side_bar.addStretch()
        
        # MOS 状态指示灯
        self.lbl_mos_chg = self.create_status_light("充电 MOS")
        self.lbl_mos_dsg = self.create_status_light("放电 MOS")
        side_bar.addWidget(self.lbl_mos_chg)
        side_bar.addWidget(self.lbl_mos_dsg)
        
        main_layout.addLayout(side_bar, 1)

        # --- 右侧主内容区 (使用 Tab 切换监控和配置) ---
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("QTabWidget::pane { border: 1px solid #333; background: #121212; } QTabBar::tab { background: #222; color: #AAA; padding: 10px; } QTabBar::tab:selected { background: #333; color: white; border-bottom: 2px solid #1DB954; }")
        
        # 页面 1: 实时监控
        monitor_page = QWidget()
        monitor_layout = QVBoxLayout(monitor_page)
        self.init_monitor_tab(monitor_layout)
        self.tabs.addTab(monitor_page, "📊 实时监控")

        # 页面 2: 参数配置
        config_page = QWidget()
        config_layout = QVBoxLayout(config_page)
        self.init_config_tab(config_layout)
        self.tabs.addTab(config_page, "⚙️ 算法参数匹配")

        main_layout.addWidget(self.tabs, 4)

    def init_monitor_tab(self, layout):
        # 顶部核心参数卡片
        cards_layout = QHBoxLayout()
        self.card_v = self.create_card("总电压", "0.00 V", "#00E676")
        self.card_a = self.create_card("实时电流", "0.0 A", "#FFD600")
        self.card_soh = self.create_card("健康度 SOH", "100%", "#00B0FF")
        self.card_cycle = self.create_card("循环次数", "0 次", "#FF5252")
        cards_layout.addWidget(self.card_v)
        cards_layout.addWidget(self.card_a)
        cards_layout.addWidget(self.card_soh)
        cards_layout.addWidget(self.card_cycle)
        layout.addLayout(cards_layout)

        # SOC 进度条
        soc_layout = QVBoxLayout()
        soc_layout.addWidget(QLabel("剩余电量 SOC"))
        self.soc_bar = QProgressBar()
        self.soc_bar.setStyleSheet("QProgressBar { border: 1px solid grey; border-radius: 5px; text-align: center; height: 25px; } QProgressBar::chunk { background-color: #1DB954; }")
        self.soc_bar.setValue(0)
        soc_layout.addWidget(self.soc_bar)
        layout.addLayout(soc_layout)

        # 中间：单体电压与温度
        mid_layout = QHBoxLayout()
        
        # 单体网格
        cell_box = QVBoxLayout()
        cell_box.addWidget(QLabel("单体电压明细 (V)"))
        self.cell_grid = QGridLayout()
        self.cell_labels = []
        for i in range(24):
            lbl = QLabel(f"{i+1}: 0.000")
            lbl.setStyleSheet("background: #1E1E1E; border: 1px solid #333; padding: 4px; font-family: 'Consolas';")
            self.cell_grid.addWidget(lbl, i // 6, i % 6)
            self.cell_labels.append(lbl)
        cell_box.addLayout(self.cell_grid)
        mid_layout.addLayout(cell_box, 3)

        # 温度列表
        temp_box = QVBoxLayout()
        temp_box.addWidget(QLabel("温度传感器 (°C)"))
        self.temp_labels = []
        for i in range(4):
            lbl = QLabel(f"T{i+1}: 0.0 °C")
            lbl.setStyleSheet("background: #1E1E1E; border-radius: 4px; padding: 5px;")
            temp_box.addWidget(lbl)
            self.temp_labels.append(lbl)
        temp_box.addStretch()
        mid_layout.addLayout(temp_box, 1)
        layout.addLayout(mid_layout)

        # 底部日志
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.setFixedHeight(100)
        self.log.setStyleSheet("background: #000; color: #00FF00; border: none; font-size: 11px;")
        layout.addWidget(self.log)

    def init_config_tab(self, layout):
        container = QFrame()
        container.setStyleSheet("background: #1E1E1E; border-radius: 10px; padding: 20px;")
        inner_layout = QVBoxLayout(container)
        
        header = QLabel("电量计算法匹配配置")
        header.setFont(QFont("Arial", 16, QFont.Bold))
        inner_layout.addWidget(header)
        inner_layout.addWidget(QLabel("通过以下四个核心参数，上位机将自动为自研芯片匹配最佳电量计算法曲线。"))
        inner_layout.addSpacing(20)

        grid = QGridLayout()

        # 1. 电芯种类
        grid.addWidget(QLabel("电芯种类 (Chemistry):"), 0, 0)
        self.cfg_type = QComboBox()
        self.cfg_type.addItems(["NMC (三元锂 3.7V 平台)", "LFP (磷酸铁锂 3.2V 平台)", "LTO (钛酸锂 2.4V 平台)", "User-Defined (自定义)"])
        self.cfg_type.setStyleSheet("padding: 5px; background: #2A2A2A; color: white; border: 1px solid #555;")
        grid.addWidget(self.cfg_type, 0, 1)

        # 2. 电芯容量
        grid.addWidget(QLabel("电芯容量 (Capacity):"), 1, 0)
        self.cfg_cap = QSpinBox()
        self.cfg_cap.setRange(100, 200000)
        self.cfg_cap.setSuffix(" mAh")
        self.cfg_cap.setValue(5000)
        self.cfg_cap.setStyleSheet("padding: 5px; background: #2A2A2A; color: white; border: 1px solid #555;")
        grid.addWidget(self.cfg_cap, 1, 1)

        # 3. 满充电压
        grid.addWidget(QLabel("满充截止电压 (Charge Cut-off):"), 2, 0)
        self.cfg_v_high = QDoubleSpinBox()
        self.cfg_v_high.setRange(1.5, 4.5)
        self.cfg_v_high.setSingleStep(0.01)
        self.cfg_v_high.setValue(4.20)
        self.cfg_v_high.setSuffix(" V")
        self.cfg_v_high.setStyleSheet("padding: 5px; background: #2A2A2A; color: white; border: 1px solid #555;")
        grid.addWidget(self.cfg_v_high, 2, 1)

        # 4. 截止电压
        grid.addWidget(QLabel("放电截止电压 (Discharge Cut-off):"), 3, 0)
        self.cfg_v_low = QDoubleSpinBox()
        self.cfg_v_low.setRange(1.0, 4.0)
        self.cfg_v_low.setSingleStep(0.01)
        self.cfg_v_low.setValue(3.00)
        self.cfg_v_low.setSuffix(" V")
        self.cfg_v_low.setStyleSheet("padding: 5px; background: #2A2A2A; color: white; border: 1px solid #555;")
        grid.addWidget(self.cfg_v_low, 3, 1)

        inner_layout.addLayout(grid)
        inner_layout.addSpacing(30)

        # 操作按钮
        btn_layout = QHBoxLayout()
        self.btn_read_cfg = QPushButton("读取当前硬件参数")
        self.btn_read_cfg.setStyleSheet("background: #555; padding: 10px; border-radius: 5px;")
        
        self.btn_write_cfg = QPushButton("🔥 同步算法配置到硬件")
        self.btn_write_cfg.setStyleSheet("background: #00B0FF; color: white; font-weight: bold; padding: 10px; border-radius: 5px;")
        self.btn_write_cfg.clicked.connect(self.apply_battery_config)
        
        btn_layout.addWidget(self.btn_read_cfg)
        btn_layout.addWidget(self.btn_write_cfg)
        inner_layout.addLayout(btn_layout)
        
        inner_layout.addStretch()
        layout.addWidget(container)

    def apply_battery_config(self):
        if not self.serial_port or not self.serial_port.is_open:
            self.log.append("❌ 错误: 请先连接设备")
            return
            
        # 构建协议包 (示例格式，可根据自研芯片协议调整)
        ctype = self.cfg_type.currentIndex()
        cap = self.cfg_cap.value()
        vh = int(self.cfg_v_high.value() * 1000) # 转为 mV
        vl = int(self.cfg_v_low.value() * 1000) # 转为 mV
        
        # 帧头 A5 A5 | 长度 08 | 类型 | 容量(4字节) | 满压(2字节) | 截止压(2字节) | 校验
        packet = bytearray([0xA5, 0xA5, 0x0A, ctype])
        packet.extend(cap.to_bytes(4, 'big'))
        packet.extend(vh.to_bytes(2, 'big'))
        packet.extend(vl.to_bytes(2, 'big'))
        
        # 计算简单校验和
        checksum = sum(packet) & 0xFF
        packet.append(checksum)
        
        try:
            self.serial_port.write(packet)
            self.log.append(f"✅ 配置指令已发送: {self.cfg_type.currentText()}, {cap}mAh, Range: {self.cfg_v_low.value()}V - {self.cfg_v_high.value()}V")
        except Exception as e:
            self.log.append(f"❌ 发送失败: {e}")

    def create_card(self, title, val, color):
        frame = QFrame()
        frame.setStyleSheet(f"background-color: #1E1E1E; border-radius: 10px; border-left: 5px solid {color};")
        layout = QVBoxLayout(frame)
        t_lbl = QLabel(title)
        t_lbl.setStyleSheet("font-size: 12px; color: #AAA;")
        v_lbl = QLabel(val)
        v_lbl.setStyleSheet(f"font-size: 24px; font-weight: bold; color: {color};")
        v_lbl.setObjectName("val")
        layout.addWidget(t_lbl)
        layout.addWidget(v_lbl)
        return frame

    def create_status_light(self, text):
        lbl = QLabel(f"● {text}")
        lbl.setStyleSheet("color: #555; font-weight: bold;")
        return lbl

    def refresh_ports(self):
        self.port_selector.clear()
        for p in serial.tools.list_ports.comports():
            self.port_selector.addItem(p.device)

    def toggle_connection(self):
        if self.serial_port is None:
            try:
                self.serial_port = serial.Serial(self.port_selector.currentText(), 19200, timeout=0.1)
                self.btn_connect.setText("断开连接")
                self.btn_connect.setStyleSheet("background-color: #FF5252; color: white; font-weight: bold; padding: 10px; border-radius: 5px;")
                self.timer.start(800)
            except Exception as e: self.log.append(f"连接失败: {e}")
        else:
            self.timer.stop()
            self.serial_port.close()
            self.serial_port = None
            self.btn_connect.setText("连接设备")
            self.btn_connect.setStyleSheet("background-color: #1DB954; color: white; font-weight: bold; padding: 10px; border-radius: 5px;")

    def comm_task(self):
        if not self.serial_port: return
        try:
            # 蚂蚁BMS标准查询帧
            self.serial_port.write(bytes.fromhex("5A 5A 00 00 01 01"))
            if self.serial_port.in_waiting > 0:
                raw = self.serial_port.read(self.serial_port.in_waiting)
                self.parse_data(raw)
        except: pass

    def parse_data(self, data):
        if len(data) < 100: return 
        
        try:
            v_total = (data[4] << 8 | data[5]) / 10.0
            amp = (int.from_bytes(data[70:74], 'big', signed=True)) / 10.0
            soc_val = data[74]
            soh_val = data[75] if len(data) > 75 else 100
            cycles = data[76] << 8 | data[77] if len(data) > 77 else 0

            self.card_v.findChild(QLabel, "val").setText(f"{v_total:.2f} V")
            self.card_a.findChild(QLabel, "val").setText(f"{amp:.1f} A")
            self.card_soh.findChild(QLabel, "val").setText(f"{soh_val}%")
            self.card_cycle.findChild(QLabel, "val").setText(f"{cycles} 次")
            self.soc_bar.setValue(min(soc_val, 100))

            for i in range(24):
                idx = 8 + (i * 2)
                v = (data[idx] << 8 | data[idx+1]) / 1000.0
                self.cell_labels[i].setText(f"{i+1}: {v:.3f}V")
                color = "#1DB954" if v > 3.0 else "#FF5252"
                self.cell_labels[i].setStyleSheet(f"color: {color}; background: #1E1E1E; border: 1px solid #333;")

            for i in range(4):
                t_idx = 90 + (i * 2)
                if len(data) > t_idx + 1:
                    t = (data[t_idx] << 8 | data[t_idx+1]) / 10.0
                    self.temp_labels[i].setText(f"T{i+1}: {t:.1f} °C")

            chg_mos = data[101] == 1 if len(data) > 101 else False
            dsg_mos = data[102] == 1 if len(data) > 102 else False
            self.lbl_mos_chg.setStyleSheet(f"color: {'#1DB954' if chg_mos else '#555'};")
            self.lbl_mos_dsg.setStyleSheet(f"color: {'#1DB954' if dsg_mos else '#555'};")

        except Exception as e:
            pass

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = BMSGuardFull()
    window.show()
    sys.exit(app.exec())
