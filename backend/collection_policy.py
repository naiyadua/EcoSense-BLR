# EcoSense BLR - Smart Waste Collection Policies


def select_bins(bins, policy, day=0):
    selected_bins = []

    for bin_data in bins:
        fill = bin_data["fill_level"]

        if policy == "Fixed Daily":
            collect = True

        elif policy == "Alternate Day":
            collect = day % 2 == 0

        elif policy == "Threshold":
            collect = fill >= 70

        elif policy == "Forecast Based":
            from backend.forecasting import forecast_fill_level

            prediction = forecast_fill_level(fill)

            collect = (
                prediction["forecast_24h"]["MLP"] >= 90
            )

        else:
            raise ValueError("Invalid collection policy")

        if collect:
            selected_bins.append(bin_data)

    return selected_bins


def compare_policies(bins, day=0):
    policies = [
        "Fixed Daily",
        "Alternate Day",
        "Threshold",
        "Forecast Based"
    ]

    results = {}

    for policy in policies:
        selected = select_bins(bins, policy, day)

        results[policy] = {
            "selected_count": len(selected),
            "selected_bins": [
                bin_data["bin_id"]
                for bin_data in selected
            ]
        }

    return results