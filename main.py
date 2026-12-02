"""
Cafe Website Server
Consumes the Cafe REST API to render a server-side Jinja2 directory.
"""

import os

from dotenv import load_dotenv
from flask import Flask, abort, flash, redirect, render_template, request, url_for

from api_client import CafeAPIClient, CafeAPIError
from forms import AddCafeForm, DeleteCafeForm
from utils import AMENITY_KEYS, filter_cafes, format_price_for_api, split_and_sort_cafes

load_dotenv()

app = Flask(__name__, static_folder="public/static", static_url_path="/static")
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY")

API_BASE_URL = os.environ.get("CAFE_API_BASE_URL", "http://127.0.0.1:5000")
api_client = CafeAPIClient(base_url=API_BASE_URL)


@app.route("/")
def home():
    """Renders the landing page."""
    return render_template("index.html")


@app.route("/cafes")
def cafes():
    """Displays all cafes or location search results with filters and sorting."""
    search_location = request.args.get("loc", "").strip()
    filters = {
        "sort": request.args.get("sort", ""),
        **{key: request.args.get(key) == "1" for key in AMENITY_KEYS},
    }

    search_notice = None
    cafe_list: list[dict] = []

    try:
        if search_location:
            cafe_list, corrected_location = api_client.search_by_location(search_location)
            if corrected_location:
                search_notice = (
                    f"No exact match for '{search_location}'. "
                    f"Showing results for '{corrected_location}' instead."
                )
            elif not cafe_list:
                flash(f"No cafes found in '{search_location}'.", "info")
        else:
            cafe_list = api_client.get_all_cafes()
    except CafeAPIError as exc:
        flash(str(exc), "error")

    filtered_cafes = filter_cafes(cafe_list, filters)
    priced_cafes, unpriced_cafes = split_and_sort_cafes(
        filtered_cafes,
        sort_order=filters["sort"],
    )

    return render_template(
        "cafes.html",
        search_location=search_location,
        filters=filters,
        priced_cafes=priced_cafes,
        unpriced_cafes=unpriced_cafes,
        search_notice=search_notice,
    )


@app.route("/cafe/<uuid:cafe_id>")
def cafe_detail(cafe_id):
    """Renders an individual cafe page using the cached UUID dictionary."""
    try:
        cafe = api_client.get_cafe_by_id(str(cafe_id))
    except CafeAPIError as exc:
        flash(str(exc), "error")
        return render_template(
            "cafes.html",
            search_location="",
            filters={},
            priced_cafes=[],
            unpriced_cafes=[],
            search_notice=None,
        ), 503

    if not cafe:
        abort(404)

    return render_template("cafe_detail.html", cafe=cafe)


@app.route("/cafe/<uuid:cafe_id>/delete", methods=["GET", "POST"])
def delete_cafe(cafe_id):
    """Renders the API-key confirmation page and forwards deletion to the API."""
    cafe_id_str = str(cafe_id)
    try:
        cafe = api_client.get_cafe_by_id(cafe_id_str)
    except CafeAPIError as exc:
        flash(str(exc), "error")
        return redirect(url_for("cafes"))

    if not cafe:
        abort(404)

    form = DeleteCafeForm()
    has_error = False

    if form.validate_on_submit():
        try:
            message = api_client.delete_cafe(
                cafe_id_str,
                form.api_key.data.strip(),
            )
            flash(message, "success")
            return redirect(url_for("cafes"))
        except CafeAPIError as exc:
            flash(str(exc), "error")
            has_error = True

    status_code = 400 if has_error or form.errors else 200
    return render_template("delete_cafe.html", cafe=cafe, form=form), status_code


@app.route("/add", methods=["GET", "POST"])
def add_cafe():
    """Validates and forwards a new cafe submission to the Cafe API."""
    form = AddCafeForm()
    has_error = False

    if form.validate_on_submit():
        payload = {
            "name": form.name.data.strip(),
            "location": form.location.data.strip().title(),
            "map_url": form.map_url.data.strip(),
            "img_url": form.img_url.data.strip(),
            "seats": form.seats.data.strip(),
            "coffee_price": format_price_for_api(form.coffee_price.data),
            "has_wifi": form.has_wifi.data == "True",
            "has_sockets": form.has_sockets.data == "True",
            "has_toilet": form.has_toilet.data == "True",
            "can_take_calls": form.can_take_calls.data == "True",
        }

        try:
            created_cafe, already_exists = api_client.add_cafe(
                payload,
                idempotency_key=form.request_id.data.strip(),
            )
            if already_exists:
                flash("This cafe already exists.", "info")
            else:
                flash("Successfully added the new cafe.", "success")

            cafe_id = created_cafe.get("id")
            if cafe_id:
                return redirect(url_for("cafe_detail", cafe_id=cafe_id))
            return redirect(url_for("cafes"))
        except CafeAPIError as exc:
            flash(str(exc), "error")
            has_error = True

    status_code = 400 if has_error or form.errors else 200
    return render_template("add_cafe.html", form=form), status_code


if __name__ == "__main__":
    app.run(debug=True, port=5001)