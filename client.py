# tmdb_client.py
import requests
from config import API_KEY


class TMDbClient:
    BASE_URL = "https://api.themoviedb.org/3"

    def __init__(self):
        self.api_key = API_KEY

    def _get(self, path: str, params: dict | None = None) -> dict:
        # Every API call goes through here - we add the API key, make the request,
        # and let any errors bubble up so the UI can show a proper message.
        if params is None:
            params = {}
        params["api_key"] = self.api_key

        url = f"{self.BASE_URL}{path}"
        response = requests.get(url, params=params)
        response.raise_for_status()
        return response.json()

    def search_movies(self, query: str) -> list[dict]:
        # Search for movies by whatever the user typed. Returns raw TMDb data
        # that we'll wrap in Movie objects later.
        data = self._get("/search/movie", {
            "query": query,
            "language": "en-US",
            "page": 1,
            "include_adult": False
        })
        return data.get("results", [])

    def get_movie_details(self, movie_id: int) -> dict:
        # Get all the details for one specific movie. Has more info than the
        # search results, in case we need it later.
        data = self._get(f"/movie/{movie_id}", {
            "language": "en-US"
        })
        return data

    def discover_movies_by_genre(self, genre_id: int) -> list[dict]:
        # Find highly rated movies in a genre. We filter out really obscure stuff
        # (needs at least 1000 votes) and grab the top 3 by rating.
        data = self._get("/discover/movie", {
            "with_genres": genre_id,
            "sort_by": "vote_average.desc",
            "vote_count.gte": 1000,
            "language": "en-US",
            "page": 1,
            "include_adult": False
        })
        return data.get("results", [])[:3]

    def get_genre_list(self) -> list[dict]:
        # Get the full list of genres from TMDb. Doesn't change often, but we
        # call it fresh each time just in case they add new ones.
        data = self._get("/genre/movie/list", {
            "language": "en-US"
        })
        return data.get("genres", [])

    def get_movie_recommendations(self, movie_id: int) -> list[dict]:
        # Ask TMDb what movies are similar to this one. We only grab the first page
        # to keep things fast - nobody wants to scroll through 100 recommendations.
        data = self._get(f"/movie/{movie_id}/recommendations", {
            "language": "en-US",
            "page": 1
        })
        return data.get("results", [])
