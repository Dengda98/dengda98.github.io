"""逐根比较频散结果，第二个文件为参考解"""

import sys

import numpy as np
from scipy.io import netcdf_file


path, ref_path = sys.argv[1:]
with netcdf_file(path, mmap=False) as actual, netcdf_file(ref_path, mmap=False) as reference:
    # ciref 为可选的参考层索引，不影响相速度比较
    keys = set(actual.variables) - {"ciref"}
    ref_keys = set(reference.variables) - {"ciref"}
    if keys != ref_keys or actual.dimensions != reference.dimensions:
        raise ValueError(f"{path} different variables or dimensions from {ref_path}")

    for name in sorted(ref_keys):
        var = actual.variables[name]
        ref = reference.variables[name]
        if var.dimensions != ref.dimensions or var.shape != ref.shape:
            raise ValueError(f"{path} [{name}] different axes or shape")
        if not np.isfinite(var[:]).all() or not np.isfinite(ref[:]).all():
            raise ValueError(f"{path} [{name}] non-finite data")

        if name in ("mode", "cnum"):
            np.testing.assert_array_equal(var[:], ref[:], err_msg=f"{path} [{name}]")
        elif name == "c":
            # 各频率的根数已由 cnum 单独检查，逐根限差以免局部偏差被其他根稀释
            np.testing.assert_allclose(var[:], ref[:], rtol=1e-6, atol=0, err_msg=f"{path} [c]")
        else:
            np.testing.assert_allclose(var[:], ref[:], rtol=1e-12, atol=1e-12, err_msg=f"{path} [{name}]")

    print(f"{path} ({len(actual.variables['c'][:])} roots) OK")
