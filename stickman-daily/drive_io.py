"""Google Drive: read existing MindSketch titles and upload the finished MP4 to the Queue folder.
Uses the same OAuth secrets as the mindsketch-uploader repo (GOOGLE_CLIENT_ID / _SECRET / _REFRESH_TOKEN)."""
import os
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload


def drive():
    creds = Credentials(token=None, refresh_token=os.environ["GOOGLE_REFRESH_TOKEN"],
                        token_uri="https://oauth2.googleapis.com/token",
                        client_id=os.environ["GOOGLE_CLIENT_ID"], client_secret=os.environ["GOOGLE_CLIENT_SECRET"])
    creds.refresh(Request())
    return build("drive", "v3", credentials=creds, cache_discovery=False)


def list_titles(svc, folder_ids):
    names = []
    for fid in folder_ids:
        if not fid: continue
        token = None
        while True:
            res = svc.files().list(q=f"'{fid}' in parents and trashed = false and mimeType contains 'video/'",
                                   fields="nextPageToken, files(name, createdTime)", orderBy="createdTime desc",
                                   pageSize=100, pageToken=token).execute()
            names += [f["name"] for f in res.get("files", [])]
            token = res.get("nextPageToken")
            if not token: break
    return [n.replace("#shorts", "").replace(".mp4", "").strip() for n in names]


def upload(svc, path, name, folder_id):
    media = MediaFileUpload(path, mimetype="video/mp4", resumable=True)
    f = svc.files().create(body={"name": name, "parents": [folder_id]}, media_body=media, fields="id, name").execute()
    return f["id"]
