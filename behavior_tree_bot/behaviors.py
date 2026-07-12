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


# Attacks the strongest enemy planet in terms of growth rate if a planet is available to take it
def spread_to_strongest_enemy_planet(state):
    if len(state.my_fleets()) >= 1:
        return False
    
    # (1) Find strongest owned planet and strongest enemy planet
    strongest_planet = max(state.my_planets(), key=lambda p: p.num_ships, default=None)
    strongest_enemy_planet = max(state.enemy_planets(), key=lambda p: p.growth_rate, default=None)

    # (2) Check for valid positions
    if not strongest_planet or not strongest_enemy_planet:
        return False

    # (3) Calculate required ships to take the strongest enemy planet
    required_ships = strongest_enemy_planet.num_ships + state.distance(strongest_planet.ID, strongest_enemy_planet.ID) * strongest_enemy_planet.growth_rate + 1

    # (4) Check if enough ships are available one last time before sending the order
    if strongest_planet.num_ships <= required_ships:
        return False

    return issue_order(state, strongest_planet.ID, strongest_enemy_planet.ID, required_ships)

# Checks for the best neutral planet based on the metrics of growth rate, distance, and ship cost for every owned planet. Assigns them orders to attack best neutral
def spread_to_best_neutral_planets(state):
    # (1) Track if any orders were given, since function sends out multiple
    orders_given = False

    # (2) Ignore any actively targeted planets and sort owned planets by strength and build list of available neutrals
    targeted_planet_ids = {fleet.destination_planet for fleet in state.my_fleets()}
    my_planets = sorted(state.my_planets(), key=lambda p: p.num_ships, reverse=True)
    neutral_planets = [planet for planet in state.neutral_planets()
                       if planet.ID not in targeted_planet_ids]

    # (3) Return false if no planets on either side available
    if not my_planets or not neutral_planets:
        return False

    # (4) For every owned planet, find the best neutral planet to assign an order to based on growth rate, distance, and cost for optimal selection
    for my_planet in my_planets:
        if not neutral_planets:
            break
        
        best_target = None
        best_overall = 99999999
        best_cost = 0
        
        for neutral in neutral_planets:
            distance = state.distance(my_planet.ID, neutral.ID)

            cost = int(neutral.num_ships + distance + 1)

            if my_planet.num_ships <= cost:
                continue
            
            score = neutral.growth_rate * 5 - cost - distance
            if score > best_overall:
                best_overall = score
                best_target = neutral
                best_cost = cost
    # (5) If target selected, send out order for that planet after all neutrals traversed for particular owned planet. Return if any orders were given
        if best_target:
            if(issue_order(state, my_planet.ID, best_target.ID, best_cost)):
                neutral_planets.remove(best_target)
                orders_given = True

    return orders_given

# Finds the single highest growth rate neutral and assigns the strongest planet to take it with a safety cushion of 1.5x the number required ships
def take_it_neutral(state):
    if len(state.my_fleets()) >= 1:
        return False

    # (1) Find the strongest owned planet and the highest growth rate neutral planet
    strongest_planet = max(state.my_planets(), key=lambda t: t.num_ships, default=None)
    
    if not strongest_planet:
        return False
    
    target_planet = max(
        (planet for planet in state.neutral_planets() if planet.num_ships < strongest_planet.num_ships / 2),
        key=lambda p: p.growth_rate,
        default=None
    )

    # (2) If no target planet, return False as orders can't be given
    if not target_planet:
        return False

    # (3) Set amounts of ships sent with a buffer of 1.5 for security. Send out order if enough ships present
    ships_required = target_planet.num_ships * 1.5
    if strongest_planet.num_ships <= ships_required:
        return False

    return issue_order(state, strongest_planet.ID, target_planet.ID, ships_required)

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