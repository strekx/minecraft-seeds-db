import hmac
import secrets
import sqlite3

from flask import Flask
from flask import abort, flash, redirect, render_template, request, session
from werkzeug.exceptions import HTTPException

import categories
import config
import db
import seeds
import users

app = Flask(__name__)
app.secret_key = config.secret_key
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = config.session_cookie_secure
db.initialize_database()


@app.errorhandler(HTTPException)
def handle_http_error(_error):
    return render_template(
        "error.html",
        error_code=_error.code,
        error_name=_error.name,
        error_description=_error.description,
    ), _error.code


@app.errorhandler(400)
def handle_bad_request(_error):
    return render_template(
        "error.html",
        error_code=400,
        error_name="Bad Request",
        error_description="The request could not be understood.",
    ), 400


@app.errorhandler(403)
def handle_forbidden(_error):
    return render_template(
        "error.html",
        error_code=403,
        error_name="Forbidden",
        error_description="You do not have permission to access this page.",
    ), 403


@app.errorhandler(404)
def handle_not_found(_error):
    return render_template(
        "error.html",
        error_code=404,
        error_name="Not Found",
        error_description="The requested page could not be found.",
    ), 404


@app.errorhandler(500)
def handle_internal_server_error(_error):
    return render_template(
        "error.html",
        error_code=500,
        error_name="Internal Server Error",
        error_description="An unexpected error occurred.",
    ), 500


def csrf_token():
    token = session.get("_csrf_token")
    if token is None:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


@app.context_processor
def inject_csrf_token():
    return {"csrf_token": csrf_token}


@app.before_request
def protect_from_csrf():
    if request.method == "POST":
        token = session.get("_csrf_token")
        submitted_token = request.form.get("csrf_token", "")
        if not token or not hmac.compare_digest(token, submitted_token):
            abort(400)


def require_login():
    if "user_id" not in session:
        abort(403)


def get_own_seed(seed_id):
    seed = seeds.get_seed(seed_id)
    if not seed:
        abort(404)
    if seed["user_id"] != session["user_id"]:
        abort(403)
    return seed


def read_seed_form():
    keys = ("title", "seed", "launcher_edition", "game_version", "description")
    values = {key: request.form.get(key, "").strip() for key in keys}
    values["category_ids"] = request.form.getlist("category_ids")
    return values


def show_seed_form(heading, values, errors):
    return render_template(
        "add_edit_seed.html",
        heading=heading,
        values=values,
        errors=errors,
        launcher_editions=seeds.get_launcher_editions(),
        game_versions=seeds.get_game_versions(),
        categories=categories.get_categories(),
    )


@app.route("/")
def index():
    search_query = request.args.get("q", "").strip()
    launcher_edition = request.args.get("launcher_edition", "")
    game_version = request.args.get("game_version", "")
    try:
        page = int(request.args.get("page", "1"))
    except ValueError:
        page = 1
    found_seeds, total_count = seeds.get_seeds(
        search_query,
        launcher_edition,
        game_version,
        page=page,
    )
    page_count = max(1, (total_count + seeds.SEEDS_PER_PAGE - 1) // seeds.SEEDS_PER_PAGE)
    page = min(max(page, 1), page_count)
    if page != int(request.args.get("page", "1")):
        return redirect(
            f"/?q={search_query}&launcher_edition={launcher_edition}"
            f"&game_version={game_version}&page={page}"
        )
    return render_template(
        "index.html",
        seeds=found_seeds,
        search_query=search_query,
        launcher_edition=launcher_edition,
        game_version=game_version,
        launcher_editions=seeds.get_launcher_editions(),
        game_versions=seeds.get_game_versions(),
        page=page,
        page_count=page_count,
    )


@app.route("/new_seed", methods=["GET", "POST"])
def new_seed():
    require_login()
    if request.method == "GET":
        return show_seed_form("Add seed", {"category_ids": []}, [])

    values = read_seed_form()
    errors = seeds.validate_seed(values)
    if errors:
        return show_seed_form("Add seed", values, errors)
    seed_id = seeds.add_seed(session["user_id"], values)
    flash("Seed post created.")
    return redirect(f"/seed/{seed_id}")


@app.route("/seed/<int:seed_id>")
def seed_detail(seed_id):
    seed = seeds.get_seed(seed_id)
    if not seed:
        abort(404)
    is_owner = session.get("user_id") == seed["user_id"]
    return render_template(
        "seed_detail.html",
        seed=seed,
        categories=categories.get_seed_categories(seed_id),
        locations=seeds.get_seed_locations(seed_id, include_pending=is_owner),
        is_owner=is_owner,
        errors=[],
        location_values={},
        location_names=seeds.get_location_names(),
    )


@app.route("/users/<int:user_id>")
def user_profile(user_id):
    profile = users.get_profile(user_id)
    if not profile:
        abort(404)

    profile_seeds = []
    for seed in seeds.get_user_seeds(user_id):
        seed_details = dict(seed)
        seed_details["categories"] = categories.get_seed_categories(seed["id"])
        profile_seeds.append(seed_details)

    return render_template(
        "user_profile.html",
        profile=profile,
        seeds=profile_seeds,
    )


@app.route("/edit/<int:seed_id>", methods=["GET", "POST"])
def edit_seed(seed_id):
    require_login()
    seed = get_own_seed(seed_id)
    if request.method == "GET":
        values = dict(seed)
        values["category_ids"] = [
            str(category["id"]) for category in categories.get_seed_categories(seed_id)
        ]
        return show_seed_form("Edit seed", values, [])

    values = read_seed_form()
    errors = seeds.validate_seed(values)
    if errors:
        return show_seed_form("Edit seed", values, errors)
    seeds.update_seed(seed["id"], session["user_id"], values)
    flash("Seed post updated.")
    return redirect(f"/seed/{seed_id}")


@app.route("/remove/<int:seed_id>", methods=["GET", "POST"])
def remove_seed(seed_id):
    require_login()
    seed = get_own_seed(seed_id)
    if request.method == "GET":
        return render_template("remove_seed.html", seed=seed)

    if "continue" in request.form:
        seeds.remove_seed(seed["id"], session["user_id"])
        flash("Seed post deleted.")
    return redirect("/")


@app.route("/seed/<int:seed_id>/locations", methods=["POST"])
def add_seed_location(seed_id):
    require_login()
    seed = seeds.get_seed(seed_id)
    if not seed:
        abort(404)
    is_owner = seed["user_id"] == session["user_id"]

    values = {
        key: request.form.get(key, "").strip()
        for key in ("name", "x", "y", "z", "description")
    }
    errors = seeds.validate_location(values)
    if errors:
        return render_template(
            "seed_detail.html",
            seed=seed,
            categories=categories.get_seed_categories(seed_id),
            locations=seeds.get_seed_locations(
                seed_id, include_pending=is_owner
            ),
            is_owner=is_owner,
            errors=errors,
            location_values=values,
            location_names=seeds.get_location_names(),
        )
    seeds.add_location(
        seed_id, session["user_id"], values, approved=is_owner
    )
    if is_owner:
        flash("Location added to your seed.")
    else:
        flash("Location submitted for the seed owner to review.")
    return redirect(f"/seed/{seed_id}")


@app.route(
    "/seed/<int:seed_id>/locations/<int:location_id>/<decision>",
    methods=["POST"],
)
def moderate_seed_location(seed_id, location_id, decision):
    require_login()
    get_own_seed(seed_id)
    if decision not in ("approve", "reject"):
        abort(404)
    if not seeds.moderate_location(
        seed_id, location_id, decision == "approve"
    ):
        abort(404)
    if decision == "approve":
        flash("Location approved and published.")
    else:
        flash("Location suggestion rejected.")
    return redirect(f"/seed/{seed_id}")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("register.html", values={}, errors=[])

    username = request.form.get("username", "").strip()
    password1 = request.form.get("password1", "")
    password2 = request.form.get("password2", "")

    errors = users.validate_user_registration(username, password1, password2)
    if not errors:
        try:
            users.create_user(username, password1)
        except sqlite3.IntegrityError:
            errors.append("Username already exists.")
        else:
            flash("Account created successfully. You can now sign in.")
            return redirect("/login")
    return render_template(
        "register.html",
        values={"username": username},
        errors=errors,
    )


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html", values={}, errors=[])

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")

    user = users.check_login(username, password)
    if user:
        session.clear()
        session["user_id"] = user["id"]
        session["username"] = user["username"]
        flash("Signed in successfully.")
        return redirect("/")
    return render_template(
        "login.html",
        values={"username": username},
        errors=["Invalid username or password."],
    )


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect("/")


if __name__ == "__main__":
    app.run(debug=True)
