"""比较静态 NetCDF 结果，第二个文件为参考解"""

import sys

import numpy as np
from scipy.io import netcdf_file


# 每个分量单独归一化，避免不同物理量的单位和量级影响判据
# 与加密离散波数积分交叉验证，现有算例的最大相对 L2 差约为 1.1e-5
RTOL = 1e-4
GRID_VARS = {"depsrc", "deprcv", "north", "east", "model", "src_va", "src_vb", "src_rho", "rcv_va", "rcv_vb", "rcv_rho"}


def compare_fields(path, fields):
    """逐道或逐变量检查整体误差和局部最大偏差"""
    errors = []
    for name, actual, reference in fields:
        actual = np.asarray(actual, dtype=np.float64)
        reference = np.asarray(reference, dtype=np.float64)
        if actual.shape != reference.shape or not reference.size:
            raise ValueError(f"{path} [{name}] invalid shapes: {actual.shape} vs {reference.shape}")
        if not np.isfinite(actual).all() or not np.isfinite(reference).all():
            raise ValueError(f"{path} [{name}] non-finite data")

        # 对称性决定的全零分量应严格为零，非零分量按参考峰值缩放后再求范数
        scale = np.max(np.abs(reference))
        if scale == 0:
            if np.any(actual):
                raise ValueError(f"{path} [{name}] expected zeros, max absolute error = {np.max(np.abs(actual)):.3e}")
            errors.append((0.0, 0.0))
            continue

        diff = (actual - reference) / scale
        l2 = np.linalg.norm(diff.ravel()) / np.linalg.norm((reference / scale).ravel())
        peak = np.max(np.abs(diff))
        errors.append((l2, peak))
        if l2 > RTOL or peak > RTOL:
            index = tuple(map(int, np.unravel_index(np.argmax(np.abs(diff)), diff.shape)))
            raise ValueError(f"{path} [{name}] relative L2 = {l2:.3e}, peak = {peak:.3e} at {index}, tolerance = {RTOL:g}")

    if not errors:
        raise ValueError(f"{path} no data to compare")
    l2, peak = np.max(errors, axis=0)
    print(f"{path} ({len(errors)} components) max relative L2 = {l2:.3e}, peak = {peak:.3e}")


def static_fields(path, actual, reference):
    if actual.dimensions != reference.dimensions:
        raise ValueError(f"{path} different dimensions: {actual.dimensions} vs {reference.dimensions}")
    if actual.variables.keys() != reference.variables.keys():
        raise ValueError(f"{path} different variables: {actual.variables.keys() ^ reference.variables.keys()}")

    for name, ref in reference.variables.items():
        var = actual.variables[name]
        if var.dimensions != ref.dimensions:
            raise ValueError(f"{path} [{name}] different axes: {var.dimensions} vs {ref.dimensions}")
        if name in GRID_VARS:
            if not np.isfinite(var[:]).all() or not np.isfinite(ref[:]).all():
                raise ValueError(f"{path} [{name}] non-finite data")
            np.testing.assert_allclose(var[:], ref[:], rtol=1e-12, atol=1e-12, err_msg=f"{path} [{name}]")
        else:
            yield name, var[:], ref[:]


if __name__ == "__main__":
    path, ref_path = sys.argv[1:]
    with netcdf_file(path, mmap=False) as actual, netcdf_file(ref_path, mmap=False) as reference:
        compare_fields(path, static_fields(path, actual, reference))
