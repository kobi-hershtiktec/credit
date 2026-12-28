"""What to search for: cities near Nitzan x field-service categories."""

CITIES = [
    "אשדוד",
    "אשקלון",
    "ראשון לציון",
    "יבנה",
    "גן יבנה",
    "קריית מלאכי",
    "ניצן",
]

# category key -> Hebrew search phrase sent to Google Maps
CATEGORIES = {
    "pest_control": "הדברה",
    "plumbing": "אינסטלטור",
    "electrician": "חשמלאי",
    "elevators": "חברת מעליות",
    "gates_cameras": "שערים חשמליים ומצלמות אבטחה",
    "solar_boilers": "דודי שמש",
    "air_conditioning": "מיזוג אוויר",
    "cleaning": "חברת ניקיון",
    "gardening": "גינון",
    "appliance_repair": "תיקון מכשירי חשמל",
    "locksmith": "מנעולן",
    "movers": "הובלות",
}

# Google free tier for this SKU is 1,000 requests/month. The scan runs once a
# day, so 25 per run stays under it (775/month) with room for manual runs.
MAX_REQUESTS_PER_RUN = 25

# Re-query a city/category only after this many days.
CACHE_DAYS = 30

# Second scan (lead_finder.big): larger businesses that may need complex systems.
# 12 x 6 = 72 requests, run by hand only, so it fits next to the daily scan.
BIG_CITIES = ["אשדוד", "ראשון לציון", "אשקלון", "רחובות", "קריית גת", "לוד"]
BIG_CATEGORIES = {
    "facility_management": "חברת ניהול ואחזקת מבנים",
    "food_distribution": "סיטונאות והפצת מזון",
    "produce": "שיווק פירות וירקות סיטונאי",
    "logistics": "חברת לוגיסטיקה ומחסנים",
    "contractor": "חברת בנייה קבלן ביצוע",
    "factory": "מפעל ייצור",
    "metalwork": "מפעל מסגרות ואלומיניום",
    "fire_safety": "מערכות גילוי וכיבוי אש",
    "guarding": "חברת שמירה ואבטחה",
    "transport": "חברת הסעות",
    "equipment_rental": "השכרת ציוד הנדסי ומנופים",
    "industrial_hvac": "מיזוג אוויר תעשייתי וקירור",
}
BIG_MAX_REQUESTS = 72
