import requests
from funcs import *
def main():
    print("=" * 60)
    print(" ⟪ TMDB WATCHLIST GENERATOR ⟫ ")
    print("=" * 60)

    # API key= eef517caf2170ab2590d78c179a07fe5
    api_key = input("\n Enter your TMDB API key: ").strip()
    if not api_key:
        print("! API key cannot be empty ! Exiting !")
        return

    watchlist = TMDBWatchlist(api_key=api_key)

    #Criterii de selectare
    while True:
        print("\n" + "-" * 60)
        print("Configure a movie search")
        print("-" * 60)

        genres = alegen(TMDBWatchlist.GENRES)
        if genres:
            print(f"✓ Selected genres: {', '.join(genres)}")

        language = limba()
        print(f"✓ Language: {language}")

        print("\n Year range (press Enter to skip):")
        year_from = ginput("  From year: ", min_val=1900, max_val=2025, allow_empty=True)
        year_to   = ginput("  To year:   ", min_val=1900, max_val=2025, allow_empty=True)

        print("\n Quality filters:")
        min_rating = gfinput(" Minimum rating (0–10) [7.5]: " or "7.5",
                                     min_val=0.0, max_val=10.0)
        min_votes  = ginput(" Minimum vote count [500]: ", min_val=0) or 500
        max_movies = ginput(" Max movies to add [10]: ",  min_val=1, max_val=100) or 10

        #Cauta si adauga
        print("\n 𝐍𝐨𝐰 𝐥𝐨𝐚𝐝𝐢𝐧𝐠... \n Searching TMDB...")
        try:
            added = watchlist.sna_movies(
                genres=genres if genres else None,
                year_from=year_from,
                year_to=year_to,
                language=language,
                min_vote_avg=min_rating,
                min_vote_c=min_votes,
                max_movies=max_movies
            )
            print(f"✓ Added {added} movie(s) to your watchlist "
                  f"(total: {len(watchlist.watchlist)})")
        except requests.exceptions.HTTPError as e:
            print(f"! API error: {e} !")
            if "401" in str(e):
                print(" Check that your API key is correct.")
            continue

        #Solicitare alt batch
        again = input("\n Add another search batch? (y/n) [n]: ").strip().lower()
        if again != "y":
            break

    #Rezultate
    if not watchlist.watchlist:
        print("\n! No movies were added ! Exiting. !")
        return

    print("\n What would you like to see?")
    print("  1. Watchlist only")
    print("  2. Full analysis (fetches runtime & cast — takes a moment)")
    print("  3. Both")
    view = input("Your choice [3]: ").strip() or "3"

    if view in ("1", "3"):
        watchlist.dispw()
    if view in ("2", "3"):
        print("\n 𝐍𝐨𝐰 𝐥𝐨𝐚𝐝𝐢𝐧𝐠... \n Fetching movie details for analysis...")
        watchlist.disp_analysis()


if __name__ == "__main__":
    main()
