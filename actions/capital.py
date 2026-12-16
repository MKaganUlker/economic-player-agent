def allocate_capital(
    player,
    amount,
    asset="stocks"
):

    # Every check comes before any money moves.

    if asset != "stocks":

        return "Unknown asset"


    if amount <= 0:

        return "Invalid amount"


    if amount > player.cash:

        return "Not enough cash"


    player.cash -= amount


    player.investments += amount


    return (
        f"Invested {amount} into stocks"
    )
