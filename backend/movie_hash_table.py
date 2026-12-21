
import csv
import io
import math
from pathlib import Path


class MovieHashTable:

    CSV_FIELDS = [
        "Movie_ID",
        "Title",
        "Genres",
        "Release_Year",
        "Demo_Rating",
        "Poster_Path"
    ]

    def __init__(self, dataset_path=None):

        if dataset_path is None:
            dataset_path = (
                Path(__file__).resolve().parent.parent
                / "movie_dataset.csv"
            )

        self.dataset_path = Path(dataset_path)
        self.movies = {}

    # Validate and format movie information
    def _normalize_movie(self, data, movie_id):

        title = str(
            data.get("title", data.get("Title", ""))
        ).strip()

        raw_genres = data.get(
            "genres", data.get("Genres", "")
        )

        if isinstance(raw_genres, list):
            genres = [
                str(g).strip() for g in raw_genres
                if str(g).strip()
            ]
        else:
            genres = [
                g.strip()
                for g in str(raw_genres).replace(",", "|").split("|")
                if g.strip()
            ]

        try:
            year = int(
                data.get("release_year", data.get("Release_Year"))
            )

            rating = float(
                data.get(
                    "rating",
                    data.get("Demo_Rating", data.get("demo_rating"))
                )
            )

        except (ValueError, TypeError):
            raise ValueError("Invalid release year or rating.")

        if not title:
            raise ValueError("Movie title is required.")

        if not genres:
            raise ValueError("At least one genre is required.")

        if year <= 0:
            raise ValueError("Invalid release year.")

        if not math.isfinite(rating) or not 0 <= rating <= 10:
            raise ValueError("Rating must be between 0 and 10.")

        poster_path = str(
            data.get(
                "poster_path",
                data.get("Poster_Path", "")
            )
        ).strip().replace("\\", "/")

        if not poster_path:
            poster_path = "static/images/posters/placeholder.png"

        return {
            "movie_id": movie_id,
            "title": title,
            "genres": genres,
            "release_year": year,
            "rating": rating,
            "poster_path": poster_path
        }

    # Load movies from CSV into Hash Table
    def load_from_csv(self, file_path=None):

        if file_path is not None:
            self.dataset_path = Path(file_path)

        if not self.dataset_path.exists():
            raise FileNotFoundError(
                f"Dataset not found: {self.dataset_path}"
            )

        loaded_movies = {}

        with open(
            self.dataset_path,
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            reader = csv.DictReader(file)

            if not reader.fieldnames:
                raise ValueError("CSV file is empty.")

            missing = [
                field for field in self.CSV_FIELDS
                if field not in reader.fieldnames
            ]

            if missing:
                raise ValueError(
                    f"Missing CSV columns: {missing}"
                )

            for row_number, row in enumerate(reader, start=2):

                if not any(
                    value and value.strip()
                    for value in row.values()
                    if isinstance(value, str)
                ):
                    continue

                try:
                    movie_id = int(row["Movie_ID"])

                    if movie_id <= 0:
                        raise ValueError("Movie ID must be positive.")

                    if movie_id in loaded_movies:
                        raise ValueError("Duplicate Movie ID.")

                    loaded_movies[movie_id] = (
                        self._normalize_movie(row, movie_id)
                    )

                except (ValueError, TypeError) as error:
                    raise ValueError(
                        f"Invalid data at CSV row {row_number}: {error}"
                    ) from error

        self.movies = loaded_movies

        return len(self.movies)

    # Save Hash Table changes permanently to CSV
    def _save_to_csv(self, movie_data):

        self.dataset_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        temp_path = self.dataset_path.with_name(
            self.dataset_path.name + ".tmp"
        )

        try:
            with open(
                temp_path,
                "w",
                encoding="utf-8-sig",
                newline=""
            ) as file:

                writer = csv.DictWriter(
                    file,
                    fieldnames=self.CSV_FIELDS
                )

                writer.writeheader()

                for movie_id in sorted(movie_data):

                    movie = movie_data[movie_id]

                    writer.writerow({
                        "Movie_ID": movie["movie_id"],
                        "Title": movie["title"],
                        "Genres": "|".join(movie["genres"]),
                        "Release_Year": movie["release_year"],
                        "Demo_Rating": movie["rating"],
                        "Poster_Path": movie["poster_path"]
                    })

            temp_path.replace(self.dataset_path)

        except Exception:
            if temp_path.exists():
                temp_path.unlink()
            raise

    # Generate a unique Movie ID
    def _generate_movie_id(self):

        if not self.movies:
            return 1

        return max(self.movies.keys()) + 1

    # Add a new movie
    def add_movie(self, movie_data):

        if not isinstance(movie_data, dict):
            raise ValueError("Movie information must be provided as a dictionary.")

        movie_id = self._generate_movie_id()

        movie = self._normalize_movie(
            movie_data,
            movie_id
        )

        updated_movies = self.movies.copy()
        updated_movies[movie_id] = movie

        self._save_to_csv(updated_movies)

        self.movies = updated_movies

        return self.get_movie(movie_id)

    # Import multiple movies from another CSV file
    def import_movies(self, source):

        if hasattr(source, "read"):

            content = source.read()

            if isinstance(content, bytes):
                content = content.decode("utf-8-sig")

            file = io.StringIO(content)

            reader = csv.DictReader(file)

        else:

            with open(
                source,
                "r",
                encoding="utf-8-sig",
                newline=""
            ) as file:

                reader = csv.DictReader(file)

                return self._import_reader(reader)

        return self._import_reader(reader)

    # Process imported CSV records
    def _import_reader(self, reader):

        if not reader.fieldnames:
            raise ValueError("Imported CSV file is empty.")

        required = [
            "Title",
            "Genres",
            "Release_Year",
            "Demo_Rating"
        ]

        missing = [
            field for field in required
            if field not in reader.fieldnames
        ]

        if missing:
            raise ValueError(
                f"Missing import columns: {missing}"
            )

        updated_movies = self.movies.copy()

        next_id = self._generate_movie_id()
        imported_count = 0

        for row_number, row in enumerate(reader, start=2):

            if not any(
                value and value.strip()
                for value in row.values()
                if isinstance(value, str)
            ):
                continue

            try:
                movie = self._normalize_movie(row, next_id)

                updated_movies[next_id] = movie

                next_id += 1
                imported_count += 1

            except (ValueError, TypeError) as error:
                raise ValueError(
                    f"Invalid imported movie at row {row_number}: {error}"
                ) from error

        if imported_count == 0:
            raise ValueError("No movies found in the imported CSV.")

        self._save_to_csv(updated_movies)

        self.movies = updated_movies

        return {
            "imported": imported_count,
            "total": len(self.movies)
        }

    # Delete a movie using its ID
    def delete_movie(self, movie_id):

        try:
            movie_id = int(movie_id)
        except (ValueError, TypeError):
            return None

        if movie_id not in self.movies:
            return None

        deleted_movie = self.get_movie(movie_id)
        poster_path = deleted_movie.get("poster_path", "")

        updated_movies = self.movies.copy()
        del updated_movies[movie_id]

        self._save_to_csv(updated_movies)

        self.movies = updated_movies

        if poster_path.startswith("static/images/posters/movie_"):
            poster_file = (
                self.dataset_path.parent
                / poster_path
            )
            if poster_file.is_file():
                poster_file.unlink()

        return deleted_movie

    # Retrieve a movie using its ID
    def get_movie(self, movie_id):

        try:
            movie_id = int(movie_id)
        except (ValueError, TypeError):
            return None

        movie = self.movies.get(movie_id)

        if movie is None:
            return None

        return {
            **movie,
            "genres": list(movie["genres"])
        }

    # Retrieve all movies
    def get_all_movies(self):

        return [
            self.get_movie(movie_id)
            for movie_id in sorted(self.movies)
        ]

    # Get total movie count
    def get_movie_count(self):

        return len(self.movies)

    # Check if a movie exists
    def contains_movie(self, movie_id):

        try:
            return int(movie_id) in self.movies
        except (ValueError, TypeError):
            return False
