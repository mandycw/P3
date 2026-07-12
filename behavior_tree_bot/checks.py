

def if_neutral_planet_available(state):
    return any(state.neutral_planets())


def have_largest_fleet(state):
    return sum(planet.num_ships for planet in state.my_planets()) \
             + sum(fleet.num_ships for fleet in state.my_fleets()) \
           > sum(planet.num_ships for planet in state.enemy_planets()) \
             + sum(fleet.num_ships for fleet in state.enemy_fleets())

# If you can grab a enemy planet, go for it
def have_planet_arbitrarily_large_as_enemy_planet(state, multiplier):
    return any(
        my_planet.num_ships >
        ((enemy_planet.num_ships + state.distance(my_planet.ID, enemy_planet.ID) * enemy_planet.growth_rate + 1) * multiplier )
        for my_planet in state.my_planets()
        for enemy_planet in state.enemy_planets())

# If you can grab a neutral planet, go for it (use behavior take_it_neutral)
def have_planet_twice_as_large_as_some_neutral_planet(state):
    return any(
        my_planet.num_ships > 2 * neutral_planet.num_ships
        for my_planet in state.my_planets()
        for neutral_planet in state.neutral_planets())

def need_defending(state):
    for my_planet in state.my_planets():
        enemy_incoming = sum(fleet.num_ships for fleet in state.enemy_fleets() if fleet.destination_planet == my_planet.ID)
        friendly_incoming = sum(fleet.num_ships for fleet in state.my_fleets() if fleet.destination_planet == my_planet.ID)

        if my_planet.num_ships + friendly_incoming < enemy_incoming + 1:
            return True

    return False

def need_aggro(state):

    if need_defending(state):
        return False

    # total number of ships for everybody
    my_total = sum(p.num_ships for p in state.my_planets()) + sum(f.num_ships for f in state.my_fleets())
    enemy_total = sum(p.num_ships for p in state.enemy_planets()) + sum(f.num_ships for f in state.enemy_fleets())

    if enemy_total == 0:
        return False

    # for now requires a 20% lead to return true
    advantage_ratio = 1.2
    # require this amount of more ships regardless of ratio
    min_advantage = 10

    if my_total >= enemy_total * advantage_ratio:
        return True

    if my_total - enemy_total >= min_advantage:
        return True

    return False
