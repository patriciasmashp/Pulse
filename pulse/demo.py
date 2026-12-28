import random

from .storage import Post
from .threads import places


def demo(end, queries):
    rng = random.Random(27)
    for i, (cat, q) in enumerate(queries):
        for h in range(48):
            rate = (14 if i % 4 == 0 else 6) * (1 - i / 70) * rng.uniform(0.55, 1.35)
            if h < 6:
                rate *= [4.2, 3, 2.4, 1.7, 0.65, 1.1, 1.6][i % 7] * (1.25 - h * 0.08)
            for _ in range(round(rate)):
                geo = rng.choice(list(places) + ["Россия"] * 8 + ["Не определено"] * 3)
                yield Post(
                    end - h * 3600 - 1,
                    cat,
                    q,
                    geo,
                    "demo_" + str(rng.randrange(900)),
                    rng.choice(
                        [
                            f"Кто ещё обсуждает тему «{q}»? Интересно узнать ваш опыт.",
                            f"Разбираемся, почему все говорят про «{q}».",
                            f"Тема дня — {q}. Что изменилось за год?",
                        ]
                    ),
                    "",
                )
