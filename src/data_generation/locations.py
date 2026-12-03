
import pandas as pd


def generate_locations():

    profiles = [
        ("Andheri", "Commercial", "High"),
        ("Bandra", "Residential", "High"),
        ("Dadar", "Railway Station", "High"),
        ("Borivali", "Residential", "High"),
        ("Malad", "Shopping Mall", "High"),
        ("Goregaon", "Commercial", "High"),
        ("Kurla", "Railway Station", "High"),
        ("Powai", "Commercial", "High"),
        ("Bhandup", "Industrial", "Medium"),
        ("Mulund", "Residential", "Medium"),
        ("Chembur", "Residential", "High"),
        ("Sion", "Hospital", "High"),
        ("Worli", "Commercial", "High"),
        ("Lower Parel", "Shopping Mall", "High"),
        ("Colaba", "Commercial", "High"),
        ("Fort", "Commercial", "High"),
        ("Byculla", "Hospital", "Medium"),
        ("Santacruz", "Airport", "High"),
        ("Vile Parle", "Residential", "High"),
        ("Kandivali", "Residential", "High"),
        ("Dahisar", "Residential", "Medium"),
        ("Wadala", "Industrial", "Medium"),
        ("Matunga", "Residential", "Medium"),
        ("Ghatkopar", "Railway Station", "High"),
        ("Sakinaka", "Industrial", "High")
    ]

    records = []

    for location_id, profile in enumerate(profiles, start=1):

        area, location_type, density = profile

        records.append({
            "location_id": location_id,
            "city": "Mumbai",
            "state": "Maharashtra",
            "area_name": area,
            "pin_code": None,
            "location_type": location_type,
            "latitude": None,
            "longitude": None,
            "population_density": density
        })

    return pd.DataFrame(records)
