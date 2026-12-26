def estimate_probabilities_setup_count(sample_size: int):
    if sample_size < 30:
        return None, "INSUFFICIENT DATA FOR RELIABLE PROBABILITY ESTIMATION."
    return None, "Historical model not trained"
