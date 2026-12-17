from pathlib import Path
import requests
import json
from datetime import date 


import os
from dotenv import load_dotenv

load_dotenv(dotenv_path="./.env")

API_KEY = os.getenv("API_KEY")

CHANNEL_HANDLE = "MrBeast"

BASE_DIR = Path(__file__).resolve().parent      # carpeta del script
# Si el script está en una subcarpeta (p. ej. src/), usa .parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_FILE = DATA_DIR / f"{CHANNEL_HANDLE}_{date.today()}.json"


max_results = 50

def get_playlist_id(channel_handle):

    try:
        url = f"https://youtube.googleapis.com/youtube/v3/channels?part=contentDetails&forHandle={channel_handle}&key={API_KEY}"
        response = requests.get(url)
        data = response.json()
        channel_items = data['items'][0]
        channel_playlistId = channel_items['contentDetails']['relatedPlaylists']['uploads']

        #print(channel_playlistId)
        return channel_playlistId
    
    except (KeyError, IndexError):
        print("Error occurred while fetching playlist ID.")
        return None
    


def get_video_ids(playlistId):

    video_ids = []

    pageToken = None
    
    base_url=f"https://youtube.googleapis.com/youtube/v3/playlistItems?part=contentDetails&maxResults={max_results}&playlistId={playlistId}&key={API_KEY}"

    try:
        while True:
            url = base_url
            if pageToken:
                url += f"&pageToken={pageToken}"

            response = requests.get(url)
            data = response.json()

            for item in data['items']:
                video_id = item['contentDetails']['videoId']
                video_ids.append(video_id)

            pageToken = data.get('nextPageToken')
            if not pageToken:
                break

        return video_ids
    
    except requests.exceptions.RequestException as e:
        print(f"Error occurred while fetching video IDs: {e}")
        return video_ids
    

def batch_list(video_id_list,batch_size):
    for video_id in range(0, len(video_id_list), batch_size):
        yield video_id_list[video_id:video_id + batch_size]



def extract_video_data(video_id_list):

    video_data = []

    for batch in batch_list(video_id_list, max_results):
        ids = ",".join(batch)
        url = f"https://youtube.googleapis.com/youtube/v3/videos?part=contentDetails&part=snippet&part=statistics&id={ids}&key={API_KEY}"
        
        try:
            response = requests.get(url)
            data = response.json()

            for item in data['items']:
                video_info = {
                    "videoId": item['id'],
                    "title": item['snippet']['title'],
                    "description": item['snippet']['description'],
                    "publishedAt": item['snippet']['publishedAt'],
                    "viewCount": item['statistics'].get('viewCount', 0),
                    "likeCount": item['statistics'].get('likeCount', 0),
                    "commentCount": item['statistics'].get('commentCount', 0),
                    "duration": item['contentDetails']['duration']

                }
                video_data.append(video_info)

        except requests.exceptions.RequestException as e:
            print(f"Error occurred while fetching video data: {e}")

    return video_data



def save_to_jason(extracted_data,output_file=OUTPUT_FILE):
    output_file = Path(output_file)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(extracted_data, f, ensure_ascii=False, indent=4)


if __name__ == "__main__":
    playlistId = get_playlist_id(CHANNEL_HANDLE)
    video_ids = get_video_ids(playlistId)
    video_data = extract_video_data(video_ids)
    save_to_jason(video_data)
