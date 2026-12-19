"""
Text plagiarism detection REST API.

- A user registers with a username and password and starts with 6 tokens.
- Each plagiarism check compares two texts with spaCy and costs 1 token.
- An admin can refill a user's tokens with the admin password.
"""
import hmac
import os

import bcrypt
import spacy
from flask import Flask, jsonify, request
from flask_restful import Api, Resource
from pymongo import MongoClient

app = Flask(__name__)
api = Api(app)

client = MongoClient(os.environ.get("MONGO_URI", "mongodb://db:27017"))
db = client.SimilarityDB
users = db["Users"]

STARTING_TOKENS = 6  # a user can call /detect 6 times before a refill

# The admin password comes from the environment, never from the code.
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")

# Load the language model once at startup, not on every request.
# en_core_web_md includes word vectors, which spaCy needs for meaningful similarity scores.
nlp = spacy.load(os.environ.get("SPACY_MODEL", "en_core_web_md"))


def missing_fields(posted_data, fields):
    """Return the required fields that are missing or empty in the request body."""
    return [field for field in fields if posted_data.get(field) in (None, "")]


def missing_response(fields):
    return jsonify({
        "status": 305,
        "msg": "Missing required fields: " + ", ".join(fields),
    })


def user_exists(username):
    return users.count_documents({"Username": username}, limit=1) > 0


def verify_pw(username, password):
    """Check the password against the stored Bcrypt hash. Unknown users fail the check."""
    user = users.find_one({"Username": username})
    if user is None:
        return False
    return bcrypt.checkpw(password.encode("utf8"), user["Password"])


def count_tokens(username):
    return users.find_one({"Username": username})["Tokens"]


class Register(Resource):
    def post(self):
        posted_data = request.get_json(silent=True) or {}

        missing = missing_fields(posted_data, ["username", "password"])
        if missing:
            return missing_response(missing)

        username = posted_data["username"]
        password = posted_data["password"]

        if user_exists(username):
            return jsonify({"status": 301, "msg": "Invalid username: it already exists"})

        hashed_pw = bcrypt.hashpw(password.encode("utf8"), bcrypt.gensalt())

        users.insert_one({
            "Username": username,
            "Password": hashed_pw,
            "Tokens": STARTING_TOKENS,
        })

        return jsonify({"status": 200, "msg": "You successfully signed up for the API"})


class Detect(Resource):
    def post(self):
        posted_data = request.get_json(silent=True) or {}

        missing = missing_fields(posted_data, ["username", "password", "text1", "text2"])
        if missing:
            return missing_response(missing)

        username = posted_data["username"]
        password = posted_data["password"]

        # Verify the username
        if not user_exists(username):
            return jsonify({"status": 301, "msg": "Invalid username"})

        # Verify the password, and stop here if it's wrong
        if not verify_pw(username, password):
            return jsonify({"status": 302, "msg": "Invalid password"})

        if count_tokens(username) <= 0:
            return jsonify({"status": 303, "msg": "You're out of tokens, please refill"})

        # Compare the two texts. The score runs from 0 to 1; closer to 1 means more similar.
        text1 = nlp(posted_data["text1"])
        text2 = nlp(posted_data["text2"])
        ratio = float(text1.similarity(text2))

        users.update_one({"Username": username}, {"$inc": {"Tokens": -1}})

        return jsonify({
            "status": 200,
            "similarity": ratio,
            "msg": "Similarity score calculated successfully",
        })


class Refill(Resource):
    def post(self):
        posted_data = request.get_json(silent=True) or {}

        missing = missing_fields(posted_data, ["username", "admin_pw", "refill"])
        if missing:
            return missing_response(missing)

        username = posted_data["username"]
        admin_pw = str(posted_data["admin_pw"])
        refill_amount = posted_data["refill"]

        if not ADMIN_PASSWORD:
            return jsonify({"status": 306, "msg": "Refills are disabled: no admin password is configured"})

        if not user_exists(username):
            return jsonify({"status": 301, "msg": "Invalid username"})

        # Constant-time comparison, so response timing doesn't leak the password
        if not hmac.compare_digest(admin_pw.encode("utf8"), ADMIN_PASSWORD.encode("utf8")):
            return jsonify({"status": 304, "msg": "Invalid admin password"})

        if isinstance(refill_amount, bool) or not isinstance(refill_amount, int) or refill_amount < 0:
            return jsonify({"status": 307, "msg": "Refill must be a whole number of 0 or more"})

        users.update_one({"Username": username}, {"$set": {"Tokens": refill_amount}})

        return jsonify({"status": 200, "msg": "Refilled successfully"})


api.add_resource(Register, "/register")
api.add_resource(Detect, "/detect")
api.add_resource(Refill, "/refill")


if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=os.environ.get("FLASK_DEBUG") == "1", use_reloader=False)
