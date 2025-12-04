# models.py


class Movie:
    # Just a wrapper around the TMDb data so we don't have to remember which
    # keys to use everywhere. Makes the code way cleaner.
    def __init__(self, data: dict):
        # TMDb always gives us an id, so crash if it's missing.
        self.id = data["id"]
        # Usually it's "title" but sometimes it's "name" - handle both.
        self.title = data.get("title") or data.get("name")
        # Keep the full date around for parsing the year later.
        self.release_date = data.get("release_date")
        # Rating out of 10, used for the star display.
        self.rating = data.get("vote_average")
        # The description text, might be None if TMDb doesn't have one.
        self.overview = data.get("overview")
        # List of genre IDs we can look up later.
        self.genre_ids = data.get("genre_ids", [])
        # Partial path to the poster - we'll build the full URL when needed.
        self.poster_path = data.get("poster_path")
        # How popular/trending this movie is, for picking "wildcard" recommendations.
        self.popularity = data.get("popularity", 0)

    def year(self) -> str:
        # Pull out just the year from the release date. If there isn't one, say "N/A".
        if self.release_date:
            return self.release_date.split("-")[0]
        return "N/A"

    def display_title(self) -> str:
        # Format the title nicely with the year, like "Inception (2010)".
        return f"{self.title} ({self.year()})"
