from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import requests

from moovita_pm_agent.models import DriveDocument, StakeholderMessage


class MCPClientError(RuntimeError):
    """Raised when MCP integration calls fail."""


class MCPBaseClient:
    def __init__(self, endpoint: str, api_key: str = "", timeout_seconds: int = 20) -> None:
        self.endpoint = endpoint.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.session = requests.Session()
        headers: Dict[str, str] = {"Accept": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        self.session.headers.update(headers)

    def _get(self, path: str = "", params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        if not self.endpoint:
            raise MCPClientError("MCP endpoint is not configured.")
        url = f"{self.endpoint}/{path.lstrip('/')}" if path else self.endpoint
        response = self.session.get(url, params=params or {}, timeout=self.timeout_seconds)
        try:
            response.raise_for_status()
        except requests.HTTPError as exc:
            raise MCPClientError(f"GET {url} failed: {exc}") from exc
        try:
            payload = response.json()
        except ValueError as exc:
            raise MCPClientError(f"GET {url} returned non-JSON response.") from exc
        if not isinstance(payload, dict):
            raise MCPClientError(f"GET {url} returned invalid payload format.")
        return payload


class WebhookMCPClient(MCPBaseClient):
    """
    Reads incoming stakeholder messages from a webhook-style MCP endpoint.

    Expected response shape (flexible keys are accepted):
    {
      "messages": [
        {"id": "...", "sender": "...", "text": "...", "timestamp": "..."}
      ],
      "next_cursor": "opaque-cursor"
    }
    """

    def fetch_new_messages(self, cursor: Optional[str]) -> Tuple[List[StakeholderMessage], Optional[str]]:
        params: Dict[str, Any] = {}
        if cursor:
            params["cursor"] = cursor
        payload = self._get(params=params)
        raw_messages = payload.get("messages") or payload.get("data") or []
        next_cursor = payload.get("next_cursor") or payload.get("cursor")
        messages: List[StakeholderMessage] = []
        if not isinstance(raw_messages, list):
            raise MCPClientError("Webhook payload field 'messages' must be a list.")

        for item in raw_messages:
            if not isinstance(item, dict):
                continue
            message_id = str(item.get("id") or item.get("message_id") or "").strip()
            sender = str(item.get("sender") or item.get("from") or "unknown").strip()
            text = str(item.get("text") or item.get("message") or "").strip()
            timestamp = str(item.get("timestamp") or item.get("created_at") or "").strip()
            if not message_id or not text:
                continue
            messages.append(
                StakeholderMessage(
                    id=message_id,
                    sender=sender or "unknown",
                    text=text,
                    timestamp=timestamp or "",
                )
            )
        return messages, str(next_cursor) if next_cursor else None


class GDriveMCPClient(MCPBaseClient):
    """
    Searches documents in Google Drive through MCP.

    Expected endpoint pattern: <base>/search?folder=<name>&q=<query>&limit=<n>
    """

    def search_documents(self, folder_name: str, query: str, limit: int = 5) -> List[DriveDocument]:
        payload = self._get(
            path="search",
            params={"folder": folder_name, "q": query, "limit": limit},
        )
        raw_documents = payload.get("documents") or payload.get("files") or payload.get("results") or []
        if not isinstance(raw_documents, list):
            raise MCPClientError("Drive payload documents field must be a list.")
        documents: List[DriveDocument] = []
        for item in raw_documents:
            if not isinstance(item, dict):
                continue
            doc_id = str(item.get("id") or item.get("file_id") or "").strip()
            name = str(item.get("name") or item.get("title") or "").strip()
            if not doc_id and not name:
                continue
            documents.append(
                DriveDocument(
                    id=doc_id or name,
                    name=name or doc_id,
                    snippet=str(item.get("snippet") or ""),
                    content=str(item.get("content") or ""),
                    url=str(item.get("url") or item.get("webViewLink") or ""),
                )
            )
        return documents

