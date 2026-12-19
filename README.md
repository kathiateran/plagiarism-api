# plagiarism-api

A text plagiarism detection REST API built with Python, Flask, MongoDB and spaCy, and run as two Docker containers. A registered user sends two texts, and the API returns a similarity score between them, calculated with spaCy's natural language processing (NLP) model. Each check costs a token, and an admin can refill a user's tokens.

Built in July 2020 and updated in December 2026 (see [2026 update](#2026-update)).

## Tech stack

- **Python 3.12** with **Flask** and **Flask-RESTful**
- **spaCy 3.8** with the `en_core_web_md` English model, which includes word vectors for comparing texts
- **MongoDB 4.2** through **PyMongo 4**
- **Bcrypt** for password hashing
- **Docker** and **Docker Compose**: one container for the API (`web`) and one for the database (`db`)
- **pytest** and **mongomock** for tests

## How it works

- A new user registers with a unique username and a password. The password is hashed with Bcrypt before it's stored, and the account starts with 6 tokens.
- For each plagiarism check, the API verifies the username and password, then compares the two texts with spaCy's `similarity()`. The score runs from 0 to 1, and the closer it is to 1, the more similar the texts are. For example, "The cat sat on the mat." and "A cat was sitting on the mat." score about 0.93.
- Each successful check takes 1 token. With no tokens left, the user has to be refilled by an admin.
- The admin password for refills is read from the `ADMIN_PASSWORD` environment variable, never from the code. If it isn't set, refills are disabled.

## Endpoints

All endpoints take a JSON body with a `POST` request.

| Endpoint | Body | What it does |
|---|---|---|
| `/register` | `username`, `password` | Creates the user with 6 tokens |
| `/detect` | `username`, `password`, `text1`, `text2` | Returns the similarity score and takes 1 token |
| `/refill` | `username`, `admin_pw`, `refill` | Sets the user's token balance (a whole number, 0 or more) |

Each response includes a `status` and a `msg` field:

| Status | Meaning |
|---|---|
| `200` | Success. `/detect` also returns `similarity` |
| `301` | Invalid username (or, on `/register`, the username already exists) |
| `302` | Invalid password |
| `303` | Out of tokens |
| `304` | Invalid admin password |
| `305` | Missing required fields, or the body isn't JSON |
| `306` | Refills are disabled because no admin password is configured |
| `307` | The refill amount isn't a whole number of 0 or more |

Example:

```bash
curl -X POST http://localhost:5000/register \
  -H "Content-Type: application/json" \
  -d '{"username": "kathia", "password": "123xyz"}'

curl -X POST http://localhost:5000/detect \
  -H "Content-Type: application/json" \
  -d '{"username": "kathia", "password": "123xyz", "text1": "The cat sat on the mat.", "text2": "A cat was sitting on the mat."}'
```

## Run it locally

With Docker installed, from the repository folder:

```bash
cp .env.example .env      # then set your own ADMIN_PASSWORD in .env
docker compose up --build
```

The API then runs at `http://localhost:5000`. You can test it with Postman or `curl`, as in the example above. The `web` image downloads the spaCy English model during the build.

## Run the tests

The tests use mongomock, an in-memory MongoDB, and a small stand-in for spaCy, so they run in seconds without Docker, a database or the language model:

```bash
pip install -r requirements-dev.txt
pytest
```

They cover registration, duplicate usernames, similarity scores, wrong passwords, unknown users, running out of tokens, refills with and without the admin password, and missing fields.

## Deployment

In 2020 the API was deployed on an AWS EC2 instance (`ec2-54-161-50-171.compute-1.amazonaws.com`, port 5000) and tested with Postman in JSON format. That instance is no longer running, so use the Docker setup above to try it.

## 2026 update

- **Fixed:** a wrong password now stops the plagiarism check with `302`. Before, the check still ran and took a token.
- **Fixed:** the admin password is no longer written in the code. It comes from the `ADMIN_PASSWORD` environment variable, is compared in constant time, and refills are disabled when it isn't set.
- **Added:** validation for missing fields, non-JSON bodies and refill amounts.
- **Improved:** spaCy now loads once when the app starts, instead of on every request, and uses `en_core_web_md`, whose word vectors give more meaningful similarity scores than the small model.
- **Updated:** pinned all library versions, moved to Python 3.12, spaCy 3.8 and PyMongo 4, and removed the old spaCy 2.3 model file and a duplicate Dockerfile.
- **Changed:** debug mode is off unless `FLASK_DEBUG=1`, and the MongoDB address can be set with `MONGO_URI`.
- **Added:** automated tests.

## Project structure

```
plagiarism-api/
├── docker-compose.yml     # runs the web and db services
├── .env.example           # template for the admin password
├── requirements-dev.txt   # test dependencies
├── db/
│   └── Dockerfile         # MongoDB 4.2.8
├── tests/
│   └── test_app.py
└── web/
    ├── Dockerfile         # Python 3.12 image for the API
    ├── requirements.txt   # includes the spaCy English model
    └── app.py             # Flask-RESTful resources: Register, Detect, Refill
```
