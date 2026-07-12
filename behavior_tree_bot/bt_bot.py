#!/usr/bin/env python
#

"""
// There is already a basic strategy in place here. You can use it as a
// starting point, or you can throw it out entirely and replace it with your
// own.
"""
import logging, traceback, sys, os, inspect
logging.basicConfig(filename=__file__[:-3] +'.log', filemode='w', level=logging.DEBUG)
currentdir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
parentdir = os.path.dirname(currentdir)
sys.path.append(parentdir)

from behavior_tree_bot.behaviors import *
from behavior_tree_bot.checks import *
from behavior_tree_bot.bt_nodes import Selector, Sequence, Action, Check

from planet_wars import PlanetWars, finish_turn


# You have to improve this tree or create an entire new one that is capable
# of winning against all the 5 opponent bots
def setup_behavior_tree():

    root = Selector(name="High Level Strategy")

    slow_enemy_sequence = Sequence(name="Take Highest Growth Enemy")
    slow_enemy_check = Check(lambda state: have_planet_arbitrarily_large_as_enemy_planet(state, 1.2))
    slow_enemy_check2 = Check(have_largest_fleet)
    slow_enemy_attack = Action(spread_to_strongest_enemy_planet)
    slow_enemy_sequence.child_nodes = [slow_enemy_check, slow_enemy_check2, slow_enemy_attack]

    high_value_neutral_sequence = Sequence(name="Take Highest Growth Neutral")
    value_check = Check(have_planet_twice_as_large_as_some_neutral_planet)
    value_check2 = Check(have_largest_fleet)
    high_value_attack = Action(take_it_neutral)
    high_value_neutral_sequence.child_nodes = [value_check, high_value_attack]

    vulnerable_attack_sequence = Sequence(name="Mass Attack Enemies")
    vulnerable_check = Check(
    lambda state: have_planet_arbitrarily_large_as_enemy_planet(state, 1))
    vulnerable_attack = Action(attack_planets)
    vulnerable_attack_sequence.child_nodes = [vulnerable_check, vulnerable_attack]

    spread_sequence = Sequence(name="Take Most Efficient Neutrals")
    spread_check = Check(if_neutral_planet_available)
    spread_check2 = Check(have_largest_fleet)
    spread_attack = Action(spread_to_best_neutral_planets)
    spread_sequence.child_nodes = [spread_check, spread_check2, spread_attack]

    defense_sequence = Sequence(name="Defense")
    defense_check = Check(need_defending)
    defense_action = Action(defend_valuables)
    defense_sequence.child_nodes = [defense_check, defense_action]

    aggressive_sequence = Sequence(name="Aggressive")
    aggressive_check = Check(need_aggro)
    aggressive_check2 = Check(have_largest_fleet)
    aggressive_action = Action(aggressive_spread)
    aggressive_sequence.child_nodes = [aggressive_check, aggressive_check2, aggressive_action]

    # General strategy is to make sure enemy doesn't have high growth planets, attack if safe, then prioritize high growth neutrals and defend if necessary.
    root.child_nodes = [
        slow_enemy_sequence,
        aggressive_sequence,
        spread_sequence,
        high_value_neutral_sequence,
        vulnerable_attack_sequence,
        defense_sequence,
    ]
    return root

# You don't need to change this function
def do_turn(state):
    behavior_tree.execute(planet_wars)

if __name__ == '__main__':
    logging.basicConfig(filename=__file__[:-3] + '.log', filemode='w', level=logging.DEBUG)

    behavior_tree = setup_behavior_tree()
    try:
        map_data = ''
        while True:
            current_line = input()
            if len(current_line) >= 2 and current_line.startswith("go"):
                planet_wars = PlanetWars(map_data)
                do_turn(planet_wars)
                finish_turn()
                map_data = ''
            else:
                map_data += current_line + '\n'

    except KeyboardInterrupt:
        print('ctrl-c, leaving ...')
    except Exception:
        traceback.print_exc(file=sys.stdout)
        logging.exception("Error in bot.")
