# EcoSense BLR - Virtual Smart Bin Simulator

bins = [
    {
        "bin_id": "BIN001",
        "area": "Koramangala",
        "fill_level": 85,
        "status": "Critical"
    },
    {
        "bin_id": "BIN002",
        "area": "Indiranagar",
        "fill_level": 45,
        "status": "Normal"
    },
    {
        "bin_id": "BIN003",
        "area": "Whitefield",
        "fill_level": 72,
        "status": "Warning"
    },
    {
        "bin_id": "BIN004",
        "area": "Jayanagar",
        "fill_level": 30,
        "status": "Normal"
    },
    {
        "bin_id": "BIN005",
        "area": "BTM Layout",
        "fill_level": 95,
        "status": "Critical"
    }
]


def get_all_bins():
    return bins


def get_bin_status(fill_level):
    if fill_level > 80:
        return "Critical"
    elif fill_level >= 70:
        return "Warning"
    return "Normal"


def add_waste(bin_id, amount):
    for bin_data in bins:
        if bin_data["bin_id"] == bin_id:
            bin_data["fill_level"] = min(
                100,
                bin_data["fill_level"] + amount
            )

            bin_data["status"] = get_bin_status(
                bin_data["fill_level"]
            )

            return bin_data

    return None


def empty_bin(bin_id):
    for bin_data in bins:
        if bin_data["bin_id"] == bin_id:
            bin_data["fill_level"] = 0
            bin_data["status"] = "Normal"
            return bin_data

    return None