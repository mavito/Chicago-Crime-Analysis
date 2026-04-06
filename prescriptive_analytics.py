def generate_recommendations(beat, vol_pred, sorted_probs):
    recommendations = []
    
    if vol_pred is None or sorted_probs is None:
        return ["Model data unavailable. Please ensure models are trained first."]
        
    if vol_pred >= 1.5:
        recommendations.append(f"🚨 High Risk Alert: Expected {vol_pred:.1f} incidents/hr in beat {beat}. Recommend strict deployment.")
    elif vol_pred >= 0.5:
        recommendations.append(f"⚠️ Moderate Activity: Expected {vol_pred:.1f} incidents/hr in beat {beat}. Maintain standard patrol.")
    else:
        recommendations.append(f"✅ Low Risk: Expected {vol_pred:.1f} incidents/hr. Normal check-ins sufficient.")
        
    top_crime, prob = sorted_probs[0]
    if prob > 0.3:
        recommendations.append(f"🎯 Targeted Advisory: Primary threat is {top_crime} ({prob*100:.1f}% likelihood).")
        
    if top_crime in ['THEFT', 'MOTOR VEHICLE THEFT', 'ROBBERY']:
        recommendations.append("📝 Actionable Intel: Ensure high visibility patrols around parking structures and commercial strips.")
    elif top_crime in ['BATTERY', 'ASSAULT']:
        recommendations.append("📝 Actionable Intel: Monitor historical hotspot intersections and active nighttime establishments.")
        
    return recommendations
