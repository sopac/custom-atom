import trafilatura
from trafilatura.spider import focused_crawler
import feedgen
from feedgen.feed import FeedGenerator, FeedEntry
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from datetime import datetime, timezone

urls = {
    "SPC_News": "https://spc.int/updates/",
    "SPC_Careers": "https://careers.spc.int/",
    "Fiji_Village": "https://www.fijivillage.com/",
}
accepted_subfolders = ["/job/", "/updates/blog/", "/news/"]


def generate():
    for name, url in urls.items():
        _, known_links = focused_crawler(url, max_seen_urls=1)
        print(f"\n{name}: {url}")
        # print(known_links)
        known_links = list(
            filter(
                lambda link: any(
                    subfolder in link for subfolder in accepted_subfolders
                ),
                known_links,
            )
        )
        print(known_links)
        # FeedGen
        generate_feed(name, url, known_links)


def generate_feed(name, source_url, links) -> bool:
    fg = FeedGenerator()
    name = name.replace("_", " ")
    fg.id(source_url)
    fg.title(name)
    fg.link(href=source_url, rel="alternate")
    fg.language("en")
    fg.description(f"Atom Feed for {name}")

    for link in links:
        fg.add_entry(entry(link))

    # fg.rss_file(f"feeds/{name.replace(" ", "_")}.xml", pretty=True)
    fg.atom_file(f"feeds/{name.replace(' ', '_')}.atom", pretty=True)
    return True


def entry(url) -> FeedEntry:
    url_content = trafilatura.fetch_url(url)
    obj = trafilatura.bare_extraction(url_content, with_metadata=True)

    fe = FeedEntry()
    fe.id(url)
    fe.title(obj.title if obj.title else url)

    if obj.description:
        fe.description(obj.description)
    elif obj.text:
        fe.description(obj.text[:200] + "..." if len(obj.text) > 200 else obj.text)
    else:
        fe.description("No description available")

    fe.content(obj.text if obj.text else "No content available")
    fe.link(href=url, rel="alternate")

    if obj.date:
        # Parse string date to datetime and add timezone
        if isinstance(obj.date, str):
            date_obj = datetime.fromisoformat(obj.date.replace("Z", "+00:00"))
        else:
            date_obj = obj.date
        # Add timezone if not present
        if date_obj.tzinfo is None:
            date_obj = date_obj.replace(tzinfo=timezone.utc)
        fe.published(date_obj)
        fe.updated(date_obj)
    else:
        now = datetime.now(timezone.utc)
        fe.published(now)
        fe.updated(now)

    return fe


# FastAPI Entry Point
app = FastAPI()


@app.get("/")
def read_root():
    return [{"App": "Custom ATOM Feeds (Sachin)"}, {"Feeds": tuple(urls.keys())}]


@app.get("/generate")
def generate_root():
    res: bool = generate()
    if res:
        return {"Status": "Complete"}
    else:
        return {"Status": "Failed"}


app.mount("/feeds", StaticFiles(directory="feeds"), name="feeds")


def main():
    print("custom-atom")


if __name__ == "__main__":
    main()
    generate()
    print("\nFinished.")
