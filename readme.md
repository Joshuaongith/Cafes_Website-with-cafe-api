# Cafes Near You — Web Directory

A server-side rendered Flask web application for discovering, filtering, and contributing work-friendly cafes. Built as a lightweight, zero-JavaScript web interface powered by a separate companion Cafe REST API.

- **Companion API:** [Cafe & Wifi REST API](https://joshuaongith-cafe-api.vercel.app/)

---

## Features

- **Location Search with Typo Fallback:** Search for cafes by neighbourhood or partial name; if no exact match exists, the site displays results for the closest matching location with a clear notice banner.
- **Amenity Filtering & Price Sorting:** Filter cafes by Wi-Fi, power sockets, toilets, and call-friendliness, and sort listings by coffee price (lowest or highest first) whilst keeping venues without listed prices separated.
- **Dedicated Cafe Detail Pages:** View seating capacity, coffee price, amenity availability, and direct Google Maps links on individual cafe pages.
- **Public Cafe Submissions:** Anyone can submit a new cafe through `/add`, with server-side form validation, CSRF protection, duplicate-submission protection on double-clicks, and automatic redirection to the newly created cafe page.
- **Protected Cafe Deletion:** Each cafe page includes a **Delete Cafe** button that opens a dedicated confirmation page requiring an API key before sending the deletion request and reporting whether it succeeded or failed.

---

## Tech Stack

- **Backend:** Python 3.12+, Flask, Jinja2
- **Forms & Security:** Flask-WTF, WTForms (CSRF protection and input validation)
- **HTTP Client:** `requests` (with short-lived caching and retry resilience for cold starts)
- **Configuration:** `python-dotenv`
- **Frontend:** HTML5, Vanilla CSS (zero JavaScript)
- **Deployment:** Vercel (Serverless Python + Edge CDN for static assets)

---

## Project Structure

```text
.
├── main.py                    # Flask routes and view logic
├── api_client.py              # HTTP client, retries, and short-term caching
├── forms.py                   # Flask-WTF forms (AddCafeForm, DeleteCafeForm)
├── utils.py                   # Filtering, sorting, and price formatting helpers
├── templates/
│   ├── base.html              # Shared layout, navbar, and flash banners
│   ├── index.html             # Landing hero page
│   ├── cafes.html             # Searchable and filterable cafe directory
│   ├── cafe_detail.html       # Individual cafe view
│   ├── add_cafe.html          # Add a new cafe form
│   └── delete_cafe.html       # API-key confirmation page for deleting a cafe
├── public/
│   └── static/
│       ├── css/styles.css
│       └── img/hero-bg.jpg
├── requirements.txt
├── LICENSE
└── README.md
```

---

## Local Setup

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/Joshuaongith/](https://github.com/Joshuaongith/)<cafe-website-repo>.git
   cd <cafe-website-repo>
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate  # Windows: .venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**  
   Generate a secure Flask `SECRET_KEY`:
   ```bash
   python3 -c "import secrets; print(secrets.token_hex(32))"
   ```
   Create a `.env` file in the project root:
   ```env
   SECRET_KEY=your_generated_hex_secret_key
   CAFE_API_BASE_URL=https://joshuaongith-cafe-api.vercel.app
   ```

5. **Run the development server:**
   ```bash
   python3 main.py
   ```
   Open `http://127.0.0.1:5001` in your browser.

---

## Environment Variables

| Variable | Required | Default                                    | Purpose |
| :--- | :---: |:-------------------------------------------| :--- |
| `SECRET_KEY` | Yes | —                                          | Signs Flask session cookies (flash banners) and Flask-WTF CSRF tokens. Must be a fixed value across deployments. |
| `CAFE_API_BASE_URL` | No | `https://joshuaongith-cafe-api.vercel.app` | Base URL of the companion Cafe API service. |

---

## Licence

This project is licensed under the terms specified in the [LICENSE](LICENSE) file.