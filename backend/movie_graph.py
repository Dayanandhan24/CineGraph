
class MovieGraph:

    def __init__(self):
        self.movies = {}
        self.adjacency_list = {}
        self.edge_genres = {}

    # Convert genres into a consistent format
    def _normalize_genres(self, genres):

        if isinstance(genres, str):
            if "|" in genres:
                genres = genres.split("|")
            else:
                genres = genres.split(",")

        return [
            str(genre).strip()
            for genre in genres
            if str(genre).strip()
        ]

    # Build graph using movie information
    def build_graph(self, movies):

        movie_data = {}
        adjacency_list = {}

        for movie in movies:

            movie_id = int(movie["movie_id"])

            if movie_id in movie_data:
                raise ValueError(
                    f"Duplicate Movie ID: {movie_id}"
                )

            movie_copy = {
                **movie,
                "movie_id": movie_id,
                "genres": self._normalize_genres(
                    movie["genres"]
                )
            }

            movie_data[movie_id] = movie_copy
            adjacency_list[movie_id] = []

        edge_genres = {}

        # Compare movies and establish relationships
        movie_ids = sorted(movie_data.keys())

        for i in range(len(movie_ids)):

            for j in range(i + 1, len(movie_ids)):

                id1 = movie_ids[i]
                id2 = movie_ids[j]

                genres1 = {
                    genre.casefold(): genre
                    for genre in movie_data[id1]["genres"]
                }

                genres2 = {
                    genre.casefold(): genre
                    for genre in movie_data[id2]["genres"]
                }

                common_genres = sorted(
                    set(genres1).intersection(genres2)
                )

                # Connect movies sharing genres
                if common_genres:

                    adjacency_list[id1].append(id2)
                    adjacency_list[id2].append(id1)

                    edge_genres[(id1, id2)] = [
                        genres1[genre]
                        for genre in common_genres
                    ]

        # Store the completed graph
        self.movies = movie_data
        self.adjacency_list = adjacency_list
        self.edge_genres = edge_genres

        return {
            "total_movies": len(self.movies),
            "total_connections": len(self.edge_genres)
        }

    # Get directly connected movie IDs
    def get_related_movie_ids(self, movie_id):

        try:
            movie_id = int(movie_id)
        except (ValueError, TypeError):
            return []

        return list(self.adjacency_list.get(movie_id, []))

    # Get related movie information
    def get_related_movies(self, movie_id):

        related_ids = self.get_related_movie_ids(movie_id)

        return [
            {
                **self.movies[related_id],
                "genres": list(
                    self.movies[related_id]["genres"]
                )
            }
            for related_id in related_ids
        ]

    # Get the genres shared between two movies
    def get_shared_genres(self, movie_id, related_id):

        try:
            movie_id = int(movie_id)
            related_id = int(related_id)
        except (ValueError, TypeError):
            return []

        edge = tuple(sorted((movie_id, related_id)))

        return list(self.edge_genres.get(edge, []))

    # Get the complete adjacency list
    def get_adjacency_list(self):

        return {
            movie_id: list(related_ids)
            for movie_id, related_ids in self.adjacency_list.items()
        }

    # Prepare graph data for frontend visualization
    def get_graph_data(self):

        nodes = []

        for movie_id in sorted(self.movies):

            movie = self.movies[movie_id]

            nodes.append({
                "movie_id": movie_id,
                "title": movie["title"],
                "genres": list(movie["genres"]),
                "release_year": movie["release_year"],
                "rating": movie["rating"],
                "poster_path": movie.get("poster_path", "")
            })

        edges = []

        for (movie_id, related_id), genres in sorted(
            self.edge_genres.items()
        ):

            edges.append({
                "source": movie_id,
                "target": related_id,
                "shared_genres": list(genres)
            })

        return {
            "nodes": nodes,
            "edges": edges
        }

    # Get total number of movies
    def get_movie_count(self):

        return len(self.movies)

    # Get total number of connections
    def get_connection_count(self):

        return len(self.edge_genres)

    # Check whether a movie exists in the graph
    def contains_movie(self, movie_id):

        try:
            return int(movie_id) in self.movies
        except (ValueError, TypeError):
            return False

    # Clear the graph
    def clear(self):

        self.movies.clear()
        self.adjacency_list.clear()
        self.edge_genres.clear()
