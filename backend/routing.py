# EcoSense BLR - Vehicle Routing Optimisation (CVRP)

import math

from ortools.constraint_solver import (
    pywrapcp,
    routing_enums_pb2
)


DEPOT = {
    "latitude": 12.9716,
    "longitude": 77.5946
}

TRUCK_CAPACITY = 10000
ROAD_FACTOR = 1.35


# Approximate virtual Bengaluru locations for simulation
LOCATIONS = {
    "BIN001": (12.9352, 77.6245),
    "BIN002": (12.9784, 77.6408),
    "BIN003": (12.9698, 77.7500),
    "BIN004": (12.9250, 77.5838),
    "BIN005": (12.9166, 77.6101)
}


def calculate_distance(lat1, lon1, lat2, lon2):
    radius = 6371

    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )

    distance = 2 * radius * math.atan2(
        math.sqrt(a),
        math.sqrt(1 - a)
    )

    return distance * ROAD_FACTOR


def optimize_route(selected_bins):
    if not selected_bins:
        return {
            "message": "No bins require collection",
            "routes": [],
            "total_distance_km": 0,
            "truck_count": 0
        }

    locations = [DEPOT]
    demands = [0]

    for bin_data in selected_bins:
        bin_id = bin_data["bin_id"]

        if bin_id not in LOCATIONS:
            continue

        lat, lon = LOCATIONS[bin_id]

        locations.append({
            "latitude": lat,
            "longitude": lon
        })

        demand = int(bin_data["fill_level"] * 10)
        demands.append(demand)

    if len(locations) == 1:
        return {
            "message": "No valid bin locations found",
            "routes": [],
            "total_distance_km": 0,
            "truck_count": 0
        }

    distance_matrix = []

    for point1 in locations:
        row = []

        for point2 in locations:
            distance = calculate_distance(
                point1["latitude"],
                point1["longitude"],
                point2["latitude"],
                point2["longitude"]
            )

            row.append(int(distance * 1000))

        distance_matrix.append(row)

    number_of_trucks = max(
        1,
        math.ceil(sum(demands) / TRUCK_CAPACITY)
    )

    manager = pywrapcp.RoutingIndexManager(
        len(locations),
        number_of_trucks,
        0
    )

    routing = pywrapcp.RoutingModel(manager)

    def distance_callback(from_index, to_index):
        from_node = manager.IndexToNode(from_index)
        to_node = manager.IndexToNode(to_index)

        return distance_matrix[from_node][to_node]

    distance_index = routing.RegisterTransitCallback(
        distance_callback
    )

    routing.SetArcCostEvaluatorOfAllVehicles(distance_index)

    def demand_callback(from_index):
        node = manager.IndexToNode(from_index)
        return demands[node]

    demand_index = routing.RegisterUnaryTransitCallback(
        demand_callback
    )

    routing.AddDimensionWithVehicleCapacity(
        demand_index,
        0,
        [TRUCK_CAPACITY] * number_of_trucks,
        True,
        "Capacity"
    )

    search_parameters = (
        pywrapcp.DefaultRoutingSearchParameters()
    )

    search_parameters.first_solution_strategy = (
        routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    )

    search_parameters.local_search_metaheuristic = (
        routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    )

    search_parameters.time_limit.seconds = 5

    solution = routing.SolveWithParameters(search_parameters)

    if solution is None:
        return {
            "message": "No feasible route found",
            "routes": [],
            "total_distance_km": 0,
            "truck_count": 0
        }

    routes = []
    total_distance = 0

    for vehicle_id in range(number_of_trucks):
        index = routing.Start(vehicle_id)

        route_bins = ["DEPOT"]
        route_distance = 0
        route_load = 0

        while not routing.IsEnd(index):
            node = manager.IndexToNode(index)

            if node > 0:
                route_bins.append(
                    selected_bins[node - 1]["bin_id"]
                )
                route_load += demands[node]

            previous_index = index

            index = solution.Value(
                routing.NextVar(index)
            )

            route_distance += routing.GetArcCostForVehicle(
                previous_index,
                index,
                vehicle_id
            )

        route_bins.append("DEPOT")

        if len(route_bins) > 2:
            distance_km = round(route_distance / 1000, 2)
            total_distance += distance_km

            routes.append({
                "truck": vehicle_id + 1,
                "route": route_bins,
                "distance_km": distance_km,
                "load_litres": route_load
            })

    return {
        "message": "Route optimisation completed",
        "routes": routes,
        "total_distance_km": round(total_distance, 2),
        "truck_count": len(routes),
        "road_factor": ROAD_FACTOR
    }