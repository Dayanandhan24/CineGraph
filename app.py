
from flask import Flask, jsonify, request, render_template
from pathlib import Path

from backend.movie_hash_table import MovieHashTable
from backend.movie_graph import MovieGraph
from backend.trie import MovieTrie
from backend.recommendation import MovieRecommendationEngine


# Initialize Flask application
app = Flask(__name__)

# Initialize project components
DATASET_PATH = Path(__file__).resolve().parent / "movie_dataset.csv"

movie_table = MovieHashTable(DATASET_PATH)
movie_graph = MovieGraph()
movie_trie = MovieTrie()

recommendation_engine = MovieRecommendationEngine(
    movie_table,
    movie_graph,
    movie_trie
)


# Load dataset and initialize data structures
def initialize_project():

    movie_table.load_from_csv()

    recommendation_engine.refresh()

    print("CineGraph Backend Initialized")
    print("Movies Loaded:", movie_table.get_movie_count())
    print("Graph Connections:", movie_graph.get_connection_count())


# API: Homepage
@app.route("/")
def home():
    return render_template("index.html")


# API: Check backend status
@app.route("/api/health", methods=["GET"])
def health():

    return jsonify({
        "status": "success",
        "message": "CineGraph backend is running",
        "total_movies": movie_table.get_movie_count()
    })


# API: Get all movies
@app.route("/api/movies", methods=["GET"])
def get_movies():

    return jsonify({
        "status": "success",
        "movies": movie_table.get_all_movies(),
        "total": movie_table.get_movie_count()
    })


# API: Get movie details
@app.route("/api/movies/<int:movie_id>", methods=["GET"])
def get_movie(movie_id):

    movie = movie_table.get_movie(movie_id)

    if movie is None:
        return jsonify({
            "status": "error",
            "message": "Movie not found"
        }), 404

    return jsonify({
        "status": "success",
        "movie": movie
    })


# API: Search movies using Trie
@app.route("/api/search", methods=["GET"])
def search_movies():

    prefix = request.args.get("q", "").strip()

    if not prefix:
        return jsonify({
            "status": "success",
            "movies": []
        })

    try:
        limit = int(request.args.get("limit", 10))

        if limit < 1:
            raise ValueError

        movies = recommendation_engine.search_movies(
            prefix,
            limit
        )

        return jsonify({
            "status": "success",
            "movies": movies
        })

    except ValueError:
        return jsonify({
            "status": "error",
            "message": "Invalid search limit"
        }), 400


# API: Get related movies using Graph
@app.route("/api/movies/<int:movie_id>/related", methods=["GET"])
def related_movies(movie_id):

    if not movie_table.contains_movie(movie_id):
        return jsonify({
            "status": "error",
            "message": "Movie not found"
        }), 404

    movies = recommendation_engine.get_related_movies(movie_id)

    return jsonify({
        "status": "success",
        "movies": movies,
        "total": len(movies)
    })


# API: Get complete movie relationship graph
@app.route("/api/graph", methods=["GET"])
def get_graph():

    return jsonify({
        "status": "success",
        "graph": movie_graph.get_graph_data()
    })


# API: Generate movie recommendations
@app.route("/api/recommendations", methods=["POST"])
def recommend_movies():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "status": "error",
            "message": "Invalid request data"
        }), 400

    try:
        limit = int(data.get("limit", 5))

        recommendations = recommendation_engine.recommend_movies(
            preferred_genres=data.get("genres"),
            selected_movie_id=data.get("selected_movie_id"),
            limit=limit
        )

        return jsonify({
            "status": "success",
            "recommendations": recommendations,
            "total": len(recommendations)
        })

    except (ValueError, TypeError) as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400


# API: Add a movie
@app.route("/api/movies", methods=["POST"])
def add_movie():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "status": "error",
            "message": "Invalid movie information"
        }), 400

    try:
        movie = movie_table.add_movie(data)

        recommendation_engine.refresh()

        return jsonify({
            "status": "success",
            "message": "Movie added successfully",
            "movie": movie
        }), 201

    except (ValueError, TypeError) as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400


# API: Import movies from CSV
@app.route("/api/movies/import", methods=["POST"])
def import_movies():

    uploaded_file = request.files.get("file")

    if not uploaded_file or not uploaded_file.filename:
        return jsonify({
            "status": "error",
            "message": "Please upload a CSV file"
        }), 400

    if not uploaded_file.filename.lower().endswith(".csv"):
        return jsonify({
            "status": "error",
            "message": "Only CSV files are supported"
        }), 400

    try:
        result = movie_table.import_movies(uploaded_file)

        recommendation_engine.refresh()

        return jsonify({
            "status": "success",
            "message": "Movies imported successfully",
            "imported": result["imported"],
            "total": result["total"]
        })

    except (ValueError, TypeError, UnicodeError) as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400


# API: Delete a movie
@app.route("/api/movies/<int:movie_id>", methods=["DELETE"])
def delete_movie(movie_id):

    deleted_movie = movie_table.delete_movie(movie_id)

    if deleted_movie is None:
        return jsonify({
            "status": "error",
            "message": "Movie not found"
        }), 404

    recommendation_engine.refresh()

    return jsonify({
        "status": "success",
        "message": "Movie deleted successfully",
        "movie": deleted_movie
    })


# Initialize project when Flask starts, including when using `flask run`
initialize_project()


# Start Flask application
if __name__ == "__main__":
    app.run(debug=True)
