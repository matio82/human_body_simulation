"""
تست راه‌اندازی پروژه
اگر همه خطوط OK نشان داد = آماده شروع
"""

import sys

def test_python_version():
    version = sys.version_info
    assert version.major == 3 and version.minor >= 11, f"Python 3.11+ required, got {version.major}.{version.minor}"
    print(f"[OK] Python {version.major}.{version.minor}.{version.micro}")

def test_numpy():
    import numpy as np
    print(f"[OK] NumPy {np.__version__}")

def test_scipy():
    import scipy
    print(f"[OK] SciPy {scipy.__version__}")

def test_pandas():
    import pandas as pd
    print(f"[OK] Pandas {pd.__version__}")

def test_matplotlib():
    import matplotlib
    print(f"[OK] Matplotlib {matplotlib.__version__}")

def test_plotly():
    import plotly
    print(f"[OK] Plotly {plotly.__version__}")

def test_rich():
    import rich
    from importlib.metadata import version
    rich_version = version("rich")
    print(f"[OK] Rich {rich_version}")


def test_pydantic():
    import pydantic
    print(f"[OK] Pydantic {pydantic.__version__}")

def test_loguru():
    import loguru
    print(f"[OK] Loguru {loguru.__version__}")

def test_networkx():
    import networkx as nx
    print(f"[OK] NetworkX {nx.__version__}")

def test_yaml():
    import yaml
    print(f"[OK] PyYAML {yaml.__version__}")

def test_project_structure():
    import os
    required_dirs = [
        "config", "core", "models", "cellular",
        "organs", "organs/heart", "organs/lungs", "organs/liver",
        "organs/kidneys", "organs/stomach", "organs/intestines",
        "organs/pancreas", "organs/spleen", "organs/skin",
        "organs/reproductive",
        "systems", "systems/cardiovascular", "systems/respiratory",
        "systems/nervous", "systems/endocrine", "systems/digestive",
        "systems/urinary", "systems/immune", "systems/lymphatic",
        "brain", "body", "simulation", "visualization",
        "data", "data/reference_values", "data/outputs", "data/logs",
        "tests", "tests/unit", "tests/integration", "tests/system",
        "docs", "scripts", "examples"
    ]
    missing = []
    for d in required_dirs:
        if not os.path.isdir(d):
            missing.append(d)
    
    if missing:
        print(f"[FAIL] Missing directories: {missing}")
    else:
        print(f"[OK] All {len(required_dirs)} directories exist")

def test_required_files():
    import os
    key_files = [
        "requirements.txt",
        "config/constants.py",
        "core/base_organ.py",
        "core/simulation_engine.py",
        "core/time_manager.py",
        "core/event_bus.py",
        "models/blood.py",
        "cellular/cell.py",
        "organs/heart/heart.py",
        "organs/lungs/lungs.py",
        "brain/brain.py",
        "body/female_body.py",
    ]
    missing = []
    for f in key_files:
        if not os.path.isfile(f):
            missing.append(f)
    
    if missing:
        print(f"[FAIL] Missing files: {missing}")
    else:
        print(f"[OK] All {len(key_files)} key files exist")


if __name__ == "__main__":
    print("=" * 50)
    print("  Human Body Simulation - Setup Test")
    print("=" * 50)
    print()
    
    tests = [
        test_python_version,
        test_numpy,
        test_scipy,
        test_pandas,
        test_matplotlib,
        test_plotly,
        test_rich,
        test_pydantic,
        test_loguru,
        test_networkx,
        test_yaml,
        test_project_structure,
        test_required_files,
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            print(f"[FAIL] {test.__name__}: {e}")
            failed += 1
    
    print()
    print("=" * 50)
    print(f"  Results: {passed} passed, {failed} failed")
    print("=" * 50)
    
    if failed == 0:
        print()
        print("  ✅ ALL SYSTEMS GO!")
        print("  Ready to start Phase 0")
        print()
    else:
        print()
        print("  ❌ Fix the issues above before continuing")
        print()
