"""
OEE 计算引擎
支持按设备/产线/班次/日期维度计算 OEE 及六大损失分析
"""
import csv
import os
from dataclasses import dataclass
from collections import defaultdict


@dataclass
class OEEResult:
    """OEE 计算结果"""
    dimension: str       # 维度名称（设备名/产线名/日期等）
    availability: float  # 可用率
    performance: float   # 性能率
    quality: float       # 合格率
    oee: float           # OEE = A × P × Q
    records: int         # 记录数
    # 损失明细
    failure_loss: float = 0      # 设备故障损失(min)
    changeover_loss: float = 0   # 换型调整损失(min)
    stoppage_loss: float = 0     # 短暂停机损失(min)
    speed_loss: float = 0        # 速度损失(min)
    defect_loss: int = 0         # 不良品数量
    startup_loss: int = 0        # 启动损失数量


class OEECalculator:
    """OEE 计算器"""

    def __init__(self, csv_path: str):
        self.csv_path = csv_path
        self.records = []
        self._load()

    def _load(self):
        """加载 CSV 数据"""
        with open(self.csv_path, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                self.records.append({
                    "date": row["日期"],
                    "shift": row["班次"],
                    "line": row["产线"],
                    "equipment": row["设备"],
                    "product": row["产品"],
                    "planned_minutes": float(row["计划时间(min)"]),
                    "failure_minutes": float(row["故障时间(min)"]),
                    "changeover_minutes": float(row["换型时间(min)"]),
                    "stoppage_minutes": float(row["短暂停机(min)"]),
                    "speed_loss_rate": float(row["速度损失率"]),
                    "total_output": int(row["总产出"]),
                    "defect_output": int(row["不良品"]),
                    "startup_loss": int(row["启动损失"]),
                    "availability": float(row["可用率"]),
                    "performance": float(row["性能率"]),
                    "quality": float(row["合格率"]),
                    "oee": float(row["OEE"]),
                })

    def calc_by_equipment(self) -> list[OEEResult]:
        """按设备维度计算 OEE"""
        return self._aggregate("equipment")

    def calc_by_line(self) -> list[OEEResult]:
        """按产线维度计算 OEE"""
        return self._aggregate("line")

    def calc_by_date(self) -> list[OEEResult]:
        """按日期维度计算 OEE 趋势"""
        return self._aggregate("date")

    def calc_by_shift(self) -> list[OEEResult]:
        """按班次维度计算 OEE"""
        return self._aggregate("shift")

    def calc_by_product(self) -> list[OEEResult]:
        """按产品维度计算 OEE"""
        return self._aggregate("product")

    def _aggregate(self, dimension: str) -> list[OEEResult]:
        """通用聚合计算"""
        groups = defaultdict(list)
        for r in self.records:
            groups[r[dimension]].append(r)

        results = []
        for key, recs in sorted(groups.items()):
            n = len(recs)
            total_planned = sum(r["planned_minutes"] for r in recs)
            total_failure = sum(r["failure_minutes"] for r in recs)
            total_changeover = sum(r["changeover_minutes"] for r in recs)
            total_stoppage = sum(r["stoppage_minutes"] for r in recs)
            total_output = sum(r["total_output"] for r in recs)
            total_defect = sum(r["defect_output"] for r in recs)
            total_startup = sum(r["startup_loss"] for r in recs)

            # 加权平均
            avg_avail = sum(r["availability"] * r["planned_minutes"] for r in recs) / total_planned if total_planned else 0
            avg_perf = sum(r["performance"] * r["planned_minutes"] for r in recs) / total_planned if total_planned else 0
            avg_qual = sum(r["quality"] * r["total_output"] for r in recs) / total_output if total_output else 0
            oee = avg_avail * avg_perf * avg_qual

            results.append(OEEResult(
                dimension=key,
                availability=avg_avail,
                performance=avg_perf,
                quality=avg_qual,
                oee=oee,
                records=n,
                failure_loss=total_failure,
                changeover_loss=total_changeover,
                stoppage_loss=total_stoppage,
                speed_loss=total_stoppage,  # 简化
                defect_loss=total_defect,
                startup_loss=total_startup,
            ))

        return results

    def get_bottleneck(self) -> OEEResult:
        """识别瓶颈设备（OEE 最低的设备）"""
        equip_results = self.calc_by_equipment()
        return min(equip_results, key=lambda x: x.oee) if equip_results else None

    def get_six_losses(self, equipment: str = None) -> dict:
        """获取六大损失分析"""
        recs = self.records
        if equipment:
            recs = [r for r in recs if r["equipment"] == equipment]

        total_planned = sum(r["planned_minutes"] for r in recs)
        total_output = sum(r["total_output"] for r in recs)

        losses = {
            "设备故障": {
                "minutes": sum(r["failure_minutes"] for r in recs),
                "percentage": sum(r["failure_minutes"] for r in recs) / total_planned if total_planned else 0,
                "category": "可用率损失",
            },
            "换型调整": {
                "minutes": sum(r["changeover_minutes"] for r in recs),
                "percentage": sum(r["changeover_minutes"] for r in recs) / total_planned if total_planned else 0,
                "category": "可用率损失",
            },
            "短暂停机": {
                "minutes": sum(r["stoppage_minutes"] for r in recs),
                "percentage": sum(r["stoppage_minutes"] for r in recs) / total_planned if total_planned else 0,
                "category": "性能率损失",
            },
            "速度降低": {
                "minutes": sum(r["stoppage_minutes"] for r in recs) * 0.5,  # 估算
                "percentage": 0,
                "category": "性能率损失",
            },
            "过程缺陷": {
                "count": sum(r["defect_output"] for r in recs),
                "percentage": sum(r["defect_output"] for r in recs) / total_output if total_output else 0,
                "category": "合格率损失",
            },
            "启动损失": {
                "count": sum(r["startup_loss"] for r in recs),
                "percentage": sum(r["startup_loss"] for r in recs) / total_output if total_output else 0,
                "category": "合格率损失",
            },
        }
        return losses

    def summary(self) -> str:
        """输出汇总报告"""
        equip_results = self.calc_by_equipment()
        line_results = self.calc_by_line()
        bottleneck = self.get_bottleneck()

        lines = ["=" * 60, "OEE 监控系统 - 汇总报告", "=" * 60, ""]

        lines.append("【设备 OEE 排名】")
        for r in sorted(equip_results, key=lambda x: x.oee):
            status = "⚠️ 瓶颈" if r == bottleneck else ""
            lines.append(f"  {r.dimension:12s}  OEE={r.oee:.1%}  "
                         f"A={r.availability:.1%}  P={r.performance:.1%}  "
                         f"Q={r.quality:.1%}  ({r.records}条记录) {status}")

        lines.append("")
        lines.append("【产线 OEE】")
        for r in line_results:
            lines.append(f"  {r.dimension:12s}  OEE={r.oee:.1%}")

        lines.append("")
        lines.append("【六大损失分析】")
        losses = self.get_six_losses()
        for name, info in losses.items():
            if "minutes" in info:
                lines.append(f"  {name:8s}  {info['minutes']:6.0f} min  ({info['percentage']:.1%})  [{info['category']}]")
            else:
                lines.append(f"  {name:8s}  {info['count']:6d} 件  ({info['percentage']:.1%})  [{info['category']}]")

        return "\n".join(lines)


if __name__ == "__main__":
    data_path = os.path.join(os.path.dirname(__file__), "..", "data", "production_data.csv")
    if not os.path.exists(data_path):
        print("Generating data first...")
        import subprocess
        subprocess.run(["python", os.path.join(os.path.dirname(__file__), "..", "data", "generate_data.py")])

    calc = OEECalculator(data_path)
    print(calc.summary())
