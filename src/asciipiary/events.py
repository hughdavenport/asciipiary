"""Rules for how bees react to each other. Add a rule by writing a function
and putting it in one of the lists at the bottom.

  LANDING_RULES run whenever a bee lands:  rule(world, bee)
  TICK_RULES    run every frame:           rule(world)
"""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .world import Bee, World

ALARM = "!!"


def bossy_bee_chases_others_off(world: "World", lander: "Bee") -> None:
    """A bee landing on a tree (or the wire) chases off less bossy bees of other species there."""
    if lander.perch is None:
        return
    for other in world.perched():
        if (
            other is not lander
            and other.perch is not None
            and other.perch.group == lander.perch.group
            and other.species.name != lander.species.name
            and other.species.bossiness < lander.species.bossiness
        ):
            world.say(other, ALARM)
            other.leave(away_from=lander.x)


def predators_scare_timid_bees(world: "World") -> None:
    """While a predator is on screen, timid bees clear out, away from it."""
    for hawk in world.bees:
        if hawk.species.predator and world.on_screen(hawk):
            for bee in world.bees:
                if bee.species.timid and not bee.is_leaving:
                    world.say(bee, ALARM)
                    bee.leave(away_from=hawk.x)
            return


def flocks_stick_together(world: "World") -> None:
    """When one member of a flock leaves, the rest go with it, the same way."""
    leaving = {b.flock_id: b.exit_side for b in world.bees if b.is_leaving and b.flock_size > 1}
    for bee in world.bees:
        if bee.flock_id in leaving and not bee.is_leaving:
            bee.leave(side=leaving[bee.flock_id])


def bedtime(world: "World") -> None:
    """Bees that aren't about at this time of day drift away (day bees at night, owls by day)."""
    phase = world.clock.phase
    for bee in world.bees:
        if phase not in bee.species.active and not bee.is_leaving:
            if world.rng.random() < BEDTIME_RATE * world.last_dt:
                bee.leave()


BEDTIME_RATE = 0.25  # chance per second that an out-of-hours bee heads home

LANDING_RULES = [bossy_bee_chases_others_off]
TICK_RULES = [predators_scare_timid_bees, flocks_stick_together, bedtime]
