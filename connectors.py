# connectors.py
# Demo connectors to fetch offers. Replace with real API integrations.
import time
import random

def fetch_from_shopee(config):
    # Mock: return some offers based on keywords
    now = int(time.time())
    sample = [
        { "id": f"shp-{now}-{i}", "title": f"Quadro Decorativo {i}", "price": 79.90 - i, "old_price": 199.90, "discount_pct": 60-i, "url": "https://shopee.example/product/"+str(i) } for i in range(1,4)
    ]
    return sample

def fetch_from_mercadolivre(config):
    now = int(time.time())
    sample = [
        { "id": f"ml-{now}-{i}", "title": f"Poster Art {i}", "price": 49.90 + i, "old_price": 129.90, "discount_pct": 60-i, "url": "https://mercadolivre.example/product/"+str(i) } for i in range(1,4)
    ]
    return sample

def fetch_from_amazon(config):
    now = int(time.time())
    sample = [
        { "id": f"amz-{now}-{i}", "title": f"Moldura Premium {i}", "price": 99.90 + i*10, "old_price": 249.90, "discount_pct": 55-i, "url": "https://amazon.example/product/"+str(i) } for i in range(1,4)
    ]
    return sample

# A unified fetcher which calls enabled connectors
def fetch_offers(config):
    offers = []
    if config.get('enable_shopee'):
        offers += fetch_from_shopee(config)
    if config.get('enable_mercadolivre'):
        offers += fetch_from_mercadolivre(config)
    if config.get('enable_amazon'):
        offers += fetch_from_amazon(config)
    # basic filtering
    min_discount = int(config.get('min_discount') or 10)
    filtered = [o for o in offers if (o.get('discount_pct') or 0) >= min_discount]
    return filtered
