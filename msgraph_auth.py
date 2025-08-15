import os
import requests
from decouple import config

TENANT_ID = config("TENANT_ID", cast=str, default="seu-tenant-id")
CLIENT_ID = config("CLIENT_ID", cast=str, default="seu-client-id")
CLIENT_SECRET = config("CLIENT_SECRET", cast=str, default="seu-client-secret")

TOKEN_URL = f"https://login.microsoftonline.com/{TENANT_ID}/oauth2/v2.0/token"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
cert_path = os.path.join(BASE_DIR, "Kaspersky_CA.pem")
def get_access_token():
    data = {
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "grant_type": "client_credentials",
        "scope": "https://graph.microsoft.com/.default"
    }

    response = requests.post(TOKEN_URL, data=data,verify=cert_path)
    response.raise_for_status()

    access_token = response.json()["access_token"]
    return access_token
