import os
from datetime import datetime, timedelta, timezone

from flask import Flask, redirect, url_for, session, render_template, request
from authlib.integrations.flask_client import OAuth
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-secret-key")

oauth = OAuth(app)

# Register Google OAuth
google = oauth.register(
    name="google",
    client_id=os.getenv("GOOGLE_CLIENT_ID"),
    client_secret=os.getenv("GOOGLE_CLIENT_SECRET"),
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
    api_base_url="https://openidconnect.googleapis.com/v1/",
    client_kwargs={"scope": "openid email profile"},
)

PHRASE = "FORMULAQSOLUTIONS"


def get_ist_time_str() -> str:
    """Returns current Indian time formatted nicely."""
    ist = datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)
    return ist.strftime("%d-%m-%Y %I:%M %p")


def generate_design(num_lines: int) -> str:
   
    if num_lines < 1:
        return ""

    L = len(PHRASE)
    rows = []

    mid = (num_lines // 2) + 1
    max_len = 2 * mid - 1

    for r in range(1, num_lines + 1):
        t = r if r <= mid else 2 * mid - r
        length = 2 * t - 1
        start = (r - 1) % L

        if r % 2 == 1:  
            s = "".join(PHRASE[(start + k) % L] for k in range(length))
        else:
            first = PHRASE[start % L]
            last = PHRASE[(start + length - 1) % L]
            middle = "-" * max(0, length - 2)
            s = first + middle + last

        # center the string using spaces so output looks like the sample
        indent = (max_len - length) // 2
        rows.append(" " * indent + s)

    return "\n".join(rows)



@app.route("/")
def index():
    user = session.get("user")

    if user:
        ist_time = get_ist_time_str()
        return render_template(
            "profile.html",
            name=user["name"],
            email=user["email"],
            picture=user.get("picture"),
            ist_time=ist_time,
            design_output=None,
            lines=None,
            error=None,
        )
    return render_template("login.html")


@app.route("/login")
def login():
    redirect_uri = url_for("auth_callback", _external=True)
    return google.authorize_redirect(redirect_uri)


@app.route("/auth/callback")
def auth_callback():
    token = google.authorize_access_token()
    resp = google.get("userinfo")
    userinfo = resp.json()

    session["user"] = {
        "name": userinfo.get("name"),
        "email": userinfo.get("email"),
        "picture": userinfo.get("picture"),
    }

    return redirect(url_for("index"))


@app.route("/design", methods=["POST"])
def design():
    user = session.get("user")
    if not user:
        return redirect(url_for("index"))

    raw_lines = request.form.get("lines", "").strip()
    error = None
    design_output = ""
    lines_value = raw_lines

    try:
        n = int(raw_lines)
        if n < 1 or n > 100:
            error = "Please enter a number between 1 and 100."
        else:
            design_output = generate_design(n)
    except ValueError:
        error = "Please enter a valid number."

    ist_time = get_ist_time_str()

    return render_template(
        "profile.html",
        name=user["name"],
        email=user["email"],
        picture=user.get("picture"),
        ist_time=ist_time,
        design_output=design_output,
        lines=lines_value,
        error=error,
    )


@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)
