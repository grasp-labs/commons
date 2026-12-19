---
name: commons-publish
description: Publish content to Commons. Playbooks (ds-file plus KG node), courses (BFF /api/web-api/courses), books (ds-file book/ prefix), public site pages (content/site, replacing the Site CMS) and legal policy versions (content/policies), privately or public via safe aic content plan/apply. Use when writing, uploading, updating or making public a playbook, course, book, public site page, or terms, privacy or cookie policy.
---

# Publish to Commons

File `https://grasp-daas.com/api/file[-dev]/v2`, KG `https://grasp-daas.com/api/knowledge-graph[-dev]/v1`,
app `https://dev.aic-project.com` | `https://aic-project.com`.

## Playbook (AI-discoverable guidance)

1. Markdown with frontmatter `name`, `description`, `when_to_use`, `prefer_skills: []`,
   `related_tools: [...]`; short body, link to the book for depth.
2. `POST /file/` `{"file_path": "playbook/<domain>/<slug>.md", "status": "active", "tags": {"kind": "playbook", "domain": "<domain>"}}`
   → `id`; then `PUT /file/<id>/content/` (`text/plain`).
3. `POST /node/` (required for discovery):
   `{"name": "playbook:<slug>", "type": "unknown", "status": "active", "rag_summary": "<description>", "content_type": "text/markdown", "uri": "dsfile://<id>", "external_id": "<id>", "tags": {"kind": "playbook", "domain": "<domain>"}}`.

Gateway models find it via `discover_tools` → `expand_tool`. Playbooks are ranked by outcome.

## Course

`POST {app}/api/web-api/courses` (Bearer), body `CourseSaveContract`: `name`, `slug`, `description`, `theme`, `status`,
`is_public`, `acl {owners: [≥1], viewers}`, `steps[{id, title, content_loaded: true, removed_column_ids: [],
columns: [{id, type: "markdown", content, width: 100, vertical_align: "top", image_alt: ""}]}]`,
`step_order`, `removed_step_ids`, `remove_cover: false`, `remove_background: false`.
Update with `PUT {app}/api/web-api/courses/{public_|tenant_}<slug>`; stored at `courses/<prefixed slug>/`.

## Book

One file per chapter: `book/<book>/<NN>-<chapter>.md`, tags `kind=book`, `book=<book>`.

## Public site pages

The public site source is `content/site/` in the staff control repository; it
replaces the whole site on publication, so never edit pages in the CMS editor.
Read `docs/content/SITE.md` there first. A page is a directory named after its
default-locale slug, nested like the site menu, with `page.yaml` and one
`<locale>.html` per translation.

1. `aic content new-site-page home/about --title "About"` creates a hidden page;
   `aic content new-site-image FILE` adds an image and prints its `<img>` tag.
2. Write safe HTML (headings, sections, lists, tables, links, `details`, site
   images, and the contact-form block; no scripts, forms, embeds, or inline
   styles); put styles in `styles.css` under `.site-page`. Set `visible: true`.
3. Run `aic content validate` until it passes.
4. A person with a staff account plans with
   `aic content plan --kind site --issuer public --env dev`, reviews, and applies.

## Legal policies

Terms of use, privacy policy and cookie policy are versioned Markdown in
`content/policies/<type>/<version>/` (`policy.yaml` plus `<locale>.md`); read
`docs/content/POLICIES.md` first. Published text never changes: create a new
version with `aic content new-policy-version TYPE VERSION --effective-from DATE`,
edit it, run `aic content validate`, and leave `published: false` until the
owner approves. A person with a staff account plans with
`aic content plan --kind policies --issuer public --env dev` and applies.

## Public

`issuer: "public"` (file, node) and `is_public: true` (course) make content visible to **every
tenant**, and only a platform-tenant token may set them. Publish to your own tenant first
(`ISSUER=tenant`), review, then publish public. Never put tenant data in public content.

## Official Commons material

The generated `grasp-labs/commons` repository distributes the public plugin,
skills, book, courses and playbooks. Do not edit generated release files to
change platform content; update the managed source and publish a new version.
