# news-digest

A GitHub Action fetches the feeds in `feeds.json` each morning (5:20 AM Sydney) and commits them to `data/latest.json`, keeping a 14-day archive in `data/archive/`.

A scheduled Claude run then reads `data/latest.json` and the swipe feedback, clusters and ranks the stories, and writes the day's digest to the Morning digest page.

To run it manually, go to Actions → Fetch feeds → Run workflow.
