import pandas as pd
import json
import requests
import time
import os
from dotenv import load_dotenv
from pathlib import Path
import random

# --------------------------------------
#              FILE PATHS
# --------------------------------------

project_root = Path(__file__).resolve().parent.parent

user_dir = project_root / "data" / "raw" / "users"
friends_dir = project_root / "data" / "raw" / "users"

output_dir = project_root / "data" / "processed"
output_dir.mkdir(parents=True, exist_ok=True)

# --------------------------------------
#          USER'S GAME DATA
# --------------------------------------

def load_user_games():
    user_profiles = []
    game_interactions = []

    for file_path in user_dir.glob("*.json"):
        steam_id = file_path.stem

        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)

        response = data.get("response", {})
        games = response.get("games", [])

        #Recording even users with no games
        total_playtime = 0
        games_played = 0

        for game in games:
            playtime = game.get("playtime_forever", 0) or 0

            game_interactions.append({
                "steam_id": steam_id,
                "appid": game.get("appid"),
                "game_name": game.get("name"),
                "playtime_forever": playtime
            })
            total_playtime += playtime

            if playtime >0:
                games_played += 1

            user_profiles.append({
                "steam_id": steam_id,
                "games_owned": len(games),
                "games_played": games_played,
                "total_playtime": total_playtime
            })

        game_interactions_df = pd.DataFrame(game_interactions)
        users_df = pd.DataFrame(user_profiles)

        return game_interactions_df, users_df

# --------------------------------------
#             FRIEND DATA
# --------------------------------------

