# Shop

## Dane

* https://python3.info/_static/shop.db

## Zadanie

Wykorzystując dane z powyższego pliku, odpowiedz na pytania:

1. Na jaką łączną kwotę dokonały zamówień wszystkie kobiety?
2. Który produkt był najczęściej kupowany i ile razy?
3. Który kraj ma najwięcej zamówień i jaka jest ich łączna kwota?
4. Który kraj ma najwyższą łączną kwotę zamówień i ile wynosi ta kwota?
5. Jak ma na imię i nazwisko osoba, kóra zapłaciła najwięcej i jaka była to kwota?
6. Jak ma na imię i nazwisko osoba, która dokonała najwięcej zamówień i ile ich było?

## Odpowiedzi

Kwoty obliczono jako sumę cen produktów przypisanych do zamówień. Kraj zamówienia
określono na podstawie adresu wysyłkowego.

1. Kobiety złożyły zamówienia na łączną kwotę **10 645,68**.
2. Najczęściej kupowano produkt **Romeo** — **6 razy**.
3. Najwięcej zamówień złożono z **USA**: **21 zamówień** o łącznej wartości **15 687,01**.
4. Najwyższa łączna wartość zamówień przypada na **USA** i wynosi **15 687,01**.
5. Najwięcej wydała **Beth Johanssen** — **9 427,79**.
6. Najwięcej zamówień złożyła **Beth Johanssen** — **11**.

Wyniki można ponownie obliczyć, uruchamiając `main.py`; skrypt pobiera bazę
za pomocą `urllib` i wykonuje zapytania przez `sqlite3`.
