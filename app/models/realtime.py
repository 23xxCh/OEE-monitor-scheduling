"""
实时监控数据模拟
为看板实时监控页面提供设备状态数据
"""
import random
import time
from dataclasses import dataclass

EQUIPMENTS = [
    {"equip": "注塑机-01", "line": "产线A-注塑", "base_oee": 0.84},
    {"equip": "注塑机-02", "line": "产线A-注塑", "base_oee": 0.86},
    {"equip": "组装机-01", "line": "产线B-组装", "base_oee": 0.88},
    {"equip": "包装机-01", "line": "产线C-包装", "base_oee": 0.90},
    {"equip": "包装机-02", "line": "产线C-包装", "base_oee": 0.89},
]

STATUSES = ["running", "running", "running", "running", "idle", "fault", "changeover"]
TARGET_OUTPUT = {
    "注塑机-01": 2400,
    "注塑机-02": 2400,
    "组装机-01": 3600,
    "包装机-01": 5760,
    "包装机-02": 5760,
}


def get_realtime_data() -> list[dict]:
    """生成当前时刻的设备实时状态（模拟数据）"""
    results = []
    now = time.strftime("%H:%M:%S")

    for eq in EQUIPMENTS:
        name = eq["equip"]
        status = random.choice(STATUSES)

        # OEE 在 base 附近波动
        oee = max(0.3, min(1.0, eq["base_oee"] + random.gauss(0, 0.05)))

        # 故障时 OEE 大幅下降
        if status == "fault":
            oee = max(0.1, oee * random.uniform(0.2, 0.5))

        # 产出
        target = TARGET_OUTPUT[name]
        progress = random.uniform(0.3, 0.95) if status == "running" else random.uniform(0.0, 0.3)
        current = int(target * progress)

        # 传感器模拟
        temperature = random.gauss(45, 12) if status == "running" else random.gauss(25, 3)
        vibration = abs(random.gauss(3.0, 1.5)) if status == "running" else abs(random.gauss(0.8, 0.3))

        # 告警
        alert = ""
        if status == "fault":
            alert = "设备故障停机"
        elif oee < 0.6:
            alert = "OEE 低于警戒线"
        elif temperature > 70:
            alert = "温度过高"
        elif vibration > 6.0:
            alert = "振动异常"

        results.append({
            "equipment": name,
            "line": eq["line"],
            "status": status,
            "oee": round(oee, 4),
            "alert": alert,
            "timestamp": now,
            "temperature": round(temperature, 1),
            "vibration": round(vibration, 1),
            "current_output": current,
            "target_output": target,
        })

    return results
