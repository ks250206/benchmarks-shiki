#!/usr/bin/env python3
"""Generate 1BRC-compatible measurements.txt with configurable row count."""

import random
import sys

STATIONS = [
    ("Abha", 18.0), ("Abidjan", 26.0), ("Accra", 26.4), ("Addis Ababa", 16.0),
    ("Adelaide", 17.3), ("Algiers", 18.2), ("Almaty", 10.0), ("Amman", 17.5),
    ("Amsterdam", 10.2), ("Anchorage", 2.8), ("Ankara", 12.0), ("Antananarivo", 17.9),
    ("Athens", 19.2), ("Atlanta", 17.0), ("Auckland", 15.2), ("Austin", 20.7),
    ("Baghdad", 22.8), ("Baku", 15.1), ("Baltimore", 13.1), ("Bamako", 27.8),
    ("Bangkok", 28.6), ("Barcelona", 18.2), ("Beijing", 12.9), ("Beirut", 20.9),
    ("Belgrade", 12.5), ("Berlin", 10.3), ("Bogota", 13.5), ("Boston", 10.9),
    ("Brasilia", 21.4), ("Brisbane", 21.4), ("Brussels", 10.5), ("Bucharest", 10.8),
    ("Budapest", 11.3), ("Buenos Aires", 17.9), ("Cairo", 21.4), ("Calgary", 4.4),
    ("Canberra", 13.1), ("Cape Town", 16.2), ("Caracas", 22.0), ("Casablanca", 18.3),
    ("Chicago", 9.8), ("Colombo", 27.4), ("Copenhagen", 9.1), ("Dakar", 24.0),
    ("Dallas", 19.0), ("Damascus", 17.0), ("Dar es Salaam", 25.8), ("Darwin", 27.6),
    ("Delhi", 25.0), ("Denver", 10.4), ("Detroit", 10.0), ("Dhaka", 25.9),
    ("Doha", 27.5), ("Dubai", 26.9), ("Dublin", 9.8), ("Edinburgh", 9.3),
    ("Frankfurt", 10.6), ("Geneva", 10.5), ("Guangzhou", 22.4), ("Hamburg", 9.7),
    ("Hanoi", 23.6), ("Harare", 18.4), ("Havana", 25.2), ("Helsinki", 5.9),
    ("Ho Chi Minh City", 27.4), ("Hong Kong", 23.3), ("Honolulu", 25.4), ("Houston", 20.8),
    ("Istanbul", 13.9), ("Jakarta", 26.7), ("Jerusalem", 18.3), ("Johannesburg", 15.5),
    ("Kabul", 12.1), ("Kampala", 20.0), ("Karachi", 26.0), ("Kathmandu", 18.3),
    ("Khartoum", 29.9), ("Kingston", 27.4), ("Kinshasa", 25.3), ("Kolkata", 26.7),
    ("Kuala Lumpur", 27.3), ("Kuwait City", 25.7), ("Kyiv", 8.4), ("Kyoto", 15.8),
    ("Lagos", 26.8), ("Lahore", 24.3), ("Las Vegas", 20.3), ("Lima", 19.2),
    ("Lisbon", 17.5), ("London", 11.3), ("Los Angeles", 18.6), ("Luanda", 25.8),
    ("Lusaka", 19.9), ("Luxembourg", 9.3), ("Madrid", 15.0), ("Manila", 28.4),
    ("Maputo", 22.8), ("Marrakesh", 19.6), ("Marseille", 15.8), ("Melbourne", 15.1),
    ("Mexico City", 17.5), ("Miami", 24.9), ("Milan", 13.0), ("Minneapolis", 7.8),
    ("Minsk", 6.7), ("Montevideo", 16.1), ("Montreal", 6.8), ("Moscow", 5.8),
    ("Mumbai", 27.1), ("Munich", 8.6), ("Nairobi", 17.8), ("Naha", 23.1),
    ("New Orleans", 20.7), ("New York", 12.9), ("Osaka", 16.9), ("Oslo", 5.7),
    ("Ottawa", 6.6), ("Panama City", 28.0), ("Paris", 12.3), ("Perth", 18.7),
    ("Philadelphia", 13.2), ("Phoenix", 23.9), ("Portland", 12.4), ("Prague", 8.4),
    ("Pyongyang", 10.8), ("Quito", 13.0), ("Rabat", 17.2), ("Reykjavik", 4.3),
    ("Riga", 6.2), ("Rio de Janeiro", 23.8), ("Riyadh", 26.0), ("Rome", 15.2),
    ("San Francisco", 14.6), ("San Jose", 16.4), ("Santiago", 14.4), ("Sao Paulo", 19.2),
    ("Sapporo", 8.9), ("Seattle", 11.3), ("Seoul", 12.5), ("Shanghai", 16.7),
    ("Singapore", 27.0), ("Sofia", 10.6), ("Stockholm", 6.6), ("Sydney", 17.7),
    ("Taipei", 23.0), ("Tallinn", 6.4), ("Tashkent", 14.8), ("Tbilisi", 12.9),
    ("Tehran", 17.0), ("Tel Aviv", 20.0), ("Tokyo", 15.4), ("Toronto", 9.4),
    ("Tripoli", 20.0), ("Tunis", 18.4), ("Ulaanbaatar", -0.4), ("Vancouver", 10.4),
    ("Vienna", 10.4), ("Vilnius", 6.0), ("Warsaw", 8.5), ("Washington, D.C.", 14.6),
    ("Wellington", 12.9), ("Winnipeg", 3.0), ("Yangon", 27.5), ("Zurich", 9.3),
]


def main() -> None:
    rows = int(sys.argv[1]) if len(sys.argv) > 1 else 100_000
    out_path = sys.argv[2] if len(sys.argv) > 2 else "measurements.txt"
    rng = random.Random(42)
    n_stations = len(STATIONS)
    batch_size = 50_000
    with open(out_path, "w", encoding="utf-8", buffering=1 << 20) as f:
        remaining = rows
        while remaining > 0:
            take = min(batch_size, remaining)
            lines = []
            for _ in range(take):
                name, mean = STATIONS[rng.randrange(n_stations)]
                val = rng.gauss(mean, 10.0)
                if val < -99.9:
                    val = -99.9
                elif val > 99.9:
                    val = 99.9
                lines.append(f"{name};{val:.1f}\n")
            f.writelines(lines)
            remaining -= take
    print(f"Generated {rows} rows -> {out_path}")


if __name__ == "__main__":
    main()
