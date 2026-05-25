def get_status(
    is_alive,
    loss_duration,
    yellow_threshold,
    red_threshold
):

    if is_alive:
        return "GREEN"

    if loss_duration < yellow_threshold:
        return "GREEN"

    elif loss_duration < red_threshold:
        return "YELLOW"

    else:
        return "RED"