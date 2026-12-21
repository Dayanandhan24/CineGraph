import csv
from pathlib import Path

movies = {}

file_path = Path(__file__).resolve().parent.parent / "movie_dataset.csv"

with open(file_path, "r", encoding="utf-8-sig") as file:

    reader = csv.DictReader(file)

    for row in reader:
        movie_id = int(row["Movie_ID"])
        movies[movie_id] = row

print("Total movies loaded:", len(movies))

for movie in movies.values():
    print(movie["Title"], "-", movie["Release_Year"])