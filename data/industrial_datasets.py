"""
工业数据加载器
支持 SECOM 半导体制造数据集 + NASA C-MAPSS 涡轮发动机数据集
公开下载，无需申请
"""
import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import urllib.request
import zipfile
import io


# ============================================================
# SECOM 半导体制造数据集
# https://archive.ics.uci.edu/ml/datasets/secom
# 1567 个样本, 591 个特征, 二分类(正常/异常)
# ============================================================

def load_secom_data(cache_dir="data/cache"):
    """
    加载 SECOM 半导体制造数据集
    如果本地没有，自动下载
    """
    os.makedirs(cache_dir, exist_ok=True)
    data_file = os.path.join(cache_dir, "secom.data")
    label_file = os.path.join(cache_dir, "secom_labels.data")

    # SECOM 数据集 URL（UCI 镜像）
    data_url = "https://archive.ics.uci.edu/ml/machine-learning-databases/secom/secom.data"
    label_url = "https://archive.ics.uci.edu/ml/machine-learning-databases/secom/secom_labels.data"

    if not os.path.exists(data_file):
        print("Downloading SECOM dataset...")
        try:
            urllib.request.urlretrieve(data_url, data_file)
            urllib.request.urlretrieve(label_url, label_file)
            print("Downloaded successfully")
        except Exception as e:
            print(f"Download failed: {e}, generating synthetic data")
            return generate_synthetic_secom()

    # 加载数据
    df = pd.read_csv(data_file, sep=" ", header=None, na_values="NaN")
    labels = pd.read_csv(label_file, sep=" ", header=None, names=["label", "timestamp"])

    # 合并
    df["label"] = labels["label"].values
    df["timestamp"] = pd.to_datetime(labels["timestamp"], errors="coerce")

    # 填充缺失值
    df = df.fillna(df.median())

    # 重命名特征列
    feature_cols = [f"sensor_{i}" for i in range(590)]
    df.columns = feature_cols + ["label", "timestamp"]

    print(f"SECOM: {len(df)} samples, {590} features, "
          f"normal={len(df[df['label']==-1])}, abnormal={len(df[df['label']==1])}")

    return df


def generate_synthetic_secom(n_samples=1567):
    """生成模拟 SECOM 数据（下载失败时的降级方案）"""
    np.random.seed(42)
    n_features = 590

    # 正常样本
    n_normal = int(n_samples * 0.93)
    n_abnormal = n_samples - n_normal

    normal_data = np.random.randn(n_normal, n_features) * 0.5
    abnormal_data = np.random.randn(n_abnormal, n_features) * 0.5 + 0.3  # 偏移

    data = np.vstack([normal_data, abnormal_data])
    labels = np.array([-1] * n_normal + [1] * n_abnormal)

    # 打乱
    idx = np.random.permutation(n_samples)
    data = data[idx]
    labels = labels[idx]

    feature_cols = [f"sensor_{i}" for i in range(n_features)]
    df = pd.DataFrame(data, columns=feature_cols)
    df["label"] = labels
    df["timestamp"] = [datetime(2025, 5, 1) + timedelta(hours=i) for i in range(n_samples)]

    print(f"Synthetic SECOM: {n_samples} samples, {n_features} features")
    return df


# ============================================================
# NASA C-MAPSS 涡轮发动机数据集
# https://www.nasa.gov/content/prognostics-center-of-excellence-data-set-repository
# 模拟涡轮发动机从正常到故障的退化过程
# ============================================================

def load_cmapss_data(cache_dir="data/cache"):
    """
    加载 NASA C-MAPSS 数据集（FD001 子集）
    100 台发动机, 21 个传感器, 运行到故障
    如果本地没有，自动生成模拟数据
    """
    os.makedirs(cache_dir, exist_ok=True)
    data_file = os.path.join(cache_dir, "train_FD001.txt")

    if not os.path.exists(data_file):
        print("C-MAPSS dataset not found, generating synthetic data...")
        return generate_synthetic_cmapss()

    # 加载真实数据
    col_names = ["engine_id", "cycle", "op_setting_1", "op_setting_2", "op_setting_3"] + \
                [f"sensor_{i}" for i in range(1, 22)]
    df = pd.read_csv(data_file, sep=" ", header=None, names=col_names)
    df = df.dropna(axis=1, how="all")

    # 计算 RUL（剩余使用寿命）
    max_cycles = df.groupby("engine_id")["cycle"].max().reset_index()
    max_cycles.columns = ["engine_id", "max_cycle"]
    df = df.merge(max_cycles, on="engine_id")
    df["rul"] = df["max_cycle"] - df["cycle"]
    df = df.drop("max_cycle", axis=1)

    print(f"C-MAPSS: {df['engine_id'].nunique()} engines, {len(df)} records, "
          f"max_cycle={max_cycles['max_cycle'].max()}")
    return df


def generate_synthetic_cmapss(n_engines=100, max_cycle=300):
    """
    生成模拟 C-MAPSS 涡轮发动机退化数据
    模拟 21 个传感器 + 3 个操作设置
    """
    np.random.seed(42)
    records = []

    for engine_id in range(1, n_engines + 1):
        # 每台发动机寿命不同
        engine_max = np.random.randint(150, max_cycle)
        # 故障模式
        fault_mode = np.random.choice(["HPC", "Fan", "EGT"])

        for cycle in range(1, engine_max + 1):
            # 退化比
            degradation = cycle / engine_max

            # 操作设置（基本不变）
            op1 = 0.0 + np.random.normal(0, 0.01)
            op2 = 0.0 + np.random.normal(0, 0.01)
            op3 = 100.0 + np.random.normal(0, 0.5)

            # 传感器数据（随退化逐渐偏移）
            sensors = {}
            # 正常传感器（噪声）
            for s in [1, 2, 3, 4, 8, 13, 14, 15, 17, 20]:
                sensors[f"sensor_{s}"] = np.random.normal(0, 0.1)
            # 缓慢漂移传感器
            for s in [5, 6, 7, 9, 10, 11, 12, 16]:
                sensors[f"sensor_{s}"] = degradation * np.random.uniform(0.5, 2.0) + np.random.normal(0, 0.05)
            # 敏感传感器（退化后期加速）
            for s in [18, 19, 21]:
                if fault_mode == "HPC" and s in [18, 19]:
                    sensors[f"sensor_{s}"] = degradation ** 2 * 2.0 + np.random.normal(0, 0.1)
                elif fault_mode == "Fan" and s == 21:
                    sensors[f"sensor_{s}"] = degradation ** 1.5 * 1.5 + np.random.normal(0, 0.1)
                else:
                    sensors[f"sensor_{s}"] = degradation * 0.3 + np.random.normal(0, 0.1)

            # 计算 RUL
            rul = engine_max - cycle

            record = {
                "engine_id": engine_id,
                "cycle": cycle,
                "op_setting_1": op1,
                "op_setting_2": op2,
                "op_setting_3": op3,
                "rul": rul,
                "fault_mode": fault_mode,
                **sensors,
            }
            records.append(record)

    df = pd.DataFrame(records)
    print(f"Synthetic C-MAPSS: {n_engines} engines, {len(df)} records, "
          f"max_cycle={max_cycle}, fault_modes=['HPC','Fan','EGT']")
    return df


# ============================================================
# 数据集统计摘要
# ============================================================

def dataset_summary(df, name="Dataset"):
    """输出数据集统计摘要"""
    print(f"\n{'='*60}")
    print(f"  {name} Summary")
    print(f"{'='*60}")
    print(f"  Rows: {len(df):,}")
    print(f"  Columns: {len(df.columns)}")

    numeric_cols = df.select_dtypes(include=[np.number]).columns
    print(f"  Numeric columns: {len(numeric_cols)}")

    if "label" in df.columns:
        print(f"  Labels: {dict(df['label'].value_counts())}")
    if "rul" in df.columns:
        print(f"  RUL range: {df['rul'].min()} - {df['rul'].max()}")
    if "engine_id" in df.columns:
        print(f"  Engines: {df['engine_id'].nunique()}")
    if "fault_mode" in df.columns:
        print(f"  Fault modes: {dict(df['fault_mode'].value_counts())}")

    # 缺失值
    missing = df.isnull().sum().sum()
    print(f"  Missing values: {missing}")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    base_dir = os.path.dirname(__file__)

    # SECOM
    print("Loading SECOM dataset...")
    secom = load_secom_data(cache_dir=os.path.join(base_dir, "cache"))
    dataset_summary(secom, "SECOM Semiconductor")

    # C-MAPSS
    print("Loading C-MAPSS dataset...")
    cmapss = load_cmapss_data(cache_dir=os.path.join(base_dir, "cache"))
    dataset_summary(cmapss, "NASA C-MAPSS Turbine Engine")
