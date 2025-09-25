# modular/tests/test_agoda_suggest.py

try:
    from modular.scraper_service.scrapers.agoda import AgodaScraper
except ModuleNotFoundError:
    from scraper_service.scrapers.agoda import AgodaScraper

scraper = AgodaScraper()

# Try a short prefix that will trigger multiple suggestions
query = "Del"

results = scraper.suggest(query=query)

print(f"Found {len(results)} suggestions for '{query}':\n")
for s in results:
    print(f"🏙  City: {s['city']}")
    print(f"   🌍 Country: {s['country']}")
    print(f"   📊 Score: {s['score']}")
    print(f"   📌 Top spots: {s['top_spots']}\n")
