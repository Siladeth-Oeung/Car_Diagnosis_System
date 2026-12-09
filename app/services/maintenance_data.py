"""Ford Ranger 2.0L 4x4 AT Raptor basic periodic maintenance schedule."""

KM = [10000, 20000, 30000, 40000, 50000, 60000, 70000, 80000, 90000, 100000]
MONTHS = [12, 24, 36, 48, 60, 72, 84, 96, 108, 120]

SCHEDULE = {
    "title": "Ford Ranger 2.0L 4x4 AT - Raptor Basic Periodic Maintenance Schedule",
    "km": KM,
    "months": MONTHS,
    "items": [
        {"name": "Fully Synthetic Engine Oil", "capacity": "7 liters", "at": KM},
        {"name": "Oil filter", "capacity": "1 piece", "at": KM},
        {"name": "Drain Plug Washer", "capacity": "1 piece", "at": KM},
        {"name": "Pollen Filter", "capacity": "1 piece", "at": [20000, 40000, 60000, 80000, 100000]},
        {"name": "Fuel filter", "capacity": "1 piece", "at": [30000, 60000, 90000]},
        {"name": "Brake Fluid", "capacity": "1 bottle", "at": [30000, 60000, 90000]},
        {"name": "Induction air filter", "capacity": "1 piece", "at": [40000, 80000]},
        {"name": "Engine Coolant (50:50)", "capacity": "2 bottles", "at": [60000, 90000]},
        {"name": "Timing Belt", "capacity": "1 piece", "at": [100000]},
        {"name": "Tensioner", "capacity": "1 piece", "at": [100000]},
        {"name": "Miscellaneous Fee", "capacity": "", "at": KM},
    ],
    "atf_note": "Automatic Transmission Fluid: replaced every 200,000 km.",
    "prices": {
        "label": "Total parts and labor price incl. VAT (Philippines listing, PHP)",
        "values": [4770, 8130, 11910, 11230, 6130, 18950, 6130, 11230, 16950, 14830],
    },
    "notes": [
        "With normal vehicle use.",
        "Additional parts such as tires, batteries, brake pads and wiper blades may be recommended by your Service Advisor and are charged separately.",
        "Prices may change without prior notice. Beginning at MY2019.",
        "This schedule comes from a Ford Philippines listing. Confirm intervals and prices with RMA Cambodia.",
    ],
}