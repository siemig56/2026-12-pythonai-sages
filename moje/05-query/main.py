import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen


DATABASE_URL = "https://python3.info/_static/shop.db"


def main():
    with TemporaryDirectory() as directory:
        database_path = Path(directory) / "shop.db"
        with urlopen(DATABASE_URL, timeout=30) as response:
            database_path.write_bytes(response.read())

        with closing(sqlite3.connect(database_path)) as connection:
            women_total = connection.execute(
                """
                SELECT SUM(products.price)
                FROM orders
                JOIN users ON users.id = orders.user_id
                JOIN products ON products.id = orders.product_id
                WHERE users.gender = 'female'
                """
            ).fetchone()[0]
            top_product = connection.execute(
                """
                SELECT products.name, COUNT(*) AS purchases
                FROM orders
                JOIN products ON products.id = orders.product_id
                GROUP BY products.id, products.name
                ORDER BY purchases DESC, products.name
                LIMIT 1
                """
            ).fetchone()
            country_most_orders = connection.execute(
                """
                SELECT addresses.country, COUNT(*) AS order_count,
                       SUM(products.price) AS total
                FROM orders
                JOIN products ON products.id = orders.product_id
                JOIN addresses ON addresses.user_id = orders.user_id
                    AND addresses.type = 'shipment'
                GROUP BY addresses.country
                ORDER BY order_count DESC, addresses.country
                LIMIT 1
                """
            ).fetchone()
            country_highest_total = connection.execute(
                """
                SELECT addresses.country, SUM(products.price) AS total
                FROM orders
                JOIN products ON products.id = orders.product_id
                JOIN addresses ON addresses.user_id = orders.user_id
                    AND addresses.type = 'shipment'
                GROUP BY addresses.country
                ORDER BY total DESC, addresses.country
                LIMIT 1
                """
            ).fetchone()
            top_spender = connection.execute(
                """
                SELECT users.firstname, users.lastname, SUM(products.price) AS total
                FROM orders
                JOIN users ON users.id = orders.user_id
                JOIN products ON products.id = orders.product_id
                GROUP BY users.id
                ORDER BY total DESC, users.lastname, users.firstname
                LIMIT 1
                """
            ).fetchone()
            most_orders = connection.execute(
                """
                SELECT users.firstname, users.lastname, COUNT(*) AS order_count
                FROM orders
                JOIN users ON users.id = orders.user_id
                GROUP BY users.id
                ORDER BY order_count DESC, users.lastname, users.firstname
                LIMIT 1
                """
            ).fetchone()

    print(f"1. Łączna kwota zamówień kobiet: {women_total:.2f}")
    print(f"2. Najczęściej kupowany produkt: {top_product[0]} ({top_product[1]} razy)")
    print(
        "3. Najwięcej zamówień ma kraj: "
        f"{country_most_orders[0]} ({country_most_orders[1]} zamówień, "
        f"łącznie {country_most_orders[2]:.2f})"
    )
    print(
        f"4. Najwyższa łączna kwota zamówień: {country_highest_total[0]} "
        f"({country_highest_total[1]:.2f})"
    )
    print(
        f"5. Najwięcej wydał(a): {top_spender[0]} {top_spender[1]} "
        f"({top_spender[2]:.2f})"
    )
    print(
        f"6. Najwięcej zamówień złożył(a): {most_orders[0]} {most_orders[1]} "
        f"({most_orders[2]})"
    )


if __name__ == "__main__":
    main()
