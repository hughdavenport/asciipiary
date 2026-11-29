"""Rules for how birds react to each other. Add a rule by writing a function
and putting it in one of the lists at the bottom.

  LANDING_RULES run whenever a bird lands:  rule(world, bird)
  TICK_RULES    run every frame:           rule(world)
"""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .world import Bird, World

ALARM = "!!"


def bossy_bird_chases_others_off(world: "World", lander: "Bird") -> None:
    """A bird landing on a tree (or the wire) chases off less bossy birds of other species there."""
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


def predators_scare_timid_birds(world: "World") -> None:
    """While a predator is on screen, timid birds clear out, away from it."""
    for hawk in world.birds:
        if hawk.species.predator and world.on_screen(hawk):
            for bird in world.birds:
                if bird.species.timid and not bird.is_leaving:
                    world.say(bird, ALARM)
                    bird.leave(away_from=hawk.x)
            return


def flocks_stick_together(world: "World") -> None:
    """When one member of a flock leaves, the rest go with it, the same way."""
    leaving = {b.flock_id: b.exit_side for b in world.birds if b.is_leaving and b.flock_size > 1}
    for bird in world.birds:
        if bird.flock_id in leaving and not bird.is_leaving:
            bird.leave(side=leaving[bird.flock_id])


def bedtime(world: "World") -> None:
    """Birds that aren't about at this time of day drift away (day birds at night, owls by day)."""
    phase = world.clock.phase
    for bird in world.birds:
        if phase not in bird.species.active and not bird.is_leaving:
            if world.rng.random() < BEDTIME_RATE * world.last_dt:
                bird.leave()


BEDTIME_RATE = 0.25  # chance per second that an out-of-hours bird heads home

LANDING_RULES = [bossy_bird_chases_others_off]
TICK_RULES = [predators_scare_timid_birds, flocks_stick_together, bedtime]
