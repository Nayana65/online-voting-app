from flask import Flask, redirect, url_for, session, render_template, request
from flask_sqlalchemy import SQLAlchemy
from authlib.integrations.flask_client import OAuth
import os

# ------------------- APP CONFIG -------------------
app = Flask(__name__)
app.secret_key = "dev-secret-key"

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(BASE_DIR, "voting.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# ------------------- DATABASE MODEL -------------------
class Vote(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(200), unique=True, nullable=False)
    name = db.Column(db.String(200), nullable=False)
    candidate = db.Column(db.String(100), nullable=False)

# ------------------- GOOGLE OAUTH -------------------
oauth = OAuth(app)

oauth.register(
    name="google",
    client_id="paste your client id",
    client_secret="paste your secret id",
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
    client_kwargs={
        "scope": "openid email profile"
    }
)

# ------------------- ROUTES -------------------
@app.route("/")
def home():
    return render_template("login.html")

@app.route("/login/google")
def login_google():
    redirect_uri = url_for("authorize_google", _external=True)
    return oauth.google.authorize_redirect(redirect_uri)

@app.route("/authorize/google")
def authorize_google():
    token = oauth.google.authorize_access_token()

    user_info = oauth.google.get(
        "https://www.googleapis.com/oauth2/v2/userinfo"
    ).json()

    session["user"] = {
        "email": user_info["email"],
        "name": user_info["name"]
    }

    return redirect("/vote")

@app.route("/vote", methods=["GET", "POST"])
def vote():
    user = session.get("user")
    if not user:
        return redirect("/")

    existing_vote = Vote.query.filter_by(email=user["email"]).first()
    if existing_vote:
        return "❌ You have already voted!"

    if request.method == "POST":
        candidate = request.form["candidate"]

        new_vote = Vote(
            email=user["email"],
            name=user["name"],
            candidate=candidate
        )

        db.session.add(new_vote)
        db.session.commit()

        return redirect("/result")

    return render_template("vote.html")

@app.route("/result")
def result():
    votes = Vote.query.all()
    return render_template("result.html", votes=votes)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ------------------- RUN APP -------------------
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
