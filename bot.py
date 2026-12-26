"""Негамакс для підказок і гри з комп’ютером."""

import random

from contracts import check, contract

from game import RULES


@contract(position="position_ok", returns="game_step")
def choose(position):
    options = RULES.legal(position)
    check("required", bool(options))
    budget = 240

    def value(p, depth, alpha, beta):
        nonlocal budget
        budget -= 1
        moves = RULES.legal(p)
        if not moves:
            return 1000 + depth
        if budget <= 0 or (depth <= 0 and p.forced is None):
            return sum((-10 if v * p.side > 0 else 10) for v in p.board if v) - min(8, len(moves))
        best = -10000
        for m in moves:
            child = RULES.apply(p, m)
            if child.side == p.side:
                score = value(child, depth, alpha, beta)
            else:
                score = -value(child, depth - 1, -beta, -alpha)
            best = max(best, score)
            alpha = max(alpha, score)
            if alpha >= beta or budget <= 0:
                break
        return best

    def rank(m):
        child = RULES.apply(position, m)
        sign = 1 if child.side == position.side else -1
        return sign * value(child, 2 if sign == 1 else 1, -10000, 10000)

    result = max(random.sample(options, len(options)), key=rank)
    check("required", result in options)
    return result
