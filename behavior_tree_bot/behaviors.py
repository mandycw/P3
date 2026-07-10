import sys
sys.path.insert(0, '../')
from planet_wars import issue_order


def attack_weakest_enemy_planet(state):
    # (1) If we currently have a fleet in flight, abort plan.
    if len(state.my_fleets()) >= 1:
        return False

    # (2) Find my strongest planet.
    strongest_planet = max(state.my_planets(), key=lambda t: t.num_ships, default=None)

    # (3) Find the weakest enemy planet.
    weakest_planet = min(state.enemy_planets(), key=lambda t: t.num_ships, default=None)

    if not strongest_planet or not weakest_planet:
        # No legal source or destination
        return False
    else:
        # (4) Send half the ships from my strongest planet to the weakest enemy planet.
        return issue_order(state, strongest_planet.ID, weakest_planet.ID, strongest_planet.num_ships)


def spread_to_weakest_neutral_planet(state):
    # (1) If we currently have a fleet in flight, just do nothing.
    if len(state.my_fleets()) >= 1:
        return False

    # (2) Find my strongest planet.
    strongest_planet = max(state.my_planets(), key=lambda p: p.num_ships, default=None)

    # (3) Find the weakest neutral planet.
    weakest_planet = min(state.neutral_planets(), key=lambda p: p.num_ships, default=None)

    if not strongest_planet or not weakest_planet:
        # No legal source or destination
        return False
    else:
        # (4) Send half the ships from my strongest planet to the weakest enemy planet.
        return issue_order(state, strongest_planet.ID, weakest_planet.ID, strongest_planet.num_ships)

#spread to multiple neutrals
def spread_to_multiple_neutrals(state):
    my_planets = iter(sorted(state.my_planets(), key=lambda p: p.num_ships))
    neutral_planets = [planet for planet in state.neutral_planets()
                      if not any(fleet.destination_planet == planet.ID for fleet in state.my_fleets())]
    neutral_planets.sort(key=lambda p: p.num_ships)
    target_planets = iter(neutral_planets)
    try:
        my_planet = next(my_planets)
        target_planet = next(target_planets)
        while True:
            required_ships = target_planet.num_ships + 1

            if my_planet.num_ships > required_ships:
                issue_order(state, my_planet.ID, target_planet.ID, required_ships)
                my_planet = next(my_planets)
                target_planet = next(target_planets)
            else:
                my_planet = next(my_planets)

    except StopIteration:
        return

# Goes through sorted planets (by strength) and assigns the next weakest enemy planet to it as a target with growth rate considered (I think)
def attack_planets(state):
    my_planets = iter(sorted(state.my_planets(), key=lambda p: p.num_ships))

    enemy_planets = [planet for planet in state.enemy_planets()
                      if not any(fleet.destination_planet == planet.ID for fleet in state.my_fleets())]
    enemy_planets.sort(key=lambda p: p.num_ships)

    target_planets = iter(enemy_planets)

    try:
        my_planet = next(my_planets)
        target_planet = next(target_planets)
        while True:
            required_ships = target_planet.num_ships + \
                                 state.distance(my_planet.ID, target_planet.ID) * target_planet.growth_rate + 1

            if my_planet.num_ships > required_ships:
                issue_order(state, my_planet.ID, target_planet.ID, required_ships)
                my_planet = next(my_planets)
                target_planet = next(target_planets)
            else:
                my_planet = next(my_planets)

    except StopIteration:
        return
    
# Spread to strongest enemy planet, using players strongest planet
def spread_to_strongest_enemy_planet(state):
    # If fleet already busy something, return failure
    if len(state.my_fleets()) >= 1:
        return False

    # Grab the strongest player planet from the current state
    strongest_planet = max(state.my_planets(), key=lambda p: p.num_ships, default=None)

    # Grab the strongest enemy planet from the current state
    strongest_enemy_planet = max(state.enemy_planets(), key=lambda p: p.num_ships, default=None)

    # If somehow no valid target, return failure
    if not strongest_planet or not strongest_enemy_planet:
        return False

    # Consider enemy gets bigger, so consider how many ACTUAL ships needed
    sent_ships = strongest_enemy_planet.num_ships + \
        state.distance(strongest_planet.ID, strongest_enemy_planet.ID) * strongest_enemy_planet.growth_rate + 1

    if strongest_planet.num_ships <= sent_ships:
        return False

    return issue_order(state, strongest_planet.ID, strongest_enemy_planet.ID, sent_ships)

# Spreads to the nearest neutral planet
def spread_to_nearest_neutral_planet(state):
    # Keep track of whether orders were given
    orders_given = False

    # Ignore neutral planets that already have one of our fleets headed there.
    targeted_planet_ids = {fleet.destination_planet for fleet in state.my_fleets()}

    # Use stronger planets first so nearest grabs are more likely to succeed.
    my_planets = sorted(state.my_planets(), key=lambda p: p.num_ships, reverse=True)
    neutral_planets = [planet for planet in state.neutral_planets()
                       if planet.ID not in targeted_planet_ids]

    if not my_planets or not neutral_planets:
        return False

    # For each of our planets, take the nearest neutral we can actually afford.
    for my_planet in my_planets:
        if not neutral_planets:
            break

        target = min(neutral_planets, key=lambda p: state.distance(my_planet.ID, p.ID))
        required_ships = target.num_ships + 1

        if my_planet.num_ships > required_ships and issue_order(state, my_planet.ID, target.ID, required_ships):
            neutral_planets.remove(target)
            orders_given = True

    # Return whether or not orders were given and taken successfully
    return orders_given

# Takes the strongest planet and sends its ships to the the highest value neutral planet that is less than half the value of the strongest planet
def take_it_neutral(state):
    if len(state.my_fleets()) >= 1:
        return False

    # Find my strongest planet
    strongest_planet = max(state.my_planets(), key=lambda t: t.num_ships, default=None)
    if not strongest_planet:
        return False

    # Find the max value neutral planet that is less than half the value of the strongest planet
    target_planet = max(
        (planet for planet in state.neutral_planets() if planet.num_ships < strongest_planet.num_ships / 2),
        key=lambda p: p.num_ships,
        default=None
    )

    # If no target found return false
    if not target_planet:
        return False

    # Calculate the number of ships needed to take the neutral planet (with some buffer for security)
    ships_sent = target_planet.num_ships + (target_planet.num_ships / 2)
    if strongest_planet.num_ships <= ships_sent:
        return False

    # Check if the ships sent is greater than available, if it is cancel order, else send it
    return issue_order(state, strongest_planet.ID, target_planet.ID, ships_sent)