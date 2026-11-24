# Project Planner

A planner for event and production projects, built on ERPNext Projects. Each project has a brief, work items grouped in categories, dated plans, datasheets (a table above a document) and item lists that go to the warehouse.

Built for Eternal Media. For how it works and how to run it, read [documentation.md](documentation.md).

## Requirements

- Frappe and ERPNext version 16 (use the `v0.01` branch)
- Python 3.14
- Optional: the `rental_management` app, for sending item lists to the warehouse. Without it the planner works, and the warehouse buttons stay hidden.

## Install

From your bench folder:

```bash
bench get-app <URL_OF_THIS_REPO> --branch v0.01
bench --site <your-site> install-app project_planner
bench --site <your-site> migrate
```

The planner is served at `/project-planner` on the site. The built frontend is committed under `project_planner/public/planner`, so a new install needs no Node build step.

## Develop

```bash
cd frontend
yarn install
yarn build    # writes the bundle to project_planner/public/planner
yarn dev      # the screens, live, while you work on them
```

Run the tests on a development site:

```bash
bench --site <your-site> run-tests --app project_planner
```

## More

- [documentation.md](documentation.md): concepts, screens, templates, the warehouse, setup and upkeep.

## Licence

MIT. See [license.txt](license.txt).
