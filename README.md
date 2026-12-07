# HerdSignal

A daily read for dairy operators. This repo is the whole publication: the issue files,
the script that turns them into the site, and the two workflows that publish it.

## How a brief gets published

1. The scheduled run writes `issues/YYYY-MM-DD.json`, appends to `ledger.json`, and pushes
   its working branch (named `claude/...`).
2. `collect.yml` copies only `issues/` and `ledger.json` from that branch onto `main`,
   checks that the site builds, and starts `publish.yml`.
3. `publish.yml` runs `python3 build.py` and deploys the result to GitHub Pages.

Nothing else on a run's branch can reach `main`. The built site (`docs/`) is not stored
in the repo.

## The build's guards

`build.py` stops, and nothing is published, if an issue file contains operator QA text,
a redirect-wrapped or tracking-tailed link, or an item with a missing field.

It also drops repeat stories. Each item in issues dated November 27, 2026 or later is
compared with every item from the previous 30 days. An item is dropped when its headline
closely matches an earlier one, or when it leads with the same dollar or percent figures on
the same topic. Dropped items are printed in the workflow log with the earlier date they
matched, and the issue file itself is not changed. The build stops only if every item in
the newest issue is a repeat. To see what the check would catch across all issues, run
`python3 build.py --check-repeats`.

## Unpublishing

Delete the issue file from `issues/` on `main`. The site rebuilds without it.

## Settings

`config.json` holds the name, tagline, footer, disclaimer (shown under the footer on every
page and in the feed description), contact address (`contact_email`, shown as a
"Questions or corrections" line on every page when set, hidden when empty), site address
(`site_url`), email signup address (`signup_action`) and custom domain (`cname`). Leave `cname` empty until the
domain is registered and pointed at GitHub Pages.

## Issue file format

```json
{
  "date": "2026-11-16",
  "intro": "Two sentences on the day's throughline.",
  "items": [
    {
      "section": "Animal health",
      "headline": "Short, plain, specific",
      "body": "What happened.",
      "why": "Why it matters to a dairy operator.",
      "url": "https://canonical-source-link",
      "source_name": "USDA"
    }
  ]
}
```

Items appear in the order listed. The first item's headline is the issue's title in the
archive and the feed.

## Email delivery (Kit)

`build.py` also writes the newest issue as an email to `docs/email/latest.json`, with inline
styles. `send_kit.py` runs after the build in the publish workflow and hands that email to
Kit. It skips itself unless all of these are true: the `KIT_API_KEY` repository secret is
set, the newest issue is dated today in Central time, and Kit has no broadcast with the same
subject yet.

Set up once:

1. In Kit, make a form and copy its numeric id. Set `signup_action` in `config.json` to
   `https://app.kit.com/forms/<FORM_ID>/subscriptions`. The site's form posts the field
   `email_address`, which is the name Kit expects.
2. In Kit, enter the postal address Kit puts in every email footer (the law requires one),
   and authenticate the sending domain.
3. Add the Kit API key as the repository secret `KIT_API_KEY`.
4. Leave the repository variable `KIT_MODE` unset for the first days: each issue is saved
   in Kit as a draft, so you can check it. Set `KIT_MODE` to `send` to have each issue
   scheduled `kit_send_delay_minutes` (default 30) after it is built, which leaves time to
   cancel it in Kit.

Optional: `kit_template_id` in `config.json` picks a Kit email template other than the
account default.
