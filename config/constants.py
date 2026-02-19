"""
ثابت‌های فیزیولوژیکی عمومی
تمام مقادیر در سیستم SI هستند
"""

# ──────────────────────────────────────────────
# Physical Constants
# ──────────────────────────────────────────────
BODY_TEMPERATURE_NORMAL = 310.15          # K (37°C)
ATMOSPHERIC_PRESSURE = 101325.0           # Pa (760 mmHg)
GAS_CONSTANT = 8.314                      # J/(mol·K)
WATER_VAPOR_PRESSURE_37C = 6266.0         # Pa (47 mmHg)

# ──────────────────────────────────────────────
# Simulation Constants
# ──────────────────────────────────────────────
DEFAULT_TIME_STEP_MS = 1.0                # milliseconds
DEFAULT_TIME_STEP_S = 0.001               # seconds
SIMULATION_PRECISION = 1e-10              # numerical precision

# ──────────────────────────────────────────────
# Biological Universal Constants
# ──────────────────────────────────────────────
ATP_ENERGY = 30500.0                      # J/mol (energy per ATP)
O2_MOLECULAR_WEIGHT = 32.0               # g/mol
CO2_MOLECULAR_WEIGHT = 44.0              # g/mol
GLUCOSE_MOLECULAR_WEIGHT = 180.16        # g/mol
HEMOGLOBIN_O2_CAPACITY = 1.34            # mL O2 per gram Hb

# ──────────────────────────────────────────────
# pH Constants
# ──────────────────────────────────────────────
NORMAL_BLOOD_PH = 7.4
BLOOD_PH_MIN_VIABLE = 6.8                # death below
BLOOD_PH_MAX_VIABLE = 7.8                # death above
PKA_CARBONIC_ACID = 6.1                  # Henderson-Hasselbalch

# ──────────────────────────────────────────────
# Organ States
# ──────────────────────────────────────────────
class OrganState:
    INACTIVE = "inactive"
    INITIALIZING = "initializing"
    ACTIVE = "active"
    STRESSED = "stressed"
    FAILING = "failing"
    DEAD = "dead"
