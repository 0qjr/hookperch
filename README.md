# hookperch

hookperch gives you a temporary URL and shows, live, the requests that Stripe, Discord, GitHub or any other service sends to it.

[Version française](README.fr.md)

![Page of a URL with its list of requests and the formatted JSON of one of them](docs/requests.png)

## Installation

hookperch needs Python 3.11 or later and [pipx](https://pipx.pypa.io).

```
pipx install git+https://github.com/0qjr/hookperch.git
```

## Usage

Start the server, then open <http://127.0.0.1:8000>:

```
hookperch
```

The button creates a URL. Send it a request with curl, from bash or from the Windows command prompt:

```
$ curl -i -H "Content-Type: application/json" -d "{\"event\": \"payment\"}" http://127.0.0.1:8000/in/5Y9z-XlMz8Y_Y54tF8TdJgQJqbXYPhM5/orders
HTTP/1.1 200 OK
Server: Werkzeug/3.1.9 Python/3.13.7
Date: Mon, 21 Dec 2026 20:52:54 GMT
Content-Security-Policy: default-src 'none'; sandbox; frame-ancestors 'none'
X-Content-Type-Options: nosniff
Cache-Control: no-store
Content-Type: text/plain; charset=utf-8
Content-Length: 2
Referrer-Policy: no-referrer
X-Frame-Options: DENY
Connection: close

OK
```

The request appears in the open page without reloading it, with its method, path, parameters, headers, body, time and size. Any path added after the URL is accepted and recorded.

From the page you can:

* read formatted JSON next to the raw body, and download the body;
* copy a request as a `curl` command for bash, which sends it to the same URL again;
* choose the response sent back: HTTP code, `text/plain` or `application/json` body, delay of up to 10 seconds;
* delete one request, or the URL with everything it received.

A service on the internet cannot reach `127.0.0.1`. To test one, host hookperch as described below.

### Two links

| Link | Use |
|---|---|
| `/in/...` | Give it to the service. It only receives requests. |
| `/view/...` | Keep it for yourself. Anyone who has it can read and delete the requests. |

The two identifiers are random and unrelated. There is no account: the home page lists your URLs from the storage of your browser. If you lose the `/view/...` link, the requests cannot be read any more.

Use test data only. Received requests often contain signatures or tokens, and they are stored as received until they are deleted.

## Configuration

All variables are optional. They are listed in `.env.example`, but that file is not loaded automatically.

| Variable | Default | Role |
|---|---|---|
| `HOOKPERCH_DATABASE` | `hookperch.db` | Path of the SQLite file |
| `HOOKPERCH_PROXY_COUNT` | `0` | Number of trusted proxies in front of the application, 5 at most |
| `HOOKPERCH_REQUESTS_PER_MINUTE` | `60` | Requests accepted per minute from one IP address |
| `HOOKPERCH_URLS_PER_HOUR` | `10` | URLs that one IP address can create per hour |
| `HOOKPERCH_LANGUAGE` | system language | `en` or `fr`, when the browser asks for neither |

`hookperch --help` lists the options `--host`, `--port`, `--lang` and `--debug`. The language and the theme can be changed at the bottom of each page.

### Production

On Linux, in a virtual environment where hookperch is installed:

```
gunicorn hookperch.wsgi:application --workers 1 --threads 64
```

Keep one worker: live updates and rate limits are held in the memory of the process. Keep 64 threads: 40 are the most that open pages can use and 10 the most that delayed responses can use, which leaves 14 for reception.

Behind an HTTPS proxy, set `HOOKPERCH_PROXY_COUNT` to 1. The rate limits then apply to the address of the sender instead of the address of the proxy. Leave 0 when there is no proxy, otherwise senders could choose their own address. The proxy must pass the original `Host` header.

### Railway

The repository contains a `Dockerfile` and a `railway.json`.

1. Create a project from your copy of the repository.
2. Add a volume to the service, with `/data` as mount path. Without a volume, URLs are lost at each deployment.
3. Set `HOOKPERCH_DATABASE` to `/data/hookperch.db` and `HOOKPERCH_PROXY_COUNT` to `1`.
4. Generate a public domain in the network settings.

Keep one replica.

## Known limits

* A URL expires after 24 hours. It is erased from the database at most one minute later, if the server is running.
* A request over 256 KB, counting its address and headers, is refused with code 413 and is not recorded.
* Each URL keeps its last 100 requests, so up to 25 MB. A server accepts 1000 active URLs.
* 40 pages can be live at once, 5 per IP address. The others are refreshed every 5 seconds.
* 10 responses can be delayed at once. Beyond that, the response is sent without delay.
* A service may drop the request if the delay is longer than its own timeout.
* A binary body cannot be copied as a `curl` command, only downloaded.
* The rate limit counts all the URLs together for one IP address. IPv6 addresses are grouped by /64 network.
* Anyone who can open the site can create a URL. Put it behind your own access control if it must stay private.

## Development

```
python -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/ruff check .
.venv/bin/pytest
```

On Windows, replace `.venv/bin/` with `.venv\Scripts\`.

## License

[MIT](LICENSE)
