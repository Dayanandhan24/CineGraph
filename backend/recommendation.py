
from backend.priority_queue import MoviePriorityQueue


class MovieRecommendationEngine:

    def __init__(self, movie_table, movie_graph, movie_trie):

        self.movie_table = movie_table
        self.movie_graph = movie_graph
        self.movie_trie = movie_trie

    # Synchronize Graph and Trie with the Hash Table
    def refresh(self):

        movies = self.movie_table.get_all_movies()

        graph_result = self.movie_graph.build_graph(movies)
        trie_count = self.movie_trie.build_trie(movies)

        return {
            "total_movies": len(movies),
            "total_connections": graph_result["total_connections"],
            "trie_movies": trie_count
        }

    # Normalize user-selected genres
    def _normalize_genres(self, genres):

        if isinstance(genres, str):
            genres = genres.replace("|", ",").split(",")

        if not isinstance(genres, (list, tuple, set)):
            return []

        return {
            str(genre).strip().casefold()
            for genre in genres
            if str(genre).strip()
        }

    # Search movies using Trie
    def search_movies(self, prefix, limit=10):

        movie_ids = self.movie_trie.search_prefix(
            prefix,
            limit
        )

        results = []

        for movie_id in movie_ids:

            movie = self.movie_table.get_movie(movie_id)

            if movie:
                results.append(movie)

        return results

    # Get related movies using Graph
    def get_related_movies(self, movie_id):

        movie_ids = self.movie_graph.get_related_movie_ids(
            movie_id
        )

        return [
            movie
            for movie_id in movie_ids
            if (movie := self.movie_table.get_movie(movie_id))
        ]

    # Generate movie recommendations
    def recommend_movies(
        self,
        preferred_genres=None,
        selected_movie_id=None,
        limit=5
    ):

        if isinstance(limit, bool) or not isinstance(limit, int):
            raise ValueError("Recommendation limit must be an integer.")

        if limit < 0:
            raise ValueError("Recommendation limit cannot be negative.")

        selected_movie = None

        # Get selected movie when provided by the user
        if selected_movie_id is not None:

            selected_movie = self.movie_table.get_movie(
                selected_movie_id
            )

            if selected_movie is None:
                raise ValueError("Selected movie was not found.")

        # Determine recommendation preferences
        genre_preferences = self._normalize_genres(
            preferred_genres
        )

        # Use selected movie genres if no genres were provided
        if not genre_preferences and selected_movie:

            genre_preferences = self._normalize_genres(
                selected_movie["genres"]
            )

        if not genre_preferences:
            return []

        # Identify recommendation candidates
        if selected_movie:

            candidate_ids = (
                self.movie_graph.get_related_movie_ids(
                    selected_movie["movie_id"]
                )
            )

        else:

            candidate_ids = [
                movie["movie_id"]
                for movie in self.movie_table.get_all_movies()
            ]

        priority_queue = MoviePriorityQueue()
        matched_genres_map = {}

        # Calculate recommendation scores
        for movie_id in candidate_ids:

            movie = self.movie_table.get_movie(movie_id)

            if not movie:
                continue

            movie_genres = {
                genre.casefold(): genre
                for genre in movie["genres"]
            }

            matched_genres = [
                movie_genres[genre]
                for genre in genre_preferences
                if genre in movie_genres
            ]

            # Ignore movies without matching genres
            if not matched_genres:
                continue

            genre_score = (
                len(matched_genres) /
                len(genre_preferences)
            )

            rating_score = movie["rating"] / 10

            # Genre matching: 60%, Movie rating: 40%
            recommendation_score = (
                (genre_score * 60) +
                (rating_score * 40)
            )

            priority_queue.add_movie(
                movie,
                recommendation_score
            )

            matched_genres_map[movie_id] = matched_genres

        # Retrieve the highest-ranked recommendations
        recommendations = priority_queue.get_top_movies(limit)

        # Add explanation for each recommendation
        for movie in recommendations:

            movie_id = movie["movie_id"]

            matched_genres = matched_genres_map[movie_id]

            if selected_movie:

                reason = (
                    f"Related to {selected_movie['title']} "
                    f"through shared genres: "
                    f"{', '.join(matched_genres)}."
                )

            else:

                reason = (
                    "Matches your selected genres: "
                    f"{', '.join(matched_genres)}."
                )

            movie["matched_genres"] = matched_genres
            movie["recommendation_reason"] = reason

        return recommendations
