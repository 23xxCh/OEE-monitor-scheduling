"""
智能排产模块
基于 OR-Tools 约束求解实现 Job-Shop 调度
目标：最小化总完工时间（makespan）+ 最大化设备利用率
"""
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Job:
    """生产工单"""
    job_id: str
    product: str
    quantity: int
    due_date: str              # 交期
    priority: int = 1          # 优先级 1-5
    operations: list = field(default_factory=list)  # 工序列表


@dataclass
class Operation:
    """工序"""
    name: str
    equipment: str             # 分配的设备
    duration_minutes: int      # 加工时间(min)
    setup_minutes: int = 0     # 换型时间(min)


@dataclass
class ScheduleResult:
    """排产结果"""
    job_id: str
    product: str
    equipment: str
    start_time: str
    end_time: str
    duration_minutes: int
    priority: int


def create_sample_orders() -> list[Job]:
    """创建示例工单"""
    orders = [
        Job(
            job_id="WO-001",
            product="连接器外壳-A",
            quantity=500,
            due_date="2025-05-03",
            priority=3,
            operations=[
                Operation("注塑成型", "注塑机-01", 120, 20),
                Operation("质量检验", "组装机-01", 30, 0),
                Operation("包装入库", "包装机-01", 45, 10),
            ]
        ),
        Job(
            job_id="WO-002",
            product="散热器底板-B",
            quantity=300,
            due_date="2025-05-03",
            priority=5,  # 最高优先级
            operations=[
                Operation("注塑成型", "注塑机-02", 90, 15),
                Operation("质量检验", "组装机-01", 25, 0),
                Operation("包装入库", "包装机-02", 35, 5),
            ]
        ),
        Job(
            job_id="WO-003",
            product="电机端盖-C",
            quantity=800,
            due_date="2025-05-04",
            priority=2,
            operations=[
                Operation("注塑成型", "注塑机-01", 180, 25),
                Operation("组装加工", "组装机-01", 60, 10),
                Operation("质量检验", "组装机-01", 20, 0),
                Operation("包装入库", "包装机-01", 50, 10),
            ]
        ),
        Job(
            job_id="WO-004",
            product="传感器支架-D",
            quantity=200,
            due_date="2025-05-03",
            priority=4,
            operations=[
                Operation("注塑成型", "注塑机-02", 60, 15),
                Operation("质量检验", "组装机-01", 20, 0),
                Operation("包装入库", "包装机-02", 25, 5),
            ]
        ),
        Job(
            job_id="WO-005",
            product="连接器外壳-A",
            quantity=1000,
            due_date="2025-05-05",
            priority=1,
            operations=[
                Operation("注塑成型", "注塑机-01", 240, 30),
                Operation("组装加工", "组装机-01", 90, 15),
                Operation("质量检验", "组装机-01", 40, 0),
                Operation("包装入库", "包装机-01", 70, 10),
            ]
        ),
    ]
    return orders


def schedule_greedy(jobs: list[Job]) -> list[ScheduleResult]:
    """
    贪心调度算法（当 OR-Tools 不可用时的降级方案）
    策略：按优先级排序，每道工序分配到最早可用的设备
    """
    # 设备可用时间线
    equipment_timeline: dict[str, int] = {}  # 设备 -> 下次可用时间(min)
    results = []

    # 按优先级排序（高优先级先排）
    sorted_jobs = sorted(jobs, key=lambda j: -j.priority)

    base_hour = 8  # 从早上 8 点开始

    for job in sorted_jobs:
        job_start = 0
        for op in job.operations:
            equip = op.equipment
            # 设备当前最早可用时间
            earliest = equipment_timeline.get(equip, 0)
            # 不能早于上一道工序完成
            start = max(earliest, job_start)
            end = start + op.setup_minutes + op.duration_minutes

            # 更新设备可用时间
            equipment_timeline[equip] = end
            job_start = end

            # 计算时间字符串
            start_hour = base_hour + start // 60
            start_min = start % 60
            end_hour = base_hour + end // 60
            end_min = end % 60

            results.append(ScheduleResult(
                job_id=job.job_id,
                product=job.product,
                equipment=equip,
                start_time=f"{int(start_hour):02d}:{int(start_min):02d}",
                end_time=f"{int(end_hour):02d}:{int(end_min):02d}",
                duration_minutes=op.setup_minutes + op.duration_minutes,
                priority=job.priority,
            ))

    return results


def schedule_with_ortools(jobs: list[Job]) -> Optional[list[ScheduleResult]]:
    """
    OR-Tools Job-Shop 调度
    如果 OR-Tools 不可用，返回 None
    """
    try:
        from ortools.sat.python import cp_model
    except ImportError:
        return None

    model = cp_model.CpModel()

    # 收集所有设备
    all_equipment = set()
    for job in jobs:
        for op in job.operations:
            all_equipment.add(op.equipment)

    # 创建任务变量
    all_tasks = {}
    for job in jobs:
        for i, op in enumerate(job.operations):
            suffix = f"_{job.job_id}_{i}"
            start = model.NewIntVar(0, 1440, f"start{suffix}")
            end = model.NewIntVar(0, 1440, f"end{suffix}")
            interval = model.NewIntervalVar(
                start, op.setup_minutes + op.duration_minutes, end,
                f"interval{suffix}"
            )
            all_tasks[(job.job_id, i)] = {
                "start": start,
                "end": end,
                "interval": interval,
                "equipment": op.equipment,
                "duration": op.setup_minutes + op.duration_minutes,
            }

    # 同一设备上的任务不能重叠
    equipment_intervals = {eq: [] for eq in all_equipment}
    for (job_id, i), task in all_tasks.items():
        equipment_intervals[task["equipment"]].append(task["interval"])

    for eq, intervals in equipment_intervals.items():
        if intervals:
            model.AddNoOverlap(intervals)

    # 同一工单的工序必须按顺序执行
    for job in jobs:
        for i in range(len(job.operations) - 1):
            model.Add(
                all_tasks[(job.job_id, i + 1)]["start"] >=
                all_tasks[(job.job_id, i)]["end"]
            )

    # 目标：最小化 makespan
    makespan = model.NewIntVar(0, 10000, "makespan")
    all_ends = [task["end"] for task in all_tasks.values()]
    model.AddMaxEquality(makespan, all_ends)
    model.Minimize(makespan)

    # 求解
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 10
    status = solver.Solve(model)

    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        results = []
        base_hour = 8
        for job in jobs:
            for i, op in enumerate(job.operations):
                task = all_tasks[(job.job_id, i)]
                start_val = solver.Value(task["start"])
                end_val = solver.Value(task["end"])

                start_hour = base_hour + start_val // 60
                start_min = start_val % 60
                end_hour = base_hour + end_val // 60
                end_min = end_val % 60

                results.append(ScheduleResult(
                    job_id=job.job_id,
                    product=job.product,
                    equipment=op.equipment,
                    start_time=f"{int(start_hour):02d}:{int(start_min):02d}",
                    end_time=f"{int(end_hour):02d}:{int(end_min):02d}",
                    duration_minutes=task["duration"],
                    priority=job.priority,
                ))
        return results

    return None


def compare_schedules(jobs: list[Job]) -> dict:
    """对比规则排产 vs 智能排产"""
    greedy_results = schedule_greedy(jobs)
    ortools_results = schedule_with_ortools(jobs)

    def calc_makespan(results):
        max_end = 0
        for r in results:
            h, m = map(int, r.end_time.split(":"))
            end_min = (h - 8) * 60 + m
            max_end = max(max_end, end_min)
        return max_end

    def calc_utilization(results):
        equip_times = {}
        for r in results:
            if r.equipment not in equip_times:
                equip_times[r.equipment] = 0
            equip_times[r.equipment] += r.duration_minutes
        makespan = calc_makespan(results)
        if makespan == 0:
            return 0
        total = sum(equip_times.values())
        return total / (makespan * len(equip_times)) if equip_times else 0

    greedy_makespan = calc_makespan(greedy_results)
    greedy_util = calc_utilization(greedy_results)

    ortools_makespan = calc_makespan(ortools_results) if ortools_results else None
    ortools_util = calc_utilization(ortools_results) if ortools_results else None

    return {
        "greedy": {
            "results": greedy_results,
            "makespan": greedy_makespan,
            "utilization": greedy_util,
        },
        "ortools": {
            "results": ortools_results,
            "makespan": ortools_makespan,
            "utilization": ortools_util,
        },
        "improvement": {
            "makespan_reduction": (1 - ortools_makespan / greedy_makespan) if ortools_makespan and greedy_makespan else None,
            "utilization_increase": (ortools_util - greedy_util) if ortools_util and greedy_util else None,
        }
    }


if __name__ == "__main__":
    jobs = create_sample_orders()
    print("=" * 60)
    print("智能排产对比：规则排产 vs OR-Tools")
    print("=" * 60)

    comparison = compare_schedules(jobs)

    print(f"\n规则排产 Makespan: {comparison['greedy']['makespan']} min")
    print(f"设备利用率: {comparison['greedy']['utilization']:.1%}")

    if comparison["ortools"]["results"]:
        print(f"\nOR-Tools Makespan: {comparison['ortools']['makespan']} min")
        print(f"设备利用率: {comparison['ortools']['utilization']:.1%}")
        imp = comparison["improvement"]
        if imp["makespan_reduction"]:
            print(f"\n✅ Makespan 缩短: {imp['makespan_reduction']:.1%}")
            print(f"✅ 利用率提升: {imp['utilization_increase']:.1%}")
    else:
        print("\n⚠️ OR-Tools 未安装，仅使用贪心算法")
        print("  安装: pip install ortools")
