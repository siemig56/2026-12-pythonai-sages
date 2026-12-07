from calendar import monthrange
from datetime import datetime, timezone


start = datetime(1961, 4, 12, 6, 7, tzinfo=timezone.utc)
end = datetime(1969, 7, 21, 2, 56, 15, tzinfo=timezone.utc)


def add_months(value, months):
    month_index = value.month - 1 + months
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    day = min(value.day, monthrange(year, month)[1])
    return value.replace(year=year, month=month, day=day)


cursor = start
years = 0
while add_months(cursor, (years + 1) * 12) <= end:
    years += 1
cursor = add_months(cursor, years * 12)

months = 0
while add_months(cursor, months + 1) <= end:
    months += 1
cursor = add_months(cursor, months)

remaining = end - cursor
days = remaining.days
hours, remainder = divmod(remaining.seconds, 60 * 60)
minutes, seconds = divmod(remainder, 60)

print(f"Lata: {years}")
print(f"Miesiące: {months}")
print(f"Dni: {days}")
print(f"Godziny: {hours}")
print(f"Minuty: {minutes}")
print(f"Sekundy: {seconds}")