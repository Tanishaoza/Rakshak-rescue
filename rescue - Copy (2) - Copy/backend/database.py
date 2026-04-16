"""
In-memory database (swap with PostgreSQL in production).
Seed data: 3 rescue teams, 2 field workers.
"""

db = {
    "alerts": {},  # alert_id -> alert dict

    "teams": {
        "TEAM001": {
            "team_id": "TEAM001",
            "name": "Alpha Rescue",
            "members": 4,
            "status": "available",       # available | assigned | en_route
            "latitude": 19.2183,
            "longitude": 72.9781,
            "phone": "+919876500001",
            "device_token": "expo_token_alpha",
        },
        "TEAM002": {
            "team_id": "TEAM002",
            "name": "Bravo Rescue",
            "members": 3,
            "status": "available",
            "latitude": 19.2350,
            "longitude": 72.9900,
            "phone": "+919876500002",
            "device_token": "expo_token_bravo",
        },
        "TEAM003": {
            "team_id": "TEAM003",
            "name": "Charlie Rescue",
            "members": 5,
            "status": "available",
            "latitude": 19.2000,
            "longitude": 72.9600,
            "phone": "+919876500003",
            "device_token": "expo_token_charlie",
        },
    },

    "workers": {
        "W001": {
            "worker_id": "W001",
            "name": "Ravi Sharma",
            "phone": "+919876000011",
            "latitude": 19.2200,
            "longitude": 72.9800,
            "available": True,
            "device_token": "expo_token_ravi",
        },
        "W002": {
            "worker_id": "W002",
            "name": "Priya Desai",
            "phone": "+919876000022",
            "latitude": 19.2250,
            "longitude": 72.9750,
            "available": True,
            "device_token": "expo_token_priya",
        },
    },
}