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
        return False
    else:
        distance = state.distance(strongest_planet.ID, weakest_planet.ID)
        required_ships = int(weakest_planet.num_ships + distance * weakest_planet.growth_rate) + 1

        if strongest_planet.num_ships <= required_ships:
            return False

        return issue_order(state, strongest_planet.ID, weakest_planet.ID, required_ships)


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
        distance = state.distance(strongest_planet.ID, weakest_planet.ID)
        required_ships = int(weakest_planet.num_ships + distance * weakest_planet.growth_rate) + 1

        if strongest_planet.num_ships <= required_ships:
            return False
        # (4) Send half the ships from my strongest planet to the weakest enemy planet.
        return issue_order(state, strongest_planet.ID, weakest_planet.ID, required_ships)

# Goes through sorted planets (by strength) and assigns the next weakest enemy planet to it as a target with growth rate considered (I think)
def attack_planets(state):
    my_planets = iter(sorted(state.my_planets(), key=lambda p: p.num_ships))
    targeted_planet_ids = {fleet.destination_planet for fleet in state.my_fleets()}
    enemy_planets = [planet for planet in state.enemy_planets()
                      if planet.ID not in targeted_planet_ids]
    
    enemy_planets.sort(key=lambda p: p.num_ships)
    
    my_planets = sorted(state.my_planets(), key=lambda p: p.num_ships)

    enemy_planets = [planet for planet in state.enemy_planets()
                      if not any(fleet.destination_planet == planet.ID for fleet in state.my_fleets())]
    enemy_planets.sort(key=lambda p: p.num_ships)

    if not my_planets or not enemy_planets:
        return

    #i is the index of my_planets and j is the index of enemy_planets; weakest->strongest
    i = 0
    j = 0

    #
    while i < len(my_planets) and j < len(enemy_planets):
        my_planet = my_planets[i]
        target_planet = enemy_planets[j]

        required_ships = int(target_planet.num_ships + \
                             state.distance(my_planet.ID, target_planet.ID) * target_planet.growth_rate) + 1

        #if my_planet can afford required_ships, issue order and advance i and j
        if my_planet.num_ships > required_ships:
            issue_order(state, my_planet.ID, target_planet.ID, required_ships)
            i += 1
            j += 1
        else:
            i += 1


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
        required_ships = target.num_ships * 1.2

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

#defend, sends ships from stronger planets to weaker ones
def defend(state):
    my_planets = [planet for planet in state.my_planets()]
    if not my_planets:
        return

    #returns number of ships, growth rate, and incoming friendly fleets, how strong we are rn considering growth rate
    def projected_strength(p):
        enemy_arrivals = [fleet.turns_remaining for fleet in state.enemy_fleets() if fleet.destination_planet == p.ID]
        #finds earliest enemy arrival time (T) 
        T = min(enemy_arrivals) if enemy_arrivals else 0

        #count of friendly/enemy fleets incoming
        friendly_incoming = sum(fleet.num_ships for fleet in state.my_fleets() if fleet.destination_planet == p.ID and fleet.turns_remaining <= T)
        enemy_incoming = sum(fleet.num_ships for fleet in state.enemy_fleets() if fleet.destination_planet == p.ID and fleet.turns_remaining <= T)

        #growth rate
        growth = p.growth_rate * T

        return p.num_ships + growth + friendly_incoming - enemy_incoming

    #count of all current ships
    current_ships = {p.ID: p.num_ships for p in my_planets}

    #average projected strength
    avg = sum(projected_strength(planet) for planet in my_planets) / len(my_planets)

    #if planet is stronger than avg then they are strong and vice versa
    weak_planets = [planet for planet in my_planets if projected_strength(planet) < avg]
    strong_planets = [planet for planet in my_planets if projected_strength(planet) > avg]

    if (not weak_planets) or (not strong_planets):
        return

    #sort the planets by strength, weak ascending, strong descending
    weak_planets = iter(sorted(weak_planets, key=projected_strength))
    strong_planets = iter(sorted(strong_planets, key=projected_strength, reverse=True))

    for weak_planets, strong_planets in zip(weak_planets, strong_planets):
        weak_planet = next(weak_planets)
        strong_planet = next(strong_planets)
        while True:
            #needs of weak planet and haves of strong planets
            need = max(0, int(avg - projected_strength(weak_planet)))
            have = max(0, int(projected_strength(strong_planet) - avg))

            #local ship tracking so we never send more than available
            available = current_ships.get(strong_planet.ID, strong_planet.num_ships)
            send = 0
            #if ships are needed send the min to helps
            if need > 0:
                send = min(available, have, need)
            else:
                send = min(available, have)
            #if sending 
            if send > 0:
                if issue_order(state, strong_planet.ID, weak_planet.ID, send):
                    #subtract available ships to update current ships for the strong planet
                    current_ships[strong_planet.ID] = available - send
                else:
                    current_ships[strong_planet.ID] = 0

            if have >= need > 0:
                weak_planet = next(weak_planets)
            elif have > 0:
                strong_planet = next(strong_planets)
            else:
                strong_planet = next(strong_planets)


def aggressive_spread(state):
    orders_given = False

    #sorted list of neutral planets excluding ones already targeted 
    targeted_planet_ids = {fleet.destination_planet for fleet in state.my_fleets()}
    neutral_planets = [planet for planet in state.neutral_planets() if planet.ID not in targeted_planet_ids]
    neutral_planets.sort(key=lambda p: p.num_ships)

    my_planets = sorted(state.my_planets(), key=lambda p: p.num_ships)
    if not my_planets or not neutral_planets:
        return False

    for my_planet in my_planets:
        if not neutral_planets:
            break
        
        #choose a neutral planet (weakest)
        target = neutral_planets[0]
        #get distance between target and my planet
        distance = state.distance(my_planet.ID, target.ID)
        #get required ships accountig for distance and growth rate + 1
        required_ships = int(target.num_ships * 1.5 + distance * target.growth_rate) + 1

        #if number of required ships met, issue order and remove target from list
        if my_planet.num_ships > required_ships and issue_order(state, my_planet.ID, target.ID, required_ships):
            neutral_planets.remove(target)
            orders_given = True

    return orders_given

#defends bigger planets, takes into account the growth rate of the planets, 
def defend_valuables(state):
    my_planets = list(state.my_planets())
    if not my_planets:
        return False
    
    #computes strength when enemey fleet arrives
    def projected_strength(p):
        #find enemy fleets heading to a planet
        enemy_fleets = [f for f in state.enemy_fleets() if f.destination_planet == p.ID]
        if not enemy_fleets:
            return p.num_ships
        
        #finds earliest enemy arrival time (T) 
        T = min(f.turns_remaining for f in enemy_fleets)

        friendly_incoming = sum(f.num_ships for f in state.my_fleets() if f.destination_planet == p.ID and f.turns_remaining <= T)
        enemy_incoming = sum(f.num_ships for f in enemy_fleets if f.turns_remaining <= T)

        #growth rate 
        growth = p.growth_rate * T

        #calculates the strength of my planet
        return p.num_ships + growth + friendly_incoming - enemy_incoming
    
    #sorts planets that have <= 0 of projected strength
    under_threat = [p for p in my_planets if projected_strength(p) <= 0]
    under_threat.sort(key=lambda p: p.growth_rate, reverse=True)

    #sorts planets that have large projected strength
    safe_planets = [p for p in my_planets if projected_strength(p) > 10]
    safe_planets.sort(key=lambda p: p.num_ships, reverse=True)

    orders_given = False

    for weak_planet in under_threat:
        #ships needed to keep planet
        need = abs(int(projected_strength(weak_planet))) + 5

        for strong_planet in safe_planets:
            if need <= 0:
                break
            #how many ships can safe planets spare
            available = int(projected_strength(strong_planet)) - 10

            if available > 0:
                #send min needed
                send = min(available, need)

                if issue_order(state, strong_planet.ID, weak_planet.ID, send):
                    #subtract sent from need
                    need -= send
                    orders_given = True

    return orders_given