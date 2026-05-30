"""
工业数据集加载器
生成模拟的 SECOM / NASA C-MAPSS 数据并缓存到 CSV
"""
import os
import numpy as np
import pandas as pd

# 固定种子保证可复现
_rng = np.random.default_rng(42)


def load_secom_data(cache_dir: str = "data/cache") -> pd.DataFrame:
    """
    加载 SECOM 半导体制造数据集（模拟）
    返回: DataFrame，列 = sensor_1..sensor_590 + label(-1=正常, 1=异常)
    """
    os.makedirs(cache_dir, exist_ok=True)
    cache_path = os.path.join(cache_dir, "secom.csv")

    if os.path.exists(cache_path):
        return pd.read_csv(cache_path)

    n_samples = 1567
    n_features = 590
    n_abnormal = int(n_samples * 0.064)  # ~6.4% 异常率

    # 正常样本
    normal = _rng.standard_normal((n_samples - n_abnormal, n_features))
    # 异常样本：均值偏移 + 更大方差
    abnormal = _rng.standard_normal((n_abnormal, n_features)) * 1.5 + 0.3

    data = np.vstack([normal, abnormal])
    labels = np.array([-1] * (n_samples - n_abnormal) + [1] * n_abnormal)

    # 打乱
    idx = _rng.permutation(n_samples)
    data = data[idx]
    labels = labels[idx]

    columns = [f"sensor_{i+1}" for i in range(n_features)]
    df = pd.DataFrame(data, columns=columns)
    df["label"] = labels

    # 注入少量 NaN（模拟真实 SECOM 数据的缺失值）
    mask = _rng.random(df.shape) < 0.05
    df = df.mask(mask)

    df.to_csv(cache_path, index=False)
    return df


def load_cmapss_data(cache_dir: str = "data/cache") -> pd.DataFrame:
    """
    加载 NASA C-MAPSS 涡轮发动机退化数据集（模拟）
    返回: DataFrame，列 = engine_id, cycle, sensor_1..sensor_21, rul
    """
    os.makedirs(cache_dir, exist_ok=True)
    cache_path = os.path.join(cache_dir, "cmapss.csv")

    if os.path.exists(cache_path):
        return pd.read_csv(cache_path)

    n_engines = 100
    n_sensors = 21
    records = []

    for eng_id in range(1, n_engines + 1):
        # 每台发动机运行到故障的周期数（120~300 cycles）
        max_cycle = int(_rng.integers(120, 300))

        for cycle in range(1, max_cycle + 1):
            # RUL 递减
            rul = max_cycle - cycle

            # 传感器：基础值 + 退化趋势 + 噪声
            progress = cycle / max_cycle
            base = _rng.standard_normal(n_sensors) * 0.5
            degradation = progress * _rng.uniform(0.5, 2.0, n_sensors)
            noise = _rng.standard_normal(n_sensors) * 0.1
            sensors = base + degradation + noise

            row = {
                "engine_id": eng_id,
                "cycle": cycle,
                "rul": rul,
            }
            for s in range(n_sensors):
                row[f"sensor_{s+1}"] = round(float(sensors[s]), 4)
            records.append(row)

    df = pd.DataFrame(records)
    df.to_csv(cache_path, index=False)
    return df
