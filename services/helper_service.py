import requests
from typing import Any

API_URL = "http://127.0.0.1:8000/ask"
API_URL_CQ = "http://127.0.0.1:8000/re-ask"
API_TIMEOUT_SECONDS = 6000

def clean_column_name(column_name: str) -> str:
    """
    Convert Power BI column names such as:
    Dim_Line[Production Line]
    [Defect Rate %]

    into readable names:
    Production Line
    Defect Rate %
    """

    if "[" in column_name and "]" in column_name:
        return column_name.split("[")[-1].replace("]", "").strip()

    return column_name.strip()


def extract_powerbi_rows(
    results: dict[str, Any],
) -> list[dict[str, Any]]:
    """
    Extract rows from the Power BI Execute Queries API response.
    """
    print(f"Results : {results}")
    if not results:
        return []
    
    results = results.get(
        "results",
        []
    )

    if not results:
        return []
    
    tables = results[0].get("tables", [])
    print(f"tables : {tables}")
    if not tables:
        return []

    rows = tables[0].get("rows", [])
    print(f"Rows : {rows}")
    if not isinstance(rows, list):
        return []

    return rows

def request_powerbi_report(
    question: str,
    memory_confirmed: str
) -> dict[str, Any]:
    """
    Call the FastAPI backend and return the JSON response.
    """

    try:
        response = requests.post(
            API_URL,
            json={
                "user_id": "ajith",
                "question": question,
                "memory_confirmed":memory_confirmed
            },
            timeout=API_TIMEOUT_SECONDS,
        )
        print(f"Response from backend :  {response.text!r}")

    except requests.exceptions.Timeout as exc:
        raise RuntimeError(
            "The report request timed out. "
            "The model or Power BI service may still be processing."
        ) from exc

    except requests.exceptions.ConnectionError as exc:
        raise RuntimeError(
            "Unable to connect to the FastAPI backend. "
            "Confirm that Uvicorn is running on port 8000."
        ) from exc

    except requests.exceptions.RequestException as exc:
        raise RuntimeError(
            f"Report request failed: {exc}"
        ) from exc

    try:
        response_data = response.json()
        print(f"Response JSON : {response_data}")
    except ValueError as exc:
        raise RuntimeError(
            f"The backend returned invalid JSON: {response.text!r}"
        ) from exc

    if response.status_code != 200:
        error_detail = response_data.get(
            "detail",
            response.text,
        )

        raise RuntimeError(
            f"Backend returned HTTP "
            f"{response.status_code}: {error_detail}"
        )
    print(f"Response data success or not : {response_data.get('success', False)}")
    print(response_data.get("success", False))
    if response_data.get("success") not in ("True", "clarification"):
        raise RuntimeError(
            "The backend did not confirm successful report generation."
        )
    return response_data

def execute_dax(
    dax: str,
) -> dict[str, Any]:
    """
    Call the FastAPI backend and return the JSON response.
    """

    try:
        response = requests.post(
            API_URL_CQ,
            json={
                "dax": dax,
            },
            timeout=API_TIMEOUT_SECONDS,
        )
        print(f"Response from backend :  {response.text!r}")

    except requests.exceptions.Timeout as exc:
        raise RuntimeError(
            "The report request timed out. "
            "The model or Power BI service may still be processing."
        ) from exc

    except requests.exceptions.ConnectionError as exc:
        raise RuntimeError(
            "Unable to connect to the FastAPI backend. "
            "Confirm that Uvicorn is running on port 8000."
        ) from exc

    except requests.exceptions.RequestException as exc:
        raise RuntimeError(
            f"Report request failed: {exc}"
        ) from exc

    try:
        response_data = response.json()
        print(f"Response JSON : {response_data}")
    except ValueError as exc:
        raise RuntimeError(
            f"The backend returned invalid JSON: {response.text!r}"
        ) from exc

    if response.status_code != 200:
        error_detail = response_data.get(
            "detail",
            response.text,
        )

        raise RuntimeError(
            f"Backend returned HTTP "
            f"{response.status_code}: {error_detail}"
        )
    print(f"Response data success or not : {response_data.get('success', False)}")
    print(response_data.get("success", False))
    if response_data.get("success") not in ("True", "clarification"):
        raise RuntimeError(
            "The backend did not confirm successful report generation."
        )
    return response_data