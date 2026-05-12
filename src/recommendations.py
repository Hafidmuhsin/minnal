def generate_recommendations(score, load_ratio, rainfall, wind_speed, hour):
    recs = {"alerts": [], "tips": [], "appliances_to_avoid": [], "appliances_safe": []}
    
    # Severe Weather
    if wind_speed > 30 or rainfall > 15:
        recs["alerts"].append({"type": "warning", "title": "Severe Weather", "msg": "Keep emergency lights and inverters fully charged."})
    
    if score < 40:
        recs["alerts"].append({"type": "error", "title": "Critical Grid Load", "msg": "The local power grid is overloaded. Power cuts are highly likely."})
        recs["appliances_to_avoid"].extend(["Water Heater", "Induction Cooker", "AC", "Water Motor Pump", "Iron Box", "Washing Machine"])
        recs["appliances_safe"].extend(["Fans", "LED Lights", "TV", "Laptops"])
    elif score < 60:
        recs["alerts"].append({"type": "warning", "title": "High Power Demand", "msg": "Trying to minimize heavy appliance usage helps prevent outages."})
        recs["appliances_to_avoid"].extend(["Water Heater", "Induction Cooker", "AC", "Water Motor Pump"])
        recs["appliances_safe"].extend(["Washing Machine (if necessary)", "Iron Box (briefly)", "TV", "Fans", "Lights"])
        recs["tips"].append({"type": "info", "title": "Savings Tip", "msg": "Try shifting heavy tasks (like pumping water) to after 10:00 PM."})
    elif score < 80:
        recs["alerts"].append({"type": "info", "title": "Moderate Stress", "msg": "The grid is handling the load well, but entering peak hours."})
        recs["appliances_to_avoid"].extend(["Water Heater", "Continuous heavy AC usage"])
        recs["appliances_safe"].extend(["Washing Machine", "Water Motor Pump", "Induction Cooker", "AC (at 26°C)", "Basic electronics"])
    else:
        recs["alerts"].append({"type": "success", "title": "Grid Stable", "msg": "Power grid is perfectly stable. No disruptions expected."})
        recs["appliances_safe"].extend(["You can safely use all heavy appliances right now (Water Heater, AC, Motor Pump, Washing Machine)."])
        
    return recs

def calculate_savings(current_hour):
    # Real KSEB Time of Use (ToU) tariff approximate rates for domestic/commercial
    # Peak: 6 PM - 10 PM (18 to 22) -> ~120% of normal (₹7.20/unit)
    # Normal: 6 AM - 6 PM (6 to 18) -> Base rate (₹6.00/unit)
    # Off-peak: 10 PM - 6 AM -> ~90% of normal (₹5.40/unit)
    
    if 18 <= current_hour <= 22:
        current_rate = 7.20
        best_rate = 5.40
        time_to_shift = "after 10:00 PM"
    elif 6 <= current_hour < 18:
        current_rate = 6.00
        best_rate = 5.40
        time_to_shift = "after 10:00 PM tonight"
    else:
        current_rate = 5.40
        best_rate = 5.40
        time_to_shift = "now"
        
    return current_rate, best_rate, time_to_shift

