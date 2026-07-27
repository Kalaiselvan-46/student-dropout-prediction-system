def suggest(risk, attendance):
    if risk > 70:
        return ["Meet counselor", "Study daily"]
    elif attendance < 75:
        return ["Improve attendance"]
    return ["Good progress"]