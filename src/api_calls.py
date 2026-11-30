from asyncio import wait
from collections import UserString

import requests
import time
import os
from dotenv import load_dotenv
from pathlib import Path
import json

from openpyxl.compat.numbers import NUMPY

#76561198434801247 steam id
load_dotenv()

API_KEY = os.getenv("STEAM_KEY")
if not API_KEY:
    raise ValueError("STEAM_API_KEY is not set.")

url = "https://api.steampowered.com/IPlayerService/GetOwnedGames/v1/"

Error_table = {400 : 'Bad Request',
               401 : 'Unauthorized',#HTTP dictionary for easy lookup
               403 : 'Forbidden',
               404: 'Not Found',
               429 : "Rate Limited",

               }
for key in range(500, 600):
    Error_table[key] = 'Server Error'

    import time
    import requests

import time
import requests


def make_request(link, parameters, max_retries=3):

    for attempt in range(max_retries):
        try:
            response = requests.get(
                link,
                params=parameters,
                timeout=10
            )
        except requests.exceptions.RequestException as exc:
            print(f'Request failed: {exc}')

            if attempt < max_retries-1:
                time.sleep(2**attempt)
                continue
            return None
        if response.status_code == 200:
            return response

        if (response.status_code == 429 or response.status_code >= 500):

            if attempt < max_retries-1:

                wait_time = 2**attempt
                print(f'HTTP {response.status_code} ({Error_table.get(response.status_code)}). Retrying in {wait_time} seconds...'
                      )

                time.sleep(wait_time)
                continue
        #other response codes
        return response

    return None


def get_games(steam_id, api_key): #fetches game data as json

    parameters = {
        "key": api_key,
        "steamid": steam_id,
        "include_appinfo": True,
        "include_played_free_games": True,
        "format": "json"

    }
    response = make_request(url, parameters)
    if response is None:
        print(f'Request failed for user {steam_id}')
        return None

    if response.status_code != 200: #not 200 means unsuccessful
        code = response.status_code
        message = Error_table.get(code, "Unexpected error") #Unexpected for errors outside the table

        print(f'Steam API HTTP code for user {steam_id}: {code}({message})')

        return None

    try:
        return response.json()

    except ValueError:

        print(f'Invalid JSON returned for user {steam_id}')

        return None



def print_games(): #prints games and called metrics
    games = get_games(steam_id='steamid', api_key=API_KEY)
    for game in games:
        print(game['name'], game['appid'], game['playtime_forever'])


def save_raw_data(data, steam_id, data_type): #saves files as json under raw/users and/or raw/friends
    project_root = Path(__file__).resolve().parent.parent #creating variable for project root

    output_dir = project_root/ "data/raw"/ data_type #setting output to data folder at the root level of the project

    file_path = output_dir / f"{steam_id}.json" #saving steam_id.json at output above
    output_dir.mkdir(parents=True, exist_ok=True) #make directory if not exists, as well as needed parents

    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)

    return file_path

def load_raw_data(steam_id, data_type):
    project_root = Path(__file__).resolve().parent.parent

    file_path = project_root/ "data/raw" / data_type / f"{steam_id}.json"

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


## FRIENDS DATA*******************************************************************************************************

friend_url = "https://api.steampowered.com/ISteamUser/GetFriendList/v0001/"
def get_friend(steam_id, api_key):
    parameters = {
        "key": api_key,
        "steamid": steam_id,
        "relationship": "friend",
        "format": "json"
    }
#TODO: CHANGE GET_FRIEND LOGIC TO MATCH GET_GAMES DUE TO NEW MAKE_REQUESTS FUNCTION
    response = make_request(friend_url, parameters)

    if response is None:
        print(f'Request failed for user {steam_id}')
        return None

    if response.status_code != 200:
        code = response.status_code
        message = Error_table.get(code, "Unexpected error")
        print(f'Steam API HTTP code for user {steam_id}: {code}({message})')

        return None

    try:
        return response.json()
    except ValueError:
        print(f'Invalid JSON returned for user {steam_id}')
        return None



#TODO


#TODO
#EXTRACT FRIEND IDS WITH FUNCTION
def friend_id_extract(data):
    friends = data.get("friendslist", {}).get("friends", [])

    return {
        friend['steamid'] for friend in friends
    }

#EXISTENCE CHECKS

def user_data_exists(steam_id):
    project_root = Path(__file__).resolve().parent.parent
    file_path = (
            project_root
            / "data"
            / "raw"
            / "users"
            / f"{steam_id}.json"
    )
    return file_path.exists()

def friend_data_exists(steam_id):
    project_root = Path(__file__).resolve().parent.parent
    file_path = (
        project_root
        / "data"
        / "raw"
        / "friendship"
        / f"{steam_id}.json"
    )
    return file_path.exists()





#MAKE to_process = {} SET WITH ONE OR MORE STARTING USERS



#MAKE processed_friends = set()
#WHILE LOOP QUEUE, SET MAX USER NUM LATER


def main(): #ROBUSTIFY OTHER FEATURES FOR HTTP ERRORS, THEN MISSING GAMES, PRIVATE PROFILES, ETC. THEN TEST AGAIN.
    #TODO: ADD RESAMPLING STRATEGY AND TEST WITH LIMITED STARTING USER NUMBER
    starting_id = 76561198434801247
    to_process = {starting_id}
    visited = set()

    max_users = 5 #raise limits after making more robust, 5 for testing
    processed = 0

    while to_process and processed < max_users:

        steam_id = to_process.pop()
        print(f"Processing {steam_id}")

        # ------------------------------
        #             GAMES
        # ------------------------------

        if not user_data_exists(steam_id):
            print(f"fetching games for {steam_id}...")

            game_data = get_games(steam_id, API_KEY)
            save_raw_data(game_data, steam_id, "users")
        else:
            print(f"User {steam_id} already processed")

        # -------------------------------
        #               FRIENDS
        # -------------------------------
        if not friend_data_exists(steam_id):
            print(f"fetching friends for {steam_id}...")
            friend_data = get_friend(steam_id, API_KEY)

            save_raw_data(friend_data, steam_id, "friendship")

        else:
            print(f"{steam_id} friends already processed")
            friend_data = load_raw_data(steam_id, "friendship")

        # --------------------------------------
        #               FINDING MORE USERS
        # --------------------------------------
        friend_ids = friend_id_extract(friend_data)
        to_process.update(friend_ids)

        processed += 1

        print(f'found {len(friend_ids)} friends')
        print(f"Queue size: {len(to_process)}")

#
#
if __name__ == "__main__":
    main()



