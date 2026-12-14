# richardguise.me

My personal site: home, about, projects, blog and contact. It's built with
[Jekyll](https://jekyllrb.com/), which GitHub Pages runs for free, so there is
nothing to build or install in order to publish.

## What's where

| To change…                       | Edit                                   |
|----------------------------------|----------------------------------------|
| Name, tagline, social links      | `_config.yml`                          |
| Home page text                   | `index.html`                           |
| About page story                 | `about.html`                           |
| Experience, certs, education     | `_data/resume.yml`                     |
| Projects (and home "Selected work") | `_data/projects.yml` (`featured: true` puts it on the home page) |
| Contact page                     | `contact.html`, `assets/js/contact.js` |
| Colours, fonts, layout           | `assets/css/style.css`                 |
| Photos                           | `assets/img/`                          |

## Writing a blog post

1. Copy `_drafts/post-template.md` into `_posts/`.
2. Rename it `YYYY-MM-DD-short-title.md`, e.g. `2027-01-20-my-first-lab.md`.
   The date is the publish date; `short-title` becomes the address:
   `/blog/2027/01/my-first-lab/`.
3. Set the `title`, `description` and `tags` at the top, write in Markdown, and save.

That's it: the blog list, the home page's "Latest writing", the RSS feed and
the older/newer links all update on their own. Everything above `<!--more-->`
is used as the preview text if you don't give a `description`.

Files in `_drafts/` are never published, so keep work in progress there.

## The contact form

There's no server and no third-party form service. Behaviour depends on
`contact_email` in `_config.yml`:

- **empty (current)**: the visitor's message is copied to their clipboard and
  your LinkedIn profile opens in a new tab, ready for them to paste it into a message.
  If the browser blocks copying, the message is shown and pre-selected so they can copy it.
- **an address**: the visitor's own email app opens with your address, a subject
  and their message already filled in.

## Previewing on this computer

Option A: quick Python preview (no Ruby needed)

```powershell
python -m venv .venv
.venv\Scripts\pip install python-liquid markdown pyyaml
```

Then, whenever you want to look:

```powershell
.venv\Scripts\python _tools\preview.py
```

Open http://localhost:4000. Add `--drafts` to include posts from `_drafts/`.
This imitates Jekyll closely enough for checking pages and posts; the RSS feed
and sitemap are only produced by the real build on GitHub.

Option B: the real Jekyll. Install Ruby (rubyinstaller.org, "with Devkit"), then
run `bundle install` once and `bundle exec jekyll serve` each time.

## Publishing for free on GitHub Pages (when you're ready)

Nothing has been published yet. When you want it live:

1. Create a free GitHub account if you don't have one, and a new **public** repository,
   e.g. `rguise.github.io` or `personal-site`.
2. Upload this folder to it (GitHub Desktop is the easiest way). `.gitignore` already
   keeps the CV PDF, the original `family.png` and build output out of the repository.
3. In the repository: **Settings → Pages → Build and deployment → Source: Deploy from a branch**,
   choose `main` and `/ (root)`, and save. After a minute the site is live at
   `https://<username>.github.io/…`.
   - If the repository is *not* named `<username>.github.io`, set
     `baseurl: "/personal-site"` (the repository name) in `_config.yml` until you
     connect your own domain.

### Moving richardguise.me over from Google Sites

1. In Google Sites, remove the custom domain from the old site (Settings → Custom domains).
2. At your domain registrar, set the DNS records:
   - `www` → **CNAME** → `<username>.github.io`
   - `@` (apex) → **A** records `185.199.108.153`, `185.199.109.153`,
     `185.199.110.153`, `185.199.111.153`
3. In GitHub **Settings → Pages → Custom domain**, enter `www.richardguise.me`, save
   (GitHub adds a `CNAME` file), wait for the DNS check, and tick **Enforce HTTPS**.
4. Make sure `_config.yml` has `url: "https://www.richardguise.me"` and `baseurl: ""`.

DNS changes can take up to a day to reach everyone.
