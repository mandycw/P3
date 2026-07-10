

def if_neutral_planet_available(state):
    return any(state.neutral_planets())


def have_largest_fleet(state):
    return sum(planet.num_ships for planet in state.my_planets()) \
             + sum(fleet.num_ships for fleet in state.my_fleets()) \
           > sum(planet.num_ships for planet in state.enemy_planets()) \
             + sum(fleet.num_ships for fleet in state.enemy_fleets())

# If you can grab a enemy planet, go for it
def have_planet_twice_as_large_as_some_enemy_planet(state):
    return any(my_planet.num_ships > 2 * enemy_planet.num_ships
               for my_planet in state.my_planets()
               for enemy_planet in state.enemy_planets())

# If you can grab a neutral planet, go for it (use behavior take_it_neutral)
def have_planet_twice_as_large_as_some_neutral_planet(state):
    return any(my_planet.num_ships > 2 * neutral_planet.num_ships
               for my_planet in state.my_planets()
               for neutral_planet in state.neutral_planets())