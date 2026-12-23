#!/usr/bin/env python3
"""Quick diagnostic: python tests/check_install.py"""
from importlib.metadata import version
from pathlib import Path
import os
import platform
import sys

import numpy as np
import lsm
from lsm import fit, Model

# Check the native-compatible Python import paths as well.
import predict_distribution
import qdistance
import qsample
import qsample_batch

print("Python:", sys.version.split()[0])
print("Platform:", platform.system(), platform.machine(), platform.libc_ver())
print("LSMkit:", version("lsmkit"), "| NumPy:", np.__version__)
print("Imported from:", Path(lsm.__file__).resolve())

# The wheel should contain both executable files, with execute permission.
for name in ("LSM", "lsm_infer"):
    binary = Path(lsm.__file__).resolve().parent / "_bin" / name
    assert binary.is_file(), f"Missing bundled runtime: {binary}"
    assert os.access(binary, os.X_OK), f"Runtime is not executable: {binary}"
    print("PASS:", name, "present and executable")

print("PASS: LSMkit installation and imports")
print("For a real runtime test, run: python tests/check_inference.py")
