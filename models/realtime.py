"""
实时数据模拟器 + WebSocket 推送
模拟产线实时 OEE 数据流，支持 WebSocket 推送到前端
"""
import asyncio
import json
import random
import time
from datetime import datetime
from dataclasses import dataclass, asdict


@dataclass
class RealtimeOEE:
    """实时 OEE 数据点"""
    timestamp: str
    line: str
    equipment: str
    status: str          # running / idle / fault / changeover
    availability: float
    performance: float
    quality: float
    oee: float
    current_output: int
    target_output: int
    temperature: float   # 设备温度
    vibration: float     # 振动值
    current: float       # 电流
    alert: str = ""      # 告警信息


# 设备配置
EQUIPMENTS = [
    {"line": "产线A-注塑", "equip": "注塑机-01", "base_oee": 0.86, "temp": 85, "vib": 2.1, "amp": 15.2},
    {"line": "产线A-注塑", "equip": "注塑机-02", "base_oee": 0.88, "temp": 82, "vib": 1.8, "amp": 14.8},
    {"line": "产线B-组装", "equip": "组装机-01", "base_oee": 0.88, "temp": 35, "vib": 1.2, "amp": 8.5},
    {"line": "产线C-包装", "equip": "包装机-01", "base_oee": 0.86, "temp": 28, "vib": 0.9, "amp": 5.2},
    {"line": "产线C-包装", "equip": "包装机-02", "base_oee": 0.88, "temp": 27, "vib": 0.8, "amp": 5.0},
]

# 状态概率
STATUS_PROBS = {"running": 0.75, "idle": 0.10, "fault": 0.05, "changeover": 0.10}

# 告警规则
ALERT_RULES = {
    "温度过高": lambda d: d["temperature"] > 95,
    "振动异常": lambda d: d["vibration"] > 4.0,
    "电流过载": lambda d: d["current"] > 20.0,
    "OEE 过低": lambda d: d["oee"] < 0.70,
    "产出不足": lambda d: d["current_output"] < d["target_output"] * 0.6,
}


def generate_realtime_point(equip_config: dict) -> dict:
    """生成单个设备的实时数据点"""
    status = random.choices(
        list(STATUS_PROBS.keys()),
        weights=list(STATUS_PROBS.values())
    )[0]

    base = equip_config["base_oee"]

    # 根据状态调整 OEE
    if status == "running":
        noise = random.gauss(0, 0.03)
        avail = min(1.0, base + 0.05 + noise)
        perf = min(1.0, base + 0.02 + noise)
        qual = min(1.0, base + 0.08 + noise * 0.5)
    elif status == "idle":
        avail = 0.0
        perf = 0.0
        qual = 1.0
    elif status == "fault":
        avail = random.uniform(0.0, 0.3)
        perf = random.uniform(0.3, 0.7)
        qual = random.uniform(0.8, 0.95)
    else:  # changeover
        avail = 0.0
        perf = 0.0
        qual = 1.0

    oee = avail * perf * qual

    # 传感器数据
    temp = equip_config["temp"] + random.gauss(0, 3) + (5 if status == "fault" else 0)
    vib = equip_config["vib"] + random.gauss(0, 0.3) + (2 if status == "fault" else 0)
    amp = equip_config["amp"] + random.gauss(0, 1) + (5 if status == "fault" else 0)

    # 产出
    target = 120 if "注塑" in equip_config["equip"] else 180 if "组装" in equip_config["equip"] else 300
    current = int(target * perf * avail) if status == "running" else 0

    data = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "line": equip_config["line"],
        "equipment": equip_config["equip"],
        "status": status,
        "availability": round(avail, 4),
        "performance": round(perf, 4),
        "quality": round(qual, 4),
        "oee": round(oee, 4),
        "current_output": current,
        "target_output": target,
        "temperature": round(temp, 1),
        "vibration": round(vib, 2),
        "current": round(amp, 1),
        "alert": "",
    }

    # 检查告警
    alerts = []
    for name, rule in ALERT_RULES.items():
        if rule(data):
            alerts.append(name)
    data["alert"] = ", ".join(alerts) if alerts else ""

    return data


def generate_batch() -> list[dict]:
    """生成所有设备的实时数据"""
    return [generate_realtime_point(eq) for eq in EQUIPMENTS]


# ============================================================
# WebSocket 服务
# ============================================================

async def websocket_handler(websocket):
    """WebSocket 处理器 - 每 2 秒推送一次数据"""
    print(f"Client connected: {websocket.remote_address}")
    try:
        while True:
            batch = generate_batch()
            await websocket.send(json.dumps(batch, ensure_ascii=False))
            await asyncio.sleep(2)
    except Exception as e:
        print(f"Client disconnected: {e}")


async def start_websocket_server(host="0.0.0.0", port=8765):
    """启动 WebSocket 服务"""
    try:
        import websockets
    except ImportError:
        print("websockets not installed, run: pip install websockets")
        return

    print(f"WebSocket server starting on ws://{host}:{port}")
    async with websockets.serve(websocket_handler, host, port):
        await asyncio.Future()  # 永远运行


# ============================================================
# HTTP API（供 Streamlit 调用）
# ============================================================

def get_realtime_data() -> list[dict]:
    """获取实时数据（同步接口，供 Streamlit 调用）"""
    return generate_batch()


if __name__ == "__main__":
    import sys

    if "--ws" in sys.argv:
        # WebSocket 模式
        asyncio.run(start_websocket_server())
    else:
        # 测试模式
        print("Generating realtime data...")
        for i in range(5):
            batch = generate_batch()
            print(f"\n--- Batch {i+1} ---")
            for d in batch:
                alert_str = f" ⚠️ {d['alert']}" if d['alert'] else ""
                print(f"  {d['equipment']:10s} | {d['status']:10s} | "
                      f"OEE={d['oee']:.1%} | "
                      f"T={d['temperature']:.1f}°C | "
                      f"V={d['vibration']:.2f}mm/s{alert_str}")
            time.sleep(1)
