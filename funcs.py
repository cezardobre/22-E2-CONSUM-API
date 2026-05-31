import requests
from collections import Counter
from dataclasses import dataclass, field
from typing import Optional

"""
    --------------------------------------
    Filmul si detaliile specifice acestuia
    --------------------------------------

    ------------------
    Cum functioneaza?
    ------------------
    Filmul este initializat ca un obiect de tip clasa cu decorator, caruia i se atribuie anumite criterii (titlu, gen, limba, runtime etc.)
    ---------------------------------------------------------------------------------------------------------------------------------------
"""

@dataclass
class Movie:
    id: int
    title: str
    genre_ids: list[int]
    yr: str
    lan: str
    vote_avg: float
    vote_c: int
    runtime: Optional[int] = None
    cast: list[str] = field(default_factory=list)


class TMDBWatchlist:
    """
    ----------------------------------------------
    Generare watchlist personalizat prin TMDB API
    ----------------------------------------------

    ------------------
    Cum functioneaza?
    ------------------
    Folosind sirul BASE_URL si dictionarul GENRES, programul incepe extragerea cu ajutorul functiei implicite requests
    Functia requests este folosita pentru a usura extragerea de date (fara a fi nevoie de a folosi siruri de link-uri URL)\
    Pe aceasta o folosim in functia "req", valorile respective fiind stocate in variabila "response"
    Cu ajutorul functiei "sm" am creat un filtru specific criteriilor din clasa Movie (gen, limba, rating etc.)
    De asemenea, functia trece prin paginile din TMDB pana la sfarsit
    Functia "atw" adauga filme, verificand ID-ul inainte pentru a nu avea dubluri
    Functia "sna_movies" apeleaza "sm" si adauga rezultatele
    Functia "moviedet" este folosita doar la optiunile 2 si 3 din afisare (contine cast-ul si runtime-ul, afisate de "disp_analysis", si nu de "dispw"
    --------------------------------------------------------------------------------------------------------------------------------------------------

    """

    BASE_URL = "https://api.themoviedb.org/3"

    GENRES = {
        28: "Action", 12: "Adventure", 16: "Animation", 35: "Comedy",
        80: "Crime", 99: "Documentary", 18: "Drama", 10751: "Family",
        14: "Fantasy", 36: "History", 27: "Horror", 10402: "Music",
        9648: "Mystery", 10749: "Romance", 878: "Science Fiction",
        10770: "TV Movie", 53: "Thriller", 10752: "War", 37: "Western"
    }

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.watchlist: list[Movie] = []
        self._genre_name_to_id = {v.lower(): k for k, v in self.GENRES.items()}

    def req(self, endpoint: str, params: dict = None) -> dict:
        params = params or {}
        params["api_key"] = self.api_key
        res = requests.get(f"{self.BASE_URL}{endpoint}", params=params)
        res.raise_for_status()
        return res.json()

    def gen_id(self, genre_name: str) -> Optional[int]:
        return self._genre_name_to_id.get(genre_name.lower())

    def sm(self, genres=None, year_from=None, year_to=None,
                      language="en", min_vote_avg=7.5, min_vote_c=500,
                      max_results=20) -> list[Movie]:
        params = {
            "sort_by": "vote_average.desc",
            "vote_average.gte": min_vote_avg,
            "vote_count.gte": min_vote_c,
            "with_original_language": language,
            "include_adult": False
        }
        if genres:
            genre_ids = [self.gen_id(g) for g in genres]
            genre_ids = [gid for gid in genre_ids if gid is not None]
            if genre_ids:
                params["with_genres"] = ",".join(map(str, genre_ids))
        if year_from:
            params["primary_release_date.gte"] = f"{year_from}-01-01"
        if year_to:
            params["primary_release_date.lte"] = f"{year_to}-12-31"

        movies = []
        page = 1
        while len(movies) < max_results:
            params["page"] = page
            data = self.req("/discover/movie", params)
            if not data.get("results"):
                break
            for item in data["results"]:
                if len(movies) >= max_results:
                    break
                yr = item.get("release_date", "")
                yr = yr[:4] if yr else "Unknown"
                movie = Movie(
                    id=item["id"], title=item["title"],
                    genre_ids=item.get("genre_ids", []),
                    yr=yr,
                    lan=item.get("original_language", ""),
                    vote_avg=item.get("vote_average", 0),
                    vote_c=item.get("vote_count", 0)
                )
                movies.append(movie)
            if page >= data.get("total_pages", 1):
                break
            page += 1
        return movies

    def atw(self, movie: Movie) -> bool:
        if any(m.id == movie.id for m in self.watchlist):
            return False
        self.watchlist.append(movie)
        return True

    def sna_movies(self, genres=None, year_from=None, year_to=None,
                               language="en", min_vote_avg=7.5,
                               min_vote_c=500, max_movies=10) -> int:
        movies = self.sm(
            genres=genres, year_from=year_from, year_to=year_to,
            language=language, min_vote_avg=min_vote_avg,
            min_vote_c=min_vote_c, max_results=max_movies
        )
        added_count = 0
        for movie in movies:
            if self.atw(movie):
                added_count += 1
        return added_count

    def moviedet(self, movie: Movie) -> None:
        details = self.req(f"/movie/{movie.id}")
        movie.runtime = details.get("runtime")
        credits = self.req(f"/movie/{movie.id}/credits")
        cast = credits.get("cast", [])[:5]
        movie.cast = [actor["name"] for actor in cast]

    def analyzew(self) -> dict:
        if not self.watchlist:
            return {
                "total_runtime": (0, 0),
                "total_runtime_formatted": "0 hours 0 minutes",
                "average_rating": 0.0,
                "movie_count": 0,
                "top_actors": [],
                "movies": []
            }
        for movie in self.watchlist:
            if movie.runtime is None:
                self.moviedet(movie)
        total_minutes = sum(m.runtime or 0 for m in self.watchlist)
        hours, minutes = divmod(total_minutes, 60)
        avg_rating = sum(m.vote_avg for m in self.watchlist) / len(self.watchlist)
        all_actors = []
        for movie in self.watchlist:
            all_actors.extend(movie.cast)
        actor_counts = Counter(all_actors)
        top_actors = actor_counts.most_common(10)
        movie_details = []
        for m in self.watchlist:
            genres = [self.GENRES.get(gid, "Unknown") for gid in m.genre_ids]
            movie_details.append({
                "title": m.title, "year": m.yr,
                "rating": m.vote_avg, "runtime": m.runtime,
                "genres": genres, "cast": m.cast
            })
        return {
            "total_runtime": (hours, minutes),
            "total_runtime_formatted": f"{hours} hours {minutes} minutes",
            "average_rating": round(avg_rating, 2),
            "movie_count": len(self.watchlist),
            "top_actors": top_actors,
            "movies": movie_details
        }

    def dispw(self) -> None:
        if not self.watchlist:
            print("Your watchlist is empty.")
            return
        print("\n" + "=" * 60)
        print("📽 YOUR PERSONALIZED WATCHLIST")
        print("=" * 60)
        for i, movie in enumerate(self.watchlist, 1):
            genres = [self.GENRES.get(gid, "") for gid in movie.genre_ids]
            genre_str = ", ".join(filter(None, genres))
            print(f"\n{i}. {movie.title} ({movie.yr})")
            print(f"   ✰ {movie.vote_avg}/10 ({movie.vote_c:,} votes)")
            print(f"   ▶ {genre_str}")

    def disp_analysis(self) -> None:
        analysis = self.analyzew()
        print("\n" + "=" * 60)
        print(" ⟪ WATCHLIST ANALYSIS ⟫ ")
        print("=" * 60)
        print(f"\n㋡ Total Movies: {analysis['movie_count']}")
        print(f"⏱ Total Watch Time: {analysis['total_runtime_formatted']}")
        print(f"✰ Average Rating: {analysis['average_rating']}/10")
        if analysis["top_actors"]:
            print("\n♡ Most Frequent Actors:")
            for actor, count in analysis["top_actors"][:5]:
                appearances = "appearance" if count == 1 else "appearances"
                print(f"   • {actor} ({count} {appearances})")
        print("\n" + "-" * 60)
        print("DETAILED MOVIE LIST:")
        print("-" * 60)
        for movie in analysis["movies"]:
            runtime_str = f"{movie['runtime']} min" if movie['runtime'] else "N/A"
            print(f"\n• {movie['title']} ({movie['year']})")
            print(f"  Rating: {movie['rating']}/10 | Runtime: {runtime_str}")
            print(f"  Genres: {', '.join(movie['genres'])}")
            if movie['cast']:
                print(f"  Cast: {', '.join(movie['cast'])}")

def ginput(prompt: str, min_val: int = None, max_val: int = None,
                  allow_empty: bool = False) -> Optional[int]:
    """
    ---------------------------------------------
    Prompt pentru validare numar (minim si maxim)
    ---------------------------------------------

    ------------------
    Cum functioneaza?
    ------------------
    --------------------------------------------------------------------------------------------------------------
    Se foloseste de exceptii (afisand mesajul respectiv in cazul in care nu e adaugata o valoare corespunzatoare)
    "raw" contine valoarea afisata
    --------------------------------------------------------------------------------------------------------------

    """
    while True:
        raw = input(prompt).strip()
        if allow_empty and raw == "":
            return None
        try:
            value = int(raw)
            if min_val is not None and value < min_val:
                print(f"! Must be at least {min_val} !")
                continue
            if max_val is not None and value > max_val:
                print(f"! Must be at most {max_val} !")
                continue
            return value
        except ValueError:
            print("! Please enter a valid number !")


def gfinput(prompt: str, min_val: float = 0.0,
                    max_val: float = 10.0) -> float:
    """
    --------------------------------------------------------
    Alegere numar format float (alegere rating)
    --------------------------------------------------------

    -----------------
    Cum functioneaza?
    -----------------
    ------------------------------------------------------------------------------------------------------
    La fel ca si functia precedenta, se foloseste de exceptii si foloseste variabile "raw" pentru afisare
    ------------------------------------------------------------------------------------------------------
    """
    while True:
        raw = input(prompt).strip()
        try:
            value = float(raw)
            if not (min_val <= value <= max_val):
                print(f"! Must be between {min_val} and {max_val}!")
                continue
            return value
        except ValueError:
            print("! Please enter a valid number !")


def alegen(available_genres: dict) -> list[str]:
    """
    ----------------------------
    Meniu alegere genul filmului
    ----------------------------

    -----------------
    Cum functioneaza?
    -----------------
    ------------------------------------------------------------------------------------------------------
    Foloseste 3 variabile importante ("sel", "indi", "val")
    "indi" reprezinta un index
    "val" reprezinta un boolean
    "sel" reprezinta o lista care returneaza genurile selectate
    ------------------------------------------------------------------------------------------------------
    """

    genre_names = sorted(available_genres.values())
    print("\n Available genres:")
    for i, name in enumerate(genre_names, 1):
        print(f"  {i:2}. {name}")
    print("\n Enter genre numbers separated by commas (e.g. 1,3,7),")
    print("or press Enter to skip genre filtering.")

    while True:
        raw = input("Your choice: ").strip()
        if raw == "":
            return []
        try:
            indi = [int(x.strip()) for x in raw.split(",")]
            sel = []
            val = True
            for idx in indi:
                if 1 <= idx <= len(genre_names):
                    sel.append(genre_names[idx - 1])
                else:
                    print(f"! '{idx}' is out of range !")
                    val = False
                    break
            if val:
                return sel
        except ValueError:
            print("! Please enter numbers only, separated by commas !")


def limba() -> str:
    """
    ----------------------------
    Meniu alegere limba filmului
    ----------------------------

    -----------------
    Cum functioneaza?
    -----------------
    ---------------------------------------------------------------------------------------------------------------------------
    Folosind comanda de input, putem introduce cheia din dictionarul "common" pentru a selecta o limba din cele 8
    In cazul in care vrem sa selectam alta limba prin optiunea 9, introducem codul ISO 639-1 pentru a selecta limba respectiva
    (Lista pentru coduri de limba -> https://en.wikipedia.org/wiki/List_of_ISO_639_language_codes)
    ---------------------------------------------------------------------------------------------------------------------------
    """
    common = {
        "1": ("en", "English"),
        "2": ("fr", "French"),
        "3": ("es", "Spanish"),
        "4": ("de", "German"),
        "5": ("it", "Italian"),
        "6": ("ja", "Japanese"),
        "7": ("ko", "Korean"),
        "8": ("zh", "Chinese"),
    }
    print("\n Language options:")
    for key, (code, name) in common.items():
        print(f"  {key}. {name} ({code})")
    print("  9. Other (type your own ISO 639-1 code)")

    while True:
        choice = input("Your choice [1]: ").strip() or "1"
        if choice in common:
            return common[choice][0]
        if choice == "9":
            code = input("  Enter ISO 639-1 language code (e.g. 'pt'): ").strip().lower()
            if len(code) == 2 and code.isalpha():
                return code
            print("! Code must be exactly 2 letters !")
        else:
            print("! Invalid option !")


