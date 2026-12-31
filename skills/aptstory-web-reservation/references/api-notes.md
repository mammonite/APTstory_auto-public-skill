# AptStory Web Parking Notes

## Confirmed apartment pattern

- Domain pattern: `https://your-apartment.aptstory.com`
- Unit-specific resident context was server-derived from the logged-in session and is intentionally omitted from this public skill.

## Finding an apartment site

- `GET https://www.aptstory.kr/home/m_board.php?ps_db=board1&ps_sele=subject&ps_ques=<CP949>` lists opening notices, 10 per page (`ps_page`).
- `GET .../m_view.php?ps_db=board1&ps_boid=<id>` contains the apartment's link. Older posts link to the apartment's own domain.
- Pages are CP949. Coverage of the board is unknown.
- `aptstory.kr/robots.txt` disallows general crawlers. `find-site` reads only what one user search needs (at most 6 list pages and 5 posts). Do not bulk-crawl or bundle a copy of the list.
- An unregistered `*.aptstory.com` name fails TLS certificate verification.

## Login flow

1. `GET /`
2. `POST /comExec/procLogin.php`
   - form fields:
     - `tbID`
     - `tbPWD`
3. Success marker on subsequent `GET /`:
   - `/member/logout.apt`

## Session model

- Authentication is cookie-based.
- Relevant cookies observed:
  - `PHPSESSID`
  - `x-app-refresh`
- No bearer token was required for the web v2 parking APIs.

## API base

- `/comExec/api/index.php?api_path=/v2`

## Confirmed endpoints

### Settings

- `GET /parking/settings`

### Visitor reservation

- `GET /parking/visit?page=1&limit=10`
- `GET /parking/visit/{visitId}`
- `POST /parking/visit`
- `PUT /parking/visit/{visitId}`
- `DELETE /parking/visit/{visitId}`

Confirmed request payload shape:

```json
{
  "carNo": "12가3456",
  "visitorPhoneNo": "",
  "visitStartDate": "2026-03-09",
  "visitEndDate": "2026-03-09",
  "memo": ""
}
```

Observed response fields:

- `visitId`
- `carNo`
- `dong`
- `ho`
- `visitorPhoneNo`
- `residentsPhoneNo`
- `visitStartDate`
- `visitEndDate`
- `memo`
- `registrationDatetime`
- `updateDatetime`
- `isVisitToday`
- `isBookmark`
- `bookmarkId`
- `bookmarkTitle`

### Bookmark

- `GET /parking/bookmark?page=1&limit=10`
- `POST /parking/bookmark`
- `PUT /parking/bookmark/{bookmarkId}`
- `DELETE /parking/bookmark/{bookmarkId}`

### Other parking APIs observed in frontend bundles

- `GET /parking/unit-info`
- `GET /parking/balance`
- `GET /parking/whitelist`
- `POST /parking/whitelist`
- `PUT /parking/whitelist/{whitelistId}`
- `DELETE /parking/whitelist/{whitelistId}`
- `GET /parking/accesses`
- `GET /parking/blacklist/logs`
- `POST /parking/blacklist`
- `GET /parking/ticket`

## CLI coverage

[`scripts/aptstory_web_cli.py`](../scripts/aptstory_web_cli.py) currently covers:

- login + settings
- visit list/get/create/update/delete
- bookmark list/create/update/delete
- relative dates (`오늘` / `내일` / `모레` / `today` / `tomorrow` / `+N`), counted in Korean time
- `--format text|json` human-readable output
- `.env` loading (`--env-file`, `./.env`, `~/.config/aptstory/.env`)
- `--dry-run` for create/update/delete
- soft API error detection when HTTP 200 embeds `{ "error": ... }` or `{ "success": false }`

Not yet wrapped in the CLI (still available on the API):

- whitelist / balance / ticket / access / blacklist helpers

## Safety caveat

The server accepted `POST /parking/visit` with only `carNo` and created a same-day reservation automatically. Do not rely on that behavior in user-facing tooling. Always send explicit `visitStartDate` and `visitEndDate`. The CLI also rejects inverted date ranges (`end-date < start-date`).

`PUT` is sent with the full payload, so fields left out of an update command are sent as empty strings.

## Not verified

The wrapper key around lists and the exact error body have not been recorded from a live response. The text output therefore prints the raw JSON when it does not recognize the shape.

## Reverse engineering guidance for another AptStory apartment

1. Confirm the apartment-specific domain.
2. Inspect `/` for the actual login action.
3. Log in manually once.
4. Open the parking menu pages.
5. Check whether the page loads a modern frontend bundle under `resource.aptstory.com/v3/pages/...`.
6. Extract API paths from that bundle or call the v2 endpoints directly with the active web session.
