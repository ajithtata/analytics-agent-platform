import requests
import os
from msal import ConfidentialClientApplication
from dotenv import load_dotenv

class PowerBIService:

    def get_token():
        load_dotenv()
        CLIENT_ID = os.getenv("CLIENT_ID")
        CLIENT_SECRET = os.getenv("CLIENT_SECRET")
        TENANT_ID = os.getenv("TENANT_ID")

        AUTHORITY = f"https://login.microsoftonline.com/{TENANT_ID}"

        SCOPE = [
            "https://analysis.windows.net/powerbi/api/.default"
        ]
        app = ConfidentialClientApplication(
            CLIENT_ID,
            authority=AUTHORITY,
            client_credential=CLIENT_SECRET
        )

        token = app.acquire_token_for_client(
            scopes=SCOPE
        )

        return token["access_token"]

    def execute_dax(dax_query):
        load_dotenv()
        token = PowerBIService.get_token()
        DATASET_ID = os.getenv("DATASET_ID")

        url = f"https://api.powerbi.com/v1.0/myorg/datasets/{DATASET_ID}/executeQueries"

        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

        body = {
            "queries": [
                {
                    "query": dax_query
                }
            ]
        }

        response = requests.post(
            url,
            headers=headers,
            json=body
        )
        print (response)
        return response.json()
    
    def run(
        self,
        dax
    ):
        return PowerBIService.execute_dax(dax)

    