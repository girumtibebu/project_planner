# Project Planner: documentation

Project Planner runs event and production projects inside ERPNext Projects. This document covers what the planner holds, how the screens fit together, how templates set up new projects, how item lists reach the warehouse, and how to set up and maintain the app.

## 1. Concepts

| Thing | What it is |
| --- | --- |
| **Project** | An ERPNext Project. Every planner item belongs to one. |
| **Page** | A document in the project: a brief, a debrief, notes, or an item list. Pages nest as sub-pages. |
| **Datasheet** | A table above a document. The table is either its own rows (an item list) or a live view of the project's work items. The document below it is edited like a page. |
| **Item list** | A datasheet or page with rows of items (for example, the Audio BOM). Its list type sets the columns, and a list type marked *pickable* can be sent to the warehouse. |
| **Work item** | A dated task in the project: an event, a call, a delivery. Work items sit in categories and can have sub-items. |
| **Category** | A deliverable or division of the project, such as Pre-production or On site. |
| **View** | A saved way to see work items: a list, a table or a timeline, with filters and grouping. |

The rule of thumb: pages hold documents. Datasheets hold tables with a document below. Work items hold dated events. Categories are the deliverables they belong to.

## 2. Screens

- **Overview**: the project's summary and recent activity.
- **Items** (work items): the list of dated items, with filters, sorting and bookmarks. Views (list, table, timeline) sit on top of the same items.
- **Pages**: documents. Each page has an icon, a title, a kind (Notes, Brief, Debrief, Call Sheet, Run Sheet), sub-pages, history and sharing. Locked pages can only be changed by their owner.
- **Datasheets**: tables with a document below. A datasheet is either an item list (its own rows) or a task table (work items of the project). The table sits on top, and the editor has the full toolbar below.
- **Library**: list templates, page templates and project templates.

The sidebar groups the project's parts: brief, lists, views, pages and datasheets.

### Datasheet layout

A datasheet opens as a page:

1. The title, with the list type (for example, Tech BOM).
2. The table, with its header: **Working list**, the number of lines, and the warehouse status.
3. The **Send to warehouse** button, when the list type is pickable and the rental app is installed.
4. The document below, with the full editor: headings, lists, checklists, tables, links, images, and a menu on selected text.

## 3. Templates

A **project template** sets up a new project in one step. It holds:

- the categories and work items,
- the pages (briefs and debriefs),
- the datasheets, made from list templates with their starter lines,
- the views and the sidebar order,
- the project type's states.

Templates are made from a project (**Save as template**), or from the project types. A project made from a template keeps its own copy: changing the template later does not change existing projects.

**List templates** hold the starter lines for a list type (for example, the Audio BOM starts with its usual microphones and cables). A datasheet made from a list template gets those lines as its own rows.

**Page templates** set up a new page's content.

## 4. Item lists and the warehouse

A list of a pickable type (Tech BOM, Venue checklist, RACI and so on) can be sent to the warehouse from its table.

- **Only internal lines go.** Lines marked Vendor or Purchase stay with operations.
- **The first send creates the project's request** in the rental app. Later sends add a new version of the same request, one section per list.
- **Edits stay in the planner until someone presses Send update.** The header shows *Changes not sent* in the meantime.
- **The warehouse answers in the rental app.** Each list shows its own answer: Pending, Accepted, or Rejected with a reason. Rejected lists can be sent again.
- **Withdraw** takes a list out of the request. Deleting a sent list or datasheet withdraws it too.
- **Notifications:** the warehouse and the team are told of new, changed, answered and withdrawn requests.

Without the rental app, nothing of this shows, and the planner works as before.

## 5. Setup on a site

1. Install ERPNext and create a company (the planner needs a company to create projects).
2. Install the app:

   ```bash
   bench --site <your-site> install-app project_planner
   bench --site <your-site> migrate
   ```

3. Open `/project-planner` and create a project, or set up an existing project from the desk.
4. Optional: install `rental_management` on the same site to enable the warehouse.

### Project types and states

Each project type has its own states (for example, Event). The planner reads them from the project type. Add a project type in ERPNext, then copy the states you need.

## 6. Development

- **Frontend:** Vue 3 with frappe-ui and Vite, in `frontend/`. Build with `yarn build`, which writes the bundle to `project_planner/public/planner`. Commit the bundle with the source.
- **Backend:** Frappe DocTypes and whitelisted methods in `project_planner/` and `project_planner/planner/`.
- **Tests:** `bench --site <site> run-tests --app project_planner`. The warehouse tests need the rental app and skip without it.
- **Pre-commit:** ruff, eslint, prettier and pyupgrade (see `.pre-commit-config.yaml`).

Key modules:

| Module | Purpose |
| --- | --- |
| `planner/parts.py` | Project parts: the brief, lists, views and debrief, and creating projects |
| `planner/boards.py` | Saving a project as a template, and laying a template onto a project |
| `planner/datasheets.py` | Datasheets: what a table may show, and creating datasheets from list templates |
| `planner/requests.py` | Sending lists to the warehouse, for pages and datasheets |
| `planner/request_notify.py` | Notices to the warehouse and the team |

## 7. Upkeep

- **Migrations:** run `bench --site <site> migrate` after each update. Patches are listed in `project_planner/patches.txt`.
- **Cache:** after a restart with stale errors, clear the site cache (`bench --site <site> clear-cache`).
- **Backups:** back up the site before each migration, as the planner's data lives in the site's database.
- **Removing a site's planner:** uninstall the app with `bench --site <site> uninstall-app project_planner`. This removes the planner's data for that site.

## 8. Known limits

- Budget against actuals is kept out of the planner on purpose. It belongs in ERPNext.
- Datasheets show up to 500 rows.
