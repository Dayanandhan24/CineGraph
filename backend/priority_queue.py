
import heapq
import math


class MoviePriorityQueue:

    def __init__(self):
        self.heap = []
        self.movie_ids = set()

    # Add a movie with its recommendation score
    def add_movie(self, movie, score):

        if not isinstance(movie, dict):
            raise ValueError("Invalid movie information.")

        try:
            movie_id = int(movie["movie_id"])
            score = float(score)
        except (KeyError, ValueError, TypeError):
            raise ValueError("Invalid movie ID or recommendation score.")

        if movie_id <= 0:
            raise ValueError("Invalid Movie ID.")

        if not math.isfinite(score) or score < 0:
            raise ValueError("Recommendation score must be non-negative.")

        if movie_id in self.movie_ids:
            raise ValueError("Movie already exists in the Priority Queue.")

        movie_copy = dict(movie)
        movie_copy["movie_id"] = movie_id

        if isinstance(movie_copy.get("genres"), list):
            movie_copy["genres"] = list(movie_copy["genres"])

        movie_copy["recommendation_score"] = score

        # Negative score creates a Max Priority Queue
        heapq.heappush(
            self.heap,
            (-score, movie_id, movie_copy)
        )

        self.movie_ids.add(movie_id)

    # Retrieve top recommended movies
    def get_top_movies(self, limit=5):

        if limit is not None:
            if isinstance(limit, bool) or not isinstance(limit, int):
                raise ValueError("Limit must be an integer.")

            if limit < 0:
                raise ValueError("Limit cannot be negative.")

        # Highest recommendation scores come first
        ranked_movies = heapq.nsmallest(
            len(self.heap) if limit is None else limit,
            self.heap
        )

        return [
            {
                **entry[2],
                "genres": list(entry[2].get("genres", []))
            }
            for entry in ranked_movies
        ]

    # View the highest-ranked movie
    def peek_top_movie(self):

        if not self.heap:
            return None

        movie = self.heap[0][2]

        return {
            **movie,
            "genres": list(movie.get("genres", []))
        }

    # Get total movies in the Priority Queue
    def get_movie_count(self):

        return len(self.heap)

    # Check whether the Priority Queue is empty
    def is_empty(self):

        return len(self.heap) == 0

    # Clear the Priority Queue
    def clear(self):

        self.heap.clear()
        self.movie_ids.clear()
