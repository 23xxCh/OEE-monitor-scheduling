"""
OEE 监控与智能排产系统 - 生产数据模拟器
模拟 3 条产线、5 台设备的生产数据，包含六大损失
"""
import random
import csv
import os
from datetime import datetime, timedelta
from dataclasses import dataclass, field

random.seed(42)

# ============================================================
# 配置
# ============================================================

LINES = ["产线A-注塑", "产线B-组装", "产线C-包装"]
EQUIPMENT = {
    "产线A-注塑": ["注塑机-01", "注塑机-02"],
    "产线B-组装": ["组装机-01"],
    "产线C-包装": ["包装机-01", "包装机-02"],
}
PRODUCTS = ["连接器外壳-A", "散热器底板-B", "电机端盖-C", "传感器支架-D"]
SHIFTS = ["早班(08:00-16:00)", "中班(16:00-00:00)", "晚班(00:00-08:00)"]

# 设备参数
EQUIPMENT_PARAMS = {
    "注塑机-01": {"ideal_cycle": 12.0, "capacity_per_shift": 2400, "failure_rate": 0.10},
    "注塑机-02": {"ideal_cycle": 12.0, "capacity_per_shift": 2400, "failure_rate": 0.08},
    "组装机-01": {"ideal_cycle": 8.0, "capacity_per_shift": 3600, "failure_rate": 0.06},
    "包装机-01": {"ideal_cycle": 5.0, "capacity_per_shift": 5760, "failure_rate": 0.05},
    "包装机-02": {"ideal_cycle": 5.0, "capacity_per_shift": 5760, "failure_rate": 0.05},
}

# 六大损失配置
LOSSES = {
    "设备故障": {"min_minutes": 30, "max_minutes": 240, "probability": 0.10},
    "换型调整": {"min_minutes": 20, "max_minutes": 90, "probability": 0.15},
    "短暂停机": {"min_minutes": 5, "max_minutes": 30, "probability": 0.25},
    "速度降低": {"min_rate": 0.5, "max_rate": 0.85, "probability": 0.22},
    "过程缺陷": {"min_rate": 0.03, "max_rate": 0.12, "probability": 0.18},
    "启动损失": {"min_rate": 0.05, "max_rate": 0.15, "probability": 0.10},
}


@dataclass
class ProductionRecord:
    date: str
    shift: str
    line: str
    equipment: str
    product: str
    planned_minutes: int = 480  # 8小时
    # 可用率相关
    equipment_failure_minutes: float = 0
    changeover_minutes: float = 0
    # 性能率相关
    minor_stoppage_minutes: float = 0
    speed_loss_rate: float = 0  # 实际速度/理想速度
    # 合格率相关
    total_output: int = 0
    defect_output: int = 0
    startup_loss_count: int = 0
    # 计算结果
    availability: float = 0
    performance: float = 0
    quality: float = 0
    oee: float = 0

    def calculate(self):
        """计算 OEE"""
        # 可用率
        operating_time = self.planned_minutes - self.equipment_failure_minutes - self.changeover_minutes
        self.availability = max(0, operating_time / self.planned_minutes)

        # 性能率
        ideal_cycle = EQUIPMENT_PARAMS[self.equipment]["ideal_cycle"]
        ideal_output = operating_time / ideal_cycle
        actual_speed_factor = 1.0 - self.speed_loss_rate
        actual_output_from_speed = ideal_output * actual_speed_factor
        # 扣除短暂停机影响
        stoppage_loss = self.minor_stoppage_minutes / ideal_cycle
        net_output = max(0, actual_output_from_speed - stoppage_loss)
        self.performance = min(1.0, net_output / ideal_output) if ideal_output > 0 else 0

        # 实际产出
        self.total_output = int(ideal_output * self.performance)
        # 合格率
        self.defect_output = int(self.total_output * random.uniform(0.01, 0.04))
        self.startup_loss_count = int(self.total_output * random.uniform(0.01, 0.03))
        good_output = self.total_output - self.defect_output - self.startup_loss_count
        self.quality = max(0, good_output / self.total_output) if self.total_output > 0 else 0

        # OEE
        self.oee = self.availability * self.performance * self.quality


def generate_data(days=30, output_dir="data"):
    """生成 30 天生产数据"""
    os.makedirs(output_dir, exist_ok=True)
    records = []
    start_date = datetime(2025, 5, 1)

    for day in range(days):
        date = start_date + timedelta(days=day)
        date_str = date.strftime("%Y-%m-%d")
        # 周末产量降低
        is_weekend = date.weekday() >= 5

        for shift_idx, shift in enumerate(SHIFTS):
            for line in LINES:
                for equip in EQUIPMENT[line]:
                    record = ProductionRecord(
                        date=date_str,
                        shift=shift,
                        line=line,
                        equipment=equip,
                        product=random.choice(PRODUCTS),
                    )

                    # 模拟六大损失
                    params = EQUIPMENT_PARAMS[equip]

                    # 1. 设备故障
                    if random.random() < params["failure_rate"]:
                        record.equipment_failure_minutes = random.uniform(
                            LOSSES["设备故障"]["min_minutes"],
                            LOSSES["设备故障"]["max_minutes"] * (0.5 if is_weekend else 1.0)
                        )

                    # 2. 换型调整
                    if random.random() < LOSSES["换型调整"]["probability"]:
                        record.changeover_minutes = random.uniform(
                            LOSSES["换型调整"]["min_minutes"],
                            LOSSES["换型调整"]["max_minutes"]
                        )

                    # 3. 短暂停机
                    if random.random() < LOSSES["短暂停机"]["probability"]:
                        record.minor_stoppage_minutes = random.uniform(
                            LOSSES["短暂停机"]["min_minutes"],
                            LOSSES["短暂停机"]["max_minutes"]
                        )

                    # 4. 速度降低
                    if random.random() < LOSSES["速度降低"]["probability"]:
                        record.speed_loss_rate = 1.0 - random.uniform(
                            LOSSES["速度降低"]["min_rate"],
                            LOSSES["速度降低"]["max_rate"]
                        )

                    record.calculate()
                    records.append(record)

    # 写 CSV
    csv_path = os.path.join(output_dir, "production_data.csv")
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow([
            "日期", "班次", "产线", "设备", "产品",
            "计划时间(min)", "故障时间(min)", "换型时间(min)",
            "短暂停机(min)", "速度损失率",
            "总产出", "不良品", "启动损失",
            "可用率", "性能率", "合格率", "OEE"
        ])
        for r in records:
            writer.writerow([
                r.date, r.shift, r.line, r.equipment, r.product,
                r.planned_minutes, round(r.equipment_failure_minutes, 1),
                round(r.changeover_minutes, 1), round(r.minor_stoppage_minutes, 1),
                round(r.speed_loss_rate, 4),
                r.total_output, r.defect_output, r.startup_loss_count,
                round(r.availability, 4), round(r.performance, 4),
                round(r.quality, 4), round(r.oee, 4)
            ])

    print(f"Generated {len(records)} records -> {csv_path}")

    # 汇总统计
    from collections import defaultdict
    stats = defaultdict(lambda: {"count": 0, "oee_sum": 0, "avail_sum": 0, "perf_sum": 0, "qual_sum": 0})
    for r in records:
        key = r.equipment
        stats[key]["count"] += 1
        stats[key]["oee_sum"] += r.oee
        stats[key]["avail_sum"] += r.availability
        stats[key]["perf_sum"] += r.performance
        stats[key]["qual_sum"] += r.quality

    print("\n=== 设备 OEE 汇总 ===")
    for equip, s in stats.items():
        n = s["count"]
        print(f"  {equip}: OEE={s['oee_sum']/n:.1%}  "
              f"可用率={s['avail_sum']/n:.1%}  "
              f"性能率={s['perf_sum']/n:.1%}  "
              f"合格率={s['qual_sum']/n:.1%}")

    return csv_path


if __name__ == "__main__":
    generate_data(days=30, output_dir=os.path.join(os.path.dirname(__file__), "data"))
