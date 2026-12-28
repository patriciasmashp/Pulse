import json
import re
from datetime import datetime
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

from .storage import Post

places = {
    "Россия": "росси[яиюей]+|москв[аыеу]|питер[ае]?|спб|санкт-петербург[ае]?|казан[ьи]|новосибирск[ае]?|рф",
    "Казахстан": "казахстан[ае]?|алматы|астан[аеы]|алма-ата",
    "Беларусь": "беларус[ьи]|минск[ае]?|белорусси[яи]",
    "Узбекистан": "узбекистан[ае]?|ташкент[ае]?",
    "Кыргызстан": "кыргызстан[ае]?|киргизи[яи]|бишкек[ае]?",
    "Армения": "армени[яи]|ереван[ае]?",
    "Азербайджан": "азербайджан[ае]?|баку",
    "Таджикистан": "таджикистан[ае]?|душанбе",
    "Молдова": "молдов[аеы]|кишин[её]в[ае]?",
    "Туркменистан": "туркменистан[ае]?|ашхабад[ае]?",
}


def region(body):
    found = [
        k
        for k, p in places.items()
        if re.search(r"\b(" + p + r")\b", body, re.IGNORECASE)
    ]
    return found[0] if len(found) == 1 else "Не определено"


def safe_link(link):
    url = urlsplit(link or "")
    if url.scheme == "https" and url.netloc in {
        "threads.net",
        "www.threads.net",
        "threads.com",
        "www.threads.com",
    }:
        return link
    return ""


def normalize(row, category, query):
    body = row.get("text") or ""
    if not re.search("[а-яё]", body, re.IGNORECASE):
        return None
    timestamp = datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00"))
    return Post(
        int(timestamp.timestamp()),
        category,
        query,
        region(body),
        row.get("username") or "",
        body[:600],
        safe_link(row.get("permalink")),
    )


class Threads:
    def __init__(self, token):
        self._token = token

    def _get(self, path, **params):
        request = Request(
            "https://graph.threads.net/" + path + "?" + urlencode(params),
            headers={"Authorization": "Bearer " + self._token},
        )
        with urlopen(request, timeout=18) as response:
            return json.load(response)

    def search(self, query):
        return self._get(
            "keyword_search",
            q=query,
            search_type="RECENT",
            fields="id,username,text,timestamp,permalink",
            limit=50,
        )["data"]

    def username(self):
        return self._get("me", fields="username").get("username")
