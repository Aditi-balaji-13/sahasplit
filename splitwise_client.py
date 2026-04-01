"""
Splitwise API v3.0 client.
Docs: https://dev.splitwise.com/
"""
from typing import Dict, List, Optional

import requests

BASE = "https://secure.splitwise.com/api/v3.0"


class SplitwiseClient:
    def __init__(self, access_token: str):
        self._session = requests.Session()
        self._session.headers.update({"Authorization": f"Bearer {access_token}"})

    # ------------------------------------------------------------------
    # User
    # ------------------------------------------------------------------

    def get_current_user(self) -> Dict:
        resp = self._session.get(f"{BASE}/get_current_user")
        resp.raise_for_status()
        data = resp.json()
        user = data.get("current_user") or data.get("user")
        if not user:
            raise RuntimeError(f"Unexpected Splitwise response: {data}")
        return user

    # ------------------------------------------------------------------
    # Friends
    # ------------------------------------------------------------------

    def get_friends(self) -> List[Dict]:
        resp = self._session.get(f"{BASE}/get_friends")
        resp.raise_for_status()
        return [
            {
                "id": f["id"],
                "name": " ".join(filter(None, [f.get("first_name", ""), f.get("last_name") or ""])).strip(),
                "email": f.get("email") if isinstance(f.get("email"), str) else (f.get("email") or {}).get("email", ""),
            }
            for f in resp.json().get("friends", [])
        ]

    # ------------------------------------------------------------------
    # Groups
    # ------------------------------------------------------------------

    def get_groups(self) -> List[Dict]:
        resp = self._session.get(f"{BASE}/get_groups")
        resp.raise_for_status()
        return [
            {
                "id": g["id"],
                "name": g["name"],
                "member_count": len(g.get("members", [])),
            }
            for g in resp.json().get("groups", [])
            if g["id"] != 0  # id=0 is the Splitwise "non-group" placeholder
        ]

    # ------------------------------------------------------------------
    # Expenses
    # ------------------------------------------------------------------

    def create_expense(
        self,
        cost: str,
        description: str,
        group_id: Optional[int],
        users: List[Dict],
    ) -> Optional[Dict]:
        """
        Create an expense with explicit per-user paid/owed shares.

        `users` is a list of dicts:
            [{"user_id": 123, "paid_share": "30.00", "owed_share": "15.00"}, ...]

        Splitwise's API expects flat keys like users__0__user_id in the POST
        body, so we build those from the list.
        """
        payload: Dict = {
            "cost": cost,
            "description": description,
            "currency_code": "USD",
            "split_equally": False,
        }
        if group_id:
            payload["group_id"] = group_id

        for i, u in enumerate(users):
            payload[f"users__{i}__user_id"] = u["user_id"]
            payload[f"users__{i}__paid_share"] = u["paid_share"]
            payload[f"users__{i}__owed_share"] = u["owed_share"]

        resp = self._session.post(f"{BASE}/create_expense", data=payload)

        if resp.status_code != 200:
            raise RuntimeError(
                f"Splitwise returned {resp.status_code}: {resp.text[:300]}"
            )

        data = resp.json()
        errors = data.get("errors", {})
        if errors and any(v for v in errors.values()):
            raise RuntimeError(f"Splitwise validation errors: {errors}")

        expenses = data.get("expenses", [])
        return expenses[0] if expenses else None
