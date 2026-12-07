# Ground-station-to-satellite reachability model from HoneySat (NDSS 2026).
# Source: github.com/HoneySat/honeysat-api, Sensors/GStoFSCommSensor.py (is_comm_reachable,
# decision, generate_random_noise) and SatellitePersonality.py (THRESHOLD_*, PROBABILITY_*).
# Copyright (c) 2024 the HoneySat authors, MIT License. Reproduced with the same constants and logic;
# only the inputs changed (elevation comes from a precomputed pass instead of a live skyfield query).
import random

# ALTITUDE ANGLE THRESHOLD VALUES IN DEGREES (0 TO 90)  -- SatellitePersonality.py
THRESHOLD_1 = 5
THRESHOLD_2 = 10
THRESHOLD_3 = 45
THRESHOLD_4 = 80
# PACKET SUCCESS PROBABILITIES RELATIVE TO ALTITUDE ANGLE (0.0 TO 1.0)  -- SatellitePersonality.py
PROBABILITY_1 = 0.0   # LESS THAN 0 DEGREES OR BELOW HORIZON
PROBABILITY_2 = 0.0   # BETWEEN 0 AND THRESHOLD 1
PROBABILITY_3 = 0.95  # BETWEEN 1 AND THRESHOLD 2
PROBABILITY_4 = 0.97  # BETWEEN 2 AND THRESHOLD 3
PROBABILITY_5 = 0.98  # BETWEEN 3 AND THRESHOLD 4
PROBABILITY_6 = 0.99  # BETWEEN 4 AND 90 DEGREES (MAX ALTITUDE ANGLE)


def generate_random_noise(min_value=-1.0, max_value=1.0):
    return random.uniform(min_value, max_value)


def decision(probability):
    return random.random() < probability


def reachability(altitude_angle):
    # HoneySat's is_comm_reachable(): returns (probability, is_reachable) for one check.
    threshold_1 = THRESHOLD_1 + generate_random_noise()
    threshold_2 = THRESHOLD_2 + generate_random_noise()
    threshold_3 = THRESHOLD_3 + generate_random_noise()
    threshold_4 = THRESHOLD_4 + generate_random_noise()
    probability, is_reachable = 0.0, False
    if altitude_angle <= 0:
        probability = PROBABILITY_1
    elif 0 < altitude_angle <= threshold_1:
        probability = PROBABILITY_2
        is_reachable = decision(probability)
    elif threshold_1 <= altitude_angle <= threshold_2:
        probability = PROBABILITY_3
        is_reachable = decision(probability)
    elif threshold_2 <= altitude_angle <= threshold_3:
        probability = PROBABILITY_4
        is_reachable = decision(probability)
    elif threshold_3 <= altitude_angle <= threshold_4:
        probability = PROBABILITY_5
        is_reachable = decision(probability)
    elif threshold_4 <= altitude_angle <= 90:
        probability = PROBABILITY_6
        is_reachable = decision(probability)
    return probability, is_reachable
