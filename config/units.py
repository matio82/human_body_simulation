"""
سیستم تبدیل واحدها
تمام محاسبات داخلی با SI انجام می‌شود
این ماژول برای تبدیل ورودی/خروجی به واحدهای پزشکی است
"""


class PressureUnits:
    """تبدیل فشار"""
    
    MMHG_TO_PA = 133.322
    PA_TO_MMHG = 1.0 / 133.322
    CMH2O_TO_PA = 98.0665
    ATM_TO_PA = 101325.0
    
    @staticmethod
    def mmhg_to_pa(mmhg: float) -> float:
        return mmhg * 133.322
    
    @staticmethod
    def pa_to_mmhg(pa: float) -> float:
        return pa / 133.322


class VolumeUnits:
    """تبدیل حجم"""
    
    ML_TO_L = 0.001
    L_TO_ML = 1000.0
    DL_TO_L = 0.1
    
    @staticmethod
    def ml_to_l(ml: float) -> float:
        return ml * 0.001
    
    @staticmethod
    def l_to_ml(liters: float) -> float:
        return liters * 1000.0


class TimeUnits:
    """تبدیل زمان"""
    
    MS_TO_S = 0.001
    S_TO_MS = 1000.0
    MIN_TO_S = 60.0
    S_TO_MIN = 1.0 / 60.0
    HOUR_TO_S = 3600.0
    DAY_TO_S = 86400.0
    
    @staticmethod
    def minutes_to_seconds(minutes: float) -> float:
        return minutes * 60.0
    
    @staticmethod
    def bpm_to_hz(bpm: float) -> float:
        """ضربان در دقیقه به هرتز"""
        return bpm / 60.0


class ConcentrationUnits:
    """تبدیل غلظت"""
    
    @staticmethod
    def mg_dl_to_mmol_l(mg_dl: float, molecular_weight: float) -> float:
        """mg/dL to mmol/L"""
        return (mg_dl * 10.0) / molecular_weight
    
    @staticmethod
    def g_dl_to_g_l(g_dl: float) -> float:
        return g_dl * 10.0


class TemperatureUnits:
    """تبدیل دما"""
    
    @staticmethod
    def celsius_to_kelvin(celsius: float) -> float:
        return celsius + 273.15
    
    @staticmethod
    def kelvin_to_celsius(kelvin: float) -> float:
        return kelvin - 273.15
    
    @staticmethod
    def fahrenheit_to_celsius(fahrenheit: float) -> float:
        return (fahrenheit - 32.0) * 5.0 / 9.0
