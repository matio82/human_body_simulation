"""
پارامترهای فیزیولوژیکی مختص زن بالغ سالم
سن مرجع: 25-30 سال
وزن مرجع: 60 kg
قد مرجع: 165 cm

منبع: Guyton & Hall Textbook of Medical Physiology
"""

# ──────────────────────────────────────────────
# General Body Parameters
# ──────────────────────────────────────────────
BODY_WEIGHT = 60.0                        # kg
BODY_HEIGHT = 1.65                        # m
BODY_SURFACE_AREA = 1.65                  # m² (Du Bois formula)
BODY_TEMPERATURE = 310.15                 # K (37°C)
AGE = 27                                  # years

# ──────────────────────────────────────────────
# Blood Parameters (Female Specific)
# ──────────────────────────────────────────────
TOTAL_BLOOD_VOLUME = 4200.0               # mL (~70 mL/kg × 60kg)
HEMOGLOBIN = 13.5                         # g/dL (normal: 12-16)
HEMATOCRIT = 0.40                         # ratio (normal: 0.36-0.44)
RED_BLOOD_CELL_COUNT = 4.5e12             # per liter
WHITE_BLOOD_CELL_COUNT = 7.0e9            # per liter
PLATELET_COUNT = 250e9                    # per liter
PLASMA_VOLUME = 2520.0                    # mL (60% of blood)

# ──────────────────────────────────────────────
# Cardiovascular Parameters (Female Specific)
# ──────────────────────────────────────────────
HEART_RATE_REST = 75.0                    # bpm (females slightly higher)
STROKE_VOLUME = 60.0                      # mL (smaller heart)
CARDIAC_OUTPUT = 4500.0                   # mL/min (HR × SV)
EJECTION_FRACTION = 0.62                  # ratio (55-70%)
SYSTOLIC_BP = 115.0                       # mmHg
DIASTOLIC_BP = 75.0                       # mmHg
MEAN_ARTERIAL_PRESSURE = 88.3             # mmHg
TOTAL_PERIPHERAL_RESISTANCE = 19.6        # mmHg·min/L
HEART_WEIGHT = 250.0                      # grams (vs 300g male)
LEFT_VENTRICLE_EDV = 100.0               # mL end-diastolic volume
LEFT_VENTRICLE_ESV = 40.0                # mL end-systolic volume

# ──────────────────────────────────────────────
# Respiratory Parameters (Female Specific)
# ──────────────────────────────────────────────
TIDAL_VOLUME = 450.0                      # mL (vs 500 male)
RESPIRATORY_RATE = 14.0                   # breaths/min
MINUTE_VENTILATION = 6300.0               # mL/min
DEAD_SPACE_VOLUME = 130.0                 # mL
VITAL_CAPACITY = 3400.0                   # mL (vs 4200 male)
TOTAL_LUNG_CAPACITY = 4700.0              # mL (vs 5800 male)
FUNCTIONAL_RESIDUAL_CAPACITY = 2000.0     # mL
PAO2_NORMAL = 100.0                       # mmHg
PACO2_NORMAL = 40.0                       # mmHg
PAO2_ARTERIAL = 95.0                      # mmHg
SAO2_NORMAL = 0.98                        # ratio

# ──────────────────────────────────────────────
# Renal Parameters (Female Specific)
# ──────────────────────────────────────────────
GFR = 95.0                                # mL/min (vs 120 male)
RENAL_BLOOD_FLOW = 1000.0                 # mL/min
URINE_OUTPUT = 1.0                        # mL/min (~1440 mL/day)
SERUM_CREATININE = 0.8                    # mg/dL (vs 1.0 male)
SERUM_SODIUM = 140.0                      # mEq/L
SERUM_POTASSIUM = 4.0                     # mEq/L
SERUM_CHLORIDE = 102.0                    # mEq/L
SERUM_BICARBONATE = 24.0                  # mEq/L

# ──────────────────────────────────────────────
# Metabolic Parameters (Female Specific)
# ──────────────────────────────────────────────
# Harris-Benedict BMR for women:
# BMR = 655.1 + (9.563 × W) + (1.850 × H_cm) - (4.676 × Age)
BMR = 655.1 + (9.563 * BODY_WEIGHT) + (1.850 * 165) - (4.676 * AGE)
# ≈ 1407 kcal/day

FASTING_GLUCOSE = 85.0                    # mg/dL
INSULIN_FASTING = 8.0                     # μU/mL
TOTAL_CHOLESTEROL = 190.0                 # mg/dL
BODY_O2_CONSUMPTION = 200.0              # mL/min (vs 250 male)
BODY_CO2_PRODUCTION = 160.0              # mL/min
RESPIRATORY_QUOTIENT = 0.8                # CO2/O2

# ──────────────────────────────────────────────
# Endocrine Parameters (Female Specific - Critical)
# ──────────────────────────────────────────────
MENSTRUAL_CYCLE_LENGTH = 28               # days

# Follicular Phase (Day 1-14)
ESTRADIOL_FOLLICULAR = 50.0               # pg/mL (early)
ESTRADIOL_PREOVULATORY = 200.0            # pg/mL (peak)
FSH_FOLLICULAR = 6.0                      # mIU/mL
LH_FOLLICULAR = 5.0                       # mIU/mL

# Ovulation (Day 14)
LH_SURGE = 40.0                           # mIU/mL
FSH_SURGE = 15.0                          # mIU/mL

# Luteal Phase (Day 15-28)
PROGESTERONE_LUTEAL = 15.0                # ng/mL (peak)
ESTRADIOL_LUTEAL = 100.0                  # pg/mL

# Other Hormones
TSH = 2.0                                 # mIU/L
FREE_T4 = 1.2                             # ng/dL
FREE_T3 = 3.0                             # pg/mL
CORTISOL_MORNING = 15.0                   # μg/dL
CORTISOL_EVENING = 5.0                    # μg/dL
PROLACTIN = 12.0                          # ng/mL

# ──────────────────────────────────────────────
# Hepatic Parameters
# ──────────────────────────────────────────────
LIVER_BLOOD_FLOW = 1350.0                 # mL/min
LIVER_WEIGHT = 1200.0                     # grams (vs 1500 male)
ALBUMIN = 4.0                             # g/dL
TOTAL_BILIRUBIN = 0.8                     # mg/dL
ALT = 20.0                                # U/L (vs 30 male)
AST = 22.0                                # U/L

# ──────────────────────────────────────────────
# Thermoregulation
# ──────────────────────────────────────────────
CORE_TEMPERATURE = 37.0                   # °C
SKIN_TEMPERATURE = 33.0                   # °C
TEMP_LUTEAL_RISE = 0.3                    # °C (progesterone effect)
SWEATING_THRESHOLD = 37.2                 # °C
SHIVERING_THRESHOLD = 36.0               # °C
