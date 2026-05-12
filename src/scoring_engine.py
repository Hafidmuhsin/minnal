def calculate_grid_health_score(load_mw, rainfall, wind_speed, temperature, base_capacity):
    """
    Calculates the Grid Health Score (0-100).
    Grid Health Score = 100 - (Load Stress Penalty) - (Weather Risk Penalty) - (Demand Surge Penalty)
    
    Args:
        load_mw (float): Predicted or current load
        rainfall (float): Rainfall in mm/h
        wind_speed (float): Wind speed in km/h
        temperature (float): Temperature in Celsius
        base_capacity (float): District base capacity
    """
    score = 100
    
    # 1. Load Stress Penalty
    load_ratio = load_mw / base_capacity
    if load_ratio > 1.2:
        score -= 30
    elif load_ratio > 1.0:
        score -= 15
    elif load_ratio > 0.8:
        score -= 5
        
    # 2. Weather Risk Penalty
    weather_penalty = 0
    if rainfall > 20: # Heavy rain
        weather_penalty += 15
    elif rainfall > 5:
        weather_penalty += 5
        
    if wind_speed > 40: # High wind
        weather_penalty += 20
    elif wind_speed > 20:
        weather_penalty += 5
        
    if temperature > 35: # Heatwave AC surge
        weather_penalty += 10
        
    score -= min(weather_penalty, 40) # Max weather penalty is 40
    
    # Floor to 0
    score = max(0, score)
    return round(score, 1)

def get_risk_status(score):
    if score >= 80:
        return "Stable"
    elif score >= 60:
        return "Moderate"
    elif score >= 40:
        return "Risky"
    else:
        return "Critical"
