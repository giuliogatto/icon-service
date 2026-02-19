# Icon Service

A Dockerized service that provides searchable access to Google Material Design Icons.

## Features

- Downloads Material Design Icons from GitHub on first startup
- Indexes SVG and PNG (24dp) icons in SQLite
- REST API for keyword-based icon search with relevance ranking
- Persistent storage via Docker volumes

## Quick Start

```bash
docker-compose up -d
```

First startup will take a few minutes to download and index icons. Subsequent startups are instant.

## API Endpoints

### Search Icons

```
GET /search_icons?keywords=communication,app&limit=50&format=svg
```

Returns icons ranked by keyword relevance.

### Get Icon File

```
GET /icon/{id}
```

Returns the actual icon file (SVG or PNG).

### Get Icon by Name

```
GET /iconbyname/{name}?format=svg&style=filled
```

Downloads an icon file directly by its name. Parameters:
- `name` (required): Name of the icon (e.g., `home`, `work_outline`)
- `format` (optional): `svg` or `png` (default: preference for svg)
- `style` (optional): Filter by style (default: preference for filled)

### Other Endpoints

- `GET /health` - Health check
- `GET /stats` - Indexing statistics
- `GET /icon/{id}/metadata` - Icon metadata only

## Example Usage

```bash
# Search for work-related icons
curl "http://localhost:9060/search_icons?keywords=work,security"

# Get a specific icon
curl "http://localhost:9060/icon/123" > icon.svg
```

## Data Persistence

Icons and database are stored in `./data/`:
- `./data/icons/` - Downloaded icon files
- `./data/db/` - SQLite database

## License

Icons are licensed under Apache-2.0 by Google.

Examples of local usage:

```bash
curl "http://localhost:9060/iconbyname/emoji_events?format=svg&style=filled"
curl -o balance.svg "http://localhost:9060/iconbyname/balance?format=svg"
```

Examples of Docker network usage:

```bash
curl "http://icon-service:9060/iconbyname/emoji_events?format=svg&style=filled"
curl -o balance.svg "http://icon-service:9060/iconbyname/balance?format=svg"
```
