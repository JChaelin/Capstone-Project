from pymongo import MongoClient
from urllib.parse import urlparse
from datetime import datetime

client = MongoClient("mongodb://mongodb:27017/")
db = client["url_checker"]

def is_blacklisted_url(url: str) -> bool:
    collection = db["blacklist_urls"]
    return collection.find_one({"url": url}) is not None

def is_whitelisted_domain(url: str) -> bool:
    domain = urlparse(url).netloc
    collection = db["whitelist_urls"]
    return collection.find_one({"domain": domain}) is not None

def insert_blacklist_url(url: str, source: str = "dynamic"):
    collection = db["blacklist_urls"]
    if collection.find_one({"url": url}):
        return
    collection.insert_one({
        "url": url,
        "source": source,
        "timestamp": datetime.utcnow()
    })

def insert_whitelist_domain(domain: str):
    collection = db["whitelist_urls"]
    if collection.find_one({"domain": domain}):
        return
    collection.insert_one({
        "domain": domain,
        "timestamp": datetime.utcnow()
    })
