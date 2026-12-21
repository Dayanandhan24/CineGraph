
class TrieNode:

    def __init__(self):
        self.children = {}
        self.movie_ids = set()


class MovieTrie:

    def __init__(self):
        self.root = TrieNode()

    # Insert a movie title into the Trie
    def insert(self, title, movie_id):

        if not isinstance(title, str) or not title.strip():
            raise ValueError("Movie title cannot be empty.")

        movie_id = int(movie_id)

        if movie_id <= 0:
            raise ValueError("Invalid Movie ID.")

        current = self.root
        title = title.strip().casefold()

        for character in title:
            if character not in current.children:
                current.children[character] = TrieNode()

            current = current.children[character]

        current.movie_ids.add(movie_id)

    # Build Trie using movies from the Hash Table
    def build_trie(self, movies):

        self.clear()

        for movie in movies:
            self.insert(
                movie["title"],
                movie["movie_id"]
            )

        return len(movies)

    # Find the Trie node corresponding to a prefix
    def _find_prefix_node(self, prefix):

        current = self.root

        for character in prefix.casefold():

            if character not in current.children:
                return None

            current = current.children[character]

        return current

    # Collect Movie IDs from matching titles
    def _collect_movie_ids(self, node, movie_ids):

        movie_ids.update(node.movie_ids)

        for character in sorted(node.children):
            self._collect_movie_ids(
                node.children[character],
                movie_ids
            )

    # Search movies using title prefix
    def search_prefix(self, prefix, limit=None):

        if not isinstance(prefix, str):
            return []

        prefix = prefix.strip()

        if not prefix:
            return []

        if limit is not None:
            if not isinstance(limit, int) or limit < 0:
                raise ValueError("Limit must be a non-negative integer.")

            if limit == 0:
                return []

        node = self._find_prefix_node(prefix)

        if node is None:
            return []

        movie_ids = set()

        self._collect_movie_ids(node, movie_ids)

        results = sorted(movie_ids)

        if limit is not None:
            results = results[:limit]

        return results

    # Remove a movie from the Trie
    def remove(self, title, movie_id):

        if not isinstance(title, str) or not title.strip():
            return False

        try:
            movie_id = int(movie_id)
        except (ValueError, TypeError):
            return False

        title = title.strip().casefold()

        def delete_node(node, depth):

            if depth == len(title):

                if movie_id not in node.movie_ids:
                    return False, False

                node.movie_ids.remove(movie_id)

                should_delete = (
                    not node.children and not node.movie_ids
                )

                return True, should_delete

            character = title[depth]

            if character not in node.children:
                return False, False

            removed, should_delete = delete_node(
                node.children[character],
                depth + 1
            )

            if should_delete:
                del node.children[character]

            should_delete_current = (
                removed
                and not node.children
                and not node.movie_ids
            )

            return removed, should_delete_current

        removed, _ = delete_node(self.root, 0)

        return removed

    # Clear the Trie
    def clear(self):

        self.root = TrieNode()
