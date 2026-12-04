from datetime import date, timedelta

FLAME_COLORS = {
    3: "#f59e0b",
    7: "#f97316",
    14: "#ef4444",
    30: "#dc2626",
}


def current_streak(dates):
    done = {date.fromisoformat(s) for s in dates}
    day = date.today()
    if day not in done:
        day -= timedelta(days=1)
    streak = 0
    while day in done:
        streak += 1
        day -= timedelta(days=1)
    return streak


def record_streak(dates):
    done = sorted({date.fromisoformat(s) for s in dates})
    best = 0
    streak = 0
    prev = None
    for day in done:
        if prev is not None and (day - prev).days == 1:
            streak += 1
        else:
            streak = 1
        best = max(best, streak)
        prev = day
    return best


def month_percent(habit, dates):
    done = {date.fromisoformat(s) for s in dates}
    today = date.today()
    if habit["freq_type"] == "daily":
        first_day = today.replace(day=1)
        expected = (today - first_day).days + 1
        actual = sum(1 for d in done if d.month == today.month
                     and d.year == today.year)
    else:
        monday = today - timedelta(days=today.weekday())
        expected = habit["freq_target"] or 1
        actual = sum(1 for d in done
                     if monday <= d <= today)
    if expected <= 0:
        return 0
    return min(100, round(actual / expected * 100))


def flame_color(streak):
    if not isinstance(streak, int) or streak < 3:
        return None
    color = None
    for threshold in sorted(FLAME_COLORS):
        if streak >= threshold:
            color = FLAME_COLORS[threshold]
    return color
