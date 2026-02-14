"""SM-2 Spaced Repetition algorithm for vocabulary flashcards."""

from datetime import date, timedelta
from dataclasses import dataclass


@dataclass
class SM2Result:
    ease_factor: float
    interval: int       # days
    repetitions: int
    next_review: date
    status: str         # new | learning | review | learned


# Rating → SM-2 quality mapping
_QUALITY = {1: 0, 2: 3, 3: 4, 4: 5}


def sm2_review(
    rating: int,
    ease_factor: float = 2.5,
    interval: int = 0,
    repetitions: int = 0,
) -> SM2Result:
    """
    Apply SM-2 algorithm for a review rating.

    Args:
        rating: 1=Again, 2=Hard, 3=Good, 4=Easy
        ease_factor: current easiness factor (min 1.3, default 2.5)
        interval: current interval in days
        repetitions: consecutive correct answers

    Returns:
        SM2Result with updated spaced repetition parameters.
    """
    q = _QUALITY[rating]

    # Update ease factor
    new_ef = ease_factor + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))
    new_ef = max(1.3, round(new_ef, 2))

    if q < 3:
        # Failed: reset
        new_reps = 0
        new_interval = 1
        status = "learning"
    else:
        new_reps = repetitions + 1
        if new_reps == 1:
            new_interval = 1
            status = "learning"
        elif new_reps == 2:
            new_interval = 6
            status = "review"
        else:
            new_interval = max(1, round(interval * new_ef))
            status = "review" if new_interval < 21 else "learned"

    return SM2Result(
        ease_factor=new_ef,
        interval=new_interval,
        repetitions=new_reps,
        next_review=date.today() + timedelta(days=new_interval),
        status=status,
    )
