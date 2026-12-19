# plagiarism-api

A text plagiarism detection REST API built with Python, Flask, MongoDB and spaCy, and run as two Docker containers. A registered user sends two texts, and the API returns a similarity score between them, calculated with spaCy's natural language processing (NLP) model. Each check costs a token, and an admin can refill a user's tokens.

Built in July 2020.

## Tech stack

- **Python 3** with **Flask** and **Flask-RESTful**
- **spaCy** with the `en_core_web_sm` English model, to compare the two texts
- **MongoDB 4.2** through **PyMongo**
- **Bcrypt** for password hashing
- **Docker** and **Docker Compose**: one container for the API (`web`) and one for the database (`db`)

## How it works

- A new user registers with a unique username and a password. The password is hashed with Bcrypt before it's stored, and the account starts with 6 tokens.
- For each plagiarism check, the API loads both texts into spaCy and compares them with `similarity()`. The score runs from 0 to 1, and the closer it is to 1, the more similar the texts are.
- Each check takes 1 token. With no tokens left, the user has to be refilled by an admin.

## Endpoints

All endpoints take a JSON body with a `POST` request.

| Endpoint | Body | What it does |
|---|---|---|
| `/register` | `username`, `password` | Creates the user with 6 tokens |
| `/detect` | `username`, `password`, `text1`, `text2` | Returns the similarity score and takes 1 token |
| `/refill` | `username`, `admin_pw`, `refill` | Sets the user's token balance |

Each response includes a `status` and a `msg` field:

| Status | Meaning |
|---|---|
| `200` | Success. `/detect` also returns `similarity` |
| `301` | Invalid username (or, on `/register`, the username is taken) |
| `303` | Out of tokens |
| `304` | Invalid admin password |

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
docker compose up --build
```

The API then runs at `http://localhost:5000`. You can test it with Postman or `curl`, as in the example above. The `web` image installs the spaCy English model from the `en_core_web_sm-2.3.1.tar.gz` file in the `web` folder.

Note: the project was built in 2020 with PyMongo 3.x and spaCy 2.3, and `web/requirements.txt` doesn't pin versions. To run it today, change those lines to `pymongo<4` and `spacy<3`: PyMongo 4 removed methods the app uses, and the included model only works with spaCy 2.3.

## Deployment

In 2020 the API was deployed on an AWS EC2 instance (`ec2-54-161-50-171.compute-1.amazonaws.com`, port 5000) and tested with Postman in JSON format. That instance is no longer running, so use the Docker setup above to try it.

## Project structure

```
plagiarism-api/
├── docker-compose.yml   # runs the web and db services
├── Dockerfile           # MongoDB 4.2.8 (same as db/Dockerfile)
├── db/
│   └── Dockerfile       # MongoDB 4.2.8
└── web/
    ├── Dockerfile       # Python 3 image; installs the spaCy model
    ├── requirements.txt
    ├── en_core_web_sm-2.3.1.tar.gz
    └── app.py           # Flask-RESTful resources: Register, Detect, Refill
```
