# PiPi Tea Help Center (static site)

A mobile-friendly copy of the PiPi Tea Help Center that runs on GitHub Pages. It uses the PiPi Tea plum, lilac and cream palette and the cream logo, with a layout based on the Resilia contact page: big search hero, topic cards, popular questions, then a "reach out" section (Live chat, Contact form, Email us, Call us) that repeats on every page.

It has 5 topics and 22 articles, with search that runs in the browser. No server, no build step needed to publish.

## Publish on GitHub Pages

1. On GitHub, click **New repository**. Name it (for example `pipitea-help-center`). Keep it **Private** until you're ready, or choose Public.
2. Click **uploading an existing file**, drag in everything from this folder (including the `assets`, `articles` and `categories` folders and the hidden `.nojekyll` file), then **Commit changes**.
3. Go to **Settings > Pages**. Under **Build and deployment**, pick **Deploy from a branch**, branch `main`, folder `/ (root)`, then **Save**.
4. After a minute the site is live at `https://<your-username>.github.io/<repo-name>/`.

Note: GitHub Pages on a private repo needs a paid GitHub plan. On a free plan the repo has to be public for Pages to work.

## Show the support email in the Email us card

The "Reach out" section on every page has four cards: Live chat, Contact form, Email us and Call us. The Email us card shows your support address and "Available 24/7". The address is a setting, so it is not in the page files: open `assets/js/config.js` on GitHub (pencil icon), put the address between the quotes after `supportEmail:`, and commit. No rebuild needed. Visitors can click it to open their email app.

## Search engines

The site is set to **noindex** by default, because it repeats content from `pipitea.com/apps/help` and you probably don't want two copies competing in Google. To allow indexing, run `python tools/build.py --index` and upload the changed files.

## Change the look

- Colors, fonts, corner radius and page width are in the block at the top of `assets/css/styles.css`.
- The logo and topic images are in `assets/img/`. The home page photo is `assets/img/hero-steam.webp`.
- Copy that isn't an article (hero text, contact cards, footer links) is in `tools/build.py`. Edit it, then run `python tools/build.py`.

## Refresh the articles from the live help center

Needs Python 3 and `pip install beautifulsoup4`.

```
python tools/crawl.py     # re-reads pipitea.com/apps/help into tools/data.json
python tools/build.py     # rebuilds every page and the search index
```

Then upload the changed files. The site is a snapshot, so it won't update on its own.

## What links out

- **Track my order** goes to the ParcelPanel page on pipitea.com.
- **Live chat** goes to the live help center, where the chat widget runs.
- **Call us** is a `tel:` link (1 888 658 8048). Hours shown: chat Mon-Fri 8:00 AM-5:00 PM ET, phone Mon-Sat 8:00 AM-8:00 PM ET.
- Footer links go to the store pages on pipitea.com.

## Folder map

```
index.html            home page
404.html              page not found
categories/           one page per topic
articles/             one page per article
search-index.json     what the search box reads
assets/css/styles.css all styling (brand tokens at the top)
assets/js/app.js      search and the Email us card
assets/js/config.js   site settings (support email)
assets/img/           logo, icons, topic images, home page photo
tools/                crawl.py, build.py, data.json
```
